import email.message
import json
import logging
import smtplib
import ssl
from urllib.request import Request, urlopen

from sqlalchemy import select
from models import Delivery

log = logging.getLogger("sike.mail")


def _send_resend(item, config):
    """Send one transactional email through Resend's HTTPS API (port 443)."""
    payload = json.dumps({
        "from": config.resend_from,
        "to": [item.recipient],
        "subject": item.subject,
        "text": item.body,
    }).encode("utf-8")
    request = Request(
        "https://api.resend.com/emails",
        data=payload,
        headers={
            "Authorization": f"Bearer {config.resend_api_key}",
            "Content-Type": "application/json",
            "Idempotency-Key": item.id,
        },
        method="POST",
    )
    # Do not log the request, response body, recipient, or API key.
    with urlopen(request, timeout=20) as response:
        if not 200 <= response.status < 300:
            raise RuntimeError("Email API returned an unsuccessful status.")
        response.read(4096)


def flush_mail(factory, config, delivery_id=None):
    with factory.begin() as session:
        query = select(Delivery).where(Delivery.sent == False, Delivery.attempts < 10)
        if delivery_id is not None:
            query = query.where(Delivery.id == delivery_id)
        rows = session.scalars(query.order_by(Delivery.created).limit(50).with_for_update(skip_locked=True)).all()
        for item in rows:
            item.attempts += 1
            try:
                if config.mail_backend == "file":
                    message = email.message.EmailMessage()
                    message["From"] = config.smtp_from
                    message["To"] = item.recipient
                    message["Subject"] = item.subject
                    message.set_content(item.body)
                    folder = config.data_dir / "mail"
                    folder.mkdir(exist_ok=True)
                    path = folder / (item.id + ".eml")
                    path.write_bytes(message.as_bytes())
                    path.chmod(0o600)
                elif config.mail_backend == "resend":
                    _send_resend(item, config)
                elif config.mail_backend == "smtp":
                    message = email.message.EmailMessage()
                    message["From"] = config.smtp_from
                    message["To"] = item.recipient
                    message["Subject"] = item.subject
                    message.set_content(item.body)
                    with smtplib.SMTP(
                        config.smtp_host, config.smtp_port, timeout=15
                    ) as smtp:
                        if config.smtp_tls:
                            smtp.starttls(context=ssl.create_default_context())
                        if config.smtp_user:
                            smtp.login(config.smtp_user, config.smtp_password)
                        smtp.send_message(message)
                else:
                    raise RuntimeError("Unsupported email backend.")
                item.sent = True
                item.body = "[Delivered; token removed from outbox]"
            except Exception:
                # Never log email bodies, reset tokens, addresses or credentials.
                log.warning(
                    "Email delivery failed; pending outbox item retained for retry"
                )
