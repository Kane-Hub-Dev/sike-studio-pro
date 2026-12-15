"""Externally triggered, database-serialized in-app reminder processing."""
import hashlib
import time
import secrets
from datetime import datetime,timedelta
from sqlalchemy import select,text,or_
from sqlalchemy.orm import sessionmaker
from models import AgendaItem,Task,User,Notification,ItemReminderHistory,SchedulerRun,Delivery,NotificationPreference,DeliveryAttempt
from reminders import KIGALI,DESTINATION


def lock_items(session):
    # Item writes and reminder generation use the same transaction lock, so a
    # completed/deleted item cannot race an already-started scan.
    if session.bind.dialect.name=='postgresql':
        session.execute(text('SELECT pg_advisory_xact_lock(742107)'))
    else:
        session.execute(text('BEGIN IMMEDIATE'))


def cancel_invalid(session, item, kind, deleted=False):
    """Permanently suppress unsent reminders invalidated by an item edit."""
    query=select(ItemReminderHistory,Delivery).join(Delivery,ItemReminderHistory.delivery_id==Delivery.id).where(
        ItemReminderHistory.item_id==item.id,ItemReminderHistory.user_id==item.user_id,
        ItemReminderHistory.item_type==kind,Delivery.sent==False,ItemReminderHistory.cancelled==False)
    for history,delivery in session.execute(query):
        inactive=deleted or (item.status not in ('open','in_progress') if kind=='agenda' else item.done)
        current=getattr(item,'scheduled_at' if history.event_type=='scheduled' else 'deadline')
        if inactive or current!=history.event_at or item.reminder_minutes!=history.reminder_minutes:
            history.cancelled=True
            stamp=time.time()
            session.add(DeliveryAttempt(delivery_id=delivery.id,started=stamp,finished=stamp,status='cancellation_requested',backend='none',attempt_number=None))


def recipient_for(owner):
    # Members' private work remains private to the member. Admin work goes to
    # the studio inbox, not necessarily the administrator's login address.
    return DESTINATION if owner.role=='admin' else owner.email


def eligible(session,history,delivery):
    model=AgendaItem if history.item_type=='agenda' else Task
    item=session.get(model,history.item_id);owner=session.get(User,history.user_id)
    if not item or item.user_id!=history.user_id or not owner or not owner.active or not owner.verified:return False
    if (history.item_type=='agenda' and item.status not in ('open','in_progress')) or (history.item_type=='task' and item.done):return False
    if item.reminder_minutes!=history.reminder_minutes or getattr(item,'scheduled_at' if history.event_type=='scheduled' else 'deadline')!=history.event_at:return False
    pref=session.get(NotificationPreference,owner.id)
    if pref and not getattr(pref,history.item_type+'_email'):return False
    # Never change a previously attempted payload under the same provider key.
    return recipient_for(owner)==delivery.recipient


