"""Executed acceptance suite; uses disposable on-disk SQLite and optional real PostgreSQL."""
import os,sys,secrets,re,json,sqlite3,hashlib,email,uuid
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text,select
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import create_app,ph
from config import Config,ROOT
from database import import_legacy,backup_sqlite
from models import User,Project,Task,Bookmark,Document,Block

BACKENDS=['sqlite']+(['postgresql'] if os.getenv('SIKE_TEST_PG_URL') else [])
@pytest.fixture(scope='module',params=BACKENDS)
def platform(request,tmp_path_factory):
 folder=tmp_path_factory.mktemp('platform-'+request.param);url='sqlite:///'+str(folder/'platform.sqlite3');pgdb=None
 if request.param=='postgresql':
  import psycopg
  from psycopg import sql
  base=os.environ['SIKE_TEST_PG_URL'];pgdb='sike_test_'+uuid.uuid4().hex[:14]
  with psycopg.connect(base,autocommit=True) as connection:connection.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(pgdb)))
  url='postgresql+psycopg://'+(base.rsplit('/',1)[0]+'/'+pgdb).split('://',1)[1]
 cfg=Config(data_dir=folder,database_url=url,public_url='http://testserver',mail_backend='file')
 app=create_app(cfg)
 with TestClient(app) as client:
  password=secrets.token_urlsafe(22);response=client.post('/api/setup',json={'email':'admin@example.com','password':password,'setup_key':(folder/'.setup-key').read_text()});assert response.status_code==200,response.text
  csrf=response.json()['csrf'];yield app,client,{'X-CSRF-Token':csrf},cfg,password
 app.state.engine.dispose()
 if pgdb:
  from psycopg import sql
  with psycopg.connect(base,autocommit=True) as connection:
   connection.execute(sql.SQL('DROP DATABASE {} WITH (FORCE)').format(sql.Identifier(pgdb)))

def register_member(app,cfg):
 client=TestClient(app);address='member-'+secrets.token_hex(5)+'@example.com';password=secrets.token_urlsafe(24)
 r=client.post('/api/register',json={'email':address,'password':password,'display_name':'Test member'});assert r.status_code==200,r.text
 assert client.post('/api/login',json={'email':address,'password':password}).status_code==403
 token=mail_token(cfg,address,'verify')
 assert client.post('/api/verify',json={'token':token}).status_code==200
 assert client.post('/api/verify',json={'token':token}).status_code==400
 response=client.post('/api/login',json={'email':address,'password':password});assert response.status_code==200,response.text
 return client,{'X-CSRF-Token':response.json()['csrf']},address,password

def mail_token(cfg,address,purpose):
 for path in sorted((cfg.data_dir/'mail').glob('*.eml'),key=lambda p:p.stat().st_mtime,reverse=True):
  message=email.message_from_bytes(path.read_bytes());part=next((p for p in message.walk() if p.get_content_type()=='text/plain'),message);body=part.get_payload(decode=True).decode()
  if message['To']==address and '#'+purpose+'=' in body:return re.search('#'+purpose+r'=([^\s]+)',body)[1]
 raise AssertionError('Expected verification/recovery email was not delivered to the development mail spool')

def test_dynamic_publish_edit_and_visibility(platform):
 app,c,h,cfg,_=platform
 r=c.post('/api/admin/categories',headers=h,json={'name':'Systems '+secrets.token_hex(3)});assert r.status_code==200
 cat=r.json()['id'];body={'kind':'idea','title':'An entirely new idea','body':'New editable content — not an original source.','status':'draft','category_id':cat,'visibility':'public'}
 r=c.post('/api/admin/content',json=body,headers=h);assert r.status_code==200,r.text;ident=r.json()['id']
 visitor=TestClient(app);assert visitor.get('/api/public/content/'+ident).status_code==404
 body['status']='published';assert c.put('/api/admin/content/'+ident,json=body,headers=h).status_code==200
 assert visitor.get('/api/public/content/'+ident).json()['body']==body['body']
 body['title']='Updated live from the database';assert c.put('/api/admin/content/'+ident,json=body,headers=h).status_code==200
 assert visitor.get('/api/public/content?q=Updated').json()['items'][0]['id']==ident
 body['status']='archived';c.put('/api/admin/content/'+ident,json=body,headers=h);assert visitor.get('/api/public/content/'+ident).status_code==404
 body.update(kind='prompt',status='draft',body='New prompt, punctuation preserved: [] {} !');r=c.post('/api/admin/content',json=body,headers=h);pid=r.json()['id'];body['body']+='\nSecond line.'
 assert c.put('/api/admin/content/'+pid,json=body,headers=h).status_code==200
 assert next(x for x in c.get('/api/admin/content?kind=prompt',headers=h).json()['items'] if x['id']==pid)['body']==body['body']
 assert c.get('/api/admin').json()['draft']>=1
 assert c.delete('/api/admin/content/'+pid,headers=h).status_code==200


def test_member_verification_recovery_bookmarks_and_isolation(platform):
 app,c,h,cfg,_=platform;member,mh,address,password=register_member(app,cfg)
 me=member.get('/api/me').json();assert me['role']=='member' and me['verified']
 assert member.get('/api/admin').status_code==403
 assert member.get('/api/admin/users').status_code==403
 assert member.get('/api/catalog').status_code==403
 assert member.get('/api/download/brand').status_code==403
 assert member.put('/api/profile',headers=mh,json={'display_name':'Attacker','bio':'','role':'admin'}).status_code==422
 assert member.put('/api/admin/users/'+me['id'],headers=mh,json={'role':'admin','active':True}).status_code==403
 assert member.put('/api/profile',headers=mh,json={'display_name':'Real member','bio':'Private profile'}).status_code==200
 body={'kind':'prompt','title':'Public exact prompt','body':'First line.\nSecond line!','status':'published','visibility':'public'}
 ident=c.post('/api/admin/content',json=body,headers=h).json()['id'];assert member.post('/api/bookmarks/'+ident,headers=mh).status_code==200
 p=member.post('/api/projects',json={'title':'My private story','notes':'Do not expose','publish_date':'2027-01-03'},headers=mh);assert p.status_code==200;pident=p.json()['id']
 other,oh,_,_=register_member(app,cfg);assert other.put('/api/projects/'+pident,headers=oh,json={'title':'Stolen'}).status_code==404
 assert pident not in [x['id'] for x in other.get('/api/workspace').json()['projects']]
 assert member.post('/api/tasks',headers=mh,json={'title':'Check a source'}).status_code==200
 assert member.post('/api/logout',headers=mh).status_code==200;assert member.get('/api/workspace').status_code==401
 response=member.post('/api/login',json={'email':address,'password':password});mh={'X-CSRF-Token':response.json()['csrf']}
 assert member.get('/api/bookmarks').json()['items'][0]['id']==ident
 assert any(x['id']==pident for x in member.get('/api/workspace').json()['projects'])
 assert member.post('/api/forgot-password',json={'email':address}).status_code==200
 token=mail_token(cfg,address,'reset');new=secrets.token_urlsafe(24)
 assert member.post('/api/reset-password',json={'token':token,'password':new}).status_code==200
 assert member.get('/api/me').status_code==401
 assert member.post('/api/reset-password',json={'token':token,'password':new}).status_code==400
 assert member.post('/api/login',json={'email':address,'password':password}).status_code==401
 assert member.post('/api/login',json={'email':address,'password':new}).status_code==200
 assert member.get('/api/me').json()['display_name']=='Real member'


