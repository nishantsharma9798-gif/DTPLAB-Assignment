from django.contrib import admin

from .models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("id", "original_filename", "file_type", "status", "word_count", "created_at")
    list_filter = ("status", "file_type")
    search_fields = ("original_filename", "title")
    readonly_fields = (
        "extracted_text",
        "llm_raw_response",
        "created_at",
        "updated_at",
    )
