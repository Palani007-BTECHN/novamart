# PDF requirement → where it is implemented
| Requirement | Implementation |
|---|---|
| A Extract and profile | `member1_extraction/extract.py`, `profile.py` |
| B Validate and quarantine | `member2_transformation/validate.py`, table `rejected_records` |
| C Transform | `member2_transformation/transform.py` |
| D Warehouse | `sql/member3_schema.sql` (plus `staging_sales`) |
| E Run control, F Monitor | `member3_loading/pipeline.py`, `member4_reporting/reconcile.py` |
| G Recover and rerun | `loader.py`, `run_log.py` |
| H Configuration | `config/config.ini`, `.env` |
| I Reusable structure | `extract_data`, `validate_data`, `transform_data`, `load_sales` / `load_masters` (load stage), `log_run`, `main` |
| J Incremental load | `--mode incremental`, `data/source/sales_orders_batch2.csv` |
| K Scorecard, L Run summary | `scorecard.py`, `run_summary.csv` |
| M Post-load verification | `sql/member4_verification.sql`, `validation_report.csv` |
| INC-01 to INC-10 | `incidents.py`, `docs/INCIDENT_GUIDE.md` |
| Ten SQL queries | `sql/member4_business_reports.sql` |
| Screenshots and demo video | **Team action:** see the evidence and presentation guides |
| Contribution reports | **Team action:** complete `docs/contributions/` |
