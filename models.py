import time,uuid
from sqlalchemy import String,Text,Integer,Float,Boolean,ForeignKey,LargeBinary,UniqueConstraint,Index
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column

def uid():return uuid.uuid4().hex
class Base(DeclarativeBase):pass
class Role(Base):
 __tablename__='roles'
 name:Mapped[str]=mapped_column(String(20),primary_key=True)
 permissions:Mapped[str]=mapped_column(Text,default='[]')
class User(Base):
 __tablename__='platform_users'
 id:Mapped[str]=mapped_column(String(64),primary_key=True,default=uid)
 email:Mapped[str]=mapped_column(String(254),unique=True,index=True)
 password:Mapped[str]=mapped_column(Text)
 role:Mapped[str]=mapped_column(ForeignKey('roles.name'),default='member')
 verified:Mapped[bool]=mapped_column(Boolean,default=False)
 active:Mapped[bool]=mapped_column(Boolean,default=True)
 created:Mapped[float]=mapped_column(Float,default=time.time)
 updated:Mapped[float]=mapped_column(Float,default=time.time)
class Profile(Base):
 __tablename__='profiles'
 user_id:Mapped[str]=mapped_column(ForeignKey('platform_users.id'),primary_key=True)
 display_name:Mapped[str]=mapped_column(String(120),default='')
 bio:Mapped[str]=mapped_column(Text,default='')
class Session(Base):
 __tablename__='auth_sessions'
 token:Mapped[str]=mapped_column(String(64),primary_key=True)
 user_id:Mapped[str]=mapped_column(ForeignKey('platform_users.id'),index=True)
 csrf:Mapped[str]=mapped_column(String(100))
 expires:Mapped[float]=mapped_column(Float,index=True)
 created:Mapped[float]=mapped_column(Float,default=time.time)
class Token(Base):
 __tablename__='auth_tokens'
 digest:Mapped[str]=mapped_column(String(64),primary_key=True)
 user_id:Mapped[str]=mapped_column(ForeignKey('platform_users.id'),index=True)
 purpose:Mapped[str]=mapped_column(String(20))
 expires:Mapped[float]=mapped_column(Float)
class Document(Base):
 __tablename__='original_documents'
 id:Mapped[str]=mapped_column(String(80),primary_key=True)
 filename:Mapped[str]=mapped_column(Text,unique=True)
 label:Mapped[str]=mapped_column(Text)
 kind:Mapped[str]=mapped_column(String(20))
 position:Mapped[int]=mapped_column(Integer,unique=True)
 sha256:Mapped[str]=mapped_column(String(64))
 bytes:Mapped[bytes]=mapped_column(LargeBinary)
 raw:Mapped[str]=mapped_column(Text,default='')
class Block(Base):
 __tablename__='original_blocks'
 id:Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=False)
 document_id:Mapped[str]=mapped_column(ForeignKey('original_documents.id'),index=True)
 kind:Mapped[str]=mapped_column(String(20))
 title:Mapped[str]=mapped_column(Text)
 parent:Mapped[str]=mapped_column(Text,default='')
 level:Mapped[int]=mapped_column(Integer)
 words:Mapped[int]=mapped_column(Integer)
 raw:Mapped[str]=mapped_column(Text)
class Category(Base):
 __tablename__='categories'
 id:Mapped[str]=mapped_column(String(64),primary_key=True,default=uid)
 name:Mapped[str]=mapped_column(String(100),unique=True)
 created:Mapped[float]=mapped_column(Float,default=time.time)
class Content(Base):
 __tablename__='editable_content'
 id:Mapped[str]=mapped_column(String(64),primary_key=True,default=uid)
 author_id:Mapped[str]=mapped_column(ForeignKey('platform_users.id'),index=True)
 category_id:Mapped[str|None]=mapped_column(ForeignKey('categories.id'),nullable=True,index=True)
 kind:Mapped[str]=mapped_column(String(20),index=True)
 title:Mapped[str]=mapped_column(String(240))
 body:Mapped[str]=mapped_column(Text)
 status:Mapped[str]=mapped_column(String(20),default='draft',index=True)
 visibility:Mapped[str]=mapped_column(String(20),default='public')
 created:Mapped[float]=mapped_column(Float,default=time.time)
 updated:Mapped[float]=mapped_column(Float,default=time.time,index=True)
