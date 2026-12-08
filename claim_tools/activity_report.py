"""Fill the activity report template (Word) and build the report ZIP (Word + PDF).

Only data is put in. Headings, tables, fonts and spacing come unchanged from
templates/activity_report_template.docx.
"""
import copy
import io
import tempfile
import zipfile
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from PIL import Image, ImageOps

from . import attachments  # noqa: F401  (importing it lets Pillow open iPhone HEIC photos)
from .bundle import safe_name
from .pdf_convert import docx_to_pdf

TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "activity_report_template.docx"

PHOTO_W, PHOTO_H = Cm(7.6), Cm(5.7)        # every photo the same size (4:3), 2 per row
POSTER_MAX_W, POSTER_MAX_H = Cm(8.25), Cm(11.68)   # same box as the sample's poster


@dataclass
class Speaker:
    name: str = ""
    position: str = ""
    organisation: str = ""
    topic: str = ""


@dataclass
class ActivityReport:
    activity_type: str
    title: str
    dates: list                      # list of datetime.date
    time: str
    venue: str
    collaboration: str = "Nil"
    speakers: list = field(default_factory=list)       # Speaker list; empty = "Nil"
    participant_type: str = ""
    participant_count: str = ""
    highlights: list = field(default_factory=list)     # one string per point
    takeaways: list = field(default_factory=list)      # one string per point
    summary: str = ""
    follow_up: str = ""
    organiser: str = "Team Documentation"
    designation: str = ""
    photos: list = field(default_factory=list)         # (filename, bytes)
    poster: tuple = None                               # (filename, bytes) or None


def report_dates_text(days) -> str:
    """4 September 2026 / 4 - 5 September 2026 / 30 September - 1 October 2026 / 4, 6 and 9 ..."""
    days = sorted(set(days))
    if not days:
        return ""
    full = lambda d: f"{d.day} {d:%B %Y}"
    if len(days) == 1:
        return full(days[0])
    consecutive = all((b - a).days == 1 for a, b in zip(days, days[1:]))
    first, last = days[0], days[-1]
    if consecutive:
        if (first.year, first.month) == (last.year, last.month):
            return f"{first.day} - {full(last)}"
        if first.year == last.year:
            return f"{first.day} {first:%B} - {full(last)}"
        return f"{full(first)} - {full(last)}"
    return ", ".join(full(d) for d in days[:-1]) + " and " + full(days[-1])


def check_report(r: ActivityReport) -> list:
    problems = []

    def need(value, label):
        if not str(value or "").strip():
            problems.append(f"Please fill in: {label}.")

    need(r.activity_type, "Type of Activity")
    need(r.title, "Title of the Activity")
    if not r.dates:
        problems.append("Please choose the date of the activity.")
    need(r.time, "Time")
    need(r.venue, "Venue")
    need(r.participant_type, "Type of Participants")
    need(r.participant_count, "No. of Participants")
    if not [h for h in r.highlights if h.strip()]:
        problems.append("Please add the Highlights of the Activity (or press 'Draft from notes (AI)').")
    if not [k for k in r.takeaways if k.strip()]:
        problems.append("Please add the Key Takeaways (or press 'Draft from notes (AI)').")
    need(r.summary, "Summary of the Activity")
    need(r.organiser, "Name of the Organiser")
    for i, s in enumerate(r.speakers, 1):
        if not s.name.strip():
            problems.append(f"Speaker {i}: please fill in the name (or delete that row).")
    if not r.photos:
        problems.append("Please upload the photos of the activity.")
    return problems


# ---------- small Word helpers ----------

def _all_paragraphs(d):
    for p in d.paragraphs:
        yield p
    for t in d.tables:
        for row in t.rows:
            for cell in row.cells:
                yield from cell.paragraphs


def _fill(d, key, value):
    for p in _all_paragraphs(d):
        for run in p.runs:
            if key in run.text:
                run.text = run.text.replace(key, value)


def _find_paragraph(d, key):
    for p in _all_paragraphs(d):
        if key in p.text:
            return p
    raise KeyError(key)


def _repeat_paragraph(d, key, items):
    """The paragraph holding `key` is copied once per item (keeps numbering and font)."""
    p = _find_paragraph(d, key)
    items = [i.strip() for i in items if i and i.strip()] or [""]
    anchor = p._p
    for text in items:
        new = copy.deepcopy(p._p)
        for t in new.iter(qn("w:t")):
            t.text = t.text.replace(key, text)
        anchor.addnext(new)
        anchor = new
    p._p.getparent().remove(p._p)


def _remove(p):
    p._p.getparent().remove(p._p)


def _prepared_image(data: bytes, crop_to=None, max_px=1600) -> io.BytesIO:
    """Upright JPEG, optionally centre-cropped to a width/height ratio, kept small."""
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
    img = img.convert("RGB")
    if crop_to:
        img = ImageOps.fit(img, (max_px, round(max_px / crop_to)), Image.LANCZOS)
    else:
        img.thumbnail((max_px, max_px), Image.LANCZOS)
    out = io.BytesIO()
    img.save(out, "JPEG", quality=85)
    out.seek(0)
    return out


def _no_borders(table):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "nil")
        borders.append(el)
    tbl_pr.append(borders)


