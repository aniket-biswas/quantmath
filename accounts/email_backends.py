"""
Send email over HTTPS (Brevo or Resend) instead of SMTP.

Render's free plan blocks outbound SMTP ports, so password-reset emails go through an
email provider's web API. Set EMAIL_API=brevo or resend, EMAIL_API_KEY and DEFAULT_FROM_EMAIL.
"""
import json
import logging
import urllib.request
from email.utils import parseaddr
from html import escape

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

log = logging.getLogger(__name__)


class HttpApiEmailBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        sent = 0
        for message in email_messages:
            try:
                self._send(message)
                sent += 1
            except Exception:  # noqa: BLE001 — report, don't crash the request
                log.exception("Email send failed")
                if not self.fail_silently:
                    raise
        return sent

    def _payload(self, message):
        html = next((c for c, mime in getattr(message, "alternatives", []) if mime == "text/html"), None)
        text = message.body
        html = html or "<p>" + escape(text).replace("\n\n", "</p><p>").replace("\n", "<br>") + "</p>"
        provider = settings.EMAIL_API
        if provider == "brevo":
            name, addr = parseaddr(message.from_email or settings.DEFAULT_FROM_EMAIL)
            return ("https://api.brevo.com/v3/smtp/email",
                    {"api-key": settings.EMAIL_API_KEY},
                    {"sender": {"email": addr, "name": name or "QuantMath"},
                     "to": [{"email": a} for a in message.to],
                     "subject": message.subject, "htmlContent": html, "textContent": text})
        return ("https://api.resend.com/emails",
                {"Authorization": f"Bearer {settings.EMAIL_API_KEY}"},
                {"from": message.from_email or settings.DEFAULT_FROM_EMAIL, "to": list(message.to),
                 "subject": message.subject, "html": html, "text": text})

    def _send(self, message):
        url, headers, body = self._payload(message)
        req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "Accept": "application/json", **headers})
        with urllib.request.urlopen(req, timeout=15) as resp:
            if resp.status >= 300:
                raise RuntimeError(f"Email API returned {resp.status}")
