from django.conf import settings
from drf_spectacular.extensions import OpenApiAuthenticationExtension


class ClinicJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = "home.authentication.ClinicJWTAuthentication"
    name = "clinicJwt"

    def get_security_definition(self, auto_schema):
        return {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}


class ClinicSessionAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = "home.authentication.ClinicSessionAuthentication"
    name = "clinicSession"

    def get_security_definition(self, auto_schema):
        return {"type": "apiKey", "in": "cookie", "name": settings.SESSION_COOKIE_NAME}

class ClinicCookieJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = "home.authentication.ClinicCookieJWTAuthentication"
    name = "clinicJwtCookie"

    def get_security_definition(self, auto_schema):
        return {"type": "apiKey", "in": "cookie", "name": "clinic_access"}