def test_authorization_csrf_and_user_management(platform):
 app,c,h,cfg,_=platform;member,mh,address,_=register_member(app,cfg);ident=member.get('/api/me').json()['id']
 assert c.post('/api/projects',json={'title':'No CSRF'}).status_code==403
 assert c.post('/api/projects',headers={**h,'Origin':'https://evil.invalid'},json={'title':'Cross origin'}).status_code==403
 assert c.put('/api/admin/users/'+ident,json={'role':'member','active':False},headers=h).status_code==200
 assert member.get('/api/me').status_code in [401,403]
 assert c.put('/api/admin/users/'+ident,json={'role':'member','active':True},headers=h).status_code==200
 assert c.put('/api/admin/users/'+ident,json={'role':'admin','active':True},headers=h).status_code==200
 adminid=c.get('/api/me').json()['id'];assert c.put('/api/admin/users/'+adminid,json={'role':'member','active':True},headers=h).status_code==400
 assert c.get('/api/admin/users?q='+address).json()['items'][0]['role']=='admin'
 assert c.get('/api/admin/users/'+ident+'/activity').status_code==200


def test_originals_exact_order_copy_download_and_db_guards(platform):
 app,c,h,cfg,_=platform;cat=c.get('/api/catalog').json();original=json.loads((ROOT/'private/catalog.json').read_text())
 assert len(cat['sources'])==11 and len(cat['blocks'])==169
 assert cat['blocks']==original['blocks']
 for block in original['blocks']:
  assert c.get('/api/vault/block/'+str(block['i'])).json()==block
 assert [x['id'] for x in cat['sources'][:9]]==[x['id'] for x in original['sources']]
 manifest=json.loads((ROOT/'source-integrity.json').read_text())
 for source in cat['sources']:
  response=c.get('/api/download/'+source['id']);assert response.status_code==200
  assert hashlib.sha256(response.content).hexdigest()==manifest[source['file']]
  assert response.content==(ROOT/'private/sources'/source['file']).read_bytes()
  document=c.get('/api/vault/document/'+source['id']).json();assert document['raw']==source['raw']
  if source['kind'] in ('md','csv','code'):
   assert document['raw']==response.content.decode('utf-8')
 assert c.get('/api/vault/integrity').json()['valid']
 assert c.get('/api/vault/search?q=SIKE').json()['total']>0
 visitor=TestClient(app);assert visitor.get('/api/download/brand').status_code==401
 assert visitor.get('/private/catalog.json').status_code==404
 assert c.put('/api/vault/block/0',headers=h,json={'raw':'bad'}).status_code in [404,405]
 with pytest.raises(Exception):
  with app.state.engine.begin() as connection:connection.execute(text("UPDATE original_blocks SET raw='changed' WHERE id=0"))
 with pytest.raises(Exception):
  with app.state.engine.begin() as connection:connection.execute(text('DELETE FROM original_documents'))
 if app.state.engine.dialect.name=='postgresql':
  with pytest.raises(Exception):
   with app.state.engine.begin() as connection:connection.execute(text('TRUNCATE original_blocks CASCADE'))
 assert c.get('/api/vault/block/0').json()['raw']==original['blocks'][0]['raw']


def test_restart_persistence_and_workspace_export(platform):
 app,c,h,cfg,_=platform
 p=c.post('/api/projects',headers=h,json={'title':'Survives a server restart','status':'Research','progress':35}).json()['id']
 # Independent app factory/engine + lifespan against the same persistent database, not in-memory state.
 with TestClient(create_app(cfg)) as restarted:
  restarted.cookies.update(c.cookies);data=restarted.get('/api/workspace');assert data.status_code==200
  assert any(x['id']==p and x['progress']==35 for x in data.json()['projects'])
  exported=restarted.get('/api/export');assert exported.status_code==200;assert any(x['id']==p for x in exported.json()['projects'])
 assert c.get('/healthz').json()['database']=='connected'


def test_settings_categories_pagination_and_registration_protection(platform):
 app,c,h,cfg,_=platform
 settings=c.get('/api/admin/settings').json();original=dict(settings);settings['registration_enabled']=False
 assert c.put('/api/admin/settings',json=settings,headers=h).status_code==200
 visitor=TestClient(app);assert visitor.post('/api/register',json={'email':'closed@example.com','password':'long-test-password'}).status_code==403
 c.put('/api/admin/settings',json=original,headers=h)
 category=c.post('/api/admin/categories',json={'name':'Temporary '+secrets.token_hex(3)},headers=h).json()['id']
 assert c.put('/api/admin/categories/'+category,json={'name':'Renamed '+secrets.token_hex(3)},headers=h).status_code==200
 assert c.delete('/api/admin/categories/'+category,headers=h).status_code==200
 assert visitor.get('/api/public/content?page=0').status_code==422
 assert visitor.post('/api/register',json={'email':'invalid','password':'long-password-123','role':'admin'}).status_code==422
 assert visitor.get('/api/public/settings').json()['registration_enabled']==original['registration_enabled']