def _speaker_tables(d, speakers):
    table = next(t for t in d.tables if "{{SPEAKER_NAME}}" in t.cell(0, 1).text)
    keys = ["{{SPEAKER_NAME}}", "{{SPEAKER_POSITION}}", "{{SPEAKER_ORG}}", "{{SPEAKER_TOPIC}}"]
    speakers = [s for s in speakers if s.name.strip()]
    if not speakers:
        values_list = [["Nil"] * 4]
    else:
        values_list = [[s.name, s.position, s.organisation, s.topic] for s in speakers]

    template_tbl = copy.deepcopy(table._tbl)
    blank_par = table._tbl.getnext()            # the empty line after the table in the sample
    anchor = table._tbl
    for n, values in enumerate(values_list):
        tbl = table._tbl if n == 0 else copy.deepcopy(template_tbl)
        if n:
            gap = copy.deepcopy(blank_par)
            anchor.addnext(gap)
            gap.addnext(tbl)
        for key, value in zip(keys, values):
            for t in tbl.iter(qn("w:t")):
                if key in t.text:
                    t.text = t.text.replace(key, value.strip() or "Nil")
        anchor = tbl


def _photo_grid(d, photos):
    marker = _find_paragraph(d, "{{PHOTOS}}")
    rows = (len(photos) + 1) // 2
    table = d.add_table(rows=rows, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    _no_borders(table)
    for i, (_name, data) in enumerate(photos):
        cell = table.cell(i // 2, i % 2)
        cell.width = Cm(8.25)
        par = cell.paragraphs[0]
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.space_before = Pt(3)
        par.paragraph_format.space_after = Pt(3)
        par.add_run().add_picture(_prepared_image(data, crop_to=PHOTO_W / PHOTO_H),
                                  width=PHOTO_W, height=PHOTO_H)
    for row in table.rows:       # a row of photos never splits over two pages
        tr_pr = row._tr.get_or_add_trPr()
        tr_pr.append(OxmlElement("w:cantSplit"))
    # keep "Photos of the activity" on the same page as the first photos
    heading = docx.text.paragraph.Paragraph(marker._p.getprevious(), marker._parent)
    heading.paragraph_format.keep_with_next = True
    marker.paragraph_format.keep_with_next = True
    marker._p.addnext(table._tbl)
    for run in marker.runs:      # the marker line stays as a small empty line before the grid
        run.text = ""


def _poster(d, poster):
    marker = _find_paragraph(d, "{{POSTER}}")
    if not poster:
        heading = docx.text.paragraph.Paragraph(marker._p.getprevious(), marker._parent)
        _remove(heading)
        _remove(marker)
        return
    heading = docx.text.paragraph.Paragraph(marker._p.getprevious(), marker._parent)
    heading.paragraph_format.keep_with_next = True   # heading stays with the poster
    _name, data = poster
    stream = _prepared_image(data, max_px=2000)
    w, h = Image.open(stream).size
    stream.seek(0)
    scale = min(POSTER_MAX_W / w, POSTER_MAX_H / h)
    run = marker.runs[0]
    run.text = ""
    run.add_picture(stream, width=int(w * scale), height=int(h * scale))


def fill_report(r: ActivityReport, out_path) -> Path:
    d = docx.Document(TEMPLATE)
    _fill(d, "{{ACTIVITY_TYPE}}", r.activity_type.strip())
    _fill(d, "{{ACTIVITY_TITLE}}", r.title.strip())
    _fill(d, "{{ACTIVITY_DATES}}", report_dates_text(r.dates))
    _fill(d, "{{ACTIVITY_TIME}}", r.time.strip())
    _fill(d, "{{VENUE}}", r.venue.strip())
    _fill(d, "{{COLLABORATION}}", r.collaboration.strip() or "Nil")
    _speaker_tables(d, r.speakers)
    _fill(d, "{{PARTICIPANT_TYPE}}", r.participant_type.strip())
    _fill(d, "{{PARTICIPANT_COUNT}}", str(r.participant_count).strip())
    _repeat_paragraph(d, "{{HIGHLIGHT}}", r.highlights)
    _repeat_paragraph(d, "{{TAKEAWAY}}", r.takeaways)
    _fill(d, "{{SUMMARY}}", r.summary.strip())
    _fill(d, "{{FOLLOW_UP}}", r.follow_up.strip())
    _fill(d, "{{ORGANISER}}", r.organiser.strip())
    _fill(d, "{{DESIGNATION}}", r.designation.strip())
    _photo_grid(d, r.photos)
    _poster(d, r.poster)
    out_path = Path(out_path)
    d.save(out_path)
    return out_path


def build_report_zip(r: ActivityReport):
    """Returns (zip_filename, zip_bytes) with the report as Word and PDF."""
    base = safe_name(r.title)
    first_day = min(r.dates) if r.dates else date.today()
    with tempfile.TemporaryDirectory() as tmp:
        word = fill_report(r, Path(tmp) / f"{base} - Activity Report.docx")
        pdf = docx_to_pdf(word)
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(word, word.name)
            z.write(pdf, pdf.name)
    return f"{base} - Activity Report {first_day:%d-%m-%Y}.zip", buffer.getvalue()
