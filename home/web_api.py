"""JSON workflows shared by the React portal and existing Django services."""
import secrets
from decimal import Decimal
from datetime import date

from django.conf import settings
from django.contrib.auth import authenticate, login as django_login, logout as django_logout
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import Count, Sum, Q
from django.middleware.csrf import get_token, rotate_token
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from rest_framework import serializers
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError, AuthenticationFailed
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from home import appointments, payments, security
from home.authentication import PROFILES, password_signature, issue_tokens, token_principal
from home.api_views import ClinicRefreshSerializer
from home.email_service import notify
from home.models import (
    AppointmentNoShow, AppointmentWaitlist, AuditLog, DoctorDetail, DoctorRating,
    DoctorsMessage, MedicalImage, Notification, Payment, RecurringAppointment,
    Report, ReportSchedule, SearchHistory, TreatmentPlan, TreatmentSession,
    UserContacts, UserDetail, appointmenthistory, bookappointment,
)
from home.permissions import doctor_has_patient, is_admin
from home.rate_limits import permit
from home.reports import generate_report
from home.serializers import (
    AppointmentHistorySerializer, BookAppointmentSerializer, DoctorDetailSerializer,
    MedicalRecordSerializer, PaymentSerializer, UserDetailSerializer,
    RecurringAppointmentSerializer, AppointmentWaitlistSerializer,
    TreatmentPlanSerializer, TreatmentSessionSerializer,
)
from home.utils import create_notification


def fail(message, status=400):
    return Response({"detail": message}, status=status)


def require_role(request, role):
    if role == "admin":
        if not is_admin(request.user):
            raise PermissionDenied()
    elif getattr(request.user, "role", None) != role:
        raise PermissionDenied()
    return request.user


def role_of(user):
    return "admin" if is_admin(user) else getattr(user, "role", None)


def principal_data(user):
    role = role_of(user)
    if role == "admin":
        return {"role": role, "name": user.get_full_name() or user.username, "email": user.email}
    if role in PROFILES:
        return {"role": role, "name": user.profile.name, "email": user.email}
    return None


def identity(role, profile):
    return {"user" if role == "patient" else "doctor": profile}


def set_browser_tokens(response, tokens):
    for name, max_age, path in (("access", 900, "/"), ("refresh", 604800, "/api/v1/web/")):
        response.set_cookie(f"clinic_{name}", tokens[name], max_age=max_age, path=path,
                            httponly=True, secure=not settings.DEBUG, samesite="Lax")
    return response


def clear_browser_tokens(response):
    response.delete_cookie("clinic_access", path="/", samesite="Lax")
    response.delete_cookie("clinic_refresh", path="/api/v1/web/", samesite="Lax")
    return response


def establish(request, role, profile, tokens=None):
    request.session.flush()
    prefix = "user" if role == "patient" else "doctor"
    request.session[f"{prefix}_logged_in"] = True
    request.session[f"{prefix}_email"] = profile.pk
    request.session["clinic_password_signature"] = password_signature(profile)
    rotate_token(request._request)
    response = Response({"user": {"role": role, "name": profile.name, "email": profile.pk},
                         "csrf": get_token(request._request)})
    return set_browser_tokens(response, tokens or issue_tokens(role, profile))


@api_view(["POST"])
@permission_classes([AllowAny])
def refresh(request):
    SessionAuthentication().enforce_csrf(request)
    raw = request.COOKIES.get("clinic_refresh")
    if not raw:
        return fail("No refresh session.", 401)
    try:
        token = RefreshToken(raw)
        user = token_principal(token)
        serializer = ClinicRefreshSerializer(data={"refresh": raw})
        serializer.is_valid(raise_exception=True)
        return establish(request, user.role, user.profile, serializer.validated_data)
    except (TokenError, ValidationError, PermissionDenied, AuthenticationFailed):
        return clear_browser_tokens(fail("Refresh session expired.", 401))


@api_view(["GET"])
@permission_classes([AllowAny])
def session(request):
    return Response({"user": principal_data(request.user), "csrf": get_token(request._request),
                     "can_refresh": bool(request.COOKIES.get("clinic_refresh"))})


