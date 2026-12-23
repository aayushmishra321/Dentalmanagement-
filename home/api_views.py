"""
REST API Views for Phase 4
Complete API endpoints for all features
"""

from rest_framework import viewsets, status, filters
from rest_framework.decorators import api_view, action, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q
from drf_spectacular.utils import extend_schema, inline_serializer
from drf_spectacular.types import OpenApiTypes
from rest_framework import serializers

from home.models import (
    UserDetail, DoctorDetail, bookappointment, appointmenthistory,
    DoctorRating, MedicalRecord, PatientAllergy, Payment,
    Notification, RecurringAppointment, AppointmentWaitlist,
    TreatmentPlan, TreatmentSession
)
from home.serializers import *
from home.security import create_2fa_otp, verify_2fa_otp, log_audit


# ============================================================================
# AUTHENTICATION API
# ============================================================================

from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from rest_framework.decorators import throttle_classes
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.views import TokenRefreshView, TokenBlacklistView
from home.authentication import PROFILES, issue_tokens, token_principal, password_signature
from django.core import signing
from home.permissions import scope, is_admin
from home.security import is_2fa_enabled


from home.rate_limits import AuthenticationThrottle as AuthThrottle


@extend_schema(request=RegisterSerializer, responses={201: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AuthThrottle])
def api_register(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = dict(serializer.validated_data)
    data.pop("confirm_password")
    try:
        validate_password(data["password"])
        data["password"] = make_password(data["password"])
        user = UserDetail.objects.create(**data)
    except ValidationError:
        return Response({"error": "Password does not meet requirements"}, status=400)
    except IntegrityError:
        return Response({"error": "Unable to register with these details"}, status=400)
    from home.email_service import notify
    notify('Welcome to Dental Management', 'Thank you for registering.', user.email)
    return Response({"user": UserDetailSerializer(user).data}, status=201)


@extend_schema(request=LoginSerializer, responses={200: OpenApiTypes.OBJECT, 202: OpenApiTypes.OBJECT, 401: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AuthThrottle])
def api_login(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    role = serializer.validated_data["user_type"]
    user = PROFILES[role].objects.filter(pk=serializer.validated_data["email"]).first()
    if not user or not check_password(serializer.validated_data["password"], user.password):
        return Response({"error": "Invalid credentials"}, status=401)
    identity = {"user" if role == "patient" else "doctor": user}
    if is_2fa_enabled(**identity):
        try:
            create_2fa_otp(**identity)
        except Exception:
            return Response({"error": "Unable to deliver verification code"}, status=503)
        challenge = signing.dumps({"role": role, "email": user.pk, "password": password_signature(user)}, salt="api-2fa")
        return Response({"challenge": challenge, "requires_2fa": True}, status=202)
    return Response(issue_tokens(role, user))


@extend_schema(request=LoginSerializer, responses={202: OpenApiTypes.OBJECT, 401: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AuthThrottle])
def api_request_2fa(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    role = data["user_type"]
    profile = PROFILES[role].objects.filter(pk=data["email"]).first()
    if not profile or not check_password(data["password"], profile.password):
        return Response({"error": "Invalid credentials"}, status=401)
    identity = {"user" if role == "patient" else "doctor": profile}
    try:
        create_2fa_otp(**identity)
    except Exception:
        return Response({"error": "Unable to deliver verification code"}, status=503)
    challenge = signing.dumps({"role": role, "email": profile.pk, "password": password_signature(profile)}, salt="api-2fa")
    return Response({"challenge": challenge, "requires_2fa": True}, status=202)


@extend_schema(request=inline_serializer("ChallengeVerification", fields={"challenge": serializers.CharField(), "otp_code": serializers.CharField()}), responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AuthThrottle])
def api_verify_2fa(request):
    try:
        data = signing.loads(request.data.get("challenge", ""), salt="api-2fa", max_age=300)
        role = data["role"]
        profile = PROFILES[role].objects.get(pk=data["email"])
        if data["password"] != password_signature(profile):
            raise ValueError
    except (signing.BadSignature, KeyError, PROFILES["patient"].DoesNotExist, PROFILES["doctor"].DoesNotExist, ValueError):
        return Response({"error": "Invalid challenge"}, status=400)
    if not verify_2fa_otp(str(request.data.get("otp_code", "")), **{"user" if role == "patient" else "doctor": profile}):
        return Response({"error": "Invalid or expired code"}, status=400)
    return Response(issue_tokens(role, profile))


class ClinicRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        token_principal(RefreshToken(attrs["refresh"]))
        return super().validate(attrs)


class ClinicRefreshView(TokenRefreshView):
    serializer_class = ClinicRefreshSerializer


class ScopedReadOnlyViewSet(viewsets.ReadOnlyModelViewSet):
    patient_field = None
    doctor_field = None

    def get_queryset(self):
        return scope(super().get_queryset(), self.request.user, self.patient_field, self.doctor_field)


class UserViewSet(ScopedReadOnlyViewSet):
    patient_field = "email"
    """API endpoint for users"""
    queryset = UserDetail.objects.order_by("email")
    serializer_class = UserDetailSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    search_fields = ['name', 'email', 'contact']
    lookup_field = 'email'
    lookup_value_regex = '[^/]+'


class DoctorViewSet(viewsets.ReadOnlyModelViewSet):
    """API endpoint for doctors"""
    queryset = DoctorDetail.objects.order_by("name", "email")
    serializer_class = DoctorDetailSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'city', 'clinicname']
    filterset_fields = ['city', 'experience']
    ordering_fields = ['consultationfee', 'name']
    lookup_field = 'email'
    lookup_value_regex = '[^/]+'


# ============================================================================
# APPOINTMENT VIEWSETS
# ============================================================================

class AppointmentViewSet(ScopedReadOnlyViewSet):
    patient_field = 'useremail'
    doctor_field = 'doctoremail'
    """API endpoint for appointments"""
    queryset = bookappointment.objects.order_by("appdate", "apptime", "pk")
    serializer_class = BookAppointmentSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['useremail', 'doctoremail', 'appdate', 'payment']
    search_fields = ['username', 'doctorname']


    def create(self, request):
        if getattr(request.user, "role", None) != "patient":
            return Response({"error": "Patient account required"}, status=403)
        from home import appointments
        try:
            appointment = appointments.book(request.user.email, request.data.get("doctoremail"),
                                            request.data.get("appdate"), request.data.get("apptime"), request.data.get("payment"))
        except (appointments.AppointmentError, DoctorDetail.DoesNotExist):
            return Response({"error": "Invalid or unavailable appointment"}, status=400)
        return Response(self.get_serializer(appointment).data, status=201)

    def destroy(self, request, *args, **kwargs):
        if getattr(request.user, "role", None) != "patient":
            return Response({"error": "Patient account required"}, status=403)
        from home import appointments
        appointment = self.get_object()
        try:
            appointments.cancel(request.user.email, appointment.pk)
        except appointments.AppointmentError as error:
            return Response({"error": str(error)}, status=400)
        return Response(status=204)

    def partial_update(self, request, *args, **kwargs):
        if getattr(request.user, "role", None) != "patient":
            return Response({"error": "Patient account required"}, status=403)
        from home import appointments
        appointment = self.get_object()
        try:
            appointment = appointments.reschedule(request.user.email, appointment.pk,
                request.data.get("appdate", appointment.appdate), request.data.get("apptime", appointment.apptime), str(request.data.get("reason", "")))
        except appointments.AppointmentError as error:
            return Response({"error": str(error)}, status=400)
        return Response(self.get_serializer(appointment).data)


class AppointmentHistoryViewSet(ScopedReadOnlyViewSet):
    patient_field = 'useremail'
    doctor_field = 'doctoremail'
    """API endpoint for appointment history"""
    queryset = appointmenthistory.objects.order_by("-appdate", "-pk")
    serializer_class = AppointmentHistorySerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['useremail', 'doctoremail', 'appdate']


class RecurringAppointmentViewSet(ScopedReadOnlyViewSet):
    patient_field = 'patient_id'
    doctor_field = 'doctor_id'
    """API endpoint for recurring appointments"""
    queryset = RecurringAppointment.objects.all()
    serializer_class = RecurringAppointmentSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['patient__email', 'doctor__email', 'frequency', 'is_active']


class WaitlistViewSet(ScopedReadOnlyViewSet):
    patient_field = 'patient_id'
    doctor_field = 'doctor_id'
    """API endpoint for waitlist"""
    queryset = AppointmentWaitlist.objects.all()
    serializer_class = AppointmentWaitlistSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['patient__email', 'doctor__email', 'is_active']


# ============================================================================
# MEDICAL RECORDS VIEWSETS
# ============================================================================

class MedicalRecordViewSet(ScopedReadOnlyViewSet):
    patient_field = 'patient_id'
    doctor_field = 'doctor_id'
    """API endpoint for medical records"""
    queryset = MedicalRecord.objects.all()
    serializer_class = MedicalRecordSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['patient__email', 'doctor__email', 'follow_up_required']


    def create(self, request):
        if getattr(request.user, "role", None) != "doctor":
            return Response({"error": "Doctor account required"}, status=403)
        from home.permissions import doctor_has_patient
        patient = request.data.get("patient")
        if not patient or not doctor_has_patient(request.user.email, patient):
            return Response({"error": "Patient not authorized"}, status=403)
        data = {field: request.data[field] for field in (
            "patient", "diagnosis", "treatment_provided", "medications", "notes",
            "teeth_treated", "procedure_type", "follow_up_required", "follow_up_date"
        ) if field in request.data}
        data["doctor"] = request.user.email
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=201)


