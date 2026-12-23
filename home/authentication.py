import hashlib

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password
from django.utils.crypto import constant_time_compare, salted_hmac
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

from home.models import DoctorDetail, UserDetail


PROFILES = {"patient": UserDetail, "doctor": DoctorDetail}


class ClinicPrincipal:
    is_authenticated = True
    is_staff = False
    is_superuser = False

    def __init__(self, role, profile):
        self.role = role
        self.profile = profile
        self.email = profile.email
        self.pk = f"{role}:{profile.pk}"


def session_principal(request):
    for role, prefix in (("patient", "user"), ("doctor", "doctor")):
        if request.session.get(f"{prefix}_logged_in"):
            profile = PROFILES[role].objects.filter(pk=request.session.get(f"{prefix}_email")).first()
            if profile:
                return ClinicPrincipal(role, profile)
    return None


def password_signature(profile):
    return salted_hmac("clinic-jwt-password", profile.password).hexdigest()


def issue_tokens(role, profile):
    # Stable Django auth identity supports the SimpleJWT outstanding-token table.
    identifier = hashlib.sha256(f"{role}:{profile.pk}".encode()).hexdigest()
    account, _ = get_user_model().objects.get_or_create(username=f"clinic_{identifier}")
    if account.has_usable_password():
        account.set_unusable_password()
        account.save(update_fields=["password"])
    if not account.is_active or account.is_staff or account.is_superuser:
        raise AuthenticationFailed("Invalid account")
    refresh = RefreshToken.for_user(account)
    refresh["role"] = role
    refresh["profile"] = profile.pk
    refresh["password_signature"] = password_signature(profile)
    return {"refresh": str(refresh), "access": str(refresh.access_token)}


def token_principal(token):
    role = token.get("role")
    if role not in PROFILES:
        raise AuthenticationFailed("Invalid clinic token")
    profile = PROFILES[role].objects.filter(pk=token.get("profile")).first()
    if not profile or not constant_time_compare(token.get("password_signature", ""), password_signature(profile)):
        raise AuthenticationFailed("Invalid or revoked clinic token")
    return ClinicPrincipal(role, profile)


class ClinicJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        account = super().get_user(validated_token)
        if account.is_staff or account.is_superuser:
            raise AuthenticationFailed("Invalid clinic token")
        return token_principal(validated_token)


class ClinicSessionAuthentication(SessionAuthentication):
    def authenticate(self, request):
        principal = session_principal(request)
        if principal:
            self.enforce_csrf(request)
            return principal, None
        return None
class ClinicCookieJWTAuthentication(ClinicJWTAuthentication):
    """Browser JWTs use HttpOnly cookies with Django CSRF protection."""

    def authenticate(self, request):
        if not request.COOKIES.get("clinic_access") or request._request.user.is_staff:
            return None
        try:
            token = self.get_validated_token(request.COOKIES["clinic_access"])
            user = self.get_user(token)
        except (AuthenticationFailed, InvalidToken, TokenError):
            return None
        SessionAuthentication().enforce_csrf(request)
        return user, token