def test_legacy_migration_preserves_records(platform,tmp_path):
 app,c,h,cfg,_=platform
 path=tmp_path/'old.sqlite3';db=sqlite3.connect(path);password=ph.hash('Long-legacy-password')
 db.executescript('CREATE TABLE users(id INTEGER PRIMARY KEY,email TEXT,password TEXT,created REAL);CREATE TABLE projects(id TEXT PRIMARY KEY,title TEXT,status TEXT,topic TEXT,publish_date TEXT,notes TEXT,created REAL,updated REAL);CREATE TABLE tasks(id TEXT PRIMARY KEY,title TEXT,done INTEGER,created REAL);CREATE TABLE pins(block INTEGER PRIMARY KEY);CREATE TABLE audit(id INTEGER,action TEXT,created REAL);')
 address='legacy-'+secrets.token_hex(4)+'@example.com';pid=secrets.token_hex(12);tid=secrets.token_hex(12)
 db.execute('INSERT INTO users VALUES(1,?,?,1)',(address,password));db.execute('INSERT INTO projects VALUES(?,?,?,?,?,?,?,?)',(pid,'Exact old project','Script','Original topic','2027-02-01','Original private notes, punctuation!',1,2));db.execute('INSERT INTO tasks VALUES(?,?,?,?)',(tid,'Exact old task',1,1));db.execute('INSERT INTO pins VALUES(0)');db.execute("INSERT INTO audit VALUES(1,'Old activity',1)");db.commit();db.close()
 report=import_legacy(app.state.engine,path);assert report['projects']==1
 import_legacy(app.state.engine,path)
 with app.state.factory() as s:
  owner=s.scalar(select(User).where(User.email==address));assert owner.role=='admin' and owner.password==password
  project=s.get(Project,pid);assert project.notes=='Original private notes, punctuation!' and project.user_id==owner.id
  assert s.get(Task,tid).done
  assert s.scalar(select(Bookmark).where(Bookmark.user_id==owner.id,Bookmark.block_id==0))
  assert len(s.scalars(select(Project).where(Project.id==pid)).all())==1
 backup=backup_sqlite(path,tmp_path/'verified.sqlite3');check=sqlite3.connect(backup);assert check.execute('PRAGMA integrity_check').fetchone()[0]=='ok';check.close()


def test_login_rate_limit_and_no_secret_leaks(platform):
 app,c,h,cfg,_=platform
 visitor=TestClient(app,client=('192.0.2.222',12345))
 for _ in range(10):assert visitor.post('/api/login',json={'email':'absent@example.com','password':'wrong'}).status_code==401
 assert visitor.post('/api/login',json={'email':'absent@example.com','password':'wrong'}).status_code==429
 public=visitor.get('/api/public/settings').text
 for secret in ['DATABASE_URL','SMTP_PASSWORD','setup_key','password','csrf']:assert secret not in public
 response=c.get('/api/me');assert 'password' not in response.json();assert response.headers['cache-control']=='no-store'


def test_production_configuration_fails_closed(tmp_path):
 with pytest.raises(RuntimeError):create_app(Config(data_dir=tmp_path,database_url='sqlite:///'+str(tmp_path/'x.sqlite3'),production=True))


def test_agenda_and_daily_reminder(platform):
 from datetime import datetime, timezone
 from reminders import KIGALI, DESTINATION, SUBJECT, queue_daily, run_daily, next_daily
 from models import AgendaItem,DailyReminder,Delivery,Notification
 app,c,h,cfg,_=platform
 from models import Attempt
 with app.state.factory.begin() as session:session.query(Attempt).delete()
 member,mh,_,_=register_member(app,cfg)
 body={'title':'Prepare release','description':'A concrete task','scheduled_at':'2040-01-05T09:00','deadline':'2040-01-05T12:00','priority':'high','status':'open','project_id':None,'notes':'private note','reminder_minutes':0}
 assert member.get('/api/admin/daily-reminder').status_code==403
 assert member.post('/api/admin/daily-reminder/test',headers=mh).status_code==403
 r=c.post('/api/agenda',json=body,headers=h);assert r.status_code==200,r.text;ident=r.json()['id']
 assert member.put('/api/agenda/'+ident,json=body,headers=mh).status_code==404
 assert not any(x['id']==ident for x in member.get('/api/agenda').json())
 bad=dict(body,scheduled_at='not a date');assert c.post('/api/agenda',json=bad,headers=h).status_code==400
 body['status']='in_progress';assert c.put('/api/agenda/'+ident,json=body,headers=h).status_code==200
 before=datetime(2040,1,5,3,59,tzinfo=timezone.utc);at_six=datetime(2040,1,5,4,0,tzinfo=timezone.utc)
 assert before.astimezone(KIGALI).hour==5 and at_six.astimezone(KIGALI).hour==6
 cfg.reminder_owner_email='admin@example.com'
 assert not queue_daily(app.state.engine,before,cfg.reminder_owner_email)
 assert queue_daily(app.state.engine,at_six,cfg.reminder_owner_email)
 assert not queue_daily(app.state.engine,at_six,cfg.reminder_owner_email)
 with app.state.factory() as s:
  record=s.get(DailyReminder,'2040-01-05');mail=s.get(Delivery,record.delivery_id)
  assert mail.recipient==DESTINATION and mail.subject==SUBJECT and 'Prepare release' in mail.body and '2040-01-05 09:00' in mail.body
  assert len(s.query(DailyReminder).filter_by(day='2040-01-05').all())==1
  owner=s.scalar(select(User).where(User.email=='admin@example.com'))
  notices=s.query(Notification).filter_by(user_id=owner.id,message='Daily work digest queued for 2040-01-05 (Africa/Kigali).').all()
  assert len(notices)==1
 assert not run_daily(app.state.engine,cfg,at_six)
 with app.state.factory() as s:
  assert s.get(Delivery,'sike-daily-2040-01-05').sent
  assert s.get(Delivery,'sike-daily-2040-01-05').attempts==1
 assert not run_daily(app.state.engine,cfg,at_six)
 with app.state.factory() as s:assert s.get(Delivery,'sike-daily-2040-01-05').attempts==1
 assert next_daily(before).hour==6
 body['status']='done';assert c.put('/api/agenda/'+ident,json=body,headers=h).json()['status']=='done'
 assert c.delete('/api/agenda/'+ident,headers=h).status_code==200


