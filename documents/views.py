import logging

from rest_framework import generics, status
from rest_framework.response import Response

from .models import Document
from .serializers import (
    DocumentDetailSerializer,
    DocumentListSerializer,
    DocumentUploadSerializer,
)
from .services.document_processor import process_document

logger = logging.getLogger("documents")


class DocumentListCreateView(generics.ListCreateAPIView):
    queryset = Document.objects.all()

    def get_serializer_class(self):
        if self.request.method == "POST":
            return DocumentUploadSerializer
        return DocumentListSerializer

    def create(self, request, *args, **kwargs):
        upload_serializer = self.get_serializer(data=request.data)
        upload_serializer.is_valid(raise_exception=True)
        uploaded_file = upload_serializer.validated_data["file"]
        extension = uploaded_file.name.rsplit(".", 1)[-1].lower()
        document = Document.objects.create(
            file=uploaded_file,
            original_filename=uploaded_file.name,
            file_type=extension,
            file_size_bytes=uploaded_file.size,
        )

        logger.info("Created document %s (%s), starting processing", document.id, document.original_filename)

        document = process_document(document)

        response_serializer = DocumentDetailSerializer(document, context={"request": request})
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


class DocumentDetailView(generics.RetrieveAPIView):
    queryset = Document.objects.all()
    serializer_class = DocumentDetailSerializer