@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    SessionAuthentication().enforce_csrf(request)
    role = request.data.get("role")
    email = str(request.data.get("email", "")).strip()
    password = str(request.data.get("password", ""))
    if not email or not password or role not in ("patient", "doctor", "admin"):
        return fail("Enter a valid username and password.")
    if not permit(f"portal-login:{role}:{email}", 10, 3600):
        return fail("Too many attempts. Please try again later.", 429)
    if role == "admin":
        user = authenticate(request=request._request, username=email, password=password)
        if not user or not is_admin(user):
            return fail("Invalid credentials.", 401)
        request.session.flush()
        django_login(request._request, user)
        return clear_browser_tokens(Response({"user": principal_data(user), "csrf": get_token(request._request)}))
    profile = PROFILES[role].objects.filter(pk=email).first()
    if not profile or not check_password(password, profile.password):
        return fail("Invalid credentials.", 401)
    if security.is_2fa_enabled(**identity(role, profile)):
        try:
            security.create_2fa_otp(**identity(role, profile))
        except Exception:
            return fail("Unable to deliver a verification code.", 503)
        request.session.flush()
        request.session.update({"portal_2fa_role": role, "portal_2fa_email": profile.pk,
                                "portal_2fa_signature": password_signature(profile)})
        rotate_token(request._request)
        return clear_browser_tokens(Response({"requires_2fa": True, "csrf": get_token(request._request)}, status=202))
    return establish(request, role, profile)


@api_view(["POST"])
@permission_classes([AllowAny])
def verify(request):
    SessionAuthentication().enforce_csrf(request)
    role = request.session.get("portal_2fa_role")
    if role not in PROFILES:
        return fail("Verification challenge expired.")
    profile = PROFILES[role].objects.filter(pk=request.session.get("portal_2fa_email")).first()
    if not profile or not constant_time_compare(password_signature(profile), request.session.get("portal_2fa_signature", "")):
        return fail("Invalid challenge.")
    if not security.verify_2fa_otp(str(request.data.get("otp", "")), **identity(role, profile)):
        return fail("Invalid or expired verification code.")
    return establish(request, role, profile)


@api_view(["POST"])
@permission_classes([AllowAny])
def logout(request):
    SessionAuthentication().enforce_csrf(request)
    if request.COOKIES.get("clinic_refresh"):
        try:
            RefreshToken(request.COOKIES["clinic_refresh"]).blacklist()
        except TokenError:
            pass
    if is_admin(request.user):
        django_logout(request._request)
    else:
        request.session.flush()
    rotate_token(request._request)
    return clear_browser_tokens(Response({"user": None, "csrf": get_token(request._request)}))


@api_view(["POST"])
@permission_classes([AllowAny])
def reset_request(request):
    SessionAuthentication().enforce_csrf(request)
    email = serializers.EmailField().run_validation(request.data.get("email"))
    role = request.data.get("role", "patient")
    if role not in PROFILES:
        return fail("Choose a patient or doctor account.")
    if not permit(f"portal-reset:{role}:{email}", 1, 60):
        return fail("Please wait before requesting another code.", 429)
    request.session.pop("portal_reset", None)
    profile = PROFILES[role].objects.filter(pk=email).first()
    if profile:
        code = str(secrets.randbelow(900000) + 100000)
        try:
            sent = send_mail("Password reset", f"Your reset code is {code}. It expires in five minutes.",
                             settings.DEFAULT_FROM_EMAIL, [email], fail_silently=False)
            if sent != 1:
                return fail("Unable to deliver the code.", 503)
        except Exception:
            return fail("Unable to deliver the code.", 503)
        request.session["portal_reset"] = {"email": email, "role": role, "hash": make_password(code),
                                          "expiry": timezone.now().timestamp() + 300, "attempts": 0}
    return Response({"message": "If the account exists, a verification code has been sent."})


@api_view(["POST"])
@permission_classes([AllowAny])
def reset_confirm(request):
    SessionAuthentication().enforce_csrf(request)
    challenge = request.session.get("portal_reset")
    if not challenge or challenge["expiry"] < timezone.now().timestamp() or challenge["attempts"] >= 3:
        request.session.pop("portal_reset", None)
        return fail("Invalid or expired verification code.")
    challenge["attempts"] += 1
    request.session["portal_reset"] = challenge
    if not check_password(str(request.data.get("otp", "")), challenge["hash"]):
        return fail("Invalid or expired verification code.")
    password = str(request.data.get("password", ""))
    try:
        validate_password(password)
    except DjangoValidationError as error:
        return fail(" ".join(error.messages))
    if password != request.data.get("confirm_password"):
        return fail("Passwords do not match.")
    PROFILES[challenge["role"]].objects.filter(pk=challenge["email"]).update(password=make_password(password))
    request.session.flush()
    rotate_token(request._request)
    return clear_browser_tokens(Response({"message": "Password changed.", "csrf": get_token(request._request)}))


class EnquirySerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200)
    email = serializers.EmailField(max_length=200)
    contact = serializers.CharField(max_length=12)
    message = serializers.CharField(max_length=2000)


@api_view(["POST"])
@permission_classes([AllowAny])
def enquiry(request, doctor=False):
    SessionAuthentication().enforce_csrf(request)
    serializer = EnquirySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    if not permit(f"enquiry:{data['email']}", 5, 3600):
        return fail("Too many enquiries. Please try again later.", 429)
    (DoctorsMessage if doctor else UserContacts).objects.create(**data, date=timezone.localdate())
    return Response({"message": "Your enquiry has been received."}, status=201)


def public_doctor(doctor):
    return {key: getattr(doctor, key) for key in ("email", "name", "clinicname", "city", "experience", "consultationfee")}


@api_view(["GET"])
@permission_classes([AllowAny])
def public_doctors(request, doctor_email=None):
    query = DoctorDetail.objects.all().order_by("name")
    if doctor_email:
        doctor = get_object_or_404(query, pk=doctor_email)
        reviews = list(DoctorRating.objects.filter(doctor=doctor, is_verified=True, publication_requested=True, public_approved=True).order_by("-created_at")
                       .values("rating", "review", "created_at")[:12])
        return Response({**public_doctor(doctor), "reviews": reviews})
    term = request.GET.get("q", "").strip()[:100]
    if term:
        query = query.filter(Q(name__icontains=term) | Q(city__icontains=term) | Q(clinicname__icontains=term))
    return Response([public_doctor(doctor) for doctor in query[:100]])