def test_daily_failure_and_safe_retry(platform,monkeypatch):
 from datetime import datetime,timezone
 from dataclasses import replace
 import mailer
 from reminders import run_daily
 from models import Delivery,DailyReminder
 app,c,h,cfg,_=platform
 config=replace(cfg,mail_backend='resend',resend_api_key='test-only',resend_from='Test <test@example.com>',reminder_owner_email='admin@example.com')
 calls=[]
 def failing(item,config):
  calls.append(item.id)
  raise RuntimeError('simulated failure')
 monkeypatch.setattr(mailer,'_send_resend',failing)
 when=datetime(2040,1,6,4,0,tzinfo=timezone.utc)
 with pytest.raises(RuntimeError):run_daily(app.state.engine,config,when)
 with app.state.factory() as s:
  record=s.get(DailyReminder,'2040-01-06');delivery=s.get(Delivery,record.delivery_id)
  assert not delivery.sent and delivery.attempts==1
 monkeypatch.setattr(mailer,'_send_resend',lambda item,config:calls.append(item.id))
 assert not run_daily(app.state.engine,config,when)
 assert not run_daily(app.state.engine,config,when)
 assert calls==['sike-daily-2040-01-06','sike-daily-2040-01-06']


def test_workspace_upload_validation_isolation_and_idempotency(platform,monkeypatch):
 import io
 from PIL import Image
 from models import Attempt,WorkspaceUpload,Delivery,Notification
 app,c,h,cfg,_=platform
 with app.state.factory.begin() as s:s.query(Attempt).delete()
 member,mh,_,_=register_member(app,cfg)
 visitor=TestClient(app)
 headers={**mh,'Content-Type':'text/plain','Idempotency-Key':'1234567890abcdef'}
 r=member.post('/api/uploads?filename=notes.txt',content=b'Exact private text',headers=headers);assert r.status_code==200,r.text
 ident=r.json()['id'];assert member.get('/api/uploads/'+ident+'/download').content==b'Exact private text'
 notice=next(n for n in member.get('/api/notifications').json() if n['message']=='File uploaded: notes.txt')
 assert notice['delivery']['status']=='processed_file' and notice['delivery']['id']=='upload-'+ident
 assert visitor.get('/api/uploads/'+ident+'/download').status_code==401
 assert c.get('/api/uploads/'+ident+'/download').status_code==200
 assert member.get('/api/uploads?scope=all').status_code==403
 with app.state.factory() as s:
  assert s.get(WorkspaceUpload,ident).content==b'Exact private text'
  assert s.get(Delivery,'upload-'+ident) is not None
  count=s.query(Notification).count()
 again=member.post('/api/uploads?filename=notes.txt',content=b'Exact private text',headers=headers)
 assert again.status_code==200 and again.json()['id']==ident
 with app.state.factory() as s:
  assert s.query(WorkspaceUpload).filter_by(id=ident).count()==1
  assert s.query(Notification).count()==count
 assert member.post('/api/uploads?filename=notes.txt',content=b'different',headers=headers).status_code==409
 for name,media,content in [('evil.exe','text/plain',b'abc'),('evil.exe.txt','text/plain',b'abc'),('image.png','image/png',b'not an image'),('hello.txt','text/plain',b'\x00bad'),('file.txt','image/png',b'hello')]:
  r=member.post('/api/uploads',params={'filename':name},content=content,headers={**mh,'Content-Type':media,'Idempotency-Key':secrets.token_hex(16)})
  assert r.status_code==400,(name,r.text)
 image=Image.new('RGB',(20,20),'red');out=io.BytesIO();image.save(out,format='PNG')
 r=member.post('/api/uploads?filename=picture.png',content=out.getvalue(),headers={**mh,'Content-Type':'image/png','Idempotency-Key':secrets.token_hex(16)})
 assert r.status_code==200,r.text
 assert member.get('/api/uploads/'+r.json()['id']+'/preview').headers['content-type']=='image/png'
 assert member.get('/api/uploads/'+ident+'/preview').status_code==404
 assert member.post('/api/uploads?filename=other.txt',content=b'hi',headers={'Content-Type':'text/plain','Idempotency-Key':secrets.token_hex(16)}).status_code==403
 import uploads
 monkeypatch.setattr(uploads,'MAX_USER',1)
 assert member.post('/api/uploads?filename=quota.txt',content=b'large',headers={**mh,'Content-Type':'text/plain','Idempotency-Key':secrets.token_hex(16)}).status_code==413


def test_daily_scheduler_execution_history(platform,monkeypatch):
 from datetime import datetime,timezone
 from dataclasses import replace
 from reminders import run_daily
 from models import SchedulerRun
 import mailer
 app,c,h,cfg,_=platform
 config=replace(cfg,mail_backend='resend',resend_api_key='test-only',resend_from='Test <test@example.com>',reminder_owner_email='admin@example.com')
 monkeypatch.setattr(mailer,'_send_resend',lambda item,config: (_ for _ in ()).throw(RuntimeError('secret must not be saved')))
 with pytest.raises(RuntimeError):run_daily(app.state.engine,config,datetime(2041,1,1,4,tzinfo=timezone.utc))
 monkeypatch.setattr(mailer,'_send_resend',lambda item,config:None)
 run_daily(app.state.engine,config,datetime(2041,1,1,4,tzinfo=timezone.utc))
 with app.state.factory() as s:
  runs=s.query(SchedulerRun).order_by(SchedulerRun.started).all()
  assert [r.status for r in runs[-2:]]==['failed','success']
  assert all(r.finished is not None for r in runs[-2:])
 response=c.get('/api/admin/daily-reminder');assert response.status_code==200
 assert response.json()['last_successful_execution'] is not None
 assert response.json()['executions'][0]['status']=='success'
 assert 'secret must not be saved' not in response.text


