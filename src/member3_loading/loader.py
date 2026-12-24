"""Member 3: staging, master upserts and idempotent sales loading."""
from __future__ import annotations

import json

from sqlalchemy import bindparam, text

from src.common.errors import SimulatedFailure

SALE_COLUMNS = ["order_id", "order_date", "customer_id", "product_id", "store_id",
                "quantity", "unit_price", "discount", "gross_amount", "net_sales"]
RAW_COLUMNS = ["order_id", "order_date", "customer_id", "product_id",
               "quantity", "unit_price", "discount", "store_id"]
MONEY = {"unit_price", "discount", "gross_amount", "net_sales"}


def _upsert(table: str, columns: list, key: str):
    updates = ", ".join(f"{c}=new.{c}" for c in columns if c != key)
    return text(f"INSERT INTO {table} ({', '.join(columns)}) "
                f"VALUES ({', '.join(':' + c for c in columns)}) AS new "
                f"ON DUPLICATE KEY UPDATE {updates}")


def stage_and_quarantine(engine, run_id, raw_sales, rejected, sales_file) -> None:
    bad_rows = set(rejected.loc[rejected["source_file"] == sales_file, "source_row"])
    staged = [{**row, "run_id": run_id, "source_row": i + 2,
               "load_action": "rejected" if i + 2 in bad_rows else "pending"}
              for i, row in enumerate(raw_sales.to_dict("records"))]
    columns = ["run_id", "source_row", *RAW_COLUMNS, "load_action"]
    with engine.begin() as conn:
        if staged:
            conn.execute(text(
                f"INSERT INTO staging_sales ({', '.join(columns)}) "
                f"VALUES ({', '.join(':' + c for c in columns)})"), staged)
        if len(rejected):
            conn.execute(text(
                "INSERT INTO rejected_records (run_id, source_file, source_row, record_key, "
                "rejection_reason, issue_type, raw_data) VALUES (:run_id, :source_file, "
                ":source_row, :record_key, :rejection_reason, :issue_type, :raw_data)"),
                [{**r, "run_id": run_id} for r in rejected.to_dict("records")])


def load_masters(engine, tables: dict) -> None:
    with engine.begin() as conn:
        for name, key in (("customers", "customer_id"), ("products", "product_id"),
                          ("stores", "store_id")):
            frame = tables[name]
            if len(frame):
                conn.execute(_upsert(name, list(frame.columns), key), frame.to_dict("records"))


def _same(existing: dict, incoming: dict) -> bool:
    for column in SALE_COLUMNS[1:]:
        old, new = existing[column], incoming[column]
        if column in MONEY:
            old, new = round(float(old), 2), round(float(new), 2)
        if old != new:
            return False
    return True


def load_sales(engine, run_id, sales, mode, chunk_size, counts, fail_after=None) -> None:
    """Load in committed chunks. 'counts' always reflects what was committed.

    full        : insert new orders, update changed ones, leave identical ones.
    incremental : insert only order_ids that are not in the warehouse yet.
    """
    rows = sales.to_dict("records")
    lookup = text(f"SELECT {', '.join(SALE_COLUMNS)} FROM sales WHERE order_id IN :ids") \
        .bindparams(bindparam("ids", expanding=True))
    upsert = _upsert("sales", SALE_COLUMNS + ["run_id"], "order_id")
    mark = text("UPDATE staging_sales SET load_action=:action "
                "WHERE run_id=:run_id AND source_row=:source_row")
    done = 0
    while done < len(rows):
        if fail_after is not None and done >= fail_after:
            raise SimulatedFailure(f"Injected partial load: stopped after {done} of {len(rows)} rows")
        size = chunk_size if fail_after is None else min(chunk_size, fail_after - done)
        chunk = rows[done:done + size]
        tally = {"inserted": 0, "updated": 0, "unchanged": 0, "skipped": 0}
        with engine.begin() as conn:                      # one transaction per chunk
            found = {r["order_id"].upper(): dict(r) for r in conn.execute(
                lookup, {"ids": [r["order_id"] for r in chunk]}).mappings()}
            writes, marks = [], []
            for row in chunk:
                old = found.get(row["order_id"].upper())
                if old is None:
                    action = "inserted"
                elif mode == "incremental":
                    action = "skipped"
                elif _same(old, row):
                    action = "unchanged"
                else:
                    action = "updated"
                tally[action] += 1
                marks.append({"action": action, "run_id": run_id, "source_row": row["source_row"]})
                if action in ("inserted", "updated"):
                    writes.append({**{c: row[c] for c in SALE_COLUMNS}, "run_id": run_id})
            if writes:
                conn.execute(upsert, writes)
            conn.execute(mark, marks)
        for action, number in tally.items():              # only after a successful commit
            counts[f"{action}_count"] += number
        counts["loaded_row_count"] = counts["inserted_count"] + counts["updated_count"]
        done += len(chunk)
