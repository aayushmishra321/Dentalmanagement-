from collections import Counter
from datetime import date, timedelta
from django.db.models import Count, Sum
from django.utils import timezone

from home.models import appointmenthistory, bookappointment, Payment, MedicalRecord, DoctorRating, AppointmentFeedback, AuditLog, AppointmentNoShow, PatientAllergy, TreatmentPlan
from .providers import generate, AIUnavailable


def operations():
    return {
        "top_doctors": "Doctors with most completed appointments",
        "revenue_last_month": "Recorded completed payment revenue last month",
        "services": "Documented procedures by frequency",
        "cancellations": "Recorded cancellations since action auditing was introduced",
        "traffic": "Completed appointments by appointment date",
        "sentiment": "Review sentiment based on submitted ratings and comment themes",
    }


def sentiment():
    distribution = Counter({"positive": 0, "neutral": 0, "negative": 0})
    themes = Counter()
    categories = {"waiting": ("wait", "delay"), "cost": ("cost", "price", "fee", "expensive"),
                  "communication": ("explain", "communication", "rude"), "cleanliness": ("clean", "hygiene", "dirty")}
    reviews = list(DoctorRating.objects.values_list("rating", "review")) + list(AppointmentFeedback.objects.values_list("overall_rating", "comments"))
    for rating, comment in reviews:
        distribution["positive" if rating >= 4 else "negative" if rating <= 2 else "neutral"] += 1
        if comment and rating <= 3:
            lower = comment.lower()
            for theme, keywords in categories.items():
                if any(word in lower for word in keywords):
                    themes[theme] += 1
    return {"title": "Review sentiment (rating-based)", "rows": [{"label": key, "value": value} for key, value in distribution.items()],
            "note": "Negative and neutral review themes: " + (", ".join(f"{name}: {count}" for name, count in themes.most_common()) or "None recorded.")}


def run(operation):
    if operation == "sentiment":
        return sentiment()
    if operation == "top_doctors":
        records = appointmenthistory.objects.values("doctorname").annotate(n=Count("id")).order_by("-n")[:15]
        rows = [{"label": row["doctorname"], "value": row["n"]} for row in records]
    elif operation == "revenue_last_month":
        now = timezone.localdate()
        end = now.replace(day=1)
        start = (end - timedelta(days=1)).replace(day=1)
        total = Payment.objects.filter(payment_status="completed", verified_at__isnull=False, payment_date__date__gte=start, payment_date__date__lt=end).aggregate(total=Sum("amount"))["total"]
        rows = [{"label": start.strftime("%B %Y"), "value": str(total or 0)}]
    elif operation == "services":
        records = MedicalRecord.objects.exclude(procedure_type__isnull=True).exclude(procedure_type="").values("procedure_type").annotate(n=Count("id")).order_by("-n")[:15]
        rows = [{"label": row["procedure_type"], "value": row["n"]} for row in records]
    elif operation == "traffic":
        weekdays = Counter()
        for row in appointmenthistory.objects.values("appdate").annotate(n=Count("id")):
            try:
                weekday = date.fromisoformat(row["appdate"]).strftime("%A")
            except ValueError:
                continue
            weekdays[weekday] += row["n"]
        rows = [{"label": day, "value": count} for day, count in weekdays.most_common()]
    elif operation == "cancellations":
        events = AuditLog.objects.filter(resource_type="appointment")
        booked = set(events.filter(action="create").values_list("resource_id", flat=True))
        cancelled = set(events.filter(action="delete").values_list("resource_id", flat=True)) & booked
        rows = [{"label": "Audited bookings", "value": len(booked)}, {"label": "Cancellations of audited bookings", "value": len(cancelled)}]
        note = "Historical cancellations were not retained by the previous system."
        if booked:
            note += f" Cancellation rate for audited bookings: {len(cancelled) / len(booked):.1%}."
        return {"title": operations()[operation], "rows": rows, "note": note}
    else:
        raise ValueError("Unknown analytics operation")
    return {"title": operations()[operation], "rows": rows, "note": "Based on recorded clinic data. No rows means no matching records."}


def natural_language(question):
    tools = [{"name": name, "description": description, "parameters": {"type": "OBJECT", "properties": {}}}
             for name, description in operations().items()]
    result = generate(question, "Select exactly one supported read-only analytics operation. Do not generate SQL or data.", tools=tools)
    return run(result.get("name"))


def medical_summary(patient, doctor, use_gemini=False):
    records = MedicalRecord.objects.filter(patient=patient, doctor=doctor).order_by("-created_at")[:30]
    treatments = TreatmentPlan.objects.filter(patient=patient, doctor=doctor).order_by("-created_at")[:20]
    visits = appointmenthistory.objects.filter(useremail=patient.email, doctoremail=doctor.email).order_by("-appdate")[:20]
    allergies = PatientAllergy.objects.filter(patient=patient)[:20]
    lines = ["Recorded appointments"] + [f"- {visit.appdate}: {visit.prescription}" for visit in visits]
    lines += ["Documented medical records"] + [f"- {record.created_at.date()}: {record.diagnosis}; {record.treatment_provided}; notes: {record.notes or 'None recorded'}; follow-up: {record.follow_up_date or 'None recorded'}" for record in records]
    lines += ["Recorded allergies"] + [f"- {allergy.allergy_name} ({allergy.severity})" for allergy in allergies]
    lines += ["Treatment plans"] + [f"- {plan.title}: {plan.completed_sessions}/{plan.total_sessions} sessions" for plan in treatments]
    text = "\n".join(lines)[:12000]
    if use_gemini:
        return generate(text, "Synthetic patient data only. Summarize documented facts in concise chronological bullets. Never infer diagnoses, medications, treatment recommendations or findings.")
    return text