def test_notification_read_unread_account_isolation(platform):
 from models import Notification,Attempt
 app,c,h,cfg,_=platform
 with app.state.factory.begin() as s:
  s.query(Attempt).delete()
  owner=s.scalar(select(User).where(User.email=='admin@example.com'))
  n=Notification(user_id=owner.id,message='Private notification');s.add(n);s.flush();ident=n.id
 member,mh,_,_=register_member(app,cfg)
 assert member.post('/api/notifications/'+ident+'/read',headers=mh).status_code==404
 assert member.post('/api/notifications/'+ident+'/unread',headers=mh).status_code==404
 assert c.post('/api/notifications/'+ident+'/read',headers=h).status_code==200
 assert next(n for n in c.get('/api/notifications').json() if n['id']==ident)['read']
 assert c.post('/api/notifications/'+ident+'/unread',headers=h).status_code==200
 assert not next(n for n in c.get('/api/notifications').json() if n['id']==ident)['read']


def test_upload_retry_background_safety(platform,monkeypatch):
 from datetime import datetime,timezone,timedelta
 from dataclasses import replace
 import mailer
 from reminders import run_upload_retries
 from models import Delivery,SchedulerRun
 app,c,h,cfg,_=platform
 config=replace(cfg,mail_backend='resend',resend_api_key='test-only',resend_from='Test <test@example.com>')
 now=datetime.now(timezone.utc);recent='upload-retry-'+secrets.token_hex(12);old='upload-old-'+secrets.token_hex(12)
 with app.state.factory.begin() as s:
  s.add_all([Delivery(id=recent,recipient='private@example.com',subject='test',body='content',created=(now-timedelta(hours=1)).timestamp()),Delivery(id=old,recipient='private@example.com',subject='test',body='content',created=(now-timedelta(hours=21)).timestamp())])
 calls=[]
 def fail(item,config):
  calls.append(item.id);raise RuntimeError('simulated failure')
 monkeypatch.setattr(mailer,'_send_resend',fail)
 with pytest.raises(RuntimeError):run_upload_retries(app.state.engine,config,now)
 monkeypatch.setattr(mailer,'_send_resend',lambda item,config:calls.append(item.id))
 assert run_upload_retries(app.state.engine,config,now)>=1
 run_upload_retries(app.state.engine,config,now)
 assert calls.count(recent)==2 and old not in calls
 with app.state.factory() as s:
  assert s.get(Delivery,recent).sent and s.get(Delivery,recent).attempts==2
  assert not s.get(Delivery,old).sent and s.get(Delivery,old).attempts==0
  runs=s.query(SchedulerRun).filter_by(job='upload-retry').order_by(SchedulerRun.started).all()
  assert [x.status for x in runs[-3:]]==['failed','success','success']
 with pytest.raises(ValueError):run_upload_retries(app.state.engine,cfg,now)


def test_item_reminders_due_edit_cancel_and_isolation(platform,monkeypatch):
 from datetime import datetime,timezone
 from models import Attempt,ItemReminderHistory
 from item_reminders import run_item_reminders
 from dataclasses import replace
 import mailer
 app,c,h,cfg,_=platform
 config=replace(cfg,mail_backend='resend',resend_api_key='test-only',resend_from='Test <test@example.com>')
 calls=[];monkeypatch.setattr(mailer,'_send_resend',lambda item,config:calls.append((item.id,item.recipient)))
 with app.state.factory.begin() as s:s.query(Attempt).delete()
 member,mh,_,_=register_member(app,cfg)
 task={'title':'Member scheduled task','scheduled_at':'2098-03-10T09:00','deadline':'','reminder_minutes':30}
 ident=member.post('/api/tasks',json=task,headers=mh).json()['id']
 ag={'title':'Owner agenda','scheduled_at':'2098-03-10T09:00','reminder_minutes':30}
 r=c.post('/api/agenda',json=ag,headers=h);assert r.status_code==200,r.text
 agenda=r.json()['id']
 assert c.put('/api/tasks/'+ident,json=task,headers=h).status_code==404
 # 08:29 Kigali, then 08:30 Kigali
 assert run_item_reminders(app.state.engine,config,datetime(2098,3,10,6,29,tzinfo=timezone.utc))==0
 assert run_item_reminders(app.state.engine,config,datetime(2098,3,10,6,30,tzinfo=timezone.utc))==2
 assert run_item_reminders(app.state.engine,config,datetime(2098,3,10,6,31,tzinfo=timezone.utc))==0
 member_messages=[n['message'] for n in member.get('/api/notifications').json()]
 owner_messages=[n['message'] for n in c.get('/api/notifications').json()]
 assert any('Member scheduled task' in x for x in member_messages)
 assert not any('Member scheduled task' in x for x in owner_messages)
 # Change time, then complete before it becomes due.
 task['scheduled_at']='2098-03-10T10:00'
 assert member.put('/api/tasks/'+ident,json=task,headers=mh).status_code==200
 assert member.patch('/api/tasks/'+ident,headers=mh).status_code==200
 assert run_item_reminders(app.state.engine,config,datetime(2098,3,10,7,30,tzinfo=timezone.utc))==0
 # Reopen and change lead time; exactly one new occurrence is generated.
 assert member.patch('/api/tasks/'+ident,headers=mh).status_code==200
 task['reminder_minutes']=15
 assert member.put('/api/tasks/'+ident,json=task,headers=mh).status_code==200
 assert run_item_reminders(app.state.engine,config,datetime(2098,3,10,7,45,tzinfo=timezone.utc))==1
 assert run_item_reminders(app.state.engine,config,datetime(2098,3,10,7,46,tzinfo=timezone.utc))==0
 ag['scheduled_at']='2098-03-10T11:00';ag['status']='done'
 assert c.put('/api/agenda/'+agenda,json=ag,headers=h).status_code==200
 assert run_item_reminders(app.state.engine,config,datetime(2098,3,10,8,30,tzinfo=timezone.utc))==0
 with app.state.factory() as s:
  assert s.query(ItemReminderHistory).filter_by(item_id=ident).count()==2
 assert len(calls)==3


