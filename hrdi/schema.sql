-- Four source tables mirror the exports a team would pull from each system.
CREATE TABLE hris (
    emp_id         TEXT PRIMARY KEY,
    first_name     TEXT,
    last_name      TEXT,
    job_code       TEXT,
    department     TEXT,
    status         TEXT CHECK (status IN ('Active', 'Leave', 'Terminated')),
    hire_date      TEXT,
    term_date      TEXT,
    annual_salary  REAL,
    benefit_plan   TEXT
);

CREATE TABLE payroll (
    emp_id            TEXT,
    pay_period_start  TEXT,
    pay_period_end    TEXT,
    status            TEXT,
    annual_salary     REAL,
    gross_pay         REAL,
    benefit_plan      TEXT
);

CREATE TABLE lifecycle_events (
    emp_id          TEXT,
    event_type      TEXT,
    effective_date  TEXT,
    detail          TEXT
);

CREATE TABLE carrier_statement (
    emp_id          TEXT,
    plan_code       TEXT,
    billed_premium  REAL
);

CREATE TABLE plan_rates (
    plan_code        TEXT PRIMARY KEY,
    monthly_premium  REAL
);
