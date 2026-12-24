-- Member 4: post-load verification. Every query must return NO rows.
USE NovaMart_ETL_DB;

-- name: valid_foreign_key_references
SELECT s.order_id FROM sales s
LEFT JOIN customers c ON c.customer_id = s.customer_id
LEFT JOIN products p ON p.product_id = s.product_id
LEFT JOIN stores t ON t.store_id = s.store_id
WHERE c.customer_id IS NULL OR p.product_id IS NULL OR t.store_id IS NULL;

-- name: non_negative_order_totals
SELECT order_id FROM sales WHERE net_sales < 0 OR gross_amount < 0;

-- name: positive_quantities
SELECT order_id FROM sales WHERE quantity <= 0;

-- name: no_duplicate_order_ids
SELECT order_id FROM sales GROUP BY order_id HAVING COUNT(*) > 1;

-- name: net_sales_matches_formula
SELECT order_id FROM sales
WHERE gross_amount <> ROUND(quantity * unit_price, 2) OR net_sales <> gross_amount - discount;
