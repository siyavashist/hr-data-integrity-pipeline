"""Reconciliation checks. Each check is one SQL query that returns exception rows.

Every query returns the same columns so results stack into one report:
    check_id, emp_id, issue, hris_value, other_value, variance
"""
import sqlite3
from dataclasses import dataclass

SALARY_TOLERANCE = 1.00   # dollars, annual salary
PREMIUM_TOLERANCE = 0.01  # dollars, monthly premium


@dataclass(frozen=True)
class Check:
    check_id: str
    name: str
    sql: str


CHECKS = [
    Check("C1", "Terminated but still paid", """
        SELECT 'C1', h.emp_id, 'Terminated in HRIS but paid in payroll',
               h.term_date, p.pay_period_end, p.gross_pay
        FROM hris h
        JOIN payroll p ON p.emp_id = h.emp_id
        WHERE h.status = 'Terminated'
          AND p.gross_pay > 0
          AND p.pay_period_start > h.term_date
    """),
    Check("C2", "Status mismatch", """
        SELECT 'C2', h.emp_id, 'Status differs between HRIS and payroll',
               h.status, p.status, NULL
        FROM hris h
        JOIN payroll p ON p.emp_id = h.emp_id
        WHERE h.status <> p.status
          AND h.status <> 'Terminated'
    """),
    Check("C3", "Salary mismatch", """
        SELECT 'C3', h.emp_id, 'Annual salary differs beyond tolerance',
               h.annual_salary, p.annual_salary,
               ABS(h.annual_salary - p.annual_salary)
        FROM hris h
        JOIN payroll p ON p.emp_id = h.emp_id
        WHERE h.status <> 'Terminated'
          AND ABS(h.annual_salary - p.annual_salary) > :salary_tol
    """),
    Check("C4", "Benefit plan mismatch", """
        SELECT 'C4', h.emp_id, 'Benefit plan differs between HRIS and payroll',
               h.benefit_plan, p.benefit_plan, NULL
        FROM hris h
        JOIN payroll p ON p.emp_id = h.emp_id
        WHERE h.status <> 'Terminated'
          AND h.benefit_plan <> p.benefit_plan
    """),
    Check("C5", "Active in HRIS, missing from payroll", """
        SELECT 'C5', h.emp_id, 'Active employee has no payroll record',
               h.hire_date, NULL, NULL
        FROM hris h
        WHERE h.status <> 'Terminated'
          AND NOT EXISTS (SELECT 1 FROM payroll p WHERE p.emp_id = h.emp_id)
    """),
    Check("C6", "Payroll record not in HRIS", """
        SELECT 'C6', p.emp_id, 'Payroll record has no HRIS employee',
               NULL, p.gross_pay, p.gross_pay
        FROM payroll p
        WHERE NOT EXISTS (SELECT 1 FROM hris h WHERE h.emp_id = p.emp_id)
    """),
    Check("P1", "Billed but not eligible", """
        SELECT 'P1', c.emp_id, 'Carrier bills a terminated employee',
               h.status, c.billed_premium, c.billed_premium
        FROM carrier_statement c
        JOIN hris h ON h.emp_id = c.emp_id
        WHERE h.status = 'Terminated'
    """),
    Check("P2", "Premium rate variance", """
        SELECT 'P2', c.emp_id, 'Billed premium differs from contracted rate',
               r.monthly_premium, c.billed_premium,
               ROUND(c.billed_premium - r.monthly_premium, 2)
        FROM carrier_statement c
        JOIN hris h ON h.emp_id = c.emp_id
        JOIN plan_rates r ON r.plan_code = h.benefit_plan
        WHERE h.status <> 'Terminated'
          AND c.plan_code = h.benefit_plan
          AND ABS(c.billed_premium - r.monthly_premium) > :premium_tol
    """),
    Check("P3", "Carrier plan mismatch", """
        SELECT 'P3', c.emp_id, 'Carrier plan differs from HRIS plan',
               h.benefit_plan, c.plan_code, NULL
        FROM carrier_statement c
        JOIN hris h ON h.emp_id = c.emp_id
        WHERE h.status <> 'Terminated'
          AND c.plan_code <> h.benefit_plan
    """),
    Check("P4", "Eligible but not on statement", """
        SELECT 'P4', h.emp_id, 'Enrolled employee missing from carrier statement',
               h.benefit_plan, NULL, NULL
        FROM hris h
        WHERE h.status <> 'Terminated'
          AND h.benefit_plan <> 'NONE'
          AND NOT EXISTS (SELECT 1 FROM carrier_statement c WHERE c.emp_id = h.emp_id)
    """),
    Check("P5", "Statement line not in HRIS", """
        SELECT 'P5', c.emp_id, 'Carrier bills someone with no HRIS record',
               NULL, c.billed_premium, c.billed_premium
        FROM carrier_statement c
        WHERE NOT EXISTS (SELECT 1 FROM hris h WHERE h.emp_id = c.emp_id)
    """),
]

COLUMNS = ["check_id", "emp_id", "issue", "hris_value", "other_value", "variance"]


def run_checks(conn: sqlite3.Connection,
               salary_tol: float = SALARY_TOLERANCE,
               premium_tol: float = PREMIUM_TOLERANCE) -> list[dict]:
    """Run every check and return exception rows ordered by employee then check."""
    params = {"salary_tol": salary_tol, "premium_tol": premium_tol}
    rows = []
    for check in CHECKS:
        # Pass only the named parameters this query uses.
        used = {k: v for k, v in params.items() if f":{k}" in check.sql}
        for r in conn.execute(check.sql, used):
            rows.append(dict(zip(COLUMNS, r)))
    return sorted(rows, key=lambda r: (r["emp_id"], r["check_id"]))
