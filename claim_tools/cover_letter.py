"""Fill the team's cover letter templates.

The templates contain {{PLACEHOLDERS}} inside the original text runs, so the filled-in
words keep exactly the same font, size and bold as the sample letters.
"""
import copy
import io
import re
from pathlib import Path

import docx
from docx.shared import Emu
from docx.text.run import Run
from PIL import Image, ImageOps

from .dates import date_segments

try:  # iPhone photos (.heic)
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:  # pragma: no cover
    pass

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
FEST_TEMPLATE = TEMPLATES / "fest_letter_template.docx"
OTHER_TEMPLATE = TEMPLATES / "other_letter_template.docx"

# Size of the geotag photo box in the team's sample letter (it fills page 2).
PHOTO_MAX_W = Emu(4985385)
PHOTO_MAX_H = Emu(8863330)
GEOTAG_KEY = "GEOTAG_PHOTO"

_PLACEHOLDER = re.compile(r"\{\{([A-Z_]+)\}\}")


def _pieces(text, values):
    """Split run text into (text, superscript) pieces with placeholders filled in."""
    pieces, pos = [], 0
    for m in _PLACEHOLDER.finditer(text):
        if m.start() > pos:
            pieces.append((text[pos:m.start()], None))
        value = values[m.group(1)]
        if isinstance(value, list):           # date pieces with superscript "th"
            pieces.extend((t, True if sup else None) for t, sup in value)
        else:
            pieces.append((str(value), None))
        pos = m.end()
    if pos < len(text):
        pieces.append((text[pos:], None))
    return pieces


def _fill_run(run, values):
    original = run._r
    for text, superscript in _pieces(run.text, values):
        new_r = copy.deepcopy(original)
        original.addprevious(new_r)
        new_run = Run(new_r, run._parent)
        new_run.text = text
        if superscript:
            new_run.font.superscript = True
    original.getparent().remove(original)


def _prepare_photo(image_file):
    """Open any photo (jpg/png/heic), turn it upright, return it as JPEG bytes."""
    img = Image.open(image_file)
    img = ImageOps.exif_transpose(img).convert("RGB")
    out = io.BytesIO()
    img.save(out, format="JPEG", quality=92)
    out.seek(0)
    return out, img.size


def _put_photo(run, image_file):
    photo, (w, h) = _prepare_photo(image_file)
    scale = min(PHOTO_MAX_W / w, PHOTO_MAX_H / h)
    run.text = ""
    run.add_picture(photo, width=Emu(int(w * scale)), height=Emu(int(h * scale)))


def fill_letter(template, values: dict, out_path, geotag_photo=None) -> Path:
    document = docx.Document(template)
    for paragraph in document.paragraphs:
        if "{{" not in paragraph.text:
            continue
        for run in list(paragraph.runs):
            if "{{" + GEOTAG_KEY + "}}" in run.text:
                if geotag_photo is None:
                    run.text = ""
                else:
                    _put_photo(run, geotag_photo)
            elif "{{" in run.text:
                _fill_run(run, values)

    leftover = [p.text for p in document.paragraphs if "{{" in p.text]
    if leftover:
        raise ValueError(f"Some blanks were not filled: {leftover}")
    out_path = Path(out_path)
    document.save(out_path)
    return out_path


def make_fest_letter(letter_date, event_name, event_dates, geotag_photo, out_path) -> Path:
    values = {
        "LETTER_DATE": date_segments([letter_date]),
        "EVENT_NAME": event_name.strip(),
        "EVENT_DATES": date_segments(event_dates),
    }
    return fill_letter(FEST_TEMPLATE, values, out_path, geotag_photo)


def make_other_letter(letter_date, subject, claim_under, contribution, role,
                      claim_dates, out_path) -> Path:
    values = {
        "LETTER_DATE": date_segments([letter_date]),
        "SUBJECT": subject.strip(),
        "CLAIM_UNDER": claim_under.strip(),
        "CONTRIBUTION": contribution.strip(),
        "ROLE": role.strip(),
        "CLAIM_DATES": date_segments(claim_dates),
    }
    return fill_letter(OTHER_TEMPLATE, values, out_path)
