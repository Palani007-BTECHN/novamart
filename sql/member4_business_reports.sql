-- Member 4: the ten minimum queries. Run the whole script in MySQL Workbench.
USE NovaMart_ETL_DB;

-- Choose a run. Default: the latest run that wrote rows. Or: SET @run_id = 'RUN-...'
SET @run_id = (SELECT run_id FROM etl_run_log WHERE loaded_row_count > 0 ORDER BY start_time DESC LIMIT 1);

-- name: q01_orders_and_net_sales_for_run
SELECT @run_id AS run_id, COUNT(*) AS total_orders, COALESCE(SUM(net_sales),0) AS net_sales
FROM sales WHERE run_id = @run_id;

-- name: q02_daily_net_sales
SELECT order_date, COUNT(*) AS orders, SUM(net_sales) AS net_sales
FROM sales GROUP BY order_date ORDER BY order_date;

-- name: q03_sales_by_store_and_region
SELECT t.region, t.store_id, t.store_name, COUNT(*) AS orders, SUM(s.net_sales) AS net_sales
FROM sales s JOIN stores t ON t.store_id = s.store_id
GROUP BY t.region, t.store_id, t.store_name ORDER BY t.region, net_sales DESC;

-- name: q04_sales_by_category
SELECT p.category, COUNT(*) AS orders, SUM(s.quantity) AS units, SUM(s.net_sales) AS net_sales
FROM sales s JOIN products p ON p.product_id = s.product_id
GROUP BY p.category ORDER BY net_sales DESC;

-- name: q05_top_five_products
SELECT p.product_id, p.product_name, SUM(s.net_sales) AS net_sales
FROM sales s JOIN products p ON p.product_id = s.product_id
GROUP BY p.product_id, p.product_name ORDER BY net_sales DESC, p.product_id LIMIT 5;

-- name: q06_missing_references
SELECT g.run_id, g.order_id, g.customer_id, g.product_id, g.store_id,
       c.customer_id IS NULL AS missing_customer,
       p.product_id IS NULL AS missing_product,
       t.store_id IS NULL AS missing_store
FROM staging_sales g
LEFT JOIN customers c ON c.customer_id = TRIM(g.customer_id)
LEFT JOIN products p ON p.product_id = TRIM(g.product_id)
LEFT JOIN stores t ON t.store_id = TRIM(g.store_id)
WHERE c.customer_id IS NULL OR p.product_id IS NULL OR t.store_id IS NULL
ORDER BY g.run_id, g.source_row;

-- name: q07_duplicate_order_ids
SELECT 'staging' AS location, run_id, order_id, COUNT(*) AS copies
FROM staging_sales GROUP BY run_id, order_id HAVING COUNT(*) > 1
UNION ALL
SELECT 'target', NULL, order_id, COUNT(*) FROM sales GROUP BY order_id HAVING COUNT(*) > 1;

-- name: q08_rejections_by_reason
SELECT rejection_reason, issue_type, COUNT(*) AS records
FROM rejected_records GROUP BY rejection_reason, issue_type ORDER BY records DESC, rejection_reason;

-- name: q09_runs_by_status
SELECT status, COUNT(*) AS runs FROM etl_run_log GROUP BY status;

-- name: q10_count_comparison
SELECT run_id, status, source_row_count, valid_row_count, rejected_row_count, loaded_row_count,
       unchanged_count, skipped_count,
       source_row_count - valid_row_count - rejected_row_count AS unaccounted_source_rows,
       valid_row_count - loaded_row_count - unchanged_count - skipped_count AS unprocessed_valid_rows
FROM etl_run_log ORDER BY start_time;