class PatientAllergyViewSet(ScopedReadOnlyViewSet):
    patient_field = 'patient_id'
    doctor_field = None
    """API endpoint for patient allergies"""
    queryset = PatientAllergy.objects.all()
    serializer_class = PatientAllergySerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['patient__email', 'severity']


# ============================================================================
# PAYMENT VIEWSETS
# ============================================================================

    def create(self, request):
        if getattr(request.user, "role", None) != "patient":
            return Response({"error": "Patient account required"}, status=403)
        data = {field: request.data[field] for field in ("allergy_name", "severity", "notes") if field in request.data}
        data["patient"] = request.user.email
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=201)

    def get_queryset(self):
        if getattr(self.request.user, "role", None) == "doctor":
            patients = set(bookappointment.objects.filter(doctoremail=self.request.user.email).values_list("useremail", flat=True))
            patients.update(appointmenthistory.objects.filter(doctoremail=self.request.user.email).values_list("useremail", flat=True))
            return self.queryset.filter(patient_id__in=patients)
        return super().get_queryset()


class PaymentViewSet(ScopedReadOnlyViewSet):
    patient_field = 'patient_id'
    doctor_field = 'doctor_id'
    """API endpoint for payments"""
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['patient__email', 'doctor__email', 'payment_status', 'payment_method']


