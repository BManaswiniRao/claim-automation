"""One-time script: turn the team's activity report sample into a clean fill-in template.

It keeps every heading, table, font, spacing and margin exactly as in the sample.
It only swaps the words that change for {{PLACEHOLDERS}} and removes the real
names, text and photos, so the template is safe to keep on public GitHub.

Run from the project folder (the sample is NOT kept in git, it has real names and photos):
    py -3.12 tools/make_report_template.py "C:/path/to/Vistas Val Report.docx"
"""
import copy
import sys
from pathlib import Path

import docx
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SAMPLE = ROOT / "Vistas Val Report.docx"
OUT = ROOT / "templates" / "activity_report_template.docx"


def ensure_run(paragraph):
    """An empty paragraph gets one run formatted like its paragraph mark."""
    if not paragraph.runs:
        run = paragraph.add_run()
        mark = paragraph._p.pPr.find(qn("w:rPr")) if paragraph._p.pPr is not None else None
        if mark is not None:
            run._r.insert(0, copy.deepcopy(mark))


def set_paragraph(paragraph, text):
    """Put text in the paragraph's first run (keeps its font/bold) and drop the other runs."""
    ensure_run(paragraph)
    runs = paragraph.runs
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def set_cell(cell, text):
    """Cell keeps only its first paragraph, holding `text`."""
    set_paragraph(cell.paragraphs[0], text)
    for p in cell.paragraphs[1:]:
        p._p.getparent().remove(p._p)


def drop_drawing_runs(paragraph):
    for r in list(paragraph.runs):
        if r._r.xpath(".//w:drawing"):
            r._r.getparent().remove(r._r)


def main(sample):
    d = docx.Document(sample)
    t = d.tables
    assert t[0].cell(0, 0).text.strip() == "Type of Activity"
    assert t[1].cell(0, 0).text.strip() == "Name"
    assert t[2].cell(0, 0).text.strip() == "Type of Participants"
    assert t[3].cell(0, 0).text.strip() == "Highlights of the Activity"
    assert t[4].cell(0, 0).text.strip() == "Name of the Organiser"

    # General Information (values keep their bold)
    for row, key in enumerate(["ACTIVITY_TYPE", "ACTIVITY_TITLE", "ACTIVITY_DATES",
                               "ACTIVITY_TIME", "VENUE", "COLLABORATION"]):
        set_cell(t[0].cell(row, 1), "{{%s}}" % key)
    # Speaker table (the app repeats this table once per speaker)
    for row, key in enumerate(["SPEAKER_NAME", "SPEAKER_POSITION", "SPEAKER_ORG",
                               "SPEAKER_TOPIC"]):
        set_cell(t[1].cell(row, 1), "{{%s}}" % key)
    # Participants
    set_cell(t[2].cell(0, 1), "{{PARTICIPANT_TYPE}}")
    set_cell(t[2].cell(1, 1), "{{PARTICIPANT_COUNT}}")
    # Synopsis: one sample paragraph each; the app copies it once per point
    set_cell(t[3].cell(0, 1), "{{HIGHLIGHT}}")
    set_cell(t[3].cell(1, 1), "{{TAKEAWAY}}")     # keeps its numbering
    set_cell(t[3].cell(2, 1), "{{SUMMARY}}")
    set_cell(t[3].cell(3, 1), "{{FOLLOW_UP}}")
    # Report prepared by
    set_cell(t[4].cell(0, 1), "{{ORGANISER}}")
    set_cell(t[4].cell(1, 1), "{{DESIGNATION}}")

    # Annexure: remove the photos and the empty lines that made room for them.
    paras = d.paragraphs
    photos_head = next(p for p in paras if p.text.strip() == "Photos of the activity")
    poster_head = next(p for p in paras if p.text.strip() == "Poster of the activity")
    body = d.element.body
    kids = list(body)
    start, end = kids.index(photos_head._p), kids.index(poster_head._p)
    drop_drawing_runs(photos_head)
    filler = kids[start + 1]            # an ordinary empty paragraph, reused as the marker
    for el in kids[start + 2:end]:
        body.remove(el)
    marker = docx.text.paragraph.Paragraph(filler, photos_head._parent)
    drop_drawing_runs(marker)
    set_paragraph(marker, "{{PHOTOS}}")

    poster_par = docx.text.paragraph.Paragraph(kids[end + 1], poster_head._parent)
    drop_drawing_runs(poster_par)
    set_paragraph(poster_par, "{{POSTER}}")
    # anything after the poster other than the section settings goes
    for el in list(body)[list(body).index(poster_par._p) + 1:]:
        if not el.tag.endswith("}sectPr"):
            body.remove(el)

    # Forget the old pictures and the Google Docs link (they would stay inside the file).
    rels = d.part.rels
    for rid, rel in list(rels.items()):
        if rel.reltype.endswith("/image") or "customXml" in rel.reltype:
            d.part.drop_rel(rid)
    leftover = [r for r in d.part.rels.values()
                if r.reltype.endswith("/image") or "customXml" in r.reltype]
    assert not leftover, leftover

    props = d.core_properties
    props.author = ""
    props.last_modified_by = ""
    OUT.parent.mkdir(exist_ok=True)
    d.save(OUT)
    print("Saved", OUT)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SAMPLE)
