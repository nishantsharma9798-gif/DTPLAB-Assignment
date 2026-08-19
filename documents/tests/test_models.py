from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from documents.models import Document


class DocumentModelTests(TestCase):
    def _make_document(self, **overrides):
        defaults = dict(
            file=SimpleUploadedFile("sample.txt", b"hello world"),
            original_filename="sample.txt",
            file_type=Document.FileType.TXT,
            file_size_bytes=11,
        )
        defaults.update(overrides)
        return Document.objects.create(**defaults)

    def test_defaults_on_creation(self):
        doc = self._make_document()

        self.assertEqual(doc.status, Document.Status.PENDING)
        self.assertEqual(doc.keywords, [])
        self.assertEqual(doc.word_count, 0)
        self.assertEqual(doc.error_message, "")
        self.assertIsNotNone(doc.created_at)
        self.assertIsNotNone(doc.updated_at)

    def test_str_representation(self):
        doc = self._make_document()
        self.assertEqual(str(doc), f"sample.txt ({Document.Status.PENDING})")

    def test_most_recent_document_comes_first(self):
        first = self._make_document(original_filename="first.txt")
        second = self._make_document(original_filename="second.txt")

        ordered_ids = list(Document.objects.values_list("id", flat=True))
        self.assertEqual(ordered_ids, [second.id, first.id])
