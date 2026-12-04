# HR Data Integrity Pipeline

A Python and SQL tool that reconciles HRIS records against payroll and benefit carrier premium statements, then reports every mismatch. It is an independent project built on **synthetic data**. No real employee information is used anywhere in this repository.

## What it checks

The tool loads four exports into SQLite and runs eleven SQL checks.

| ID | Check | What it catches |
|----|-------|-----------------|
| C1 | Terminated but still paid | HRIS shows a termination, payroll still pays for a later period |
| C2 | Status mismatch | HRIS and payroll disagree on Active or Leave |
| C3 | Salary mismatch | Annual salary differs by more than the tolerance (default $1.00) |
| C4 | Benefit plan mismatch | HRIS plan differs from the plan in payroll deductions |
| C5 | Active, missing from payroll | A new hire or active employee has no payroll record |
| C6 | Payroll record not in HRIS | Someone is being paid who has no HRIS record |
| P1 | Billed but not eligible | The carrier bills a terminated employee |
| P2 | Premium rate variance | Billed premium differs from the contracted plan rate |
| P3 | Carrier plan mismatch | The statement lists a different plan than HRIS |
| P4 | Eligible but not on statement | An enrolled employee is missing from the carrier bill |
| P5 | Statement line not in HRIS | The carrier bills someone with no HRIS record |

Each check is a single query in `hrdi/checks.py`. All queries return the same columns, so results stack into one report.

## Run it

```
pip install -r requirements.txt
python scripts/generate_sample_data.py     # recreates the sample files in data/
python run_reconciliation.py               # writes output/exception_report.xlsx and exceptions.csv
python -m pytest                           # 17 tests
```

To use your own exports, replace the files in `data/` and keep the column names. Salary and premium tolerances are set with `--salary-tol` and `--premium-tol`.

## Sample data and the known answer

The sample files cover 36 employees. Eight exceptions are planted on purpose: a terminated employee still paid and billed, a status mismatch, two salary mismatches, a plan mismatch across all three systems, a new hire missing from payroll and the carrier statement, a payroll and carrier record with no HRIS employee, and one premium billed at the wrong rate. These produce 12 exception rows across 8 employees.

The last test in `tests/test_checks.py` runs the full sample files and fails if the output differs from that known answer by even one row. Every other test builds a tiny database with one clean employee and one planted error, so each check is proven on its own.

## Design choices

- **SQL for the checks, Python for plumbing.** Each rule reads as a plain query that someone in HR operations could audit.
- **A terminated employee is paid-in-error only when the pay period starts after the termination date.** Pay that covers days worked before the termination is not flagged.
- **A wrong plan on the carrier statement raises one exception (P3), not two.** P2 only compares rates when the plan codes agree.
- **Terminated employees are excluded from the salary, status, and plan checks.** Those problems are already reported by C1 and P1.

## Limits

- The data is synthetic and small, so this shows the logic, not performance at scale.
- It compares one pay period and one carrier statement at a time.
- It does not connect to Workday, a payroll provider, or any carrier. It reads CSV exports.
- Plan rates are invented.

## Structure

```
data/                 sample CSV exports
hrdi/schema.sql       table definitions
hrdi/database.py      loads CSVs into SQLite
hrdi/checks.py        the eleven checks
hrdi/report.py        Excel and CSV output
run_reconciliation.py command line entry point
scripts/              sample data generator
tests/                17 tests
```
