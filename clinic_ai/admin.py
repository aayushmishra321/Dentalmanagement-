from django.contrib import admin, messages
from django.conf import settings
from django import forms
from .models import KnowledgeDocument, ReviewedSummary
from .tasks import ingest_knowledge


class KnowledgeDocumentForm(forms.ModelForm):
    def clean_file(self):
        file = self.cleaned_data["file"]
        if not settings.ENABLE_PRIVATE_UPLOADS:
            raise forms.ValidationError("Persistent storage is required for uploads.")
        return file

    class Meta:
        model = KnowledgeDocument
        fields = "__all__"


@admin.register(KnowledgeDocument)
class KnowledgeDocumentAdmin(admin.ModelAdmin):
    form = KnowledgeDocumentForm
    list_display = ["title", "approved", "indexed", "indexed_at"]
    readonly_fields = ["indexed", "indexed_at", "uploaded_at"]
    actions = ["index_documents"]

    def save_model(self, request, obj, form, change):
        if "file" in form.changed_data or "approved" in form.changed_data:
            obj.indexed = False
        super().save_model(request, obj, form, change)

    @admin.action(description="Index approved clinic knowledge")
    def index_documents(self, request, queryset):
        from django.conf import settings
        count = 0
        for document in queryset.filter(approved=True):
            try:
                if settings.REDIS_URL:
                    ingest_knowledge.delay(document.pk)
                else:
                    ingest_knowledge.run(document.pk)
                count += 1
            except Exception:
                self.message_user(request, "Indexing failed. Review provider and document configuration.", messages.ERROR)
        self.message_user(request, f"{count} document(s) submitted for indexing.")


@admin.register(ReviewedSummary)
class ReviewedSummaryAdmin(admin.ModelAdmin):
    list_display = ["doctor", "patient", "created_at", "reviewed_at"]
    readonly_fields = ["content", "patient", "doctor", "created_at", "reviewed_at"]
