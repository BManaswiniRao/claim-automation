"""Make test files with MADE-UP students so the team can open and check them.

Run from the project folder:
    py -3.12 tests/make_test_outputs.py
Files appear in the test_outputs/ folder.
"""
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from claim_tools.excel_sheet import build_claim_workbook  # noqa: E402
from claim_tools.models import StudentRow  # noqa: E402

OUT = ROOT / "test_outputs"

FAKE_ROWS = [
    StudentRow("2420101", "Test Student One", "6 BBA A", date(2026, 11, 19),
               {"Period9_45AM", "Period10_45AM", "Period11_45AM"}, 72.5, 95),
    StudentRow("2420102", "Test Student Two", "6 BBA B", date(2026, 11, 19),
               {"Period13_45PM", "Period14_45PM"}, 80, 100),
    StudentRow("2620103", "Test Student Three", "2 IMBA", date(2026, 11, 19),
               {"Period15_45PM"}, 66.67, 70.83),
    StudentRow("2420101", "Test Student One", "6 BBA A", date(2026, 11, 20),
               {"Period9_45AM", "Period10_45AM", "Period11_45AM",
                "Period13_45PM", "Period14_45PM", "Period15_45PM"}, 72.5, 100),
    StudentRow("2420102", "Test Student Two", "6 BBA B", date(2026, 11, 20),
               {"Period10_45AM"}, 80, 84.2),
]


def make_excel():
    path = build_claim_workbook(FAKE_ROWS, "Zerodha Varsity Quiz Claims",
                                OUT / "TEST - Claim Sheet.xlsx")
    print("Excel:", path)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    make_excel()
