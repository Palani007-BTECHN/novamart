
"""NovaMart: Export ETL monitoring and SQL reports to Excel."""

from pathlib import Path
import re

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
RUNS_DIR = BASE_DIR / "reports" / "runs"
SQL_DIR = BASE_DIR / "reports" / "sql"
INCIDENT_FILE = BASE_DIR / "reports" / "incidents" / "incident_evidence.md"
OUTPUT_FILE = BASE_DIR / "reports" / "novamart_monitoring_report.xlsx"


def safe_sheet_name(name, used):
    """Create a valid, unique Excel worksheet name."""
    name = re.sub(r'[\[\]:*?/\\]', '_', name)
    name = name[:31] or "Report"

    original = name
    counter = 1

    while name.lower() in used:
        suffix = f"_{counter}"
        name = original[:31 - len(suffix)] + suffix
        counter += 1

    used.add(name.lower())
    return name


def export_excel():
    if not RUNS_DIR.exists():
        raise FileNotFoundError(f"Run reports folder not found: {RUNS_DIR}")

    run_folders = [
        folder for folder in RUNS_DIR.iterdir()
        if folder.is_dir()
    ]

    if not run_folders:
        raise FileNotFoundError("No ETL run reports are available.")

    # Select the most recently modified run folder.
    latest_run = max(run_folders, key=lambda folder: folder.stat().st_mtime)

    used_sheets = set()
    exported = []

    with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:

        # Export every CSV report from the latest ETL run.
        for csv_file in sorted(latest_run.glob("*.csv")):
            frame = pd.read_csv(csv_file)
            sheet = safe_sheet_name(csv_file.stem, used_sheets)
            frame.to_excel(writer, sheet_name=sheet, index=False)
            exported.append(sheet)

        # Export all ten business SQL reports.
        if SQL_DIR.exists():
            for csv_file in sorted(SQL_DIR.glob("*.csv")):
                frame = pd.read_csv(csv_file)
                sheet = safe_sheet_name(csv_file.stem, used_sheets)
                frame.to_excel(writer, sheet_name=sheet, index=False)
                exported.append(sheet)

        # Include incident evidence as a worksheet.
        if INCIDENT_FILE.exists():
            lines = INCIDENT_FILE.read_text(
                encoding="utf-8"
            ).splitlines()

            incident_frame = pd.DataFrame({
                "Incident Evidence": lines
            })

            sheet = safe_sheet_name("Incident_Evidence", used_sheets)
            incident_frame.to_excel(
                writer, sheet_name=sheet, index=False
            )
            exported.append(sheet)

    print("Excel export completed successfully.")
    print(f"Latest run: {latest_run.name}")
    print(f"Worksheets created: {len(exported)}")
    print(f"Output file: {OUTPUT_FILE}")

    for sheet in exported:
        print(f" - {sheet}")


if __name__ == "__main__":
    export_excel()
