# NovaMart – Automated ETL Pipeline Development and Troubleshooting

CSV files → Extract → Validate → Transform → MySQL → Reconcile → Reports and dashboard.

![Architecture](docs/architecture.png)

## Who owns what
| Member | Module | Folders and files |
|---|---|---|
| 1 | Extraction and profiling | `src/member1_extraction`, `data/source`, `sql/member1_*`, `tests/test_member1.py` |
| 2 | Validation and transformation | `src/member2_transformation`, `sql/member2_*`, `tests/test_member2.py` |
| 3 | Database, loading, recovery | `src/member3_loading`, `src/common`, `config`, `run_pipeline.py`, `sql/member3_*`, `tests/test_member3.py` |
| 4 | Reconciliation, reports, dashboard | `src/member4_reporting`, `dashboard`, `scripts`, `sql/member4_*`, `tests/test_member4.py` |

## Setup on Windows with VS Code
Needs Python 3.10+, MySQL Server 8.0.19+ (running), MySQL Workbench and VS Code.

1. Extract the ZIP. In VS Code choose **File > Open Folder** and pick `NovaMart_ETL_Hackathon`.
2. Open **Terminal > New Terminal** (PowerShell) and run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env        # type your MySQL password, save, close
```
3. In VS Code press Ctrl+Shift+P, choose **Python: Select Interpreter**, pick `.venv`.
4. If `Activate.ps1` is allowed, run `.\.venv\Scripts\Activate.ps1`; then `python` means the venv.
   If it is blocked, type `.\.venv\Scripts\python.exe` wherever this file says `python`.

Host, port and user are in `config/config.ini`. Put the password only in `.env`.

## Run
```powershell
python run_pipeline.py --init-db                          # create database and tables
python -m src.member1_extraction.profile                  # source profiling
python run_pipeline.py --batch batch1                     # first load
python run_pipeline.py --batch batch1                     # same batch: 0 inserts
python run_pipeline.py --batch batch2 --mode incremental  # only new order_ids
python run_pipeline.py --batch batch2 --mode full         # applies the one corrected order
python -m src.member4_reporting.reconcile                 # latest completed run
python -m src.member4_reporting.sql_reports               # ten queries to reports/sql
python -m src.member4_reporting.incidents                 # INC-01..10 on a _demo database
python -m streamlit run dashboard/app.py                  # http://localhost:8501
python -m pytest -q                                       # uses a _test database
```
`--reset-db` **deletes** the configured database and recreates it. The incident runner drops
`NovaMart_ETL_DB_demo`; the tests drop `NovaMart_ETL_DB_test`.

In MySQL Workbench, open any file in `sql/` and run it. `member3_schema.sql` can create the schema by hand.

## Behaviour
- **Status:** `success` = all rows loaded cleanly; `partial_success` = run completed but some rows
  were rejected or flagged; `failed` = stopped. A failed partial load still reports committed rows.
- The sample batches contain bad rows on purpose, so `partial_success` is the expected result.
- **full mode:** inserts new orders, updates changed ones. **incremental:** inserts new `order_id`s only.
- **Counts:** source = valid + rejected; valid = inserted + updated + unchanged + skipped.
  `loaded_row_count` = inserted + updated.
- **Duplicates:** `order_id` is the primary key, and repeats inside one file are rejected.
- **Recovery:** sales are committed in chunks (`chunk_size`). Rerun the same batch after a failure.
  If MySQL is down the run is written to `logs/run_log.jsonl` and copied to MySQL on the next run.

## Outputs
| Output | Location |
|---|---|
| Profile, rejects, scorecard, reconciliation, verification, run summary, reporting data | `reports/runs/<run_id>/` |
| Processed and rejected records | `data/processed/`, `data/rejected/` |
| Logs | `logs/etl_pipeline.log`, `logs/run_log.jsonl`, table `etl_run_log` |
| Incident evidence | `reports/incidents/incident_evidence.md` |

The outputs shipped in the ZIP were produced on Linux with MySQL 8.0.46 and Python 3.12.
Run the commands yourselves so that your submission shows your own machine.

## Limitations
- Each file is processed in memory, so this is meant for small and medium batches.
- Dates must be `YYYY-MM-DD` unless you add formats in `config.ini`.
- Master data is validated against the current master files. Deletions are not propagated.
- One currency; no tax or returns handling. A master email conflicting with a different
  existing customer_id can overwrite that row's details and fail the load, so keep emails unique.
- In full mode the last file processed wins: rerunning batch1 after batch2 restores the old value of the
  corrected order.
- One pipeline run at a time (MySQL named lock). No scheduler is included; use Windows Task
  Scheduler with `.venv\Scripts\python.exe run_pipeline.py` for daily automation.
- The dashboard has no login. Run it on your own machine only.