def test_item_email_retry_and_completion_suppression(platform,monkeypatch):
 from datetime import datetime,timezone
 from dataclasses import replace
 from models import Delivery,ItemReminderHistory
 from item_reminders import run_item_reminders
 import mailer
 app,c,h,cfg,_=platform
 config=replace(cfg,mail_backend='resend',resend_api_key='test-only',resend_from='Test <test@example.com>')
 when=datetime(2097,1,1,7,30,tzinfo=timezone.utc)
 calls=[]
 def fail(item,config):calls.append(item.id);raise RuntimeError('temporary')
 monkeypatch.setattr(mailer,'_send_resend',fail)
 task={'title':'Retry completion safety','scheduled_at':'2097-01-01T10:00','reminder_minutes':30}
 ident=c.post('/api/tasks',json=task,headers=h).json()['id']
 with pytest.raises(RuntimeError):run_item_reminders(app.state.engine,config,when)
 notice=next(x for x in c.get('/api/notifications').json() if 'Retry completion safety' in x['message'])
 assert notice['delivery']['status']=='failed' and notice['delivery']['attempts']==1
 assert c.patch('/api/tasks/'+ident,headers=h).status_code==200
 monkeypatch.setattr(mailer,'_send_resend',lambda item,config:calls.append(item.id))
 run_item_reminders(app.state.engine,config,when)
 notice=next(x for x in c.get('/api/notifications').json() if 'Retry completion safety' in x['message'])
 assert notice['delivery']['status']=='cancelled' and len(calls)==1
 # Generic mail flush is not allowed to bypass the reminder source-state check.
 mailer.flush_mail(app.state.factory,config,delivery_id=calls[0])
 with app.state.factory() as s:assert not s.get(Delivery,calls[0]).sent


def test_item_retry_and_deduplicated_provider_acceptance(platform,monkeypatch):
 from datetime import datetime,timezone,timedelta
 from dataclasses import replace
 from models import Delivery,ItemReminderHistory,SchedulerRun
 from item_reminders import run_item_reminders
 import mailer
 app,c,h,cfg,_=platform
 config=replace(cfg,mail_backend='resend',resend_api_key='test-only',resend_from='Test <test@example.com>')
 when=datetime(2096,4,2,7,30,tzinfo=timezone.utc);calls=[]
 task={'title':'Retry stable key','deadline':'2096-04-02T10:00','reminder_minutes':30}
 ident=c.post('/api/tasks',json=task,headers=h).json()['id']
 def failing(item,config):calls.append(item.id);raise RuntimeError('temporary')
 monkeypatch.setattr(mailer,'_send_resend',failing)
 with pytest.raises(RuntimeError):run_item_reminders(app.state.engine,config,when)
 monkeypatch.setattr(mailer,'_send_resend',lambda item,config:calls.append(item.id))
 assert run_item_reminders(app.state.engine,config,when+timedelta(minutes=1))==0
 assert run_item_reminders(app.state.engine,config,when+timedelta(minutes=2))==0
 assert len(calls)==2 and calls[0]==calls[1]
 with app.state.factory() as s:
  history=s.query(ItemReminderHistory).filter_by(item_id=ident).one();delivery=s.get(Delivery,history.delivery_id)
  assert delivery.sent and delivery.attempts==2
  runs=s.query(SchedulerRun).filter_by(job='item-reminders').order_by(SchedulerRun.started).all()
  assert [r.status for r in runs[-3:]]==['failed','success','success']
 notice=next(n for n in c.get('/api/notifications').json() if 'Retry stable key' in n['message'])
 assert notice['delivery']['status']=='provider_accepted'


def test_lease_allows_edits_during_provider_call_and_prevents_parallel_send(platform,monkeypatch):
 import threading
 from concurrent.futures import ThreadPoolExecutor
 from dataclasses import replace
 from datetime import datetime,timezone
 from models import Delivery
 from reminders import DESTINATION
 from item_reminders import run_item_reminders
 import mailer
 app,c,h,cfg,_=platform
 config=replace(cfg,mail_backend='resend',resend_api_key='test-only',resend_from='Test <test@example.com>')
 when=datetime(2093,4,2,7,30,tzinfo=timezone.utc)
 task={'title':'Concurrent completion lease','deadline':'2093-04-02T10:00','reminder_minutes':30}
 ident=c.post('/api/tasks',json=task,headers=h).json()['id']
 entered=threading.Event();release=threading.Event();calls=[]
 def slow(item,config):
  calls.append((item.id,item.recipient));entered.set();assert release.wait(10)
 monkeypatch.setattr(mailer,'_send_resend',slow)
 with ThreadPoolExecutor(max_workers=2) as pool:
  future=pool.submit(run_item_reminders,app.state.engine,config,when)
  try:
   assert entered.wait(10)
   # A slow external request must not hold the item editing lock.
   assert c.patch('/api/tasks/'+ident,headers=h).status_code==200
   other=pool.submit(run_item_reminders,app.state.engine,config,when)
   assert other.result(timeout=5)==0
  finally:release.set()
  future.result(timeout=10)
 assert len(calls)==1 and calls[0][1]==DESTINATION
 # An already started provider request cannot be recalled; report acceptance.
 with app.state.factory() as s:assert s.get(Delivery,calls[0][0]).sent


def test_notification_preference_is_account_scoped_and_suppresses_email(platform,monkeypatch):
 from dataclasses import replace
 from datetime import datetime,timezone
 from models import Attempt
 from item_reminders import run_item_reminders
 import mailer
 app,c,h,cfg,_=platform
 with app.state.factory.begin() as s:s.query(Attempt).delete()
 member,mh,address,_=register_member(app,cfg)
 assert member.get('/api/notification-preferences').json()['item_email'] is True
 assert member.put('/api/notification-preferences',json={'item_email':False},headers=mh).status_code==200
 assert c.get('/api/notification-preferences').json()['item_email'] is True
 config=replace(cfg,mail_backend='resend',resend_api_key='test-only',resend_from='Test <test@example.com>')
 when=datetime(2092,4,2,7,30,tzinfo=timezone.utc);calls=[]
 monkeypatch.setattr(mailer,'_send_resend',lambda item,config:calls.append((item.id,item.recipient)))
 task={'title':'Member opted out','deadline':'2092-04-02T10:00','reminder_minutes':30}
 member.post('/api/tasks',json=task,headers=mh)
 assert run_item_reminders(app.state.engine,config,when)==1 and not calls
 note=next(n for n in member.get('/api/notifications').json() if 'Member opted out' in n['message'])
 assert note['delivery']['status']=='muted'
 assert member.put('/api/notification-preferences',json={'item_email':True},headers=mh).status_code==200
 run_item_reminders(app.state.engine,config,when)
 assert len(calls)==1 and calls[0][1]==address


