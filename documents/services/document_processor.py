import logging
from documents.exceptions import DocumentProcessingError, EmptyDocumentError
from documents.models import Document
from documents.services.llm_service import get_structured_summary
from documents.services.text_extraction import extract_text

logger = logging.getLogger("documents")


def process_document(document: Document) -> Document:
    document.status = Document.Status.PROCESSING
    document.save(update_fields=["status", "updated_at"])

    try:
        text = extract_text(document.file, document.file_type)
        if not text:
            raise EmptyDocumentError(
                "No text could be found in this document (it may be empty, "
                "scanned as images, or unsupported)."
            )

        document.extracted_text = text
        document.word_count = len(text.split())

        llm_result = get_structured_summary(text)

        document.title = llm_result.get("title", "")[:255]
        document.summary = llm_result.get("summary", "")
        document.keywords = llm_result.get("keywords", [])
        document.language = llm_result.get("language", "")[:50]
        document.llm_raw_response = llm_result
        document.status = Document.Status.COMPLETED
        document.error_message = ""

    except DocumentProcessingError as exc:
        logger.warning("Processing failed for document %s: %s", document.id, exc)
        document.status = Document.Status.FAILED
        document.error_message = exc.message

    except Exception as exc:  # noqa: BLE001 - last line of defence
        logger.exception("Unexpected error processing document %s", document.id)
        document.status = Document.Status.FAILED
        document.error_message = f"Unexpected error: {exc}"

    document.save()
    return document