class Project(Base):
 __tablename__='user_projects'
 id:Mapped[str]=mapped_column(String(64),primary_key=True,default=uid)
 user_id:Mapped[str]=mapped_column(ForeignKey('platform_users.id'),index=True)
 title:Mapped[str]=mapped_column(String(240))
 status:Mapped[str]=mapped_column(String(30),default='Ideas',index=True)
 topic:Mapped[str]=mapped_column(String(120),default='')
 publish_date:Mapped[str]=mapped_column(String(10),default='',index=True)
 notes:Mapped[str]=mapped_column(Text,default='')
 progress:Mapped[int]=mapped_column(Integer,default=0)
 archived:Mapped[bool]=mapped_column(Boolean,default=False)
 created:Mapped[float]=mapped_column(Float,default=time.time)
 updated:Mapped[float]=mapped_column(Float,default=time.time)
class Task(Base):
 __tablename__='user_tasks'
 id:Mapped[str]=mapped_column(String(64),primary_key=True,default=uid)
 user_id:Mapped[str]=mapped_column(ForeignKey('platform_users.id'),index=True)
 title:Mapped[str]=mapped_column(String(300))
 done:Mapped[bool]=mapped_column(Boolean,default=False)
 scheduled_at:Mapped[str]=mapped_column(String(16),default='')
 deadline:Mapped[str]=mapped_column(String(16),default='')
 reminder_minutes:Mapped[int]=mapped_column(Integer,default=30)
 created:Mapped[float]=mapped_column(Float,default=time.time)
class Bookmark(Base):
 __tablename__='bookmarks'
 id:Mapped[str]=mapped_column(String(64),primary_key=True,default=uid)
 user_id:Mapped[str]=mapped_column(ForeignKey('platform_users.id'),index=True)
 block_id:Mapped[int|None]=mapped_column(ForeignKey('original_blocks.id'),nullable=True)
 content_id:Mapped[str|None]=mapped_column(ForeignKey('editable_content.id',ondelete='CASCADE'),nullable=True)
 __table_args__=(UniqueConstraint('user_id','block_id'),UniqueConstraint('user_id','content_id'))
class Audit(Base):
 __tablename__='activity_logs'
 id:Mapped[str]=mapped_column(String(64),primary_key=True,default=uid)
 user_id:Mapped[str|None]=mapped_column(ForeignKey('platform_users.id'),nullable=True,index=True)
 action:Mapped[str]=mapped_column(Text)
 created:Mapped[float]=mapped_column(Float,default=time.time,index=True)
class Setting(Base):
 __tablename__='platform_settings'
 key:Mapped[str]=mapped_column(String(80),primary_key=True)
 value:Mapped[str]=mapped_column(Text)
class Attempt(Base):
 __tablename__='rate_limits'
 id:Mapped[str]=mapped_column(String(64),primary_key=True,default=uid)
 identity:Mapped[str]=mapped_column(String(100),index=True)
 created:Mapped[float]=mapped_column(Float,default=time.time,index=True)
class MigrationReceipt(Base):
 __tablename__='legacy_imports'
 fingerprint:Mapped[str]=mapped_column(String(64),primary_key=True)
 imported:Mapped[float]=mapped_column(Float,default=time.time)
class Notification(Base):
 __tablename__='notifications'
 id:Mapped[str]=mapped_column(String(64),primary_key=True,default=uid)
 user_id:Mapped[str]=mapped_column(ForeignKey('platform_users.id'),index=True)
 message:Mapped[str]=mapped_column(Text)
 delivery_id:Mapped[str|None]=mapped_column(ForeignKey('mail_outbox.id'),nullable=True)
 read:Mapped[bool]=mapped_column(Boolean,default=False)
 created:Mapped[float]=mapped_column(Float,default=time.time)
class Delivery(Base):
 __tablename__='mail_outbox'
 id:Mapped[str]=mapped_column(String(64),primary_key=True,default=uid)
 recipient:Mapped[str]=mapped_column(String(254))
 subject:Mapped[str]=mapped_column(Text)
 body:Mapped[str]=mapped_column(Text)
 sent:Mapped[bool]=mapped_column(Boolean,default=False)
 attempts:Mapped[int]=mapped_column(Integer,default=0)
 processed_backend:Mapped[str|None]=mapped_column(String(20),nullable=True)
 lease_token:Mapped[str|None]=mapped_column(String(64),nullable=True)
 lease_until:Mapped[float|None]=mapped_column(Float,nullable=True)
 created:Mapped[float]=mapped_column(Float,default=time.time)