def test_interrupted_item_lease_expires_and_reuses_key(platform,monkeypatch):
 from datetime import datetime,timezone
 from dataclasses import replace
 from models import ItemReminderHistory,Delivery
 from item_reminders import run_item_reminders
 import mailer
 app,c,h,cfg,_=platform
 config=replace(cfg,mail_backend='resend',resend_api_key='test-only',resend_from='Test <test@example.com>')
 when=datetime(2091,4,2,7,30,tzinfo=timezone.utc)
 ident=c.post('/api/tasks',json={'title':'Interrupted item','deadline':'2091-04-02T10:00','reminder_minutes':30},headers=h).json()['id']
 calls=[]
 def interrupted(item,config):calls.append(item.id);raise KeyboardInterrupt()
 monkeypatch.setattr(mailer,'_send_resend',interrupted)
 with pytest.raises(KeyboardInterrupt):run_item_reminders(app.state.engine,config,when)
 monkeypatch.setattr(mailer,'_send_resend',lambda item,config:calls.append(item.id))
 assert run_item_reminders(app.state.engine,config,when)==0 and len(calls)==1
 with app.state.factory.begin() as s:
  history=s.query(ItemReminderHistory).filter_by(item_id=ident).one();assert history.lease_token
  history.lease_until=0
 assert run_item_reminders(app.state.engine,config,when)==0
 assert len(calls)==2 and calls[0]==calls[1]
 with app.state.factory() as s:
  history=s.query(ItemReminderHistory).filter_by(item_id=ident).one()
  assert s.get(Delivery,history.delivery_id).sent and history.lease_token is None


def test_admin_item_retry_authorization_and_stable_key(platform,monkeypatch):
 from datetime import datetime,timedelta
 from models import Attempt
 from item_reminders import run_item_reminders
 from reminders import KIGALI
 import mailer
 app,c,h,cfg,_=platform
 with app.state.factory.begin() as s:s.query(Attempt).delete()
 member,mh,_,_=register_member(app,cfg)
 monkeypatch.setattr(cfg,'mail_backend','resend')
 now=datetime.now(KIGALI).replace(second=0,microsecond=0)
 body={'title':'Admin retry security','deadline':(now+timedelta(minutes=30)).strftime('%Y-%m-%dT%H:%M'),'reminder_minutes':30}
 c.post('/api/tasks',json=body,headers=h);calls=[]
 def fail(item,config):calls.append(item.id);raise RuntimeError('temporary')
 monkeypatch.setattr(mailer,'_send_resend',fail)
 with pytest.raises(RuntimeError):run_item_reminders(app.state.engine,cfg,now)
 note=next(x for x in c.get('/api/notifications').json() if 'Admin retry security' in x['message'])
 delivery_id=note['delivery']['id']
 assert member.post('/api/admin/item-reminders/'+delivery_id+'/retry',headers=mh).status_code==403
 monkeypatch.setattr(mailer,'_send_resend',lambda item,config:calls.append(item.id))
 r=c.post('/api/admin/item-reminders/'+delivery_id+'/retry',headers=h);assert r.status_code==200,r.text
 assert calls==[delivery_id,delivery_id]
 assert c.post('/api/admin/item-reminders/'+delivery_id+'/retry',headers=h).status_code==409


def test_admin_studio_delivery_retry_is_scoped_and_time_limited(platform,monkeypatch):
 import time
 from models import Attempt,Delivery,Notification
 from reminders import DESTINATION
 import mailer
 app,c,h,cfg,_=platform
 with app.state.factory.begin() as s:s.query(Attempt).delete()
 member,mh,_,_=register_member(app,cfg)
 monkeypatch.setattr(cfg,'mail_backend','resend');calls=[]
 monkeypatch.setattr(mailer,'_send_resend',lambda item,config:calls.append(item.id))
 with app.state.factory.begin() as s:
  owner=s.scalar(select(User).where(User.email=='admin@example.com'))
  for suffix,created in [('fresh',time.time()-10),('old',time.time()-21*3600)]:
   d=Delivery(id='upload-retry-'+suffix,recipient=DESTINATION,subject='test',body='content',attempts=1,created=created)
   s.add(d);s.flush();s.add(Notification(user_id=owner.id,message='test '+suffix,delivery_id=d.id))
 assert member.post('/api/admin/studio-deliveries/upload-retry-fresh/retry',headers=mh).status_code==403
 assert c.post('/api/admin/studio-deliveries/upload-retry-old/retry',headers=h).status_code==409
 assert c.post('/api/admin/studio-deliveries/upload-retry-fresh/retry',headers=h).status_code==200
 assert calls==['upload-retry-fresh']
 assert c.post('/api/admin/studio-deliveries/upload-retry-fresh/retry',headers=h).status_code==409


def test_notification_type_preferences_preserve_required_studio_email(platform,monkeypatch):
 from datetime import datetime,timezone
 from dataclasses import replace
 from models import Attempt,Delivery,DailyReminder
 from reminders import DESTINATION,queue_daily
 from item_reminders import run_item_reminders
 import mailer
 app,c,h,cfg,_=platform
 with app.state.factory.begin() as s:s.query(Attempt).delete()
 member,mh,address,_=register_member(app,cfg)
 prefs={'upload_in_app':False,'daily_in_app':False,'agenda_email':False,'task_email':True}
 assert member.put('/api/notification-preferences',json=prefs,headers=mh).status_code==200
 assert member.get('/api/notification-preferences').json()['agenda_email'] is False
 r=member.post('/api/uploads?filename=private-pref.txt',content=b'ok',headers={**mh,'Content-Type':'text/plain','Idempotency-Key':secrets.token_hex(16)})
 assert r.status_code==200,r.text
 assert not any('private-pref.txt' in n['message'] for n in member.get('/api/notifications').json())
 with app.state.factory() as s:assert s.get(Delivery,'upload-'+r.json()['id']).recipient==DESTINATION
 before=c.get('/api/notification-preferences').json()
 assert c.put('/api/notification-preferences',json={'daily_in_app':False},headers=h).status_code==200
 try:
  when=datetime(2089,4,2,4,tzinfo=timezone.utc)
  assert queue_daily(app.state.engine,when,'admin@example.com')
  with app.state.factory() as s:assert s.get(Delivery,s.get(DailyReminder,'2089-04-02').delivery_id).recipient==DESTINATION
  assert not any('2089-04-02' in n['message'] for n in c.get('/api/notifications').json())
  config=replace(cfg,mail_backend='resend',resend_api_key='test-only',resend_from='Test <test@example.com>')
  calls=[];monkeypatch.setattr(mailer,'_send_resend',lambda item,config:calls.append((item.id,item.recipient)))
  member.post('/api/agenda',json={'title':'Private agenda mute','deadline':'2089-04-02T10:00','reminder_minutes':30},headers=mh)
  member.post('/api/tasks',json={'title':'Private task on','deadline':'2089-04-02T10:00','reminder_minutes':30},headers=mh)
  run_item_reminders(app.state.engine,config,datetime(2089,4,2,7,30,tzinfo=timezone.utc))
  assert len(calls)==1 and calls[0][1]==address
  notes=member.get('/api/notifications').json()
  assert next(n for n in notes if 'Private agenda mute' in n['message'])['delivery']['status']=='muted'
 finally:c.put('/api/notification-preferences',json=before,headers=h)


