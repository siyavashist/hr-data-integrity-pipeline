"""Generate synthetic HRIS, payroll, lifecycle, and carrier files.

All data is invented. Eight exceptions are planted on purpose so the checks
can be proven against a known answer. Re-running produces identical files.
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(7)
OUT = Path(__file__).resolve().parent.parent / "data"
OUT.mkdir(exist_ok=True)

FIRST = ["Ava", "Noah", "Maya", "Liam", "Zara", "Owen", "Isla", "Ethan", "Nora", "Leo",
         "Priya", "Marcus", "Chloe", "Daniel", "Aisha", "Samuel", "Tessa", "Victor",
         "Hana", "Jordan", "Sofia", "Caleb", "Mei", "Andre", "Lena", "Ravi", "Emma",
         "Felix", "Dina", "Omar", "Grace", "Tobias", "Yara", "Colin", "Ines", "Reid"]
LAST = ["Nguyen", "Okafor", "Patel", "Martin", "Chen", "Silva", "Tremblay", "Singh",
        "Roy", "Khan", "Walker", "Ahmed", "Lopez", "Fraser", "Kim", "Dubois", "Shah",
        "Murray", "Ito", "Costa", "Bauer", "Young", "Reyes", "Hall", "Lam", "Gill",
        "Cook", "Mehta", "Boyd", "Zhou", "Price", "Rossi", "Gauthier", "Ali", "Wood", "Ross"]
# (job_code, title, department, band_min, band_max)
JOBS = [
    ("J100", "HR Coordinator", "Human Resources", 52000, 68000),
    ("J110", "Payroll Analyst", "Finance", 60000, 80000),
    ("J120", "Operations Analyst", "Operations", 58000, 78000),
    ("J130", "Client Service Rep", "Client Services", 48000, 62000),
    ("J140", "Compliance Associate", "Compliance", 62000, 84000),
]
PLANS = {"EMP-S": 118.50, "EMP-F": 342.75, "NONE": 0.0}  # monthly premium by plan
PERIOD_START, PERIOD_END = date(2026, 11, 16), date(2026, 11, 30)
AS_OF = date(2026, 11, 30)

hris, payroll, events, carrier = [], [], [], []
for i in range(1, 37):
    eid = f"EMP{i:03d}"
    job = JOBS[i % len(JOBS)]
    salary = round(random.randint(job[3], job[4]) / 500) * 500
    plan = random.choice(["EMP-S", "EMP-F", "EMP-S"])
    hire = date(2021, 1, 4) + timedelta(days=random.randint(0, 1500))
    hris.append(dict(emp_id=eid, first_name=FIRST[i - 1], last_name=LAST[i - 1],
                     job_code=job[0], department=job[2], status="Active",
                     hire_date=hire.isoformat(), term_date="", annual_salary=salary,
                     benefit_plan=plan))
    events.append(dict(emp_id=eid, event_type="Hire", effective_date=hire.isoformat(),
                       detail=job[1]))
    payroll.append(dict(emp_id=eid, pay_period_start=PERIOD_START.isoformat(),
                        pay_period_end=PERIOD_END.isoformat(), status="Active",
                        annual_salary=salary, gross_pay=round(salary / 24, 2),
                        benefit_plan=plan))
    carrier.append(dict(emp_id=eid, plan_code=plan, billed_premium=PLANS[plan]))

by_id = {h["emp_id"]: h for h in hris}
pay_by_id = {p["emp_id"]: p for p in payroll}
car_by_id = {c["emp_id"]: c for c in carrier}

# 1. EMP005 terminated in HRIS but still paid and still billed by the carrier
by_id["EMP005"]["status"] = "Terminated"
by_id["EMP005"]["term_date"] = "2026-10-31"
events.append(dict(emp_id="EMP005", event_type="Termination", effective_date="2026-10-31",
                   detail="Resignation"))
# 2. EMP017 on leave in HRIS, still Active in payroll
by_id["EMP017"]["status"] = "Leave"
events.append(dict(emp_id="EMP017", event_type="Leave of Absence",
                   effective_date="2026-11-02", detail="Parental leave"))
# 3 and 4. Salary mismatches
pay_by_id["EMP011"]["annual_salary"] = by_id["EMP011"]["annual_salary"] + 2400
pay_by_id["EMP028"]["annual_salary"] = by_id["EMP028"]["annual_salary"] - 1800
events.append(dict(emp_id="EMP011", event_type="Compensation Change",
                   effective_date="2026-11-01", detail="Merit increase"))
# 5. EMP023 plan mismatch between HRIS, payroll deductions, and carrier
by_id["EMP023"]["benefit_plan"] = "EMP-F"
pay_by_id["EMP023"]["benefit_plan"] = "EMP-S"
car_by_id["EMP023"]["plan_code"] = "EMP-S"
car_by_id["EMP023"]["billed_premium"] = PLANS["EMP-S"]
# 6. EMP034 new hire in HRIS only (missing from payroll and carrier)
by_id["EMP034"]["hire_date"] = "2026-11-23"
events = [e for e in events if not (e["emp_id"] == "EMP034" and e["event_type"] == "Hire")]
events.append(dict(emp_id="EMP034", event_type="Hire", effective_date="2026-11-23",
                   detail="Operations Analyst"))
del pay_by_id["EMP034"]
payroll = [p for p in payroll if p["emp_id"] != "EMP034"]
carrier = [c for c in carrier if c["emp_id"] != "EMP034"]
# 7. EMP099 exists in payroll and carrier but not in HRIS
payroll.append(dict(emp_id="EMP099", pay_period_start=PERIOD_START.isoformat(),
                    pay_period_end=PERIOD_END.isoformat(), status="Active",
                    annual_salary=61000, gross_pay=round(61000 / 24, 2), benefit_plan="EMP-S"))
carrier.append(dict(emp_id="EMP099", plan_code="EMP-S", billed_premium=PLANS["EMP-S"]))
# 8. EMP008 premium billed at the wrong rate
car_by_id["EMP008"]["billed_premium"] = car_by_id["EMP008"]["billed_premium"] + 22.40


def write(name, rows):
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


write("hris_export.csv", hris)
write("payroll_export.csv", payroll)
write("lifecycle_events.csv", events)
write("carrier_statement.csv", carrier)
write("plan_rates.csv", [dict(plan_code=k, monthly_premium=v) for k, v in PLANS.items()])
print("employees in HRIS:", len(hris), "| payroll rows:", len(payroll),
      "| carrier rows:", len(carrier))