def run_item_reminders(engine, config, now=None, only_delivery_id=None):
    if config.mail_backend != 'resend':
        raise ValueError('Item reminder delivery requires Resend idempotency.')
    from mailer import _send_resend
    factory=sessionmaker(engine,expire_on_commit=False)
    now=(now or datetime.now(KIGALI)).astimezone(KIGALI)
    with factory.begin() as s:
        run=SchedulerRun(job='item-reminders',started=time.time(),status='running');s.add(run);s.flush();run_id=run.id
    status='failed'
    try:
        count=0
        with factory.begin() as s:
            lock_items(s)
            for model,kind in ((AgendaItem,'agenda'),(Task,'task')):
                query=select(model).join(User,model.user_id==User.id).where(User.active==True,User.verified==True)
                query=query.where(model.status.in_(['open','in_progress'])) if kind=='agenda' else query.where(model.done==False)
                for item in s.scalars(query):
                    if item.reminder_minutes<0:continue
                    for event_type,event_at in (('scheduled',item.scheduled_at),('deadline',item.deadline)):
                        if not event_at:continue
                        try:target=datetime.strptime(event_at,'%Y-%m-%dT%H:%M').replace(tzinfo=KIGALI)
                        except ValueError:continue
                        if now < target-timedelta(minutes=item.reminder_minutes):continue
                        # Do not surprise users with stale alerts after extended outages.
                        if now > target+timedelta(hours=24):continue
                        key=hashlib.sha256(f'{kind}|{item.id}|{event_type}|{event_at}|{item.reminder_minutes}'.encode()).hexdigest()
                        if s.get(ItemReminderHistory,key):continue
                        note=Notification(user_id=item.user_id,message=f'{kind.title()} reminder: {item.title} · {event_type} {event_at.replace("T"," ")} (Africa/Kigali)')
                        owner=s.get(User,item.user_id)
                        delivery=Delivery(id='item-'+key[:59],created=now.timestamp(),recipient=recipient_for(owner),subject='SIKE STUDIO: '+kind+' reminder',body=f'{kind.title()} reminder: {item.title}\n{event_type.title()}: {event_at.replace("T"," ")} (Africa/Kigali)\n\nSign in: {config.public_url}/#agenda\n')
                        s.add(delivery);s.flush();note.delivery_id=delivery.id;s.add(note);s.flush()
                        s.add(ItemReminderHistory(id=key,user_id=item.user_id,item_type=kind,item_id=item.id,event_type=event_type,event_at=event_at,reminder_minutes=item.reminder_minutes,notification_id=note.id,delivery_id=delivery.id));count+=1
            s.flush()
        failed=False
        seen=set()
        # Only the claim and state validation hold the database lock. Network
        # requests happen after the transaction commits, so edits remain usable.
        for _ in range(50):
            token=secrets.token_hex(24);claimed=None
            with factory.begin() as s:
                lock_items(s)
                lease_now=time.time()
                query=select(ItemReminderHistory,Delivery).join(Delivery,ItemReminderHistory.delivery_id==Delivery.id).where(
                    Delivery.sent==False,Delivery.attempts<10,
                    Delivery.created>=now.timestamp()-20*3600,Delivery.created<=now.timestamp(),
                    ItemReminderHistory.cancelled==False,
                    or_(ItemReminderHistory.lease_until==None,ItemReminderHistory.lease_until<lease_now))
                if only_delivery_id:query=query.where(Delivery.id==only_delivery_id)
                for history,delivery in s.execute(query.order_by(Delivery.created)).all():
                    if history.id in seen or not eligible(s,history,delivery):continue
                    history.lease_token=token;history.lease_until=lease_now+120
                    delivery.attempts+=1
                    attempt=DeliveryAttempt(delivery_id=delivery.id,started=lease_now,status='started',backend='resend',attempt_number=delivery.attempts)
                    s.add(attempt);s.flush();claimed=(history.id,delivery,attempt.id);seen.add(history.id);break
            if not claimed:break
            history_id,delivery,attempt_id=claimed
            # A cancellation between claim and this check prevents the request.
            # Once a request starts, the provider may accept it even if the user
            # completes the item concurrently; an HTTP request cannot be recalled.
            with factory.begin() as s:
                lock_items(s)
                history=s.get(ItemReminderHistory,history_id);current=s.get(Delivery,delivery.id)
                ready=bool(history and current and history.lease_token==token and
                           history.lease_until>time.time() and not current.sent and
                           not history.cancelled and eligible(s,history,current))
                if not ready:
                    attempt=s.get(DeliveryAttempt,attempt_id)
                    if attempt:attempt.finished=time.time();attempt.status='not_sent'
                    if history and history.lease_token==token:
                        history.lease_token=None;history.lease_until=None
            if not ready:continue
            accepted=False
            try:
                _send_resend(delivery,config);accepted=True
            except Exception:
                failed=True
            with factory.begin() as s:
                lock_items(s)
                history=s.get(ItemReminderHistory,history_id);current=s.get(Delivery,delivery.id)
                attempt=s.get(DeliveryAttempt,attempt_id)
                if attempt:attempt.finished=time.time();attempt.status='provider_accepted' if accepted else 'failed'
                if accepted and current:
                    current.sent=True;current.processed_backend='resend';current.body='[Accepted by provider]'
                if history and history.lease_token==token:
                    history.lease_token=None;history.lease_until=None
        if failed:raise RuntimeError('One or more item reminder emails failed; inspect delivery history.')
        status='success';return count
    finally:
        with factory.begin() as s:
            run=s.get(SchedulerRun,run_id)
            if run:run.finished=time.time();run.status=status
