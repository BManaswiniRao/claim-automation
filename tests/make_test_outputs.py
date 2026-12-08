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

from claim_tools.activity_report import ActivityReport, Speaker, fill_report  # noqa: E402
from claim_tools.attachments import build_attachments_pdf  # noqa: E402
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


def fake_pdf(name, colour):
    path = fake_image(name, (1240, 1754), colour)
    pdf_path = path.with_suffix(".pdf")
    Image.open(path).save(pdf_path, resolution=150)
    return pdf_path


def make_attachments():
    def as_upload(path):
        return (path.name, path.read_bytes())

    certificates = [fake_pdf("Certificate 1 (PDF)", "lightyellow"),
                    fake_image("Certificate 2 (photo)", (1240, 1754), "khaki")]
    email = [fake_pdf("Email approval", "lightgreen")]
    photos = [fake_image("Event photo 1 (wide)", (1600, 900), "pink"),
              fake_image("Event photo 2 (tall)", (900, 1600), "plum")]
    path = build_attachments_pdf(
        [[as_upload(p) for p in group] for group in (certificates, email, photos)],
        OUT / "TEST - Attachments.pdf")
    print("Attachments PDF:", path)


def make_activity_reports():
    def as_upload(path):
        return (path.name, path.read_bytes())

    photos = [fake_image(f"Activity photo {i}", size, colour) for i, (size, colour) in enumerate(
        [((1600, 900), "pink"), ((900, 1600), "plum"), ((1200, 1200), "lightblue"),
         ((1600, 1200), "lightgreen"), ((1000, 800), "khaki")], 1)]
    poster = fake_image("Poster", (1080, 1528), "orange")
    report = ActivityReport(
        activity_type="Valedictory Ceremony", title="Test Fest 2026 - Closing Day",
        dates=[date(2026, 9, 4)], time="1:45PM - 4:45PM",
        venue="Main Auditorium, Test Campus", collaboration="Nil",
        speakers=[Speaker("Ms. Test Speaker", "Managing Director", "Example Company",
                          "Small acts of goodness"),
                  Speaker("Dr. Second Speaker", "Professor", "Example University",
                          "Learning from failure")],
        participant_type="Students", participant_count="450",
        highlights=["The ceremony began with an introduction by the emcees.",
                    "The welcome address was delivered by the coordinator.",
                    "The chief guest addressed the gathering."],
        takeaways=["Confidence and optimism matter.", "Resilience helps in solving problems.",
                   "Small acts of goodness create impact."],
        summary="The closing ceremony of Test Fest 2026 was held on 4 September 2026. " * 4,
        follow_up="", organiser="Team Documentation", designation="",
        photos=[as_upload(p) for p in photos], poster=as_upload(poster))
    for name, changes in (("TEST - Activity Report.docx", {}),
                          ("TEST - Activity Report (no speakers, no poster).docx",
                           {"speakers": [], "poster": None, "photos": report.photos[:2]})):
        r = ActivityReport(**{**report.__dict__, **changes})
        path = fill_report(r, OUT / name)
        print("Report:", path)
        print("PDF:   ", docx_to_pdf(path))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    make_excel()
    make_letters()
    make_attachments()
    make_activity_reports()
