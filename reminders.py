"""Persistent daily reminder; invoked by an external scheduler, never an in-process timer."""
from datetime import datetime, time, timedelta
import time as clock
from zoneinfo import ZoneInfo
from sqlalchemy import select, text, or_
from sqlalchemy.orm import sessionmaker
from models import AgendaItem, DailyReminder, Delivery, Task, User, SchedulerRun, Notification, NotificationPreference
from mailer import flush_mail

KIGALI = ZoneInfo('Africa/Kigali')
DESTINATION = 'sike.studiohub@gmail.com'
SUBJECT = "Good Morning! It's Time to Work on SIKE STUDIO."


def reminder_text(session, now, owner_id):
    today = now.date().isoformat()
    # Only administrator-owned work belongs in the administrator digest.
    admins = [owner_id]
    items = list(session.scalars(select(AgendaItem).where(AgendaItem.user_id.in_(admins), AgendaItem.status.in_(['open','in_progress'])).order_by(AgendaItem.deadline, AgendaItem.scheduled_at, AgendaItem.title)))
    tasks = list(session.scalars(select(Task).where(Task.user_id.in_(admins), Task.done == False).order_by(Task.created)))
    overdue = [i for i in items if i.deadline and i.deadline < now.strftime('%Y-%m-%dT%H:%M')]
    scheduled = [i for i in items if i.scheduled_at.startswith(today)]
    upcoming = [i for i in items if i.deadline and i.deadline >= now.strftime('%Y-%m-%dT%H:%M')]
    def line(i):
        return '- '+i.title + (' | scheduled '+i.scheduled_at.replace('T',' ') if i.scheduled_at else '') + (' | deadline '+i.deadline.replace('T',' ') if i.deadline else '') + ' | priority '+i.priority
    def section(title, rows):
        return '\n'+title+'\n'+ ('\n'.join(rows) if rows else 'None recorded.')+'\n'
    body = "GOOD MORNING!\n\nIt's 6:00 AM. Time to work on SIKE STUDIO!\n\nAnother day is an opportunity to build something exceptional. Focus on your priorities and make meaningful progress today.\n"
    body += section("TODAY'S AGENDA (Africa/Kigali)", [line(i) for i in scheduled])
    body += section('OVERDUE', [line(i) for i in overdue])
    body += section('UPCOMING DEADLINES', [line(i) for i in upcoming[:20]])
    body += section('UNFINISHED TASKS', ['- '+t.title + (' | scheduled '+t.scheduled_at.replace('T',' ') if t.scheduled_at else '') + (' | deadline '+t.deadline.replace('T',' ') if t.deadline else '') for t in tasks[:30]])
    priority = sorted(items, key=lambda i: (i not in overdue, {'high':0,'normal':1,'low':2}.get(i.priority,1), i.deadline or '9999', i.scheduled_at or '9999'))
    action = priority[0].title if priority else (tasks[0].title if tasks else None)
    body += '\nNEXT ACTION\n'+ ('Start with: '+action if action else 'Open your workspace and choose your next step.')
    return body+'\n\nYOUR SIKE STUDIO WORKDAY STARTS NOW.\nhttps://sikestudio.me\n'


def queue_daily(engine, now=None, owner_email=None):
    if not owner_email:
        raise ValueError('SIKE_REMINDER_OWNER_EMAIL must identify the administrator whose agenda is included.')
    now = (now or datetime.now(KIGALI)).astimezone(KIGALI)
    if now.time() < time(6, 0):
        return False
    day = now.date().isoformat()
    with sessionmaker(engine).begin() as session:
        if engine.dialect.name == 'postgresql':
            session.execute(text('SELECT pg_advisory_xact_lock(742106)'))
        else:
            session.execute(text('BEGIN IMMEDIATE'))
        if session.get(DailyReminder, day):
            return False
        owner = session.scalar(select(User).where(User.email==owner_email.lower(), User.role=='admin', User.active==True, User.verified==True))
        if not owner:
            raise ValueError('Configured reminder owner must be an active, verified administrator.')
        ident = 'sike-daily-'+day
        session.add(Delivery(id=ident, recipient=DESTINATION, subject=SUBJECT, body=reminder_text(session,now,owner.id)))
        session.flush()
        session.add(DailyReminder(day=day, delivery_id=ident))
        pref=session.get(NotificationPreference,owner.id)
        if not pref or pref.daily_in_app:
            session.add(Notification(user_id=owner.id,message='Daily work digest queued for '+day+' (Africa/Kigali).',delivery_id=ident))
    return True


