from django.utils.cache import add_never_cache_headers


class PrivateResponseMiddleware:
    """Prevent personal pages and API responses from entering browser caches."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from home.authentication import session_principal, password_signature
        from django.utils.crypto import constant_time_compare
        if request.session.get("user_logged_in") or request.session.get("doctor_logged_in"):
            principal = session_principal(request)
            if not principal or not constant_time_compare(
                request.session.get("clinic_password_signature", ""), password_signature(principal.profile)
            ):
                request.session.flush()
        response = self.get_response(request)
        if not request.path.startswith("/static/"):
            add_never_cache_headers(response)
        return response
