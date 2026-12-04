"""Join all fest attachments into one PDF, in order:
certificates, then email approval, then event photos.

Each upload can be a PDF or a picture (jpg, png, heic, webp...).
Every picture goes on its own A4 page, kept upright and scaled to fit.
"""
import io
from pathlib import Path

from PIL import Image, ImageOps
from pypdf import PdfReader, PdfWriter

try:  # iPhone photos (.heic)
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:  # pragma: no cover
    pass

PDF_TYPES = {".pdf"}
IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".bmp", ".tif", ".tiff"}
ALLOWED_TYPES = sorted(t.lstrip(".") for t in PDF_TYPES | IMAGE_TYPES)

DPI = 200
A4 = (round(8.27 * DPI), round(11.69 * DPI))  # portrait, in pixels
MARGIN = round(0.4 * DPI)                     # about 1 cm


class AttachmentError(ValueError):
    pass


def image_to_pdf_page(data: bytes) -> bytes:
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    page_w, page_h = A4 if img.height >= img.width else (A4[1], A4[0])
    scale = min((page_w - 2 * MARGIN) / img.width, (page_h - 2 * MARGIN) / img.height)
    img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))),
                     Image.LANCZOS)
    page = Image.new("RGB", (page_w, page_h), "white")
    page.paste(img, ((page_w - img.width) // 2, (page_h - img.height) // 2))
    out = io.BytesIO()
    page.save(out, format="PDF", resolution=DPI, quality=88)
    return out.getvalue()


def _add_file(writer: PdfWriter, filename: str, data: bytes):
    kind = Path(filename).suffix.lower()
    try:
        if kind in PDF_TYPES:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                reader.decrypt("")
            writer.append(reader)
        elif kind in IMAGE_TYPES:
            writer.append(PdfReader(io.BytesIO(image_to_pdf_page(data))))
        else:
            raise AttachmentError(
                f'"{filename}" is not a PDF or a photo. Allowed: {", ".join(ALLOWED_TYPES)}.')
    except AttachmentError:
        raise
    except Exception as exc:
        raise AttachmentError(
            f'Could not read "{filename}". It may be damaged or password-protected.') from exc


def build_attachments_pdf(sections, out_path) -> Path:
    """sections: list of lists of (filename, file_bytes), already in the right order."""
    writer = PdfWriter()
    for files in sections:
        for filename, data in files:
            _add_file(writer, filename, data)
    out_path = Path(out_path)
    with open(out_path, "wb") as f:
        writer.write(f)
    return out_path
