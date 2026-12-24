"""Member 4: run the post-load verification SQL and save the report."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.common.sqlutil import statements


def verify(engine, folder: Path | None = None) -> tuple:
    results = []
    with engine.connect() as conn:
        for name, sql in statements("member4_verification.sql"):
            bad = conn.exec_driver_sql(sql).fetchall()
            results.append({"check": name, "failing_rows": len(bad),
                            "status": "PASS" if not bad else "FAIL",
                            "examples": ", ".join(str(r[0]) for r in bad[:5])})
    frame = pd.DataFrame(results)
    if folder:
        frame.to_csv(folder / "validation_report.csv", index=False)
    return frame, bool((frame["status"] == "PASS").all())
