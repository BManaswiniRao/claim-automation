"""Check a claim and build the final ZIP (Excel + cover letter Word/PDF + attachments PDF + print copy)."""
import io
import re
import tempfile
import zipfile
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from .attachments import build_attachments_pdf
from .cover_letter import make_fest_letter, make_other_letter
from pypdf import PdfWriter

from .excel_sheet import build_claim_workbook, printable_copy
from .pdf_convert import PdfConversionError, docx_to_pdf, xlsx_to_pdf

FEST = "Fest"
OTHER = "Other exemption"


@dataclass
class Claim:
    claim_type: str                     # FEST or OTHER
    excel_title: str                    # "... - <this>" in the Excel title
    letter_date: date
    rows: list                          # StudentRow list (already checked)
    # Fest letter
    event_name: str = ""
    # Other-exemption letter
    subject: str = ""
    claim_under: str = ""
    contribution: str = ""
    role: str = ""
    # Fest uploads: lists of (filename, bytes); geotag is one (filename, bytes) or None
    certificates: list = field(default_factory=list)
    email_approval: list = field(default_factory=list)
    photos: list = field(default_factory=list)
    geotag: tuple = None

    @property
    def claim_dates(self):
        return sorted({r.day for r in self.rows})


def check_claim(claim: Claim) -> list:
    """Everything that is missing, in plain words. Empty list = ready."""
    problems = []

    def need(value, label):
        if not str(value or "").strip():
            problems.append(f"Please fill in: {label}.")

    need(claim.excel_title, "Claim title for the Excel")
    if not claim.letter_date:
        problems.append("Please choose the letter date.")
    if claim.claim_type == FEST:
        need(claim.event_name, "Fest name and place")
        for files, label in ((claim.certificates, "participation certificates"),
                             (claim.email_approval, "email approval"),
                             (claim.photos, "event photos")):
            if not files:
                problems.append(f"Fest claim: please upload the {label}.")
        if not claim.geotag:
            problems.append("Fest claim: please upload the geotagged photo.")
    else:
        need(claim.subject, "Subject")
        need(claim.claim_under, "Claims under")
        need(claim.contribution, "Contributed towards")
        need(claim.role, "Serving as")
    if not claim.rows:
        problems.append("Please add at least one student.")
    return problems


def safe_name(text: str) -> str:
    text = re.sub(r'[\\/:*?"<>|\r\n\t]+', " ", text)
    return re.sub(r"\s+", " ", text).strip()[:60] or "Claim"


def make_print_copy(letter_pdf, excel, attachments, out_path):
    """One PDF to print in one go: cover letter, claim sheet, then attachments.
    Returns None if the Excel could not be turned into a PDF (the other files are still made)."""
    try:
        sheet_pdf = xlsx_to_pdf(printable_copy(excel, out_path.with_name("print sheet.xlsx")))
    except PdfConversionError:
        return None
    writer = PdfWriter()
    for part in (letter_pdf, sheet_pdf, attachments):
        if part:
            writer.append(str(part))
    with open(out_path, "wb") as f:
        writer.write(f)
    return out_path


def build_zip(claim: Claim):
    """Returns (zip_filename, zip_bytes). Nothing is kept on disk afterwards."""
    base = safe_name(claim.event_name if claim.claim_type == FEST else claim.subject)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        files = []
        excel = build_claim_workbook(claim.rows, claim.excel_title, tmp / f"{base} - Claim Sheet.xlsx")
        files.append(excel)
        letter_path = tmp / f"{base} - Cover Letter.docx"
        if claim.claim_type == FEST:
            geotag_name, geotag_bytes = claim.geotag
            make_fest_letter(claim.letter_date, claim.event_name, claim.claim_dates,
                             io.BytesIO(geotag_bytes), letter_path)
        else:
            make_other_letter(claim.letter_date, claim.subject, claim.claim_under,
                              claim.contribution, claim.role, claim.claim_dates, letter_path)
        files.append(letter_path)
        letter_pdf = docx_to_pdf(letter_path)
        files.append(letter_pdf)
        attachments = None
        if claim.claim_type == FEST:
            attachments = build_attachments_pdf(
                [claim.certificates, claim.email_approval, claim.photos],
                tmp / f"{base} - Attachments.pdf")
            files.append(attachments)
        print_copy = make_print_copy(letter_pdf, excel, attachments, tmp / f"{base} - PRINT COPY.pdf")
        if print_copy:
            files.insert(0, print_copy)

        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
            for f in files:
                z.write(f, f.name)
    zip_name = f"{base} - Claim {claim.letter_date:%d-%m-%Y}.zip"
    return zip_name, buffer.getvalue()
