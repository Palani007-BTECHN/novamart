# Incident demonstration guide
`python -m src.member4_reporting.incidents` runs all ten automatically and writes evidence.
To show one live, copy `data/source/sales_orders.csv` to `data/incidents/demo.csv`, make the
change, and run `python run_pipeline.py --sales-file data/incidents/demo.csv`.

| ID | Inject | Diagnosis (where to look) | Controlled handling | Corrective action |
|---|---|---|---|---|
| INC-01 Missing field | Delete the `discount` column | Log: SchemaError in stage extract | Fails before any load | Restore the column, rerun |
| INC-02 Wrong type | Quantity = `three` | `rejected_records`: INVALID_QUANTITY | Row quarantined, others load | Fix the value, rerun |
| INC-03 Duplicate delivery | Run batch1 twice | Run summary: inserted 0, unchanged 51 | Primary key + compare | None needed |
| INC-04 Broken reference | product_id = `P999` | UNKNOWN_PRODUCT, issue_type review | Row quarantined | Add the product or fix the ID, rerun |
| INC-05 DB unavailable | Admin PowerShell: `net stop MySQL80` | Log shows connection refused | Retries, exit code 1, local log | `net start MySQL80`, rerun |
| INC-06 Partial load | `python run_pipeline.py --batch batch1 --fail-after 20` (empty database) | Run failed, loaded 20 | Committed chunks stay consistent | Rerun: 20 unchanged, rest inserted |
| INC-07 Wrong totals | `UPDATE sales SET gross_amount=gross_amount+500, net_sales=net_sales+500 WHERE order_id='ORD1001';` | `reconcile` FAIL, discrepancies CSV names the order | Verification/reconciliation flags it | Rerun the file that holds the order in full mode |
| INC-08 Invalid date | order_date = `31-02-2026` | INVALID_ORDER_DATE | Row quarantined | Correct the date, rerun |
| INC-09 Empty input | Header only, or a 0-byte file | EmptyInputError | Fail (header only can be set to warn) | Get the file resent |
| INC-10 Logging gap | `python run_pipeline.py --simulate-crash transform` | `etl_run_log` has stage, error, end_time | `finally` block; killed runs closed next run | Rerun |

The service name may differ; check it in Windows Services. For INC-07, pick the order named in the
discrepancies file. The design choice for an empty file is **fail**, so management never
receives a report that silently shows zero sales.
