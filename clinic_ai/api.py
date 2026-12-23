"""React JSON endpoints for the existing AI workflows."""
from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from home.permissions import doctor_has_patient
from home.models import DoctorDetail, UserDetail, bookappointment
from home.web_api import require_role, fail
from clinic_ai import analytics, booking, knowledge, prediction
from clinic_ai.models import ChatMessage, AppointmentProposal, ReviewedSummary
from clinic_ai.providers import AIUnavailable
from clinic_ai.views import limit, question_from


@api_view(["GET", "POST"])
def chat(request):
    user = require_role(request, "patient")
    if request.method == "POST":
        try:
            question = question_from(request)
            limit(user.email)
            recent = list(ChatMessage.objects.filter(patient=user.profile, role="user").order_by("-created_at")
                         .values_list("content", flat=True)[:3])
            answer, citations = knowledge.answer(question, history=list(reversed(recent)))
            ChatMessage.objects.create(patient=user.profile, role="user", content=question)
            ChatMessage.objects.create(patient=user.profile, role="assistant", content=answer, citations=citations)
        except (ValueError, AIUnavailable) as error:
            return fail(str(error), 400)
    history = list(ChatMessage.objects.filter(patient=user.profile).order_by("-created_at")
                   .values("id", "role", "content", "citations", "created_at")[:40])
    return Response({"history": list(reversed(history))})


@api_view(["GET", "POST"])
def appointments(request):
    user = require_role(request, "patient")
    result = None
    if request.method == "POST":
        try:
            question = question_from(request, allow_email=True)
            limit(user.email)
            result = booking.execute_request(user.profile, question)
        except (AIUnavailable, ValueError, KeyError, TypeError, DoctorDetail.DoesNotExist, bookappointment.DoesNotExist):
            return fail("Unable to process the scheduling request. Check the date, time and doctor or appointment identifier.")
    return Response({"result": result, "upcoming": booking.upcoming(user.profile)})


@api_view(["POST"])
def confirm(request, proposal_id):
    user = require_role(request, "patient")
    if request.data.get("confirm") is not True:
        return fail("Explicit confirmation is required.")
    try:
        result = booking.confirm(user.profile, proposal_id)
    except (ValueError, AppointmentProposal.DoesNotExist, bookappointment.DoesNotExist, DoctorDetail.DoesNotExist):
        return fail("The proposal is invalid, expired or no longer available.")
    return Response({"message": result, "upcoming": booking.upcoming(user.profile)})


@api_view(["GET", "POST"])
def insights(request):
    require_role(request, "admin")
    result, risk = analytics.sentiment(), None
    if request.method == "POST":
        operation = request.data.get("operation")
        try:
            if operation == "predict":
                risk = prediction.train_and_predict()
            elif operation == "ask":
                limit(f"admin-{request.user.pk}")
                result = analytics.natural_language(question_from(request))
            else:
                result = analytics.run(operation)
        except (AIUnavailable, ValueError, TypeError):
            return fail("Analytics request could not be completed.")
    return Response({"result": result, "operations": analytics.operations(), "risk": risk})


@api_view(["GET", "POST"])
def summary(request, patient_email):
    user = require_role(request, "doctor")
    if not doctor_has_patient(user.email, patient_email):
        raise PermissionDenied()
    patient = get_object_or_404(UserDetail, pk=patient_email)
    results = ReviewedSummary.objects.filter(doctor=user.profile, patient=patient).order_by("-created_at")
    synthetic_enabled = settings.AI_SYNTHETIC_SUMMARIES and patient_email.endswith("@synthetic.example.test")
    if request.method == "POST":
        try:
            if request.data.get("action") == "review":
                draft = get_object_or_404(results, pk=request.data.get("summary_id"), reviewed_at__isnull=True)
                if request.data.get("confirm") is not True:
                    return fail("Doctor review is required.")
                content = str(request.data.get("content", ""))[:12000].strip()
                if not content:
                    return fail("Summary cannot be empty.")
                draft.content = content
                draft.reviewed_at = timezone.now()
                draft.save(update_fields=["content", "reviewed_at"])
            else:
                use_gemini = synthetic_enabled and request.data.get("synthetic") is True
                if use_gemini:
                    limit(user.email)
                content = analytics.medical_summary(patient, user.profile, use_gemini=use_gemini)
                ReviewedSummary.objects.create(patient=patient, doctor=user.profile, content=content)
        except (ValueError, AIUnavailable) as error:
            return fail(str(error))
    return Response({"patient": patient.name, "synthetic_enabled": synthetic_enabled,
                     "summaries": list(results.values("id", "content", "created_at", "reviewed_at")[:10])})
