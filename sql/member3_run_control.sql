-- Member 3: run control and recovery checks (MySQL Workbench).
USE NovaMart_ETL_DB;

SELECT * FROM etl_run_log ORDER BY start_time DESC;

-- Failed runs and how far each one got
SELECT run_id, error_stage, valid_row_count, loaded_row_count, error_details
FROM etl_run_log WHERE status = 'failed' ORDER BY start_time DESC;

-- Proof of idempotency: these two numbers must be equal
SELECT COUNT(*) AS sales_rows, COUNT(DISTINCT order_id) AS distinct_orders FROM sales;

-- Rows each run actually wrote
SELECT run_id, load_action, COUNT(*) AS row_count
FROM staging_sales GROUP BY run_id, load_action ORDER BY run_id, load_action;
