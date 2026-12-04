"""Write the exception report to Excel and CSV."""
import csv
from collections import Counter
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from .checks import CHECKS, COLUMNS


def summarize(rows: list[dict]) -> list[tuple]:
    """One line per check: how many exceptions and the dollar variance where one exists."""
    counts = Counter(r["check_id"] for r in rows)
    out = []
    for check in CHECKS:
        variance = sum(r["variance"] or 0 for r in rows if r["check_id"] == check.check_id)
        out.append((check.check_id, check.name, counts.get(check.check_id, 0),
                    round(variance, 2)))
    return out


def write_reports(rows: list[dict], out_dir: Path) -> None:
    out_dir.mkdir(exist_ok=True)

    with open(out_dir / "exceptions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)

    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    header_fill = PatternFill("solid", fgColor="DDDDDD")
    ws.append(["Check", "Name", "Exceptions", "Variance ($)"])
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = header_fill
    for line in summarize(rows):
        ws.append(list(line))
    ws.append(["", "Total exceptions", len(rows), ""])
    ws.cell(row=ws.max_row, column=2).font = Font(bold=True)

    ex = wb.create_sheet("Exceptions")
    ex.append(["Check", "Employee", "Issue", "HRIS value", "Other system value", "Variance ($)"])
    for cell in ex[1]:
        cell.font = Font(bold=True)
        cell.fill = header_fill
    for r in rows:
        ex.append([r[c] for c in COLUMNS])

    for sheet in (ws, ex):
        for i, col in enumerate(sheet.columns, start=1):
            width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
            sheet.column_dimensions[get_column_letter(i)].width = min(width + 3, 60)
        sheet.freeze_panes = "A2"
    wb.save(out_dir / "exception_report.xlsx")
