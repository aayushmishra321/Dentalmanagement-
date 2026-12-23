from django.conf import settings
from django.db import connection, DatabaseError
from pathlib import Path
from PIL import Image
from home.models import Report
from clinic_ai.models import KnowledgeDocument
from django.http import JsonResponse, FileResponse, Http404
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth import get_user_model
from django.urls import path, include
from django.contrib import admin
from django.shortcuts import get_object_or_404
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from home.authentication import session_principal
from home.models import MedicalImage
from home.permissions import is_admin


def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})


def private_media(request, name):
    if name.startswith("knowledge/") and is_admin(request.user):
        document = get_object_or_404(KnowledgeDocument, file=name)
        try:
            return FileResponse(document.file.open("rb"), as_attachment=True)
        except FileNotFoundError:
            raise Http404
    image = get_object_or_404(MedicalImage.objects.select_related("medical_record"), image=name)
    principal = session_principal(request)
    record = image.medical_record
    if not (is_admin(request.user) or principal and (
        principal.role == "patient" and principal.email == record.patient_id
        or principal.role == "doctor" and principal.email == record.doctor_id
    )):
        raise Http404
    try:
        with image.image.open("rb") as stream:
            with Image.open(stream) as source:
                mime = Image.MIME.get(source.format)
                source.verify()
        if mime not in {"image/jpeg", "image/png", "image/webp", "image/gif"}:
            raise Http404
        return FileResponse(image.image.open("rb"), content_type=mime, as_attachment=False)
    except (FileNotFoundError, OSError, ValueError):
        raise Http404


def private_report(request, report_id):
    if not is_admin(request.user):
        raise Http404
    report = get_object_or_404(Report, pk=report_id, status="completed")
    if not report.file_path:
        raise Http404
    base = (settings.MEDIA_ROOT / "reports").resolve()
    name = Path(report.file_path.replace("\\", "/")).name
    path = (base / name).resolve()
    if not path.is_relative_to(base):
        raise Http404
    try:
        return FileResponse(path.open("rb"), as_attachment=True)
    except FileNotFoundError:
        raise Http404


urlpatterns = [
    path("health/", health, name="health"),
    path("private-report/<int:report_id>/", private_report, name="private_report"),
    path("admin/", admin.site.urls),
    path("private-media/<path:name>", private_media, name="private_media"),
    path("api/v1/schema/", user_passes_test(is_admin)(SpectacularAPIView.as_view()), name="schema"),
    path("api/v1/docs/", user_passes_test(is_admin)(SpectacularSwaggerView.as_view(url_name="schema")), name="swagger"),
    path("api/v1/", include("home.api_urls")),
    path("ai/", include("clinic_ai.urls")),
    path("", include("home.urls")),
]
