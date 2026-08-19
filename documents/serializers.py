from django.conf import settings
from rest_framework import serializers

from .models import Document


class DocumentUploadSerializer(serializers.ModelSerializer):

    class Meta:
        model = Document
        fields = ["id", "file"]
        read_only_fields = ["id"]

    def validate_file(self, uploaded_file):
        extension = uploaded_file.name.rsplit(".", 1)[-1].lower() if "." in uploaded_file.name else ""

        if extension not in settings.ALLOWED_UPLOAD_EXTENSIONS:
            raise serializers.ValidationError(
                f"Unsupported file type '.{extension}'. "
                f"Allowed types: {', '.join(settings.ALLOWED_UPLOAD_EXTENSIONS)}."
            )

        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if uploaded_file.size > max_bytes:
            raise serializers.ValidationError(
                f"File is too large ({uploaded_file.size / (1024 * 1024):.1f}MB). "
                f"Maximum allowed size is {settings.MAX_UPLOAD_SIZE_MB}MB."
            )

        if uploaded_file.size == 0:
            raise serializers.ValidationError("The uploaded file is empty.")

        return uploaded_file


class DocumentListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = [
            "id",
            "original_filename",
            "file_type",
            "status",
            "title",
            "language",
            "word_count",
            "created_at",
        ]


class DocumentDetailSerializer(serializers.ModelSerializer):

    file_url = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = [
            "id",
            "file_url",
            "original_filename",
            "file_type",
            "file_size_bytes",
            "status",
            "error_message",
            "extracted_text",
            "title",
            "summary",
            "keywords",
            "language",
            "word_count",
            "llm_raw_response",
            "created_at",
            "updated_at",
        ]

    def get_file_url(self, obj):
        request = self.context.get("request")
        if not obj.file:
            return None
        return request.build_absolute_uri(obj.file.url) if request else obj.file.url
