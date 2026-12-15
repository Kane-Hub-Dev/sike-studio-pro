"""One-shot synthetic verification. Never called by application or scheduled jobs.

The database must be dedicated, empty, explicitly marked and TLS-verified. This
harness deliberately sends four clearly labelled emails to the studio inbox.
"""
import hashlib
import hmac
import os
import re
import secrets
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

# Allow direct execution from a checkout as well as module execution.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from config import Config
from database import engine_for
from models import Delivery, DeliveryAttempt, User
from reminders import DESTINATION, KIGALI, run_daily, run_upload_retries
from item_reminders import run_item_reminders
import mailer
from server import create_app, ph

PREFIX='[SIKE STAGING TEST]'
ACK='I_CONFIRM_ISOLATED_STAGING'


def validate_target(raw_url, allowed_host, marker, ack, destination_ack):
    """Fail closed before opening a database connection or sending an email."""
    if ack!=ACK or destination_ack!=DESTINATION:
        raise ValueError('Explicit isolation and recipient confirmations are required.')
    if len(marker)<32 or len(set(marker))<10:
        raise ValueError('A strong, unique staging database marker is required.')
    url=make_url(raw_url)
    host=(url.host or '').lower()
    if url.get_backend_name()!='postgresql' or not url.username or not url.password:
        raise ValueError('A dedicated authenticated PostgreSQL URL is required.')
    if not re.fullmatch(r'[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?',host) or host!=(allowed_host or '').lower():
        raise ValueError('The database hostname must match the environment allowlist exactly.')
    if not re.fullmatch(r'sike_staging_[a-z0-9_]{1,48}',url.database or ''):
        raise ValueError('The dedicated database name must start with sike_staging_.')
    if set(url.query)-{'sslmode','sslrootcert'} or url.query.get('sslmode')!='verify-full':
        raise ValueError('The database URL must enforce verified TLS without alternate host options.')
    return url.set(drivername='postgresql+psycopg')


def check_empty_marked_database(engine,marker):
    """Refuse all populated databases before any migration or other writes."""
    with engine.connect() as c:
        tables=set(c.scalars(text("SELECT n.nspname || '.' || c.relname FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace WHERE c.relkind IN ('r','p','v','m','f') AND n.nspname NOT IN ('pg_catalog','information_schema') AND n.nspname NOT LIKE 'pg_toast%' AND n.nspname NOT LIKE 'pg_temp_%'")))
        if tables!={'public.sike_staging_guard'}:
            raise ValueError('The staging database must contain only the guard table.')
        records=c.scalars(text('SELECT marker_digest FROM public.sike_staging_guard LIMIT 2')).all()
        expected=hashlib.sha256(marker.encode()).hexdigest()
        if len(records)!=1 or not hmac.compare_digest(str(records[0]),expected):
            raise ValueError('The database marker does not match the staging environment.')


