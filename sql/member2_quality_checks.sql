-- Member 2: inspect quarantine and confirm transformations.
USE NovaMart_ETL_DB;

SELECT run_id, source_file, source_row, record_key, rejection_reason, issue_type
FROM rejected_records ORDER BY rejected_at DESC, source_row;

SELECT record_key, rejection_reason FROM rejected_records WHERE issue_type = 'review';

SELECT DISTINCT city FROM customers ORDER BY city;
SELECT DISTINCT category FROM products ORDER BY category;

SELECT order_id, quantity, unit_price, discount, gross_amount, net_sales FROM sales LIMIT 10;
