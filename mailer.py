import email.message
import html
import json
import logging
import smtplib
import ssl
import time
import secrets
from urllib.request import Request, urlopen

from sqlalchemy import select, or_, text
from models import Delivery, DeliveryAttempt

log = logging.getLogger("sike.mail")


def render_html(body):
    """Encode all user-provided content; keep a plain text alternative."""
    content=html.escape(body)
    return ("<!doctype html><html><body style='margin:0;background:#101115;color:#f5f1eb;font-family:Arial,sans-serif'>"
            "<div style='max-width:620px;margin:auto;padding:32px 22px'>"
            "<p style='font-size:12px;letter-spacing:3px;color:#ffb000'>SIKE STUDIO</p>"
            "<div style='background:#1c1d22;border:1px solid #38383c;border-radius:12px;padding:24px'>"
            "<div style='white-space:pre-wrap;line-height:1.7;font-size:16px;color:#f5f1eb'>"+content+"</div>"
            "</div><p style='margin:24px 0'><a style='color:#fff;background:#df241c;padding:12px 18px;text-decoration:none;border-radius:6px;display:inline-block' href='https://sikestudio.me'>Open SIKE STUDIO</a></p>"
            "</div></body></html>")


def _send_resend(item, config):
    """Send one transactional email through Resend's HTTPS API (port 443)."""
    payload = json.dumps({
        "from": config.resend_from,
        "to": [item.recipient],
        "subject": item.subject,
        "text": item.body,
        "html": render_html(item.body),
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


def _deliver(item, config):
    if config.mail_backend == 'resend':
        _send_resend(item, config)
        return
    message = email.message.EmailMessage()
    message['From'] = config.smtp_from
    message['To'] = item.recipient
    message['Subject'] = item.subject
    message.set_content(item.body)
    message.add_alternative(render_html(item.body), subtype='html')
    if config.mail_backend == 'file':
        folder = config.data_dir / 'mail'
        folder.mkdir(exist_ok=True)
        path = folder / (item.id + '.eml')
        path.write_bytes(message.as_bytes())
        path.chmod(0o600)
    elif config.mail_backend == 'smtp':
        with smtplib.SMTP(config.smtp_host, config.smtp_port, timeout=15) as smtp:
            if config.smtp_tls:smtp.starttls(context=ssl.create_default_context())
            if config.smtp_user:smtp.login(config.smtp_user, config.smtp_password)
            smtp.send_message(message)
    else:
        raise RuntimeError('Unsupported email backend.')


def flush_mail(factory, config, delivery_id=None):
    """Persist a lease and attempt before sending; never replay unsafe old mail."""
    seen=set()
    for _ in range(50):
        token=secrets.token_hex(24);claimed=None
        with factory.begin() as session:
            if session.bind.dialect.name=='sqlite':session.execute(text('BEGIN IMMEDIATE'))
            now=time.time()
            query=select(Delivery).where(Delivery.sent==False,Delivery.attempts<10,
                ~Delivery.id.like('item-%'),or_(Delivery.lease_until==None,Delivery.lease_until<now))
            if config.mail_backend=='resend':query=query.where(Delivery.created>=now-20*3600)
            else:query=query.where(Delivery.attempts==0)
            if delivery_id is not None:query=query.where(Delivery.id==delivery_id)
            if seen:query=query.where(~Delivery.id.in_(seen))
            item=session.scalar(query.order_by(Delivery.created).limit(1).with_for_update(skip_locked=True))
            if item:
                item.lease_token=token;item.lease_until=now+120;item.attempts+=1
                attempt=DeliveryAttempt(delivery_id=item.id,started=now,status='started',backend=config.mail_backend,attempt_number=item.attempts)
                session.add(attempt);session.flush();claimed=(item,attempt.id);seen.add(item.id)
                # Detach the immutable payload before the claim transaction closes.
                session.expunge(item)
        if not claimed:break
        item,attempt_id=claimed;accepted=False
        try:
            _deliver(item,config);accepted=True
        except Exception:
            log.warning('Email delivery failed; pending outbox item retained for retry')
        with factory.begin() as session:
            if session.bind.dialect.name=='sqlite':session.execute(text('BEGIN IMMEDIATE'))
            current=session.get(Delivery,item.id);attempt=session.get(DeliveryAttempt,attempt_id)
            if attempt:
                attempt.finished=time.time()
                attempt.status=('provider_accepted' if config.mail_backend=='resend' else 'processed_'+config.mail_backend) if accepted else 'failed'
            if current:
                if accepted:
                    current.sent=True;current.processed_backend=config.mail_backend
                    current.body='[Processed; token removed from outbox]'
                if current.lease_token==token:
                    current.lease_token=None;current.lease_until=None
