from django.core.exceptions import PermissionDenied
from django.db.models import Q

from home.authentication import session_principal
from home.models import bookappointment, appointmenthistory


def is_admin(user):
    return bool(user and user.is_authenticated and user.is_staff and user.is_superuser)


def doctor_has_patient(doctor_email, patient_email):
    return (bookappointment.objects.filter(doctoremail=doctor_email, useremail=patient_email).exists()
            or appointmenthistory.objects.filter(doctoremail=doctor_email, useremail=patient_email).exists())


def scope(queryset, principal, patient_field=None, doctor_field=None):
    if is_admin(principal):
        return queryset
    role = getattr(principal, "role", None)
    field = patient_field if role == "patient" else doctor_field if role == "doctor" else None
    if field:
        return queryset.filter(**{field: principal.email})
    return queryset.none()
