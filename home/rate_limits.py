import hashlib
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework.throttling import BaseThrottle

from home.models import RateLimitBucket


@transaction.atomic
def permit(key, maximum, seconds):
    digest = hashlib.sha256(key.encode()).hexdigest()
    bucket, _ = RateLimitBucket.objects.select_for_update().get_or_create(key=digest)
    now = timezone.now()
    if bucket.expires_at <= now:
        bucket.count = 0
        bucket.expires_at = now + timedelta(seconds=seconds)
    if bucket.count >= maximum:
        return False
    bucket.count += 1
    bucket.save(update_fields=["count", "expires_at"])
    return True


class DatabaseThrottle(BaseThrottle):
    def allow_request(self, request, view):
        if request.user.is_authenticated:
            return permit(f"api:user:{request.user.pk}", 1000, 3600)
        return permit(f"api:anonymous:{self.get_ident(request)}", 100, 3600)

    def wait(self):
        return 3600


class AuthenticationThrottle(BaseThrottle):
    def allow_request(self, request, view):
        # Limit both source and target identity; no raw email or IP is retained.
        source = self.get_ident(request)
        identity = request.data.get("email", "")
        return permit(f"auth:source:{source}", 30, 3600) and permit(f"auth:identity:{identity}", 10, 3600)

    def wait(self):
        return 3600
