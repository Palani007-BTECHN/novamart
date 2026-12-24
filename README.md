# NovaMart — Automated ETL Pipeline Development and Troubleshooting

An end-to-end retail data engineering project that automates CSV extraction, data profiling, validation, transformation, MySQL loading, reconciliation, run logging, and business reporting.

## Project Overview

Retail data may contain missing values, duplicate transactions, invalid dates, inconsistent formats, and unknown customer, product, or store references. The NovaMart pipeline processes source data through controlled ETL stages, quarantines invalid records, loads accepted data into MySQL, and provides dashboards for monitoring and analysis.

### Pipeline Flow

```mermaid
flowchart LR
    A["Source CSV files<br/>Customers · Products · Stores · Sales"] --> B["Extract & Profile"]
    B --> C["Validate"]
    C -->|Accepted| D["Transform<br/>Python / Pandas"]
    C -->|Rejected| Q["Quarantine<br/>Rejected records"]
    D --> E["Load<br/>MySQL"]
    E --> F["Reconcile<br/>Counts & totals"]
    F --> G["Report<br/>SQL + dashboards"]
    E --> L["Run log<br/>MySQL + local JSONL"]
```

## Team G — Members and Responsibilities

| Member | Name | HCL ID | USN | Assigned Role | Responsibilities |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Team Leader / Member 4** | **GUGGILLA PALANI KUMAR REDDY** | HCLTFP2283134 | 23BTREC035 | **Team Leader & Data Quality Analyst** | Profiling, validation, rejected rows, quality scorecard, task allocation, common table structures and relationships, architecture guidance, integration coordination, and documentation. |
| **Member 1** | **MADDE PAVAN** | HCLTFP2283133 | 23BTLEI001 | **Monitoring and Reporting Lead** | Reconciliation, incident tracking, SQL reports, monitoring and Excel dashboards, exports, documentation, and final demonstration. |
| **Member 2** | **K BALARAM** | HCLTFP2263489 | 23BTRCCL201 | **Database and Recovery Engineer** | MySQL database and tables, data loading, database relationships, run control, and stop/restart recovery testing. |
| **Member 3** | **GUNJI CHANIKYA** | HCLTFP2316251 | 23BTRCA055 | **Pipeline Developer** | Data transformation, configuration, batch loading, shared utilities, and pipeline execution. |

### Team Leadership

As team leader, Palani allocated technical tasks among four members, established common table structures and relationships, coordinated individual contributions, provided architectural guidance, and organised documentation for the integrated data warehouse solution.

## Technology Stack

| Area | Technologies |
| :--- | :--- |
| Programming | Python |
| Data processing | Pandas, NumPy |
| Database | MySQL, MySQL Workbench |
| Database connectivity | MySQL Connector for Python |
| Querying and analysis | SQL, joins, aggregate functions |
| Monitoring | Streamlit |
| Business reporting | Excel dashboard and exported reports |
| Collaboration | Git and GitHub |

## ETL Implementation

### 1. Extract and Profile

Reads retail CSV files for customers, products, stores, and sales orders. The extraction stage inspects schemas and profiles source data before validation.

### 2. Validate and Quarantine

Business rules check required identifiers and dates, duplicate order IDs, customer/product/store references, product activity, numeric quantity and unit price, and discount constraints. Invalid rows are written to rejected-record outputs with reasons.

Example rejection reasons include:
- `INVALID_ORDER_DATE`
- `INVALID_QUANTITY`
- `DISCOUNT_EXCEEDS_GROSS`
- `DUPLICATE_ORDER_ID`
- `INACTIVE_PRODUCT`
- `INVALID_DISCOUNT`
- `INVALID_UNIT_PRICE`
- `MISSING_STORE_ID`
- `UNKNOWN_CUSTOMER`
- `UNKNOWN_PRODUCT`

### 3. Transform

Python and Pandas standardise text, normalise city names, convert dates and numeric fields, and prepare clean master and sales datasets.

```text
gross_amount = quantity * unit_price
net_sales    = gross_amount - discount
```

### 4. Load

Loads transformed records into MySQL using controlled batch operations. The pipeline supports full and incremental modes, chunked loading, and duplicate-safe processing.

### 5. Reconcile and Log

Compares source, accepted, rejected, and warehouse counts. Each run receives a unique `run_id`; run information is maintained in MySQL `etl_run_log` and a local JSONL log for traceability and recovery.

### 6. Report

Provides a Streamlit ETL monitor and Excel dashboard with daily net sales, category sales, top products, store sales, rejection analysis, run status, and data-quality indicators.

## Repository Layout

The following is the intended logical layout based on the team's allocation. Keep paths aligned with the actual files committed to GitHub.

```text
novamart/
├── src/
│   ├── member1_extraction/
│   ├── member2_transformation/
│   ├── member3_loading/
│   └── member4_reporting/
├── config/
├── data/
│   ├── source/
│   ├── processed/
│   └── rejected/
├── sql/
│   ├── member1/
│   ├── member2/
│   ├── member3/
│   └── member4/
├── tests/
├── scripts/
├── dashboard/
├── docs/
├── run_pipeline.py
├── export_excel.py
├── requirements.txt
├── .env.example
└── README.md
```

