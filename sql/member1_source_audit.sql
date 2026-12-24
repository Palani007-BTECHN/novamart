-- Member 1: check what was extracted from the source files.
USE NovaMart_ETL_DB;

SELECT 'customers' AS table_name, COUNT(*) AS row_count FROM customers
UNION ALL SELECT 'products', COUNT(*) FROM products
UNION ALL SELECT 'stores', COUNT(*) FROM stores
UNION ALL SELECT 'staging_sales', COUNT(*) FROM staging_sales;

SELECT run_id, COUNT(*) AS extracted_rows,
       SUM(TRIM(order_id) = '') AS null_order_id,
       SUM(TRIM(store_id) = '') AS null_store_id,
       COUNT(*) - COUNT(DISTINCT order_id) AS repeated_order_ids
FROM staging_sales GROUP BY run_id;
