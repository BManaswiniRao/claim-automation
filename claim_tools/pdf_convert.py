"""Turn a Word or Excel file into a PDF.

- On a Windows computer with Microsoft Office: Word/Excel make the PDF (looks exactly like Office).
- Online (Streamlit Cloud / Linux): LibreOffice makes the PDF (installed via packages.txt).
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


class PdfConversionError(RuntimeError):
    pass


WORD_TIME_LIMIT = 120  # seconds
WORKERS = {".docx": ("claim_tools.word_worker", "WINWORD.EXE"),
           ".xlsx": ("claim_tools.excel_worker", "EXCEL.EXE")}


def _office_pids(image="WINWORD.EXE") -> set:
    out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {image}", "/FO", "CSV", "/NH"],
                         capture_output=True, text=True).stdout
    return {line.split('","')[1] for line in out.splitlines()
            if line.upper().startswith('"' + image.split(".")[0])}


def _with_word(docx_path: Path, pdf_path: Path) -> bool:
    """Word for .docx, Excel for .xlsx (the name is kept from when only Word was used)."""
    if sys.platform != "win32":
        return False
    try:
        import win32com.client  # noqa: F401
    except ImportError:
        return False
    worker, image = WORKERS[docx_path.suffix.lower()]
    project = Path(__file__).resolve().parent.parent
    before = _office_pids(image)
    with tempfile.TemporaryDirectory() as tmp:
        pid_file = Path(tmp, "word.pid")
        try:
            subprocess.run(
                [sys.executable, "-m", worker,
                 str(docx_path), str(pdf_path), str(pid_file)],
                cwd=project, capture_output=True, timeout=WORD_TIME_LIMIT,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except subprocess.TimeoutExpired:
            # Stop the stuck Word. If Word got stuck before saying its id,
            # stop any Word that was not already open before we started.
            stuck = {pid_file.read_text().strip()} if pid_file.exists() else _office_pids(image) - before
            for pid in stuck:
                subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True)
            return False
    return pdf_path.exists()


def _find_libreoffice():
    for name in ("soffice", "libreoffice"):
        found = shutil.which(name)
        if found:
            return found
    for path in (r"C:\Program Files\LibreOffice\program\soffice.exe",
                 r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
                 "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        if os.path.exists(path):
            return path
    return None


def _with_libreoffice(docx_path: Path, pdf_path: Path) -> bool:
    soffice = _find_libreoffice()
    if not soffice:
        return False
    with tempfile.TemporaryDirectory() as tmp:
        profile = Path(tmp, "profile").as_uri()  # separate profile = safe for parallel users
        subprocess.run(
            [soffice, f"-env:UserInstallation={profile}", "--headless",
             "--convert-to", "pdf", "--outdir", tmp, str(docx_path)],
            check=False, capture_output=True, timeout=180,
        )
        made = Path(tmp, docx_path.stem + ".pdf")
        if not made.exists():
            return False
        shutil.move(str(made), pdf_path)
    return True


def docx_to_pdf(docx_path, pdf_path=None) -> Path:
    docx_path = Path(docx_path).resolve()
    pdf_path = Path(pdf_path).resolve() if pdf_path else docx_path.with_suffix(".pdf")
    if _with_word(docx_path, pdf_path) or _with_libreoffice(docx_path, pdf_path):
        return pdf_path
    raise PdfConversionError(
        "Could not make the PDF of the cover letter. This computer needs Microsoft Word "
        "or LibreOffice (free) installed."
    )


def xlsx_to_pdf(xlsx_path, pdf_path=None) -> Path:
    xlsx_path = Path(xlsx_path).resolve()
    pdf_path = Path(pdf_path).resolve() if pdf_path else xlsx_path.with_suffix(".pdf")
    if _with_word(xlsx_path, pdf_path) or _with_libreoffice(xlsx_path, pdf_path):
        return pdf_path
    raise PdfConversionError("Could not make the PDF of the Excel sheet. This computer needs "
                             "Microsoft Excel or LibreOffice (free) installed.")