@api_view(["GET", "PATCH"])
def profile(request):
    role = role_of(request.user)
    if role not in PROFILES:
        raise PermissionDenied()
    obj = request.user.profile
    klass = UserDetailSerializer if role == "patient" else DoctorDetailSerializer
    if request.method == "PATCH":
        allowed = ("name", "contact", "address", "pincode", "dateofbirth", "gender") if role == "patient" else ("name", "contact", "experience", "clinicname", "city", "consultationfee")
        if role == "doctor" and "consultationfee" in request.data:
            try:
                fee = Decimal(str(request.data["consultationfee"]).replace("\u20b9", "").strip())
                if not fee.is_finite() or fee <= 0 or fee > 99999999:
                    raise ValueError
            except (ValueError, ArithmeticError):
                return fail("Enter a valid consultation fee.")
        serializer = klass(obj, data={key: request.data[key] for key in allowed if key in request.data}, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            serializer.save()
        except IntegrityError:
            return fail("Those contact details are already in use.")
    return Response(klass(obj).data)


@api_view(["GET", "POST"])
def two_factor(request):
    role = role_of(request.user)
    if role not in PROFILES:
        raise PermissionDenied()
    args = identity(role, request.user.profile)
    if request.method == "POST":
        if not check_password(str(request.data.get("password", "")), request.user.profile.password):
            return fail("Confirm your current password.", 403)
        enabled = request.data.get("enabled")
        if type(enabled) is not bool:
            return fail("Select an authentication preference.")
        (security.enable_2fa if enabled else security.disable_2fa)(**args)
    return Response({"enabled": security.is_2fa_enabled(**args)})


@api_view(["GET"])
def availability(request, doctor_email):
    doctor = get_object_or_404(DoctorDetail, pk=doctor_email)
    day = request.GET.get("date", timezone.localdate().isoformat())
    slots = []
    for slot in appointments.SLOTS:
        try:
            appointments.validate_slot(day, slot)
        except appointments.AppointmentError:
            continue
        if appointments.slot_available(doctor.pk, day, slot):
            slots.append(slot)
    return Response({"doctor": public_doctor(doctor), "date": day, "slots": slots})


@api_view(["POST"])
def book(request):
    user = require_role(request, "patient")
    emergency = request.data.get("emergency") is True
    day = timezone.localdate().isoformat() if emergency else request.data.get("date")
    try:
        visit = appointments.book(user.email, request.data.get("doctor"), day, request.data.get("time"),
                                  request.data.get("payment"), emergency=emergency)
    except (appointments.AppointmentError, DoctorDetail.DoesNotExist):
        return fail("Invalid or unavailable appointment.")
    notify("Appointment confirmed", f"Your appointment is scheduled for {visit.appdate} at {visit.apptime}.", user.email)
    return Response(BookAppointmentSerializer(visit).data, status=201)


@api_view(["POST"])
@transaction.atomic
def appointment_action(request, appointment_id):
    user = require_role(request, "doctor")
    visit = get_object_or_404(bookappointment.objects.select_for_update(), pk=appointment_id, doctoremail=user.email)
    patient = get_object_or_404(UserDetail, pk=visit.useremail)
    action = request.data.get("action")
    if action == "complete":
        note = serializers.CharField(max_length=4000).run_validation(request.data.get("prescription"))
        result = appointmenthistory.objects.create(**{
            field: getattr(visit, field) for field in ("username", "useremail", "doctorname", "doctoremail", "appdate", "apptime", "consultationfee", "payment")
        }, prescription=note)
        response = AppointmentHistorySerializer(result).data
    elif action == "no-show":
        AppointmentNoShow.objects.create(appointment=visit, patient=patient, doctor=user.profile,
                                        appointment_date=visit.appdate, appointment_time=visit.apptime,
                                        notes=str(request.data.get("notes", ""))[:1000])
        response = {"message": "Appointment marked as no-show."}
    elif action == "cancel":
        if Payment.objects.filter(appointment=visit, payment_status__in=["pending", "completed"]).exists():
            return fail("Contact the clinic to cancel an appointment with an active payment.")
        response = {"message": "Appointment cancelled."}
    else:
        return fail("Invalid action.")
    AuditLog.objects.create(doctor=user.profile, action="update", resource_type="appointment", resource_id=str(visit.pk),
                            description=f"Doctor appointment action: {action}")
    day, slot = visit.appdate, visit.apptime
    visit.delete()
    if action in ("cancel", "no-show"):
        appointments.notify_open_slot(user.email, day, slot)
    create_notification(user=patient, title="Appointment updated", message=f"Your appointment status changed: {action}.",
                        notification_type="appointment")
    return Response(response)


@api_view(["POST"])
@transaction.atomic
def recurring(request):
    user = require_role(request, "patient")
    data = {key: request.data[key] for key in ("doctor", "frequency", "start_date", "end_date", "time") if key in request.data}
    data["patient"] = user.email
    serializer = RecurringAppointmentSerializer(data=data)
    serializer.is_valid(raise_exception=True)
    values = serializer.validated_data
    if values["start_date"] < timezone.localdate() or (values.get("end_date") and values["end_date"] < values["start_date"]):
        return fail("Choose valid recurrence dates.")
    try:
        appointments.validate_slot(values["start_date"].isoformat(), values["time"])
    except appointments.AppointmentError as error:
        return fail(str(error))
    serializer.save(is_active=True)
    return Response(serializer.data, status=201)


@api_view(["POST"])
@transaction.atomic
def waitlist(request):
    user = require_role(request, "patient")
    data = {key: request.data[key] for key in ("doctor", "preferred_date", "preferred_time", "notes") if key in request.data}
    data["patient"] = user.email
    serializer = AppointmentWaitlistSerializer(data=data)
    serializer.is_valid(raise_exception=True)
    values = serializer.validated_data
    if values["preferred_date"] < timezone.localdate():
        return fail("Choose a future date.")
    UserDetail.objects.select_for_update().get(pk=user.email)
    if AppointmentWaitlist.objects.filter(patient=user.profile, doctor=values["doctor"], preferred_date=values["preferred_date"], is_active=True).exists():
        return fail("You are already on this waitlist.")
    serializer.save()
    return Response(serializer.data, status=201)


@api_view(["POST"])
def review(request, doctor_email):
    user = require_role(request, "patient")
    doctor = get_object_or_404(DoctorDetail, pk=doctor_email)
    if not appointmenthistory.objects.filter(useremail=user.email, doctoremail=doctor.pk).exists():
        raise PermissionDenied("A completed visit is required to submit a review.")
    rating = serializers.IntegerField(min_value=1, max_value=5).run_validation(request.data.get("rating"))
    DoctorRating.objects.update_or_create(patient=user.profile, doctor=doctor,
        defaults={"rating": rating, "review": str(request.data.get("review", ""))[:2000], "is_verified": True, "publication_requested": request.data.get("publish") is True, "public_approved": False})
    return Response({"message": "Review saved."})


@api_view(["POST"])
@transaction.atomic
def medical_record(request, patient_email):
    user = require_role(request, "doctor")
    if not doctor_has_patient(user.email, patient_email):
        raise PermissionDenied()
    data = {key: request.data[key] for key in ("diagnosis", "treatment_provided", "medications", "notes", "teeth_treated", "procedure_type", "follow_up_required", "follow_up_date") if key in request.data and request.data[key] != ""}
    data.update({"patient": patient_email, "doctor": user.email})
    serializer = MedicalRecordSerializer(data=data)
    serializer.is_valid(raise_exception=True)
    images = request.FILES.getlist("images")
    if images and not settings.ENABLE_PRIVATE_UPLOADS:
        return fail("Persistent private storage is required for attachments.", 503)
    validated = [serializers.ImageField(max_length=255).run_validation(image) for image in images]
    if any(image.size > 5 * 1024 * 1024 for image in validated) or len(validated) > 5:
        return fail("A maximum of five images, up to 5 MB each, is allowed.")
    record = serializer.save()
    for image in validated:
        MedicalImage.objects.create(medical_record=record, image=image, image_type="other")
    return Response(MedicalRecordSerializer(record).data, status=201)


@api_view(["POST"])
@transaction.atomic
def treatment_plan(request, patient_email):
    user = require_role(request, "doctor")
    if not doctor_has_patient(user.email, patient_email):
        raise PermissionDenied()
    data = {key: request.data[key] for key in ("title", "description", "total_sessions", "start_date", "estimated_end_date", "total_cost") if key in request.data}
    data.update({"patient": patient_email, "doctor": user.email})
    serializer = TreatmentPlanSerializer(data=data)
    serializer.is_valid(raise_exception=True)
    values = serializer.validated_data
    if not 1 <= values["total_sessions"] <= 100 or values["total_cost"] < 0 or values["estimated_end_date"] < values["start_date"]:
        return fail("Invalid treatment plan dates, cost or session count.")
    plan = serializer.save(completed_sessions=0, paid_amount=0)
    TreatmentSession.objects.bulk_create([TreatmentSession(treatment_plan=plan, session_number=i) for i in range(1, plan.total_sessions + 1)])
    return Response(TreatmentPlanSerializer(plan).data, status=201)


@api_view(["PATCH"])
@transaction.atomic
def treatment_session(request, session_id):
    user = require_role(request, "doctor")
    visit = get_object_or_404(TreatmentSession.objects.select_for_update(), pk=session_id, treatment_plan__doctor=user.profile)
    plan = TreatmentPlan.objects.select_for_update().get(pk=visit.treatment_plan_id)
    data = {key: request.data[key] for key in ("status", "notes", "scheduled_date", "scheduled_time") if key in request.data}
    serializer = TreatmentSessionSerializer(visit, data=data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save(completed_at=timezone.now() if serializer.validated_data.get("status", visit.status) == "completed" else None)
    plan.completed_sessions = plan.sessions.filter(status="completed").count()
    plan.save(update_fields=["completed_sessions"])
    return Response(serializer.data)


@api_view(["POST"])
def checkout(request, appointment_id):
    require_role(request, "patient")
    if not request.session.get("user_logged_in"):
        raise PermissionDenied("Browser session required.")
    try:
        payment, url = payments.start_payment(request, appointment_id, request.data.get("method"))
    except (payments.PaymentError, bookappointment.DoesNotExist):
        return fail("Payment unavailable. Check the appointment or payment method.")
    except Exception:
        return fail("Checkout provider is unavailable.", 503)
    return Response({"payment": PaymentSerializer(payment).data, "checkout_url": url})


@api_view(["GET"])
def dashboard(request):
    role = role_of(request.user)
    today = timezone.localdate().isoformat()
    if role == "patient":
        email = request.user.email
        upcoming = bookappointment.objects.filter(useremail=email, appdate__gte=today).order_by("appdate", "apptime")
        history = appointmenthistory.objects.filter(useremail=email).order_by("-appdate")
        pay = Payment.objects.filter(patient_id=email, payment_status="completed", verified_at__isnull=False)
        metrics = {"Upcoming appointments": upcoming.count(), "Completed visits": history.count(),
                   "Verified payments": pay.aggregate(total=Sum("amount"))["total"] or 0,
                   "Unread notifications": Notification.objects.filter(user_id=email, is_read=False).count()}
    elif role == "doctor":
        email = request.user.email
        upcoming = bookappointment.objects.filter(doctoremail=email, appdate__gte=today).order_by("appdate", "apptime")
        history = appointmenthistory.objects.filter(doctoremail=email).order_by("-appdate")
        metrics = {"Today's appointments": upcoming.filter(appdate=today).count(), "Completed visits": history.count(),
                   "Verified revenue": Payment.objects.filter(doctor_id=email, payment_status="completed", verified_at__isnull=False).aggregate(total=Sum("amount"))["total"] or 0,
                   "No-shows": AppointmentNoShow.objects.filter(doctor_id=email).count()}
    elif role == "admin":
        upcoming = bookappointment.objects.filter(appdate__gte=today).order_by("appdate", "apptime")
        history = appointmenthistory.objects.order_by("-appdate")
        metrics = {"Patients": UserDetail.objects.count(), "Doctors": DoctorDetail.objects.count(),
                   "Upcoming appointments": upcoming.count(), "Completed visits": history.count(),
                   "Verified revenue": Payment.objects.filter(payment_status="completed", verified_at__isnull=False).aggregate(total=Sum("amount"))["total"] or 0,
                   "No-shows": AppointmentNoShow.objects.count()}
    else:
        raise PermissionDenied()
    return Response({"metrics": metrics, "upcoming": BookAppointmentSerializer(upcoming[:6], many=True).data,
                     "history": AppointmentHistorySerializer(history[:6], many=True).data})


@api_view(["GET"])
def search_history(request):
    role = role_of(request.user)
    if role not in PROFILES:
        return Response([])
    field = "user" if role == "patient" else "doctor"
    return Response(list(SearchHistory.objects.filter(**{field: request.user.profile}).order_by("-searched_at")
                         .values("search_query", "search_type", "results_count", "searched_at")[:30]))


@api_view(["GET", "POST"])
def reports(request):
    require_role(request, "admin")
    if request.method == "GET":
        return Response(list(Report.objects.order_by("-generated_at").values("id", "title", "report_type", "file_format", "status", "generated_at")[:100]))
    if not settings.ENABLE_PRIVATE_UPLOADS:
        return fail("Persistent private storage is required.", 503)
    report_type = request.data.get("report_type")
    file_format = request.data.get("file_format", "pdf")
    if report_type not in dict(Report.REPORT_TYPE_CHOICES) or file_format not in {"pdf", "csv"}:
        return fail("Choose a valid report format and type.")
    try:
        start = date.fromisoformat(request.data["start_date"]) if request.data.get("start_date") else None
        end = date.fromisoformat(request.data["end_date"]) if request.data.get("end_date") else None
        path, _ = generate_report(report_type, file_format, start, end)
    except Exception:
        return fail("Unable to generate this report.")
    report = Report.objects.create(report_type=report_type, title=report_type.replace("_", " ").title(),
                                   file_format=file_format, file_path=path, status="completed")
    return Response({"id": report.pk, "download": f"/private-report/{report.pk}/"}, status=201)


class ReportScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportSchedule
        fields = ["id", "report_type", "frequency", "recipients", "is_active", "next_run", "last_run"]
        read_only_fields = ["last_run"]

    def validate_recipients(self, value):
        recipients = [item.strip() for item in value.split(",") if item.strip()]
        if not recipients or len(recipients) > 10:
            raise serializers.ValidationError("Enter one to ten authorized email addresses.")
        field = serializers.EmailField()
        return ",".join(field.run_validation(address) for address in recipients)


@api_view(["GET", "POST"])
def schedules(request):
    require_role(request, "admin")
    if request.method == "GET":
        return Response(ReportScheduleSerializer(ReportSchedule.objects.order_by("-created_at")[:100], many=True).data)
    serializer = ReportScheduleSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save(next_run=timezone.now())
    return Response(serializer.data, status=201)


@api_view(["GET"])
def admin_audit(request):
    require_role(request, "admin")
    return Response(list(AuditLog.objects.order_by("-timestamp").values("id", "action", "resource_type",
                         "resource_id", "description", "timestamp", "status_code")[:100]))