# ============================================================================
# RATING VIEWSETS
# ============================================================================

class DoctorRatingViewSet(ScopedReadOnlyViewSet):
    patient_field = 'patient_id'
    doctor_field = 'doctor_id'
    """API endpoint for doctor ratings"""
    queryset = DoctorRating.objects.all()
    serializer_class = DoctorRatingSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['doctor__email', 'patient__email', 'rating', 'is_verified']


# ============================================================================
# NOTIFICATION VIEWSETS
# ============================================================================

class NotificationViewSet(ScopedReadOnlyViewSet):
    patient_field = 'user_id'
    doctor_field = 'doctor_id'
    """API endpoint for notifications"""
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['user__email', 'doctor__email', 'is_read', 'notification_type']


# ============================================================================
# TREATMENT PLAN VIEWSETS
# ============================================================================

    def partial_update(self, request, *args, **kwargs):
        notification = self.get_object()
        notification.is_read = True
        notification.save(update_fields=["is_read"])
        return Response(self.get_serializer(notification).data)


class TreatmentPlanViewSet(ScopedReadOnlyViewSet):
    patient_field = 'patient_id'
    doctor_field = 'doctor_id'
    """API endpoint for treatment plans"""
    queryset = TreatmentPlan.objects.all()
    serializer_class = TreatmentPlanSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['patient__email', 'doctor__email', 'is_active']


class TreatmentSessionViewSet(ScopedReadOnlyViewSet):
    patient_field = 'treatment_plan__patient_id'
    doctor_field = 'treatment_plan__doctor_id'
    """API endpoint for treatment sessions"""
    queryset = TreatmentSession.objects.all()
    serializer_class = TreatmentSessionSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['treatment_plan__id', 'status']


# ============================================================================
# SEARCH API
# ============================================================================

@extend_schema(responses=OpenApiTypes.OBJECT)
@api_view(['GET'])
def api_search(request):
    """Advanced search across all resources"""
    query = request.GET.get('q', '')
    search_type = request.GET.get('type', 'all')
    
    results = {}
    
    if search_type in ['all', 'doctors']:
        doctors = DoctorDetail.objects.filter(
            Q(name__icontains=query) |
            Q(city__icontains=query) |
            Q(clinicname__icontains=query)
        )[:10]
        results['doctors'] = DoctorDetailSerializer(doctors, many=True).data
    
    if search_type in ['all', 'appointments']:
        appointments = scope(bookappointment.objects.all(), request.user, "useremail", "doctoremail").filter(
            Q(username__icontains=query) |
            Q(doctorname__icontains=query)
        )[:10]
        results['appointments'] = BookAppointmentSerializer(appointments, many=True).data
    
    if search_type in ["all", "medical_records"]:
        records = scope(MedicalRecord.objects.all(), request.user, "patient_id", "doctor_id").filter(Q(diagnosis__icontains=query) | Q(treatment_provided__icontains=query))[:10]
        results["medical_records"] = MedicalRecordSerializer(records, many=True).data
    from home.models import SearchHistory
    role = getattr(request.user, "role", None)
    if role in ("patient", "doctor") and query:
        SearchHistory.objects.create(**{"user" if role == "patient" else "doctor": request.user.profile}, search_query=query[:500], search_type=search_type[:50], results_count=sum(len(items) for items in results.values()))
    return Response(results)


# ============================================================================
# STATISTICS API
# ============================================================================

@extend_schema(responses=OpenApiTypes.OBJECT)
@api_view(['GET'])
def api_statistics(request):
    """Get system statistics"""
    if not is_admin(request.user):
        return Response({"error": "Administrator required"}, status=403)
    stats = {
        'total_users': UserDetail.objects.count(),
        'total_doctors': DoctorDetail.objects.count(),
        'total_appointments': bookappointment.objects.count(),
        'total_payments': Payment.objects.filter(payment_status='completed', verified_at__isnull=False).count(),
        'total_medical_records': MedicalRecord.objects.count(),
        'total_treatment_plans': TreatmentPlan.objects.filter(is_active=True).count(),
    }
    
    return Response(stats)
