import logging

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


@shared_task(bind=True, autoretry_for=(RuntimeError,), retry_backoff=True, max_retries=3, ignore_result=True)
def deliver(self, subject, message, recipient):
    try:
        result = send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [recipient], fail_silently=False)
    except Exception:
        raise RuntimeError("Email delivery failed") from None
    if result != 1:
        raise RuntimeError("Email delivery failed")
    return True


def notify(subject, message, recipient):
    """Queue when a broker is configured; use synchronous best effort locally."""
    try:
        if settings.REDIS_URL:
            deliver.delay(subject, message, recipient)
        else:
            deliver.run(subject, message, recipient)
    except Exception:
        logger.warning("Notification delivery unavailable")
        return False
    return True
