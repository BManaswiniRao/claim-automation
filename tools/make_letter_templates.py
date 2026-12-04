"""One-time script: turn the team's two Word samples into fill-in templates.

It only replaces the words that change from claim to claim with {{PLACEHOLDERS}}.
Each placeholder lives inside an existing run, so its font, size and bold stay the same.
Nothing else in the document (layout, spacing, fonts, margins) is touched.

Run from the project folder:
    py -3.12 tools/make_letter_templates.py
"""
from pathlib import Path

import docx

ROOT = Path(__file__).resolve().parent.parent
FEST_SAMPLE = ROOT / "Cover letter sample.docx"
OTHER_SAMPLE = ROOT / "word sample claims.docx"
OUT = ROOT / "templates"


def set_runs(paragraph, changes):
    """changes: {run_index: new_text or None}. None removes that run."""
    runs = paragraph.runs
    for idx, text in changes.items():
        if text is not None:
            runs[idx].text = text
    for idx in sorted((i for i, t in changes.items() if t is None), reverse=True):
        runs[idx]._r.getparent().remove(runs[idx]._r)


def clear_personal_metadata(document):
    props = document.core_properties
    props.author = ""
    props.last_modified_by = ""


def make_fest_template():
    d = docx.Document(FEST_SAMPLE)
    p = d.paragraphs
    assert p[4].text.strip() == "25th November 2026", p[4].text
    # Letter date: "25th November 2026"
    set_runs(p[4], {0: "{{LETTER_DATE}}", 1: None, 2: None, 3: None})
    # Subject: "Sub: Request for yellow form claims for <fest name>" (fest name bold)
    set_runs(p[6], {2: "{{EVENT_NAME}}", 3: None})
    # Body: fest name (bold), dates (bold), fest name again (normal)
    set_runs(p[9], {1: "{{EVENT_NAME}}", 2: None,
                    5: "{{EVENT_DATES}}", 6: None, 7: None,
                    9: "{{EVENT_NAME}}", 10: None})

    # Geotag photo at the end: remove the old photo (real students) and leave a marker.
    photo_par = p[-1]
    blips = photo_par._p.xpath(".//a:blip")
    assert len(blips) == 1
    rid = blips[0].get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
    photo_run = photo_par.runs[0]
    for child in list(photo_run._r):
        if child.tag.endswith("}drawing") or child.tag.endswith("}lastRenderedPageBreak"):
            photo_run._r.remove(child)
    photo_run.text = "{{GEOTAG_PHOTO}}"
    d.part.drop_rel(rid)

    clear_personal_metadata(d)
    d.save(OUT / "fest_letter_template.docx")


def make_other_template():
    d = docx.Document(OTHER_SAMPLE)
    p = d.paragraphs
    assert p[4].text.strip() == "3rd December 2026", p[4].text
    set_runs(p[4], {0: "{{LETTER_DATE}}", 1: None, 2: None, 3: None, 4: None})
    # Subject (bold): "Work Contribution Claims for Esprit 2027"
    set_runs(p[6], {2: "{{SUBJECT}}"})
    # "...claims under ……. for the student who contributed significantly towards……… .
    #  The claims are for the student serving……. Claims were taken on……….."
    set_runs(p[9], {1: "{{CLAIM_UNDER}} ",
                    3: " {{CONTRIBUTION}}",
                    5: " {{ROLE}}", 6: None,
                    11: " {{CLAIM_DATES}}"})
    clear_personal_metadata(d)
    d.save(OUT / "other_letter_template.docx")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    make_fest_template()
    make_other_template()
    for name in ["fest_letter_template.docx", "other_letter_template.docx"]:
        d = docx.Document(OUT / name)
        print(f"--- {name}")
        for par in d.paragraphs:
            if "{{" in par.text:
                print("   ", par.text)
