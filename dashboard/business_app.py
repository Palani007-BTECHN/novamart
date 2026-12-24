
"""NovaMart Business Analytics Dashboard."""

from pathlib import Path

import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parents[1]
REPORT_DIR = BASE_DIR / "reports" / "sql"

st.set_page_config(
    page_title="NovaMart Business Analytics",
    page_icon="📊",
    layout="wide"
)

st.title("NovaMart Business Analytics")
st.caption("Sales performance | Products | Stores | Data quality")

# Load SQL reports
@st.cache_data
def load_report(filename):
    path = REPORT_DIR / filename
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


daily = load_report("q02_daily_net_sales.csv")
stores = load_report("q03_sales_by_store_and_region.csv")
categories = load_report("q04_sales_by_category.csv")
products = load_report("q05_top_five_products.csv")
rejections = load_report("q08_rejections_by_reason.csv")

reports = {
    "Daily sales": daily,
    "Store sales": stores,
    "Category sales": categories,
    "Top products": products,
    "Rejection analysis": rejections,
}

missing = [name for name, frame in reports.items() if frame.empty]

if missing:
    st.error("Missing or empty SQL reports: " + ", ".join(missing))
    st.stop()

# Sidebar filters
st.sidebar.header("Dashboard Filters")

regions = ["All"] + sorted(stores["region"].dropna().unique().tolist())
selected_region = st.sidebar.selectbox("Select region", regions)

if selected_region == "All":
    filtered_stores = stores.copy()
else:
    filtered_stores = stores[stores["region"] == selected_region]

# KPI metrics
total_sales = categories["net_sales"].sum()
total_orders = categories["orders"].sum()
total_units = categories["units"].sum()
total_stores = stores["store_id"].nunique()

st.subheader("Business Overview")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Net Sales", f"₹{total_sales:,.2f}")
c2.metric("Orders", f"{total_orders:,}")
c3.metric("Units Sold", f"{total_units:,}")
c4.metric("Stores", f"{total_stores:,}")

st.divider()

# Daily sales trend
st.subheader("Daily Net Sales Trend")

daily["order_date"] = pd.to_datetime(daily["order_date"])
daily = daily.sort_values("order_date")

st.line_chart(
    daily.set_index("order_date")[["net_sales"]],
    y_label="Net Sales (₹)"
)

# Category performance
left, right = st.columns(2)

with left:
    st.subheader("Sales by Category")
    category_chart = categories.set_index("category")[["net_sales"]]
    st.bar_chart(category_chart, y_label="Net Sales (₹)")

with right:
    st.subheader("Units Sold by Category")
    units_chart = categories.set_index("category")[["units"]]
    st.bar_chart(units_chart, y_label="Units")

st.divider()

# Regional and store performance
st.subheader("Store and Regional Performance")

region_summary = (
    filtered_stores.groupby("region", as_index=False)
    .agg(net_sales=("net_sales", "sum"), orders=("orders", "sum"))
)

left, right = st.columns(2)

with left:
    st.write("Regional Sales")
    st.bar_chart(region_summary.set_index("region")[["net_sales"]])

with right:
    st.write("Store Sales")
    st.bar_chart(
        filtered_stores.sort_values("net_sales", ascending=False)
        .set_index("store_name")[["net_sales"]]
    )

st.dataframe(
    filtered_stores.sort_values("net_sales", ascending=False),
    use_container_width=True
)

# Top five products
st.divider()
st.subheader("Top Five Products")

st.bar_chart(
    products.sort_values("net_sales")
    .set_index("product_name")[["net_sales"]]
)

st.dataframe(products, use_container_width=True)

# Rejection analysis
st.divider()
st.subheader("Data Quality and Rejection Analysis")

rejection_summary = (
    rejections.groupby("issue_type", as_index=False)["records"].sum()
)

left, right = st.columns(2)

with left:
    st.write("Rejected vs Review Records")
    st.bar_chart(
        rejection_summary.set_index("issue_type")[["records"]]
    )

with right:
    st.write("Rejection Reasons")
    st.dataframe(
        rejections.sort_values("records", ascending=False),
        use_container_width=True
    )

st.caption(
    "Source: NovaMart SQL business reports in reports/sql. "
    "Refresh SQL reports after a new ETL batch to update this dashboard."
)

if st.button("Refresh dashboard data"):
    st.cache_data.clear()
    st.rerun()
