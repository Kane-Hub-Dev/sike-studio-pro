import smtplib,ssl,email.message,logging
from pathlib import Path
from sqlalchemy import select
from models import Delivery
log=logging.getLogger('sike.mail')
def flush_mail(factory,config):
 with factory.begin() as s:
  rows=s.scalars(select(Delivery).where(Delivery.sent==False,Delivery.attempts<10).order_by(Delivery.created).limit(50).with_for_update(skip_locked=True)).all()
  for item in rows:
   item.attempts+=1
   try:
    message=email.message.EmailMessage();message['From']=config.smtp_from;message['To']=item.recipient;message['Subject']=item.subject;message.set_content(item.body)
    if config.mail_backend=='file':
     folder=config.data_dir/'mail';folder.mkdir(exist_ok=True);path=folder/(item.id+'.eml');path.write_bytes(message.as_bytes());path.chmod(0o600)
    else:
     with smtplib.SMTP(config.smtp_host,config.smtp_port,timeout=15) as smtp:
      if config.smtp_tls:smtp.starttls(context=ssl.create_default_context())
      if config.smtp_user:smtp.login(config.smtp_user,config.smtp_password)
      smtp.send_message(message)
    item.sent=True;item.body='[Delivered; token removed from outbox]'
   except Exception:
    # No email bodies, reset tokens or credentials go into logs.
    log.warning('Email delivery failed; pending outbox item retained for retry')
