"""Fill the team's claim Excel template: one sheet per date.

The template sheet (title row, headers, merged cells, column widths, borders)
is copied as it is for each date. Only the title text and the student rows are filled in.
"""
from collections import defaultdict
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, Side

from .dates import long_date, sheet_name
from .models import PERIOD_NAMES

TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "claim_sheet_template.xlsx"

FIRST_DATA_ROW = 4  # rows 1-3 are the title and headers
# Column numbers in the template (A=1)
COL_SL, COL_REG, COL_NAME, COL_CLASS, COL_DATE = 1, 2, 3, 4, 5
COL_FIRST_PERIOD = 6            # F .. K = the 6 periods
COL_PHYSICAL = 12               # L
COL_WITH_CLAIMS = 13            # M

# Same look as the student rows in the team's filled sample Excel
_thin = Side(style="thin")
ROW_FONT = Font(name="Times New Roman", size=12)
ROW_ALIGN = Alignment(horizontal="center")
ROW_BORDER = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)


def _reg_no_value(reg_no: str):
    reg_no = str(reg_no).strip()
    return int(reg_no) if reg_no.isdigit() else reg_no


def _pct_value(value):
    if value is None:
        return None
    value = float(value)
    return int(value) if value.is_integer() else round(value, 2)


def build_claim_workbook(rows, claim_title: str, out_path) -> Path:
    """rows: list of StudentRow. Writes the Excel file and returns its path."""
    wb = load_workbook(TEMPLATE)
    template_ws = wb.worksheets[0]

    by_date = defaultdict(list)
    for row in rows:
        by_date[row.day].append(row)

    for day in sorted(by_date):
        ws = wb.copy_worksheet(template_ws)
        ws.title = sheet_name(day)
        ws.cell(1, 1).value = f"Claim Sheet for {long_date(day)} - {claim_title.strip()}"

        for i, row in enumerate(by_date[day]):
            r = FIRST_DATA_ROW + i
            values = {
                COL_SL: i + 1,
                COL_REG: _reg_no_value(row.reg_no),
                COL_NAME: row.name.strip(),
                COL_CLASS: row.class_name.strip(),
                COL_DATE: day.strftime("%d/%m/%Y"),
                COL_PHYSICAL: _pct_value(row.physical_pct),
                COL_WITH_CLAIMS: _pct_value(row.with_claims_pct),
            }
            for p, period in enumerate(PERIOD_NAMES):
                values[COL_FIRST_PERIOD + p] = period if period in row.periods else None

            for col in range(COL_SL, COL_WITH_CLAIMS + 1):
                cell = ws.cell(r, col)
                cell.value = values.get(col)
                cell.font = ROW_FONT
                cell.alignment = ROW_ALIGN
                cell.border = ROW_BORDER

    wb.remove(template_ws)
    wb.active = 0
    out_path = Path(out_path)
    wb.save(out_path)
    return out_path


def printable_copy(xlsx_path, out_path):
    """A copy of the claim Excel set to print landscape, one page wide, on A4.
    Only used to make the print PDF; the Excel given to the team is not changed."""
    from openpyxl import load_workbook
    wb = load_workbook(xlsx_path)
    for ws in wb.worksheets:
        ws.page_setup.orientation = "landscape"
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.print_options.horizontalCentered = True
    wb.save(out_path)
    return Path(out_path)
