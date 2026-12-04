"""Each check is proven against a tiny database with one clean employee and one planted error.

The final test runs the full sample data and compares against the known answer.
"""
import sqlite3
from pathlib import Path

import pytest

from hrdi.checks import run_checks
from hrdi.database import SCHEMA, load_database

DATA = Path(__file__).resolve().parent.parent / "data"


def make_db(hris=(), payroll=(), carrier=()):
    """Build an in-memory database. Rates: EMP-S 100.00, EMP-F 300.00."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA.read_text())
    conn.executemany("INSERT INTO plan_rates VALUES (?, ?)",
                     [("EMP-S", 100.0), ("EMP-F", 300.0), ("NONE", 0.0)])
    conn.executemany("INSERT INTO hris VALUES (?,?,?,?,?,?,?,?,?,?)", hris)
    conn.executemany("INSERT INTO payroll VALUES (?,?,?,?,?,?,?)", payroll)
    conn.executemany("INSERT INTO carrier_statement VALUES (?,?,?)", carrier)
    return conn


def h(emp, status="Active", salary=60000.0, plan="EMP-S", term=None):
    return (emp, "Test", emp, "J100", "HR", status, "2024-01-08", term, salary, plan)


def p(emp, status="Active", salary=60000.0, plan="EMP-S", gross=2500.0):
    return (emp, "2026-11-16", "2026-11-30", status, salary, gross, plan)


def c(emp, plan="EMP-S", billed=100.0):
    return (emp, plan, billed)


def flagged(conn, check_id):
    return [r["emp_id"] for r in run_checks(conn) if r["check_id"] == check_id]


def test_clean_data_flags_nothing():
    conn = make_db([h("A")], [p("A")], [c("A")])
    assert run_checks(conn) == []


def test_c1_terminated_still_paid():
    conn = make_db([h("A"), h("B", "Terminated", term="2026-10-31")],
                   [p("A"), p("B")], [c("A")])
    assert flagged(conn, "C1") == ["B"]


def test_c1_final_pay_for_prior_period_is_not_flagged():
    # Termination falls inside the pay period, so this pay covers days worked.
    conn = make_db([h("B", "Terminated", term="2026-11-20")], [p("B")], [])
    assert flagged(conn, "C1") == []


def test_c2_status_mismatch():
    conn = make_db([h("A", "Leave")], [p("A", "Active")], [c("A")])
    assert flagged(conn, "C2") == ["A"]


def test_c3_salary_mismatch_beyond_tolerance():
    conn = make_db([h("A")], [p("A", salary=62400.0)], [c("A")])
    assert flagged(conn, "C3") == ["A"]


def test_c3_difference_within_tolerance_is_not_flagged():
    conn = make_db([h("A")], [p("A", salary=60000.50)], [c("A")])
    assert flagged(conn, "C3") == []


def test_c4_benefit_plan_mismatch():
    conn = make_db([h("A", plan="EMP-F")], [p("A", plan="EMP-S")], [c("A", "EMP-F", 300.0)])
    assert flagged(conn, "C4") == ["A"]


def test_c5_active_employee_missing_from_payroll():
    conn = make_db([h("A"), h("B")], [p("A")], [c("A"), c("B")])
    assert flagged(conn, "C5") == ["B"]


def test_c6_payroll_record_not_in_hris():
    conn = make_db([h("A")], [p("A"), p("Z")], [c("A")])
    assert flagged(conn, "C6") == ["Z"]


def test_p1_billed_for_terminated_employee():
    conn = make_db([h("B", "Terminated", term="2026-10-31")], [], [c("B")])
    assert flagged(conn, "P1") == ["B"]


def test_p2_premium_rate_variance():
    conn = make_db([h("A")], [p("A")], [c("A", billed=122.40)])
    rows = [r for r in run_checks(conn) if r["check_id"] == "P2"]
    assert [r["emp_id"] for r in rows] == ["A"]
    assert rows[0]["variance"] == pytest.approx(22.40)


def test_p3_carrier_plan_differs_from_hris():
    conn = make_db([h("A", plan="EMP-F")], [p("A", plan="EMP-F")], [c("A", "EMP-S", 100.0)])
    assert flagged(conn, "P3") == ["A"]


def test_p3_plan_mismatch_does_not_also_raise_rate_variance():
    # Wrong plan on the statement is one problem, not two.
    conn = make_db([h("A", plan="EMP-F")], [p("A", plan="EMP-F")], [c("A", "EMP-S", 100.0)])
    assert flagged(conn, "P2") == []


def test_p4_enrolled_employee_missing_from_statement():
    conn = make_db([h("A"), h("B")], [p("A"), p("B")], [c("A")])
    assert flagged(conn, "P4") == ["B"]


def test_p4_employee_with_no_plan_is_not_expected_on_statement():
    conn = make_db([h("A", plan="NONE")], [p("A", plan="NONE")], [])
    assert flagged(conn, "P4") == []


def test_p5_statement_line_not_in_hris():
    conn = make_db([h("A")], [p("A")], [c("A"), c("Z")])
    assert flagged(conn, "P5") == ["Z"]


def test_sample_data_matches_known_answer():
    """The sample files plant 12 exceptions across 8 employees. Nothing else may flag."""
    expected = {
        ("C1", "EMP005"), ("P1", "EMP005"), ("P2", "EMP008"), ("C3", "EMP011"),
        ("C2", "EMP017"), ("C4", "EMP023"), ("P3", "EMP023"), ("C3", "EMP028"),
        ("C5", "EMP034"), ("P4", "EMP034"), ("C6", "EMP099"), ("P5", "EMP099"),
    }
    rows = run_checks(load_database(DATA))
    assert {(r["check_id"], r["emp_id"]) for r in rows} == expected
    assert len(rows) == 12
