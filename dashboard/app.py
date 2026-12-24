"""Member 4: NovaMart monitoring dashboard (live MySQL data).  streamlit run dashboard/app.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st

from src.common.config import load_settings
from src.common.logging_setup import get_logger
from src.member3_loading.database import connect

st.set_page_config(page_title="NovaMart ETL monitor", layout="wide")
st.title("NovaMart ETL monitor")


def query(engine, sql):
    with engine.connect() as conn:
        cursor = conn.exec_driver_sql(sql)
        return pd.DataFrame(cursor.fetchall(), columns=list(cursor.keys()))


try:
    settings = load_settings()
    engine = connect(settings, get_logger(settings.logs_dir), create=False)
    runs = query(engine, "SELECT * FROM etl_run_log ORDER BY start_time DESC LIMIT 25")
    sales = query(engine, "SELECT s.order_id, s.order_date, s.quantity, s.gross_amount, s.net_sales, "
                  "p.product_name, p.category, t.store_name FROM sales s "
                  "JOIN products p USING (product_id) JOIN stores t USING (store_id)")
except Exception as exc:
    st.error(f"Cannot read the warehouse. Check that MySQL is running and .env is correct.\n\n{exc}")
    st.stop()

st.button("Refresh data")
if runs.empty:
    st.info("No runs yet. Run: python run_pipeline.py --batch batch1")
    st.stop()

for column in ("quantity", "gross_amount", "net_sales"):
    sales[column] = sales[column].astype(float)

latest = runs.iloc[0]
message = f"Latest run {latest.run_id}: {latest.status}"
{"success": st.success, "partial_success": st.warning, "failed": st.error}.get(latest.status, st.info)(message)
if latest.status == "failed":
    st.write(f"Failed in stage “{latest.error_stage}”: {latest.error_details}")

top = st.columns(4)
top[0].metric("Total orders", f"{len(sales):,}")
top[1].metric("Units sold", f"{sales.quantity.sum():,.0f}")
top[2].metric("Gross sales", f"₹{sales.gross_amount.sum():,.2f}")
top[3].metric("Net revenue", f"₹{sales.net_sales.sum():,.2f}")

checked = runs[runs.source_row_count > 0]
if not checked.empty:
    run = checked.iloc[0]
    st.subheader("Data quality of the latest processed batch")
    st.caption(f"{run.run_id}, file {run.source_file}")
    bottom = st.columns(3)
    bottom[0].metric("Accepted records", int(run.valid_row_count))
    bottom[1].metric("Rejected records", int(run.rejected_row_count))
    bottom[2].metric("Data quality", f"{100 * run.valid_row_count / run.source_row_count:.1f}%")

if not sales.empty:
    st.subheader("Daily net sales")
    daily = sales.assign(order_date=sales.order_date.astype(str)).groupby("order_date").net_sales.sum()
    st.line_chart(daily)
    left, right = st.columns(2)
    left.subheader("Sales by category")
    left.bar_chart(sales.groupby("category").net_sales.sum())
    right.subheader("Top five products")
    right.dataframe(sales.groupby("product_name").net_sales.sum().nlargest(5).reset_index(),
                    hide_index=True)
    st.subheader("Sales by store")
    st.bar_chart(sales.groupby("store_name").net_sales.sum())

st.subheader("Recent ETL runs")
st.dataframe(runs[["run_id", "batch_name", "load_mode", "status", "start_time", "duration_seconds",
                   "source_row_count", "valid_row_count", "rejected_row_count", "inserted_count",
                   "updated_count", "error_details"]], hide_index=True)
