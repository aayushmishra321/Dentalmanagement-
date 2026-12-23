from django.conf import settings
from home.rate_limits import permit
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.http import require_POST
import re
import hashlib

from home.authentication import session_principal
from home.permissions import is_admin, doctor_has_patient
from home.models import UserDetail, DoctorDetail, bookappointment
from home.appointments import AppointmentError
from .models import ChatMessage, AppointmentProposal, ReviewedSummary
from .providers import AIUnavailable
from . import knowledge, booking, analytics, prediction


def patient_principal(request):
    principal = session_principal(request)
    if not principal or principal.role != "patient":
        raise PermissionDenied
    return principal.profile


def limit(key):
    if not permit(f"clinic-ai:{key}", 30, 86400):
        raise AIUnavailable("Daily assistant usage limit reached")


def question_from(request, allow_email=False):
    data = getattr(request, "data", request.POST)
    text = str(data.get("question", "")).strip()
    if not text or len(text) > 1200:
        raise ValueError("Enter a question of up to 1,200 characters.")
    if data.get("consent") not in ("yes", True):
        raise ValueError("Confirm that your question contains no personal medical information.")
    emails = re.findall(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}", text)
    if re.search(r"\b\d{10,}\b", text) or emails and (not allow_email or any(
            not DoctorDetail.objects.filter(pk=email).exists() for email in emails)):
        raise ValueError("Remove personal contact information from your question.")
    return text


def chat(request):
    patient = patient_principal(request)
    if request.method == "POST":
        try:
            question = question_from(request)
            limit(patient.pk)
            recent = list(ChatMessage.objects.filter(patient=patient, role="user").order_by("-created_at").values_list("content", flat=True)[:3])
            answer, citations = knowledge.answer(question, history=list(reversed(recent)))
            ChatMessage.objects.create(patient=patient, role="user", content=question)
            ChatMessage.objects.create(patient=patient, role="assistant", content=answer, citations=citations)
            return redirect("clinic_ai:chat")
        except (AIUnavailable, ValueError) as error:
            messages.error(request, str(error))
    history = list(ChatMessage.objects.filter(patient=patient).order_by("-created_at")[:40])
    return render(request, "ai_chat.html", {"history": reversed(history)})


def appointments(request):
    patient = patient_principal(request)
    result = None
    if request.method == "POST":
        try:
            question = question_from(request, allow_email=True)
            limit(patient.pk)
            result = booking.execute_request(patient, question)
        except (AIUnavailable, ValueError, KeyError, TypeError, DoctorDetail.DoesNotExist, bookappointment.DoesNotExist):
            messages.error(request, "Unable to process that scheduling request. Choose a specific doctor, date, time or appointment ID.")
    return render(request, "ai_booking.html", {"result": result, "upcoming": booking.upcoming(patient)})


@require_POST
def confirm_appointment(request, proposal_id):
    patient = patient_principal(request)
    try:
        if request.POST.get("confirm") != "yes":
            raise ValueError("Explicit confirmation is required.")
        messages.success(request, booking.confirm(patient, proposal_id))
    except (ValueError, AppointmentProposal.DoesNotExist, bookappointment.DoesNotExist, DoctorDetail.DoesNotExist):
        messages.error(request, "The proposed action is invalid, expired or no longer available.")
    return redirect("clinic_ai:appointments")


def insights(request):
    if not is_admin(request.user):
        raise PermissionDenied
    result = analytics.sentiment()
    risk = None
    if request.method == "POST":
        try:
            choice = request.POST.get("operation")
            if choice == "predict":
                risk = prediction.train_and_predict()
            elif choice == "ask":
                limit(f"admin-{request.user.pk}")
                result = analytics.natural_language(question_from(request))
            else:
                result = analytics.run(choice)
        except (AIUnavailable, ValueError, TypeError):
            messages.error(request, "Analytics request could not be completed.")
    return render(request, "ai_insights.html", {"result": result, "operations": analytics.operations(), "risk": risk})


def summary(request, patient_email):
    principal = session_principal(request)
    if not principal or principal.role != "doctor" or not doctor_has_patient(principal.email, patient_email):
        raise PermissionDenied
    patient = get_object_or_404(UserDetail, pk=patient_email)
    summaries = ReviewedSummary.objects.filter(doctor=principal.profile, patient=patient).order_by("-created_at")
    if request.method == "POST":
        try:
            if request.POST.get("action") == "review":
                draft = get_object_or_404(summaries, pk=request.POST.get("summary_id"), reviewed_at__isnull=True)
                if request.POST.get("confirm") != "yes":
                    raise ValueError("Doctor review is required.")
                draft.content = request.POST.get("content", "")[:12000]
                if not draft.content.strip():
                    raise ValueError("Summary cannot be empty.")
                draft.reviewed_at = timezone.now()
                draft.save(update_fields=["content", "reviewed_at"])
                messages.success(request, "Reviewed summary saved.")
            else:
                use_gemini = settings.AI_SYNTHETIC_SUMMARIES and patient.email.endswith("@synthetic.example.test") and request.POST.get("synthetic") == "yes"
                if use_gemini:
                    limit(principal.email)
                content = analytics.medical_summary(patient, principal.profile, use_gemini=use_gemini)
                ReviewedSummary.objects.create(patient=patient, doctor=principal.profile, content=content)
                messages.info(request, "Draft created. Review before use.")
            return redirect("clinic_ai:summary", patient_email=patient_email)
        except (AIUnavailable, ValueError) as error:
            messages.error(request, str(error))
    return render(request, "ai_summary.html", {"patient": patient, "summaries": summaries[:10],
                  "synthetic_enabled": settings.AI_SYNTHETIC_SUMMARIES and patient.email.endswith("@synthetic.example.test")})
