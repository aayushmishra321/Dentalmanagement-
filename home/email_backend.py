import base64
import time
import uuid

import requests
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend


class ResendEmailBackend(BaseEmailBackend):
    """Django email backend using Resend's HTTPS API."""

    def send_messages(self, email_messages):
        count = 0
        for message in email_messages:
            try:
                self._send(message)
                count += 1
            except Exception:
                if not self.fail_silently:
                    raise
        return count

    def _send(self, message):
        if not settings.RESEND_API_KEY:
            raise RuntimeError("Email provider is not configured")
        payload = {"from": message.from_email, "to": message.to, "subject": message.subject, "text": message.body}
        if message.cc:
            payload["cc"] = message.cc
        if message.bcc:
            payload["bcc"] = message.bcc
        if message.reply_to:
            payload["reply_to"] = message.reply_to
        if message.attachments:
            payload["attachments"] = [
                {"filename": attachment[0], "content": base64.b64encode(
                    attachment[1].encode() if isinstance(attachment[1], str) else attachment[1]
                ).decode()}
                for attachment in message.attachments
            ]
        headers = {"Authorization": f"Bearer {settings.RESEND_API_KEY}", "Idempotency-Key": str(uuid.uuid4())}
        for attempt in range(3):
            try:
                response = requests.post("https://api.resend.com/emails", json=payload, headers=headers, timeout=(3, 8))
                if response.ok and response.json().get("id"):
                    return
                if response.status_code < 500 and response.status_code != 429:
                    raise RuntimeError("Email provider rejected message")
            except (requests.Timeout, requests.ConnectionError):
                pass
            if attempt < 2:
                time.sleep(2 ** attempt)
        raise RuntimeError("Email provider temporarily unavailable")