def test_delivery_attempt_history_and_legacy_are_scoped(platform,monkeypatch):
 from datetime import datetime,timezone
 from dataclasses import replace
 from models import Notification,Attempt,User
 from item_reminders import run_item_reminders
 import mailer
 app,c,h,cfg,_=platform
 with app.state.factory.begin() as s:
  s.query(Attempt).delete();owner=s.scalar(select(User).where(User.email=='admin@example.com'))
  n=Notification(user_id=owner.id,message='Legacy history');s.add(n);s.flush();legacy=n.id
 member,mh,_,_=register_member(app,cfg)
 assert member.get('/api/notifications/'+legacy+'/delivery-history').status_code==404
 data=c.get('/api/notifications/'+legacy+'/delivery-history').json()
 assert not data['available'] and not data['events'] and 'cannot be reconstructed' in data['reason']
 config=replace(cfg,mail_backend='resend',resend_api_key='test-only',resend_from='Test <test@example.com>')
 when=datetime(2088,4,2,7,30,tzinfo=timezone.utc)
 c.post('/api/tasks',json={'title':'Audited email','deadline':'2088-04-02T10:00','reminder_minutes':30},headers=h)
 monkeypatch.setattr(mailer,'_send_resend',lambda item,config:(_ for _ in ()).throw(RuntimeError('private failure text')))
 with pytest.raises(RuntimeError):run_item_reminders(app.state.engine,config,when)
 monkeypatch.setattr(mailer,'_send_resend',lambda item,config:None)
 run_item_reminders(app.state.engine,config,when)
 note=next(n for n in c.get('/api/notifications').json() if 'Audited email' in n['message'])
 response=c.get('/api/notifications/'+note['id']+'/delivery-history')
 events=response.json()['events']
 assert [x['status'] for x in reversed(events)]==['failed','provider_accepted']
 assert [x['attempt_number'] for x in reversed(events)]==[1,2]
 assert all(x['started'] and x['finished'] for x in events)
 assert 'private failure text' not in response.text
 assert member.get('/api/notifications/'+note['id']+'/delivery-history').status_code==404


def test_generic_delivery_failure_acceptance_history(platform,monkeypatch):
 import time
 from dataclasses import replace
 from models import Delivery,Notification
 import mailer
 app,c,h,cfg,_=platform
 config=replace(cfg,mail_backend='resend',resend_api_key='test-only',resend_from='Test <test@example.com>')
 ident='upload-audit-'+secrets.token_hex(8)
 with app.state.factory.begin() as s:
  owner=s.scalar(select(User).where(User.email=='admin@example.com'))
  d=Delivery(id=ident,recipient='private@example.com',subject='test',body='private',created=time.time());s.add(d);s.flush()
  n=Notification(user_id=owner.id,message='Upload audit',delivery_id=ident);s.add(n);s.flush();note=n.id
 monkeypatch.setattr(mailer,'_send_resend',lambda item,config:(_ for _ in ()).throw(RuntimeError('secret')))
 mailer.flush_mail(app.state.factory,config,ident)
 monkeypatch.setattr(mailer,'_send_resend',lambda item,config:None)
 mailer.flush_mail(app.state.factory,config,ident)
 data=c.get('/api/notifications/'+note+'/delivery-history').json()
 assert [x['status'] for x in reversed(data['events'])]==['failed','provider_accepted']
 assert [x['attempt_number'] for x in reversed(data['events'])]==[1,2]
 assert 'secret' not in str(data)


def test_generic_interruption_records_unknown_and_lease_prevents_duplicate(platform,monkeypatch):
 import time
 from dataclasses import replace
 from models import Delivery,DeliveryAttempt
 import mailer
 app,c,h,cfg,_=platform
 config=replace(cfg,mail_backend='resend',resend_api_key='test-only',resend_from='Test <test@example.com>')
 ident='upload-lease-'+secrets.token_hex(8);calls=[]
 with app.state.factory.begin() as s:s.add(Delivery(id=ident,recipient='private@example.com',subject='test',body='body'))
 def interrupted(item,config):calls.append(item.id);raise KeyboardInterrupt()
 monkeypatch.setattr(mailer,'_send_resend',interrupted)
 with pytest.raises(KeyboardInterrupt):mailer.flush_mail(app.state.factory,config,ident)
 with app.state.factory() as s:
  d=s.get(Delivery,ident);events=s.query(DeliveryAttempt).filter_by(delivery_id=ident).all()
  assert d.attempts==1 and d.lease_token and not d.sent
  assert len(events)==1 and events[0].status=='started' and events[0].finished is None
 monkeypatch.setattr(mailer,'_send_resend',lambda item,config:calls.append(item.id))
 mailer.flush_mail(app.state.factory,config,ident);assert len(calls)==1
 with app.state.factory.begin() as s:s.get(Delivery,ident).lease_until=time.time()-1
 mailer.flush_mail(app.state.factory,config,ident)
 assert calls==[ident,ident]
 with app.state.factory() as s:
  assert s.get(Delivery,ident).sent
  events=s.query(DeliveryAttempt).filter_by(delivery_id=ident).order_by(DeliveryAttempt.started).all()
  assert [e.status for e in events]==['started','provider_accepted']
