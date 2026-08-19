import logging
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger("documents")


class DocumentProcessingError(Exception):
    code = "processing_error"

    def __init__(self, message):
        self.message = message
        super().__init__(message)


class UnsupportedFileTypeError(DocumentProcessingError):
    code = "unsupported_file_type"


class FileTooLargeError(DocumentProcessingError):
    code = "file_too_large"


class TextExtractionError(DocumentProcessingError):
    code = "text_extraction_failed"


class EmptyDocumentError(DocumentProcessingError):
    code = "empty_document"


class LLMServiceError(DocumentProcessingError):
    code = "llm_service_error"


class InvalidLLMResponseError(DocumentProcessingError):
    code = "invalid_llm_response"


def custom_exception_handler(exc, context):

    response = drf_exception_handler(exc, context)

    if response is not None:
        detail = response.data
        if isinstance(detail, dict) and "detail" in detail:
            message = detail["detail"]
        else:
            message = detail
        response.data = {
            "error": {
                "code": getattr(exc, "default_code", "error"),
                "message": message,
            }
        }
        return response
    logger.exception("Unhandled exception in %s", context.get("view"))
    return Response(
        {
            "error": {
                "code": "internal_server_error",
                "message": "Something went wrong while processing your request.",
            }
        },
        status=500,
    )
