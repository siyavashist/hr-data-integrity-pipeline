"""Load the CSV exports into an in-memory SQLite database."""
import csv
import sqlite3
from pathlib import Path

SCHEMA = Path(__file__).with_name("schema.sql")

FILES = {
    "hris": "hris_export.csv",
    "payroll": "payroll_export.csv",
    "lifecycle_events": "lifecycle_events.csv",
    "carrier_statement": "carrier_statement.csv",
    "plan_rates": "plan_rates.csv",
}


def _clean(value: str):
    """Blank CSV cells become NULL so SQL comparisons behave."""
    return None if value == "" else value


def load_database(data_dir: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA.read_text())
    for table, filename in FILES.items():
        with open(Path(data_dir) / filename, newline="") as f:
            reader = csv.DictReader(f)
            cols = reader.fieldnames
            marks = ",".join("?" for _ in cols)
            conn.executemany(
                f"INSERT INTO {table} ({','.join(cols)}) VALUES ({marks})",
                ([_clean(row[c]) for c in cols] for row in reader),
            )
    conn.commit()
    return conn