## Setup and Execution

### Prerequisites

- Python 3.10+
- MySQL Server and MySQL Workbench
- Git

### 1. Clone the repository

```bash
git clone https://github.com/Palani007-BTECHN/novamart.git
cd novamart
```

### 2. Create a virtual environment

**Windows PowerShell**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure MySQL

Create a local `.env` file using `.env.example` as the template. Configure the MySQL host, port, database name, username, and password expected by the application. Run the database/schema SQL script present in the repository before starting the pipeline.

> **Security Note:** Never commit `.env`, passwords, tokens, or other secrets to GitHub.

### 5. Run a full batch

```bash
python run_pipeline.py --batch batch1 --mode full
```

### 6. Run an incremental batch

```bash
python run_pipeline.py --batch batch2 --mode incremental
```

### 7. Launch the dashboard

If the Streamlit entry point is `dashboard/app.py`:

```bash
streamlit run dashboard/app.py
```

*If the committed dashboard file has another name, use its actual path.*

## Demonstration Results

The following figures are transcribed from the team's supplied terminal screenshots.

| Execution | Source Rows | Valid | Rejected | Inserted | Updated | Unchanged / Skipped | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Batch 1 — full | 61 | 51 | 10 | 51 | 0 | 0 | `partial_success` |
| Batch 2 — incremental | 36 | 34 | 2 | 26 | 0 | 8 skipped | `partial_success` |
| Batch 1 — repeated run | 61 | 51 | 10 | 0 | 0 | 51 unchanged | `partial_success` |

*`partial_success` means the run completed but some records were rejected or flagged; it does not mean the whole pipeline failed.*

### Dashboard KPI Snapshot

| KPI | Value |
| :--- | ---: |
| Total orders | 77 |
| Units sold | 208 |
| Gross sales | ₹4,12,192.00 |
| Net revenue | ₹4,09,542.00 |
| Accepted records | 51 |
| Rejected records | 10 |
| Data quality | 83.6% |

*These are the values displayed in the supplied Excel dashboard snapshot. They should not be interpreted as the totals for every individual terminal run.*

### Category Sales Shown in the Dashboard

| Category | Net Sales |
| :--- | ---: |
| Home | ₹98,331 |
| Grocery | ₹88,435 |
| Sports | ₹79,236 |
| Clothing | ₹72,315 |
| Electronics | ₹71,225 |

### Top Products Shown in the Dashboard

- **Almonds 500g** — ₹40,436
- **Green Tea** — ₹35,391
- **Water Bottle** — ₹31,542
- **Power Bank** — ₹31,009
- **Cricket Bat** — ₹30,437

## Incident and Recovery Testing

The supplied incident evidence shows PASS for all scenarios:

| Test | Scenario | Result |
| :--- | :--- | :---: |
| INC-01 | Missing discount column | PASS |
| INC-02 | Text in quantity; corrected file rerun | PASS |
| INC-03 | Same batch processed twice | PASS |
| BATCH-2 | Incremental load with new and existing order IDs | PASS |
| INC-04 | Unknown `product_id` | PASS |
| INC-05 | Database unreachable, followed by recovery | PASS |
| INC-06 | Partial load followed by safe rerun | PASS |
| INC-07 | Warehouse total tampered, traced, and repaired | PASS |
| INC-08 | Invalid date | PASS |
| INC-09 | Empty input | PASS |
| INC-10 | Every run ends with a final status or error | PASS |

## Challenges and Resolutions

| Challenge | Resolution |
| :--- | :--- |
| Missing values, duplicates, and inconsistent formats | Profiled and validated source data; standardised fields and rejected invalid rows. |
| Invalid values and unknown master references | Applied business-rule checks and quarantine handling. |
| MySQL connectivity and loading problems | Checked connection configuration and tested outage/recovery. |
| Duplicate processing during reruns | Verified repeat-safe behaviour; repeated batch showed 0 inserts and 51 unchanged records. |
| Partial-load recovery | Used run-level logs and safe rerun testing. |
| Dashboard header and relationship issues | Corrected headers and relationships and used prepared reporting data. |

## Learning Outcomes

- Understanding the end-to-end ETL lifecycle and integration of modules.
- Python and Pandas for profiling, validation, and transformation.
- MySQL database design, loading, and SQL analysis.
- Data-quality management and rejected-record handling.
- Full and incremental loading strategies.
- Idempotency, reconciliation, run logging, and recovery.
- Dashboard development and business reporting.
- Git/GitHub collaboration, task allocation, and integration.

## Future Enhancements

- Schedule recurring ETL execution.
- Add automated alerts for failed or partial-success runs.
- Extend monitoring with historical run comparisons.
- Add role-based dashboard access.
- Improve performance for larger datasets.
- Add automated CI checks for tests and code quality.

## Project Repository

**GitHub:** [Palani007-BTECHN/novamart](https://github.com/Palani007-BTECHN/novamart)

---

*Project information and results are based on the team's supplied role allocation, implementation details, terminal outputs, and dashboard screenshots. Update file paths, commands, and screenshots whenever the committed implementation changes.*
````[cite: 1]
