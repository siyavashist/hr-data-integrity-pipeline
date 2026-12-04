"""Run every check against the CSV exports and write the exception report.

Usage:
    python run_reconciliation.py
    python run_reconciliation.py --data data --out output --salary-tol 1.00
"""
import argparse
from pathlib import Path

from hrdi.checks import run_checks
from hrdi.database import load_database
from hrdi.report import summarize, write_reports


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default="data", type=Path)
    parser.add_argument("--out", default="output", type=Path)
    parser.add_argument("--salary-tol", default=1.00, type=float)
    parser.add_argument("--premium-tol", default=0.01, type=float)
    args = parser.parse_args()

    conn = load_database(args.data)
    rows = run_checks(conn, args.salary_tol, args.premium_tol)
    write_reports(rows, args.out)

    print(f"{'Check':<6}{'Name':<40}{'Count':>6}{'Variance $':>13}")
    for check_id, name, count, variance in summarize(rows):
        print(f"{check_id:<6}{name:<40}{count:>6}{variance:>13,.2f}")
    print(f"\n{len(rows)} exceptions across {len({r['emp_id'] for r in rows})} employees.")
    print(f"Report written to {args.out}/")


if __name__ == "__main__":
    main()
