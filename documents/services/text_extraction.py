
import logging

from docx import Document as DocxDocument
from pypdf import PdfReader

from documents.exceptions import TextExtractionError, UnsupportedFileTypeError

logger = logging.getLogger("documents")


def extract_from_txt(file_obj):
    raw = file_obj.read()
    if isinstance(raw, bytes):
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            return raw.decode("latin-1")
    return raw


def extract_from_docx(file_obj):
    doc = DocxDocument(file_obj)
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n".join(paragraphs)


def extract_from_pdf(file_obj):
    reader = PdfReader(file_obj)
    pages_text = []
    for page in reader.pages:
        text = page.extract_text() or ""
        pages_text.append(text)
    return "\n".join(pages_text)


EXTRACTORS = {
    "txt": extract_from_txt,
    "docx": extract_from_docx,
    "pdf": extract_from_pdf,
}


def extract_text(file_field, file_type):
    extractor = EXTRACTORS.get(file_type)
    if extractor is None:
        raise UnsupportedFileTypeError(f"No text extractor for file type '{file_type}'.")

    try:
        file_field.open("rb")
        try:
            text = extractor(file_field)
        finally:
            file_field.close()
    except UnsupportedFileTypeError:
        raise
    except Exception as exc:  # noqa: BLE001 - any parsing library can raise anything
        logger.warning("Text extraction failed for %s: %s", file_field.name, exc)
        raise TextExtractionError(
            f"Could not read text from this {file_type.upper()} file. "
            f"It may be corrupted, password-protected, or empty."
        ) from exc

    return text.strip()
