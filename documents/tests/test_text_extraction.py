import io

from django.core.files.base import ContentFile
from django.test import SimpleTestCase
from docx import Document as DocxDocument

from documents.exceptions import TextExtractionError, UnsupportedFileTypeError
from documents.services.text_extraction import extract_text


def make_docx_bytes(paragraphs):
    doc = DocxDocument()
    for text in paragraphs:
        doc.add_paragraph(text)
    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.read()


class ExtractTextTests(SimpleTestCase):
    def test_extracts_plain_text_file(self):
        file_field = ContentFile(b"Hello there, this is plain text.", name="sample.txt")
        result = extract_text(file_field, "txt")
        self.assertEqual(result, "Hello there, this is plain text.")

    def test_extracts_docx_paragraphs(self):
        docx_bytes = make_docx_bytes(["First paragraph.", "Second paragraph."])
        file_field = ContentFile(docx_bytes, name="sample.docx")

        result = extract_text(file_field, "docx")

        self.assertIn("First paragraph.", result)
        self.assertIn("Second paragraph.", result)

    def test_unsupported_file_type_raises(self):
        file_field = ContentFile(b"whatever", name="sample.xyz")
        with self.assertRaises(UnsupportedFileTypeError):
            extract_text(file_field, "xyz")

    def test_corrupted_pdf_raises_text_extraction_error(self):
        file_field = ContentFile(b"this is not a real pdf", name="broken.pdf")
        with self.assertRaises(TextExtractionError):
            extract_text(file_field, "pdf")
