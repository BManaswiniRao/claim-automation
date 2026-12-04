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

from PIL import Image, ImageDraw  # noqa: E402

from claim_tools.cover_letter import make_fest_letter, make_other_letter  # noqa: E402
from claim_tools.excel_sheet import build_claim_workbook  # noqa: E402
from claim_tools.models import StudentRow  # noqa: E402
from claim_tools.pdf_convert import docx_to_pdf  # noqa: E402

OUT = ROOT / "test_outputs"
FAKE_FILES = OUT / "fake_uploads"


def fake_image(name, size, colour):
    """A plain coloured picture with a label, standing in for a real upload."""
    FAKE_FILES.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", size, colour)
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, size[0] - 20, size[1] - 20], outline="black", width=8)
    draw.text((60, 60), name, fill="black", font_size=max(size) // 20)
    path = FAKE_FILES / f"{name}.jpg"
    img.save(path)
    return path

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


def make_letters():
    claim_dates = sorted({r.day for r in FAKE_ROWS})
    geotag = fake_image("TEST GEOTAG PHOTO", (900, 1600), "lightblue")
    fest = make_fest_letter(date(2026, 11, 25), "Zerodha Varsity Quiz - Christ University, Bannerghatta",
                            claim_dates, geotag, OUT / "TEST - Fest Cover Letter.docx")
    other = make_other_letter(date(2026, 12, 3), "Work Contribution Claims for Esprit 2027",
                              "Work Contribution Claims", "the organisation of Esprit 2027",
                              "as Head of Logistics for Esprit 2027", claim_dates,
                              OUT / "TEST - Other Exemption Cover Letter.docx")
    for path in (fest, other):
        print("Letter:", path)
        print("PDF:   ", docx_to_pdf(path))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    make_excel()
    make_letters()
