from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase

from documents.exceptions import LLMServiceError
from documents.models import Document

FAKE_LLM_RESPONSE = {
    "title": "A Short Test Document",
    "summary": "This document says hello in a very short way.",
    "keywords": ["hello", "test"],
    "language": "English",
}


class DocumentUploadAPITests(APITestCase):
    url = "/api/documents/"

    @patch("documents.services.document_processor.get_structured_summary")
    def test_upload_txt_file_succeeds(self, mock_llm):
        mock_llm.return_value = FAKE_LLM_RESPONSE
        upload = SimpleUploadedFile("note.txt", b"Hello world, this is a test note.")

        response = self.client.post(self.url, {"file": upload}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], Document.Status.COMPLETED)
        self.assertEqual(response.data["title"], FAKE_LLM_RESPONSE["title"])
        self.assertEqual(response.data["keywords"], FAKE_LLM_RESPONSE["keywords"])
        self.assertEqual(response.data["word_count"], 7)
        mock_llm.assert_called_once()

    def test_upload_rejects_unsupported_file_type(self):
        upload = SimpleUploadedFile("image.png", b"\x89PNG fake bytes")

        response = self.client.post(self.url, {"file": upload}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)

    def test_upload_rejects_empty_file(self):
        upload = SimpleUploadedFile("empty.txt", b"")

        response = self.client.post(self.url, {"file": upload}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("documents.services.document_processor.get_structured_summary")
    def test_llm_failure_marks_document_failed_but_still_returns_201(self, mock_llm):
        mock_llm.side_effect = LLMServiceError("OpenAI is down")
        upload = SimpleUploadedFile("note.txt", b"Hello world, this is a test note.")

        response = self.client.post(self.url, {"file": upload}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], Document.Status.FAILED)
        self.assertIn("OpenAI is down", response.data["error_message"])


class DocumentListDetailAPITests(APITestCase):
    def setUp(self):
        self.document = Document.objects.create(
            file=SimpleUploadedFile("sample.txt", b"hello world"),
            original_filename="sample.txt",
            file_type=Document.FileType.TXT,
            file_size_bytes=11,
            status=Document.Status.COMPLETED,
            title="Sample title",
            word_count=2,
        )

    def test_list_documents(self):
        response = self.client.get("/api/documents/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.document.id)

    def test_retrieve_document_detail(self):
        response = self.client.get(f"/api/documents/{self.document.id}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Sample title")

    def test_retrieve_missing_document_returns_404_envelope(self):
        response = self.client.get("/api/documents/99999/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("error", response.data)
