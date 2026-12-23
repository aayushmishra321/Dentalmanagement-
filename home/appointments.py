from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from home.models import DoctorDetail, UserDetail, bookappointment, AppointmentReschedule, AuditLog, Payment, AppointmentWaitlist, Notification

SLOTS = ("09:00 AM", "10:00 AM", "11:00 AM", "12:00 PM", "01:00 PM", "02:00 PM", "03:00 PM", "04:00 PM", "05:00 PM")
METHODS = {"Online Payment", "Offline Payment", "Ofline Payment"}


class AppointmentError(ValueError):
    pass


def validate_slot(day, slot):
    try:
        parsed = date.fromisoformat(day)
        normalized = datetime.strptime(slot.upper(), "%I:%M %p").strftime("%I:%M %p")
    except (TypeError, ValueError, AttributeError):
        raise AppointmentError("Choose a valid date and time")
    if parsed < timezone.localdate() or normalized not in SLOTS:
        raise AppointmentError("Choose a future appointment slot")
    if parsed == timezone.localdate() and datetime.strptime(normalized, "%I:%M %p").time() <= timezone.localtime().time():
        raise AppointmentError("Choose a future appointment slot")
    return parsed.isoformat(), normalized


def slot_available(doctor_email, day, slot, exclude=None):
    return not bookappointment.objects.filter(doctoremail=doctor_email, appdate=day, apptime__iexact=slot).exclude(pk=exclude).exists()


def audit(patient, action, appointment):
    AuditLog.objects.create(user=patient, action=action, resource_type="appointment",
                            resource_id=str(appointment.pk), description="Confirmed appointment action")


def notify_open_slot(doctor_email, day, slot):
    """Offer available times without booking on another patient's behalf."""
    try:
        validate_slot(day, slot)
    except AppointmentError:
        return
    entries = AppointmentWaitlist.objects.select_for_update().filter(
        doctor_id=doctor_email, preferred_date=day, is_active=True, notified=False
    ).filter(Q(preferred_time__iexact=slot) | Q(preferred_time="") | Q(preferred_time__isnull=True))
    for entry in entries:
        Notification.objects.create(user_id=entry.patient_id, title="Waitlist availability",
                                    message=f"A clinic slot opened on {day} at {slot}. Visit your booking page to check availability.",
                                    notification_type="appointment")
        entry.notified = True
        entry.save(update_fields=["notified"])


@transaction.atomic
def book(patient_email, doctor_email, day, slot, method, emergency=False):
    day, slot = validate_slot(day, slot)
    if method not in METHODS:
        raise AppointmentError("Choose a payment method")
    doctor = DoctorDetail.objects.select_for_update().get(pk=doctor_email)
    patient = UserDetail.objects.select_for_update().get(pk=patient_email)
    if not slot_available(doctor.email, day, slot):
        raise AppointmentError("This time is already booked")
    if bookappointment.objects.filter(useremail=patient.email, appdate=day).exists():
        raise AppointmentError("You already have an appointment on this date")
    fee = doctor.consultationfee
    if emergency:
        try:
            fee = str(Decimal(fee.replace("₹", "").strip()) + Decimal(150))
        except InvalidOperation:
            raise AppointmentError("Consultation fee is unavailable")
    appointment = bookappointment.objects.create(
        username=patient.name, useremail=patient.email, doctorname=doctor.name, doctoremail=doctor.email,
        clinicname=doctor.clinicname, city=doctor.city, appdate=day, apptime=slot,
        consultationfee=fee, payment=method,
    )
    audit(patient, "create", appointment)
    return appointment


@transaction.atomic
def reschedule(patient_email, appointment_id, day, slot, reason=""):
    day, slot = validate_slot(day, slot)
    appointment = bookappointment.objects.get(pk=appointment_id, useremail=patient_email)
    DoctorDetail.objects.select_for_update().get(pk=appointment.doctoremail)
    patient = UserDetail.objects.select_for_update().get(pk=patient_email)
    appointment = bookappointment.objects.select_for_update().get(pk=appointment_id, useremail=patient_email)
    if not slot_available(appointment.doctoremail, day, slot, exclude=appointment.pk):
        raise AppointmentError("This time is already booked")
    if bookappointment.objects.filter(useremail=patient_email, appdate=day).exclude(pk=appointment.pk).exists():
        raise AppointmentError("You already have an appointment on this date")
    old_day, old_slot = appointment.appdate, appointment.apptime
    AppointmentReschedule.objects.create(
        appointment=appointment, old_date=appointment.appdate, old_time=appointment.apptime,
        new_date=day, new_time=slot, reason=reason[:1000], rescheduled_by=patient_email,
    )
    appointment.appdate, appointment.apptime = day, slot
    appointment.reminder_sent_at = None
    appointment.save(update_fields=["appdate", "apptime", "reminder_sent_at"])
    audit(patient, "update", appointment)
    if (old_day, old_slot) != (day, slot):
        notify_open_slot(appointment.doctoremail, old_day, old_slot)
    return appointment


@transaction.atomic
def cancel(patient_email, appointment_id):
    appointment = bookappointment.objects.get(pk=appointment_id, useremail=patient_email)
    DoctorDetail.objects.select_for_update().get(pk=appointment.doctoremail)
    patient = UserDetail.objects.select_for_update().get(pk=patient_email)
    appointment = bookappointment.objects.select_for_update().get(pk=appointment_id, useremail=patient_email)
    if Payment.objects.filter(appointment=appointment, payment_status__in=["pending", "completed"]).exists():
        raise AppointmentError("Contact the clinic to cancel an appointment with an active payment")
    audit(patient, "delete", appointment)
    doctor_email, day, slot = appointment.doctoremail, appointment.appdate, appointment.apptime
    appointment.delete()
    notify_open_slot(doctor_email, day, slot)