def _run_daily(engine, config, now=None):
    now = (now or datetime.now(KIGALI)).astimezone(KIGALI)
    queued = queue_daily(engine, now, config.reminder_owner_email)
    # Only retry today's item. Resend idempotency keys expire; old uncertain
    # deliveries require manual review rather than an unsafe delayed retry.
    if now.time() >= time(6, 0):
        delivery_id = 'sike-daily-'+now.date().isoformat()
        factory = sessionmaker(engine, expire_on_commit=False)
        flush_mail(factory, config, delivery_id=delivery_id)
        with factory() as session:
            delivery = session.get(Delivery, delivery_id)
            if not delivery or not delivery.sent:
                raise RuntimeError('Daily reminder was not accepted by the mail service; inspect the outbox.')
    return queued


def run_daily(engine, config, now=None):
    """Record an invocation, including failed and interrupted executions.

    A record left running may mean the worker stopped; it is not a success.
    Failure details are deliberately generic to avoid leaking credentials.
    """
    factory=sessionmaker(engine, expire_on_commit=False)
    with factory.begin() as session:
        run=SchedulerRun(job='daily-reminder',started=clock.time(),status='running')
        session.add(run);session.flush();run_id=run.id
    status='failed'
    try:
        result=_run_daily(engine,config,now)
        status='success'
        return result
    finally:
        with factory.begin() as session:
            record=session.get(SchedulerRun,run_id)
            if record:
                record.finished=clock.time();record.status=status


def next_daily(now=None):
    now=(now or datetime.now(KIGALI)).astimezone(KIGALI)
    target=datetime.combine(now.date(),time(6),KIGALI)
    return target if now < target else target+timedelta(days=1)


def run_upload_retries(engine, config, now=None):
    """Retry recent upload emails from an external, independently scheduled worker.

    Resend's idempotency keys are time-limited. Never automatically retry an
    old or uncertain upload delivery beyond our conservative 20-hour window.
    SMTP has no equivalent idempotency guarantee and is intentionally excluded.
    """
    if config.mail_backend != 'resend':
        raise ValueError('Automatic upload retries require Resend idempotency.')
    factory=sessionmaker(engine, expire_on_commit=False)
    timestamp=clock.time() if now is None else now.timestamp()
    with factory.begin() as session:
        run=SchedulerRun(job='upload-retry',started=clock.time(),status='running')
        session.add(run);session.flush();run_id=run.id
    status='failed'
    try:
        with factory() as session:
            ids=list(session.scalars(select(Delivery.id).where(
                Delivery.id.like('upload-%'),Delivery.sent==False,
                Delivery.attempts<10,Delivery.created>=timestamp-20*3600,
                Delivery.created<=timestamp).order_by(Delivery.created).limit(50)))
        for ident in ids:
            flush_mail(factory,config,delivery_id=ident)
        with factory() as session:
            pending=session.scalar(select(Delivery.id).where(Delivery.id.in_(ids),Delivery.sent==False,or_(Delivery.lease_until==None,Delivery.lease_until<clock.time())).limit(1)) if ids else None
            if pending:raise RuntimeError('One or more upload deliveries failed; inspect the outbox.')
        status='success'
        return len(ids)
    finally:
        with factory.begin() as session:
            run=session.get(SchedulerRun,run_id)
            if run:run.finished=clock.time();run.status=status
