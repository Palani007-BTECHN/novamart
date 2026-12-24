"""NovaMart ETL entry point.  Run `python run_pipeline.py --help`."""
from __future__ import annotations

import argparse
import sys

from src.common.config import load_settings
from src.common.errors import ETLError
from src.common.logging_setup import get_logger
from src.member3_loading.database import connect
from src.member3_loading.pipeline import run_pipeline


def main() -> int:
    parser = argparse.ArgumentParser(description="NovaMart automated ETL pipeline")
    parser.add_argument("--init-db", action="store_true", help="create the database and tables, then exit")
    parser.add_argument("--reset-db", action="store_true", help="DROP the database, recreate it, then exit")
    parser.add_argument("--batch", help="batch name from config.ini (batch1, batch2)")
    parser.add_argument("--sales-file", help="load this sales CSV instead of a configured batch")
    parser.add_argument("--mode", choices=["full", "incremental"])
    parser.add_argument("--fail-after", type=int, help="demo: stop after N sales rows are committed")
    parser.add_argument("--simulate-crash", choices=["extract", "validate", "transform", "load"],
                        help="demo: raise an error in this stage")
    parser.add_argument("--config", help="alternative config.ini")
    args = parser.parse_args()
    try:
        settings = load_settings(args.config)
        if args.init_db or args.reset_db:
            connect(settings, get_logger(settings.logs_dir), reset=args.reset_db).dispose()
            print(f"Database {settings.db_name} is ready.")
            return 0
        record = run_pipeline(settings, args.batch, args.sales_file, args.mode,
                              args.fail_after, args.simulate_crash)
    except ETLError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 1 if record["status"] == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())