class AgendaItem(Base):
 __tablename__='agenda_items'
 id:Mapped[str]=mapped_column(String(64),primary_key=True,default=uid)
 user_id:Mapped[str]=mapped_column(ForeignKey('platform_users.id'),index=True)
 title:Mapped[str]=mapped_column(String(300))
 description:Mapped[str]=mapped_column(Text,default='')
 scheduled_at:Mapped[str]=mapped_column(String(16),default='')
 deadline:Mapped[str]=mapped_column(String(16),default='')
 priority:Mapped[str]=mapped_column(String(20),default='normal')
 status:Mapped[str]=mapped_column(String(20),default='open')
 project_id:Mapped[str|None]=mapped_column(ForeignKey('user_projects.id'),nullable=True)
 notes:Mapped[str]=mapped_column(Text,default='')
 reminder_minutes:Mapped[int]=mapped_column(Integer,default=0)
 created:Mapped[float]=mapped_column(Float,default=time.time)
 updated:Mapped[float]=mapped_column(Float,default=time.time)

class DailyReminder(Base):
 __tablename__='daily_reminders'
 day:Mapped[str]=mapped_column(String(10),primary_key=True)
 delivery_id:Mapped[str]=mapped_column(ForeignKey('mail_outbox.id'),unique=True)
 created:Mapped[float]=mapped_column(Float,default=time.time)

class WorkspaceUpload(Base):
 __tablename__='workspace_uploads'
 id:Mapped[str]=mapped_column(String(64),primary_key=True,default=uid)
 user_id:Mapped[str]=mapped_column(ForeignKey('platform_users.id'),index=True)
 project_id:Mapped[str|None]=mapped_column(ForeignKey('user_projects.id'),nullable=True)
 filename:Mapped[str]=mapped_column(String(180))
 media_type:Mapped[str]=mapped_column(String(80))
 size:Mapped[int]=mapped_column(Integer)
 sha256:Mapped[str]=mapped_column(String(64))
 content:Mapped[bytes]=mapped_column(LargeBinary)
 request_key:Mapped[str]=mapped_column(String(80))
 created:Mapped[float]=mapped_column(Float,default=time.time)
 __table_args__=(UniqueConstraint('user_id','request_key',name='uq_workspace_upload_request'),)

class SchedulerRun(Base):
 __tablename__='scheduler_runs'
 id:Mapped[str]=mapped_column(String(64),primary_key=True,default=uid)
 job:Mapped[str]=mapped_column(String(40))
 started:Mapped[float]=mapped_column(Float,default=time.time,index=True)
 finished:Mapped[float|None]=mapped_column(Float,nullable=True)
 status:Mapped[str]=mapped_column(String(20),default='running')

class ItemReminderHistory(Base):
 __tablename__='item_reminder_history'
 id:Mapped[str]=mapped_column(String(64),primary_key=True)
 user_id:Mapped[str]=mapped_column(ForeignKey('platform_users.id'),index=True)
 item_type:Mapped[str]=mapped_column(String(12))
 item_id:Mapped[str]=mapped_column(String(64))
 event_type:Mapped[str]=mapped_column(String(12))
 event_at:Mapped[str]=mapped_column(String(16))
 reminder_minutes:Mapped[int]=mapped_column(Integer)
 notification_id:Mapped[str]=mapped_column(ForeignKey('notifications.id'))
 delivery_id:Mapped[str]=mapped_column(ForeignKey('mail_outbox.id'),unique=True)
 cancelled:Mapped[bool]=mapped_column(Boolean,default=False)
 lease_token:Mapped[str|None]=mapped_column(String(64),nullable=True)
 lease_until:Mapped[float|None]=mapped_column(Float,nullable=True)
 created:Mapped[float]=mapped_column(Float,default=time.time)

class NotificationPreference(Base):
 __tablename__='notification_preferences'
 user_id:Mapped[str]=mapped_column(ForeignKey('platform_users.id'),primary_key=True)
 item_email:Mapped[bool]=mapped_column(Boolean,default=True)
 upload_in_app:Mapped[bool]=mapped_column(Boolean,default=True)
 daily_in_app:Mapped[bool]=mapped_column(Boolean,default=True)
 agenda_email:Mapped[bool]=mapped_column(Boolean,default=True)
 task_email:Mapped[bool]=mapped_column(Boolean,default=True)

class DeliveryAttempt(Base):
 __tablename__='delivery_attempts'
 id:Mapped[str]=mapped_column(String(64),primary_key=True,default=uid)
 # No FK: attempt logging must not wait on an outbox row locked by a sender.
 delivery_id:Mapped[str]=mapped_column(String(64),index=True)
 started:Mapped[float]=mapped_column(Float,default=time.time)
 finished:Mapped[float|None]=mapped_column(Float,nullable=True)
 status:Mapped[str]=mapped_column(String(32))
 backend:Mapped[str]=mapped_column(String(20))
 attempt_number:Mapped[int|None]=mapped_column(Integer,nullable=True)