def run_synthetic(app,config,send_real,tag):
    """Exercise existing APIs and all three existing runners; no cleanup/deletion."""
    password=secrets.token_urlsafe(32)
    owner_email=f'{tag}@example.com'
    config.reminder_owner_email=owner_email
    accepted=[];forced_failures=[]
    original=mailer._send_resend
    def guarded_send(item,cfg):
        if item.recipient!=DESTINATION or tag not in item.body:
            raise RuntimeError('Refusing non-synthetic content or unexpected recipient.')
        if item.id.startswith('upload-') and not forced_failures:
            forced_failures.append(item.id)
            raise RuntimeError('Simulated first upload delivery failure.')
        previous=item.subject;previous_body=item.body
        item.subject=f'{PREFIX} {tag} {previous}'
        item.body=f'{PREFIX} {tag} — synthetic staging data. The daily 06:00 clock is simulated.\n\n'+previous_body
        try:
            send_real(item,cfg)
            accepted.append(item.id)
        finally:item.subject=previous;item.body=previous_body
    mailer._send_resend=guarded_send
    try:
        with TestClient(app,base_url=config.public_url) as client:
            with sessionmaker(app.state.engine).begin() as session:
                user=User(email=owner_email,password=ph.hash(password),role='admin',active=True,verified=True)
                session.add(user)
            login=client.post('/api/login',json={'email':owner_email,'password':password})
            if login.status_code!=200:raise RuntimeError('Synthetic account login failed.')
            headers={'X-CSRF-Token':login.json()['csrf']}
            now=datetime.now(KIGALI).replace(second=0,microsecond=0)
            target=(now+timedelta(minutes=5)).strftime('%Y-%m-%dT%H:%M')
            agenda=client.post('/api/agenda',headers=headers,json={'title':f'{tag} agenda','scheduled_at':target,'reminder_minutes':30})
            task=client.post('/api/tasks',headers=headers,json={'title':f'{tag} task','deadline':target,'reminder_minutes':30})
            if agenda.status_code!=200 or task.status_code!=200:raise RuntimeError('Synthetic item creation failed.')
            upload=client.post('/api/uploads',params={'filename':tag+'.txt'},headers={**headers,'Content-Type':'text/plain','Idempotency-Key':secrets.token_hex(24)},content=(tag+' synthetic upload').encode())
            if upload.status_code!=200 or len(forced_failures)!=1:raise RuntimeError('Synthetic upload failure simulation did not occur.')
            upload_id='upload-'+upload.json()['id']
            run_upload_retries(app.state.engine,config)
            if run_item_reminders(app.state.engine,config,now)!=2:raise RuntimeError('Expected exactly two item reminders.')
            # A virtual 06:00 on the current Kigali day exercises the existing
            # daily runner without changing its production clock or schedule.
            virtual_six=now.replace(hour=6,minute=0)
            if not run_daily(app.state.engine,config,virtual_six):raise RuntimeError('Daily reminder was not queued.')
            daily_id='sike-daily-'+virtual_six.date().isoformat()
            with sessionmaker(app.state.engine)() as session:
                upload_mail=session.get(Delivery,upload_id);daily=session.get(Delivery,daily_id)
                attempts=list(session.scalars(select(DeliveryAttempt).where(DeliveryAttempt.delivery_id==upload_id).order_by(DeliveryAttempt.started)))
                if not upload_mail or not daily or not upload_mail.sent or not daily.sent or upload_mail.processed_backend!='resend' or daily.processed_backend!='resend':raise RuntimeError('Expected provider acceptance was not recorded.')
                if [a.status for a in attempts]!=['failed','provider_accepted']:raise RuntimeError('Upload retry history did not match expectations.')
            if len(accepted)!=4 or len(set(accepted))!=4:raise RuntimeError('Expected exactly four unique provider acceptances.')
    finally:
        mailer._send_resend=original
    return tag


def main():
    # Distinct environment-specific names are intentional. The workflow must
    # never fall back to production variables or the normal DATABASE_URL.
    raw=os.environ.get('SIKE_STAGING_DATABASE_URL','')
    marker=os.environ.get('SIKE_STAGING_DATABASE_MARKER','')
    url=validate_target(raw,os.environ.get('SIKE_STAGING_DATABASE_HOST',''),marker,
                        os.environ.get('SIKE_STAGING_SAFETY_ACK',''),os.environ.get('SIKE_STAGING_DESTINATION_ACK',''))
    key=os.environ.get('SIKE_STAGING_RESEND_API_KEY','')
    sender=os.environ.get('SIKE_STAGING_RESEND_FROM','')
    if not key or not sender or '\n' in sender or '\r' in sender:raise ValueError('Staging Resend key and verified sender are required.')
    engine=engine_for(url.render_as_string(hide_password=False))
    try:check_empty_marked_database(engine,marker)
    finally:engine.dispose()
    tag='sike-stage-'+secrets.token_hex(6)
    with tempfile.TemporaryDirectory(prefix='sike-stage-') as directory:
        config=Config(data_dir=Path(directory),database_url=url.render_as_string(hide_password=False),production=True,cookie_secure=True,public_url='https://staging.sikestudio.invalid',mail_backend='resend',resend_api_key=key,resend_from=sender)
        app=create_app(config)
        run_synthetic(app,config,mailer._send_resend,tag)
    print('Four labelled synthetic emails were accepted by Resend.')
    print('Inbox verification is still required. Search for:',PREFIX,tag)
    summary=os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary,'a',encoding='utf-8') as f:
            f.write(f'## Staging provider acceptance\nFour synthetic messages were accepted. Search the authorized studio inbox for `{PREFIX} {tag}`. Inbox delivery is **not yet verified**.\n')

if __name__=='__main__':
    try:main()
    except Exception:
        # Do not expose connection strings, provider payloads or credentials.
        print('Staging verification failed; inspect environment setup and staging records. No inbox delivery has been verified.',file=sys.stderr)
        sys.exit(1)
