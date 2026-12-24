from sqlalchemy import text

from src.member3_loading.pipeline import run_pipeline
from src.member4_reporting.reconcile import reconcile
from src.member4_reporting.sql_reports import run_reports
from src.member4_reporting.verify import verify


def test_reports_reconciliation_and_verification(settings, database, tmp_path):
    run = run_pipeline(settings, "batch1")
    assert reconcile(database, run["run_id"])[1]
    assert verify(database)[1]
    reports = run_reports(database, tmp_path / "sql")
    assert len(reports) == 10
    assert reports["q01_orders_and_net_sales_for_run"].total_orders[0] == run["inserted_count"]
    with database.begin() as conn:
        conn.execute(text("UPDATE sales SET net_sales = net_sales + 1 LIMIT 1"))
    assert not reconcile(database, run["run_id"])[1]
    assert not verify(database)[1]
