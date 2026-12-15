"""SIKE STUDIO platform. Existing FastAPI feature set extended for multi-user use."""
import json,time,secrets,hashlib,hmac,logging,re
from pathlib import Path
from urllib.parse import urlparse
from contextlib import asynccontextmanager
from datetime import date,datetime,timezone
from fastapi import FastAPI,Request,HTTPException,Depends,BackgroundTasks,Query
from fastapi.responses import FileResponse,JSONResponse,Response,RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel,ConfigDict,Field,EmailStr
from sqlalchemy import select,func,delete,or_,text,update
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError
from argon2 import PasswordHasher
from config import Config,ROOT
from database import engine_for,migrate,seed,verify_files,import_legacy
from models import *
from mailer import flush_mail
log=logging.getLogger('sike');ph=PasswordHasher();DUMMY_HASH=ph.hash(secrets.token_urlsafe(24))
STAGES=['Ideas','Research','Script','Production','Scheduled','Published']
def digest(v):return hashlib.sha256(v.encode()).hexdigest()
class Input(BaseModel):model_config=ConfigDict(extra='forbid')
class Credentials(Input):
 email:EmailStr
 password:str=Field(min_length=1,max_length=256)
 setup_key:str=Field(default='',max_length=200)
class Register(Credentials):display_name:str=Field(default='',max_length=120)
class EmailOnly(Input):email:EmailStr
class TokenInput(Input):token:str=Field(min_length=10,max_length=150)
class Reset(TokenInput):password:str=Field(min_length=12,max_length=256)
class ProjectInput(Input):
 title:str=Field(min_length=1,max_length=180)
 status:str='Ideas'
 topic:str=Field(default='',max_length=120)
 publish_date:str=Field(default='',max_length=10)
 notes:str=Field(default='',max_length=30000)
 progress:int=Field(default=0,ge=0,le=100)
 archived:bool=False
class TaskInput(Input):
 title:str=Field(min_length=1,max_length=300)
 done:bool=False
 scheduled_at:str=Field(default='',max_length=16)
 deadline:str=Field(default='',max_length=16)
 reminder_minutes:int=Field(default=30,ge=-1,le=10080)
class AgendaInput(Input):
 title:str=Field(min_length=1,max_length=300)
 description:str=Field(default='',max_length=5000)
 scheduled_at:str=Field(default='',max_length=16)
 deadline:str=Field(default='',max_length=16)
 priority:str='normal'
 status:str='open'
 project_id:str|None=None
 notes:str=Field(default='',max_length=5000)
 reminder_minutes:int=Field(default=30,ge=-1,le=10080)

class ContentInput(Input):
 kind:str
 title:str=Field(min_length=1,max_length=240)
 body:str=Field(max_length=100000)
 category_id:str|None=None
 status:str='draft'
 visibility:str='public'
class NotificationPreferencesInput(Input):
 item_email:bool|None=None
 upload_in_app:bool|None=None
 daily_in_app:bool|None=None
 agenda_email:bool|None=None
 task_email:bool|None=None
class CategoryInput(Input):name:str=Field(min_length=1,max_length=100)
class ProfileInput(Input):
 display_name:str=Field(max_length=120)
 bio:str=Field(max_length=2000)
class UserUpdate(Input):
 role:str
 active:bool
class PasswordInput(Input):
 current:str=Field(min_length=1,max_length=256)
 new:str=Field(min_length=12,max_length=256)
class SettingsInput(Input):
 registration_enabled:bool
 site_title:str=Field(min_length=1,max_length=100)
 studio_intro:str=Field(max_length=3000)
 brand_asset:str='sike-studio-red.png'

def create_app(config=None):
 cfg=config or Config.env();cfg.validate();engine=engine_for(cfg.database_url);Factory=sessionmaker(engine,expire_on_commit=False)
 @asynccontextmanager
 async def lifespan(app):
  migrate(engine);seed(engine)
  legacy=cfg.data_dir/'studio.sqlite3'
  if legacy.exists():import_legacy(engine,legacy)
  yield
  engine.dispose()
 app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
 app.state.config=cfg;app.state.engine=engine;app.state.factory=Factory
 keypath=cfg.data_dir/'.setup-key'
 if not keypath.exists():keypath.write_text(secrets.token_urlsafe(32));keypath.chmod(0o600)
 setup_key=cfg.setup_key or keypath.read_text().strip()
 def session_db():
  with Factory() as s:
   try:yield s;s.commit()
   except: s.rollback();raise
 def audit(s,u,action):s.add(Audit(user_id=u.id if isinstance(u,User) else u,action=action))
 def setting(s,key,default=None):
  item=s.get(Setting,key);return json.loads(item.value) if item else default
 def lock_admin(s):
  if engine.dialect.name=='postgresql':s.execute(text('SELECT pg_advisory_xact_lock(743982)'))
  else:s.execute(text('BEGIN IMMEDIATE'))
 def current(request:Request,s=Depends(session_db)):
  token=request.cookies.get('sike_session','');session=s.get(Session,digest(token));now=time.time()
  if not session or session.expires<now:raise HTTPException(401,'Please sign in')
  user=s.get(User,session.user_id)
  if not user or not user.active or not user.verified:raise HTTPException(403,'Account inactive or email not verified')
  if request.method not in ['GET','HEAD','OPTIONS']:
   if not hmac.compare_digest(request.headers.get('x-csrf-token','').encode(),session.csrf.encode()):raise HTTPException(403,'Invalid security token. Refresh and retry.')
  request.state.auth_session=session;return user
 def admin(user=Depends(current)):
  if user.role!='admin':raise HTTPException(403,'Administrator access required')
  return user
 def throttle(request,s,purpose,limit=10):
  ip=request.client.host if request.client else 'unknown';ident=digest(purpose+':'+ip);now=time.time();s.execute(delete(Attempt).where(Attempt.created<now-900))
  n=s.scalar(select(func.count()).select_from(Attempt).where(Attempt.identity==ident,Attempt.created>now-900))
  if n>=limit:raise HTTPException(429,'Too many attempts. Try again in 15 minutes.')
  s.add(Attempt(identity=ident));s.commit()
 def response_session(s,u):
  token=secrets.token_urlsafe(40);csrf=secrets.token_urlsafe(30);s.execute(delete(Session).where(Session.expires<time.time()));s.add(Session(token=digest(token),user_id=u.id,csrf=csrf,expires=time.time()+43200));s.commit()
  r=JSONResponse({'ok':True,'csrf':csrf,'role':u.role});r.set_cookie('sike_session',token,httponly=True,secure=cfg.cookie_secure,samesite='strict',max_age=43200,path='/');return r
 def email_token(s,u,purpose):
  s.execute(delete(Token).where(Token.user_id==u.id,Token.purpose==purpose));token=secrets.token_urlsafe(32);s.add(Token(digest=digest(token),user_id=u.id,purpose=purpose,expires=time.time()+(86400 if purpose=='verify' else 1800)))
  link=cfg.public_url+'/#'+('verify=' if purpose=='verify' else 'reset=')+token
  subject='Verify your Sike Studio account' if purpose=='verify' else 'Reset your Sike Studio password'
  s.add(Delivery(recipient=u.email,subject=subject,body=subject+'\n\n'+link+'\n\nIf you did not request this, ignore this message.'))
 def consume(s,token,purpose):
  t=s.scalar(select(Token).where(Token.digest==digest(token),Token.purpose==purpose,Token.expires>time.time()).with_for_update())
  if not t:raise HTTPException(400,'This link is invalid or expired. Request a new one.')
  u=s.get(User,t.user_id);removed=s.execute(delete(Token).where(Token.digest==t.digest)).rowcount
  if removed!=1:raise HTTPException(400,'This link has already been used.')
  return u
 def check_project(b):
  if not b.title.strip() or b.status not in STAGES:raise HTTPException(400,'Use a title and a valid production stage.')
  if b.publish_date:
   try:date.fromisoformat(b.publish_date)
   except ValueError:raise HTTPException(400,'Use a valid publishing date.')
 def project_record(s,ident,u):
  p=s.get(Project,ident)
  if not p or p.user_id!=u.id:raise HTTPException(404,'Project not found')
  return p
 def content_dict(c):return {k:getattr(c,k) for k in ['id','author_id','category_id','kind','title','body','status','visibility','created','updated']}
 def project_dict(p):return {k:getattr(p,k) for k in ['id','user_id','title','status','topic','publish_date','notes','progress','archived','created','updated']}
 def task_dict(t):return {k:getattr(t,k) for k in ['id','title','done','scheduled_at','deadline','reminder_minutes','created']}
 def block_dict(b):return {'i':b.id,'src':b.document_id,'kind':b.kind,'title':b.title,'parent':b.parent,'level':b.level,'words':b.words,'raw':b.raw}
 def document_dict(d,s,raw=True):
  x={'id':d.id,'file':d.filename,'label':d.label,'kind':d.kind,'position':d.position,'sha256':d.sha256,'count':s.scalar(select(func.count()).select_from(Block).where(Block.document_id==d.id))}
  if raw:x['raw']=d.raw
  return x
 @app.middleware('http')
 async def security(request,call_next):
  # Same-origin application. No wildcard CORS or browser-held service secrets.
  origin=request.headers.get('origin')
  if request.method not in ['GET','HEAD','OPTIONS'] and origin:
   expected=urlparse(cfg.public_url).netloc
   if origin not in [cfg.public_url] and (cfg.production or urlparse(origin).netloc!=request.headers.get('host')):return JSONResponse({'detail':'Cross-origin writes denied'},403)
  # Redirect browser document navigation only; never replay writes or protected API/download requests.
  host=request.headers.get('host','').lower()
  mode=request.headers.get('sec-fetch-mode','').lower()
  html_navigation=mode=='navigate' or (not mode and 'text/html' in request.headers.get('accept','').lower())
  path=request.scope.get('path','')
  if (cfg.render_host and host in (cfg.render_host,cfg.render_host+':443')
      and request.method in ('GET','HEAD') and html_navigation
      and path!='/healthz' and path!='/api' and not path.startswith('/api/')
      and path not in ('/sw.js','/canonical.js') and not path.startswith('/assets/')):
   raw_path=request.scope.get('raw_path',path.encode('utf-8')).decode('latin-1')
   query=request.scope.get('query_string',b'').decode('latin-1')
   target=cfg.public_url+raw_path+('?' + query if query else '')
   r=RedirectResponse(target,status_code=308,headers={'Cache-Control':'private, no-store'})
  else:
   try:r=await call_next(request)
   except Exception:
    log.exception('Unhandled application error (request body not logged)');r=JSONResponse({'detail':'An internal error occurred. Please retry.'},500)
  r.headers.update({'X-Content-Type-Options':'nosniff','Referrer-Policy':'same-origin','Permissions-Policy':'camera=(), microphone=(), geolocation=()','Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; base-uri 'self'; form-action 'self'"})
  if cfg.production:r.headers['Strict-Transport-Security']='max-age=31536000';r.headers['X-Frame-Options']='DENY';r.headers['Content-Security-Policy']+="; frame-ancestors 'none'"
  if request.url.path.startswith('/api/'):r.headers['Cache-Control']='no-store'
  return r
 @app.exception_handler(IntegrityError)
 async def integrity_error(request,exc):return JSONResponse({'detail':'This operation conflicts with an existing record.'},409)
 @app.exception_handler(RequestValidationError)
 async def validation_error(request,exc):return JSONResponse({'detail':'Invalid fields. Check required values, email format, lengths, and unsupported fields.'},422)
 @app.get('/')
 @app.get('/app')
 @app.get('/admin')
 def index():return FileResponse(ROOT/'public/index.html')
 @app.get('/canonical.js', include_in_schema=False)
 def canonical_script():
  # An older service worker can follow a redirect internally without changing the
  # browser URL. Check again before the rest of the application can initialize.
  if not cfg.render_host:return Response('',media_type='application/javascript',headers={'Cache-Control':'no-store'})
  script=('if(location.hostname.toLowerCase()==='+json.dumps(cfg.render_host)+')'
          '{window.stop();location.replace('+json.dumps(cfg.public_url)+'+location.pathname+location.search+location.hash);}')
  return Response(script,media_type='application/javascript',headers={'Cache-Control':'no-store'})
 @app.get('/sw.js', include_in_schema=False)
 def service_worker():return FileResponse(ROOT/'public/sw.js', media_type='application/javascript', headers={'Cache-Control':'no-cache'})
 app.mount('/assets',StaticFiles(directory=ROOT/'public/assets'),name='assets')
 @app.get('/healthz')
 def health():
  with engine.connect() as c:c.execute(text('SELECT 1'))
  return {'status':'ok','database':'connected'}
 @app.get('/api/status')
 def status(s=Depends(session_db)):return {'configured':bool(s.scalar(select(func.count()).select_from(User).where(User.role=='admin'))),'registration_enabled':setting(s,'registration_enabled',True),'mail_mode':cfg.mail_backend}
 @app.post('/api/setup')
 def setup(body:Credentials,request:Request,s=Depends(session_db)):
  throttle(request,s,'setup');lock_admin(s)
  if s.scalar(select(func.count()).select_from(User).where(User.role=='admin')) or setting(s,'bootstrap_complete',False):raise HTTPException(409,'Platform already configured')
  if not hmac.compare_digest(body.setup_key.encode(),setup_key.encode()):raise HTTPException(403,'Invalid setup key')
  if len(body.password)<12:raise HTTPException(400,'Use at least 12 password characters')
  u=User(email=str(body.email).lower(),password=ph.hash(body.password),role='admin',verified=True,active=True);s.add(u);s.flush();s.add(Profile(user_id=u.id,display_name='Studio administrator',bio=''));s.get(Setting,'bootstrap_complete').value='true';audit(s,u,'Administrator bootstrapped');return response_session(s,u)
 @app.post('/api/register')
 def register(body:Register,request:Request,bg:BackgroundTasks,s=Depends(session_db)):
  throttle(request,s,'register',5)
  if not setting(s,'registration_enabled',True):raise HTTPException(403,'Registration is currently closed')
  if len(body.password)<12:raise HTTPException(400,'Use at least 12 password characters')
  email=str(body.email).lower();existing=s.scalar(select(User).where(User.email==email))
  if not existing:
   u=User(email=email,password=ph.hash(body.password),role='member',verified=False,active=True);s.add(u);s.flush();s.add(Profile(user_id=u.id,display_name=body.display_name,bio=''));email_token(s,u,'verify');audit(s,u,'Account registered; verification requested');s.commit();bg.add_task(flush_mail,Factory,cfg)
  return {'ok':True,'message':'If your registration was accepted, verification instructions will be sent. Check your email.'}
 @app.post('/api/verify')
 def verify(body:TokenInput,request:Request,s=Depends(session_db)):
  throttle(request,s,'verify',15);u=consume(s,body.token,'verify');u.verified=True;u.updated=time.time();audit(s,u,'Email verified');s.add(Notification(user_id=u.id,message='Welcome to your Sike Studio workspace.'));return {'ok':True}
 @app.post('/api/resend-verification')
 def resend(body:EmailOnly,request:Request,bg:BackgroundTasks,s=Depends(session_db)):
  throttle(request,s,'resend',5);u=s.scalar(select(User).where(User.email==str(body.email).lower()))
  if u and not u.verified and u.active:email_token(s,u,'verify');s.commit();bg.add_task(flush_mail,Factory,cfg)
  return {'ok':True,'message':'If eligible, verification instructions will be sent.'}
 @app.post('/api/forgot-password')
 def forgot(body:EmailOnly,request:Request,bg:BackgroundTasks,s=Depends(session_db)):
  throttle(request,s,'forgot',5);u=s.scalar(select(User).where(User.email==str(body.email).lower()))
  if u and u.active and u.verified:email_token(s,u,'reset');audit(s,u,'Password recovery requested');s.commit();bg.add_task(flush_mail,Factory,cfg)
  return {'ok':True,'message':'If the account is eligible, password-reset instructions will be sent.'}
 @app.post('/api/reset-password')
 def reset(body:Reset,request:Request,s=Depends(session_db)):
  throttle(request,s,'reset',10);u=consume(s,body.token,'reset')
  if not u.active:raise HTTPException(403,'Account suspended')
  u.password=ph.hash(body.password);u.updated=time.time();s.execute(delete(Session).where(Session.user_id==u.id));audit(s,u,'Password reset; all sessions revoked');return {'ok':True}
 @app.post('/api/login')
 def login(body:Credentials,request:Request,s=Depends(session_db)):
  throttle(request,s,'login');u=s.scalar(select(User).where(User.email==str(body.email).lower()))
  try:ph.verify(u.password if u else DUMMY_HASH,body.password)
  except Exception:
   audit(s,u.id if u else None,'Failed login');s.commit();raise HTTPException(401,'Email or password is incorrect')
  if not u or not u.active:raise HTTPException(403,'Account suspended or unavailable')
  if not u.verified:raise HTTPException(403,'Verify your email before signing in')
  audit(s,u,'Signed in');return response_session(s,u)
 @app.get('/api/me')
 def me(request:Request,u=Depends(current),s=Depends(session_db)):
  p=s.get(Profile,u.id);return {'id':u.id,'email':u.email,'role':u.role,'verified':u.verified,'created':u.created,'csrf':request.state.auth_session.csrf,'display_name':p.display_name if p else '', 'bio':p.bio if p else ''}
 @app.put('/api/profile')
 def profile(body:ProfileInput,u=Depends(current),s=Depends(session_db)):
  p=s.get(Profile,u.id)
  if not p:p=Profile(user_id=u.id);s.add(p)
  p.display_name=body.display_name;p.bio=body.bio;u.updated=time.time();audit(s,u,'Profile updated');return {'ok':True}
 @app.post('/api/logout')
 def logout(request:Request,u=Depends(current),s=Depends(session_db)):
  s.delete(request.state.auth_session);audit(s,u,'Signed out');r=JSONResponse({'ok':True});r.delete_cookie('sike_session',path='/');return r
 @app.post('/api/account/password')
 @app.post('/api/admin/password')
 def password(body:PasswordInput,request:Request,u=Depends(current),s=Depends(session_db)):
  try:ph.verify(u.password,body.current)
  except:raise HTTPException(403,'Current password is incorrect')
  u.password=ph.hash(body.new);u.updated=time.time();s.execute(delete(Session).where(Session.user_id==u.id,Session.token!=request.state.auth_session.token));audit(s,u,'Password changed; other sessions revoked');return {'ok':True}
 @app.post('/api/account/revoke')
 @app.post('/api/admin/revoke')
 def revoke(request:Request,u=Depends(current),s=Depends(session_db)):
  s.execute(delete(Session).where(Session.user_id==u.id,Session.token!=request.state.auth_session.token));audit(s,u,'Other account sessions revoked');return {'ok':True}
 @app.get('/api/activity')
 def activity(page:int=Query(1,ge=1),u=Depends(current),s=Depends(session_db)):
  return {'items':[{'action':a.action,'created':a.created} for a in s.scalars(select(Audit).where(Audit.user_id==u.id).order_by(Audit.created.desc()).offset((page-1)*30).limit(30))]}
 def agenda_dict(item):
  return {k:getattr(item,k) for k in ['id','title','description','scheduled_at','deadline','priority','status','project_id','notes','reminder_minutes','created','updated']}
 def check_agenda(body,u,s):
  if not body.title.strip() or body.priority not in ('low','normal','high') or body.status not in ('open','in_progress','done','cancelled'):
   raise HTTPException(400,'Invalid agenda title, priority or status')
  validate_reminder_dates(body)
  if body.project_id:
   project=s.get(Project,body.project_id)
   if not project or project.user_id!=u.id:raise HTTPException(404,'Project not found')
 def validate_reminder_dates(body):
  for value in (body.scheduled_at,body.deadline):
   if value:
    try:
     parsed=datetime.strptime(value,'%Y-%m-%dT%H:%M')
     if parsed.strftime('%Y-%m-%dT%H:%M')!=value:raise ValueError()
    except ValueError:raise HTTPException(400,'Use local Kigali date and time in YYYY-MM-DDTHH:MM format')
 @app.get('/api/agenda')
 def list_agenda(u=Depends(current),s=Depends(session_db)):
  return [agenda_dict(x) for x in s.scalars(select(AgendaItem).where(AgendaItem.user_id==u.id).order_by(AgendaItem.created.desc()).limit(500))]
 @app.post('/api/agenda')
 def create_agenda(body:AgendaInput,u=Depends(current),s=Depends(session_db)):
  from item_reminders import lock_items
  lock_items(s);check_agenda(body,u,s);item=AgendaItem(user_id=u.id,**body.model_dump());s.add(item);s.flush();audit(s,u,'Agenda item created');return agenda_dict(item)
 @app.put('/api/agenda/{ident}')
 def update_agenda(ident:str,body:AgendaInput,u=Depends(current),s=Depends(session_db)):
  from item_reminders import lock_items
  lock_items(s);item=s.get(AgendaItem,ident)
  if not item or item.user_id!=u.id:raise HTTPException(404,'Agenda item not found')
  check_agenda(body,u,s)
  for k,v in body.model_dump().items():setattr(item,k,v)
  from item_reminders import cancel_invalid
  cancel_invalid(s,item,'agenda');item.updated=time.time();audit(s,u,'Agenda item updated');return agenda_dict(item)
 @app.delete('/api/agenda/{ident}')
 def delete_agenda(ident:str,u=Depends(current),s=Depends(session_db)):
  from item_reminders import lock_items
  lock_items(s);item=s.get(AgendaItem,ident)
  if not item or item.user_id!=u.id:raise HTTPException(404,'Agenda item not found')
  from item_reminders import cancel_invalid
  cancel_invalid(s,item,'agenda',deleted=True);s.delete(item);audit(s,u,'Agenda item removed');return {'ok':True}
 @app.get('/api/admin/daily-reminder')
 def reminder_status(u=Depends(admin),s=Depends(session_db)):
  from reminders import next_daily
  rows=s.execute(select(DailyReminder,Delivery).join(Delivery,DailyReminder.delivery_id==Delivery.id).order_by(DailyReminder.day.desc()).limit(30)).all()
  successful=next((r.day for r,d in rows if d.sent),None)
  runs=list(s.scalars(select(SchedulerRun).where(SchedulerRun.job=='daily-reminder').order_by(SchedulerRun.started.desc()).limit(20)))
  last_success=s.scalar(select(func.max(SchedulerRun.finished)).where(SchedulerRun.job=='daily-reminder',SchedulerRun.status=='success'))
  return {'scheduler_status':'unverified','last_successful_execution':last_success,'executions':[{'started':r.started,'finished':r.finished,'status':r.status} for r in runs],'mail_mode':cfg.mail_backend,'timezone':'Africa/Kigali','next_scheduled':next_daily().isoformat(),'last_successful_day':successful,'history':[{'day':r.day,'sent':d.sent,'attempts':d.attempts,'created':d.created} for r,d in rows]}
 @app.post('/api/admin/daily-reminder/test')
 def test_reminder(bg:BackgroundTasks,u=Depends(admin),s=Depends(session_db)):
  from reminders import DESTINATION,SUBJECT,KIGALI,reminder_text
  s.add(Delivery(recipient=DESTINATION,subject='[TEST] '+SUBJECT,body=reminder_text(s,datetime.now(KIGALI),u.id)))
  audit(s,u,'Daily reminder test queued');s.commit();bg.add_task(flush_mail,Factory,cfg);return {'ok':True,'message':'Test queued; delivery depends on the configured mail service.'}
 def upload_dict(item):
  return {'id':item.id,'filename':item.filename,'media_type':item.media_type,'size':item.size,'created':item.created,'project_id':item.project_id,'user_id':item.user_id}
 def upload_for_user(ident,u,s):
  item=s.get(WorkspaceUpload,ident)
  if not item or (item.user_id!=u.id and u.role!='admin'):raise HTTPException(404,'Upload not found')
  return item
 @app.get('/api/uploads')
 def list_uploads(scope:str='',u=Depends(current),s=Depends(session_db)):
  if scope not in ('','all'):raise HTTPException(400,'Invalid scope')
  if scope=='all' and u.role!='admin':raise HTTPException(403,'Administrator access required')
  query=select(WorkspaceUpload)
  if scope!='all':query=query.where(WorkspaceUpload.user_id==u.id)
  return {'items':[upload_dict(x) for x in s.scalars(query.order_by(WorkspaceUpload.created.desc()).limit(200))]}
 @app.post('/api/uploads')
 async def upload_file(request:Request,bg:BackgroundTasks,filename:str=Query(...,max_length=180),project_id:str='',u=Depends(current),s=Depends(session_db)):
  from uploads import validate_upload,MAX_FILE,MAX_USER
  from reminders import DESTINATION
  key=request.headers.get('idempotency-key','')
  if not re.fullmatch(r'[A-Za-z0-9_-]{16,80}',key):raise HTTPException(400,'A valid idempotency key is required')
  try:length=int(request.headers.get('content-length','0'))
  except ValueError:raise HTTPException(400,'Invalid content length')
  if length<0 or length>MAX_FILE:raise HTTPException(413,'File exceeds 5 MiB')
  content=bytearray()
  async for chunk in request.stream():
   content.extend(chunk)
   if len(content)>MAX_FILE:raise HTTPException(413,'File exceeds 5 MiB')
  content=bytes(content)
  try:name,media=validate_upload(filename,request.headers.get('content-type','').lower(),content)
  except ValueError as exc:raise HTTPException(400,str(exc))
  if project_id:
   project=s.get(Project,project_id)
   if not project or project.user_id!=u.id:raise HTTPException(404,'Project not found')
  else:project=None
  if engine.dialect.name=='postgresql':s.execute(select(User.id).where(User.id==u.id).with_for_update()).first()
  else:s.execute(text('BEGIN IMMEDIATE'))
  digest_value=digest_bytes(content)
  existing=s.scalar(select(WorkspaceUpload).where(WorkspaceUpload.user_id==u.id,WorkspaceUpload.request_key==key))
  if existing:
   if (existing.sha256,existing.filename,existing.media_type,existing.project_id)!=(digest_value,name,media,project_id or None):raise HTTPException(409,'Idempotency key already used for a different upload')
   return upload_dict(existing)
  used=s.scalar(select(func.coalesce(func.sum(WorkspaceUpload.size),0)).where(WorkspaceUpload.user_id==u.id))
  if used+len(content)>MAX_USER:raise HTTPException(413,'Workspace storage quota exceeded')
  item=WorkspaceUpload(user_id=u.id,project_id=project_id or None,filename=name,media_type=media,size=len(content),sha256=digest_value,content=content,request_key=key)
  s.add(item);s.flush()
  message='File uploaded: '+name
  recipients=set(s.scalars(select(User.id).where(User.role=='admin',User.active==True,User.verified==True)));recipients.add(u.id)
  link=cfg.public_url+'/?upload='+item.id+'#files'
  body='A file was uploaded.\n\nFile: '+name+'\nType: '+media+'\nTime (UTC): '+datetime.fromtimestamp(item.created,timezone.utc).isoformat()+'\nUploader: '+u.email+'\nProject: '+(project.title if project else 'None')+'\n\nSign in to view: '+link+'\n'
  delivery_id='upload-'+item.id
  s.add(Delivery(id=delivery_id,recipient=DESTINATION,subject='SIKE STUDIO: file uploaded',body=body));s.flush()
  for ident in recipients:
   pref=s.get(NotificationPreference,ident)
   if not pref or pref.upload_in_app:s.add(Notification(user_id=ident,message=message,delivery_id=delivery_id))
  audit(s,u,'Workspace file uploaded');s.commit()
  bg.add_task(flush_mail,Factory,cfg,delivery_id)
  return upload_dict(item)
 @app.get('/api/uploads/{ident}/download')
 def download_upload(ident:str,u=Depends(current),s=Depends(session_db)):
  from urllib.parse import quote
  item=upload_for_user(ident,u,s)
  if digest_bytes(item.content)!=item.sha256:raise HTTPException(503,'Upload integrity check failed')
  return Response(item.content,media_type='application/octet-stream',headers={'Content-Disposition':"attachment; filename*=UTF-8''"+quote(item.filename),'Cache-Control':'no-store'})
 @app.get('/api/uploads/{ident}/preview')
 def preview_upload(ident:str,u=Depends(current),s=Depends(session_db)):
  from uploads import safe_preview
  item=upload_for_user(ident,u,s)
  if item.media_type not in ('image/png','image/jpeg'):raise HTTPException(404,'Preview not available')
  if digest_bytes(item.content)!=item.sha256:raise HTTPException(503,'Upload integrity check failed')
  try:preview=safe_preview(item.content)
  except Exception:raise HTTPException(422,'Preview unavailable')
  return Response(preview,media_type='image/png',headers={'Content-Disposition':'inline; filename="preview.png"','Cache-Control':'no-store'})
 @app.get('/api/notification-preferences')
 def notification_preferences(u=Depends(current),s=Depends(session_db)):
  pref=s.get(NotificationPreference,u.id);return {key:getattr(pref,key) if pref else True for key in ('item_email','upload_in_app','daily_in_app','agenda_email','task_email')}
 @app.put('/api/notification-preferences')
 def update_notification_preferences(body:NotificationPreferencesInput,u=Depends(current),s=Depends(session_db)):
  from item_reminders import lock_items
  lock_items(s);pref=s.get(NotificationPreference,u.id)
  if not pref:pref=NotificationPreference(user_id=u.id);s.add(pref)
  values=body.model_dump(exclude_none=True)
  if 'item_email' in values:pref.item_email=values['item_email'];pref.agenda_email=values['item_email'];pref.task_email=values['item_email']
  for key in ('upload_in_app','daily_in_app','agenda_email','task_email'):
   if key in values:setattr(pref,key,values[key])
  return {key:getattr(pref,key) for key in ('item_email','upload_in_app','daily_in_app','agenda_email','task_email')}
 @app.get('/api/notifications')
 def notifications(page:int=Query(1,ge=1,le=10000),u=Depends(current),s=Depends(session_db)):
  result=[]
  for n in s.scalars(select(Notification).where(Notification.user_id==u.id).order_by(Notification.created.desc()).offset((page-1)*30).limit(30)):
   history=s.scalar(select(ItemReminderHistory).where(ItemReminderHistory.notification_id==n.id,ItemReminderHistory.user_id==u.id))
   delivery=s.get(Delivery,history.delivery_id if history else n.delivery_id) if (history or n.delivery_id) else None
   state=None
   if delivery and history:
    source=s.get(AgendaItem if history.item_type=='agenda' else Task,history.item_id)
    active=bool(not history.cancelled and source and source.user_id==u.id and (source.status in ('open','in_progress') if history.item_type=='agenda' else not source.done) and source.reminder_minutes==history.reminder_minutes and getattr(source,'scheduled_at' if history.event_type=='scheduled' else 'deadline')==history.event_at)
    from item_reminders import recipient_for
    pref=s.get(NotificationPreference,u.id)
    status=('provider_accepted' if delivery.sent else ('cancelled_or_in_flight' if not active and history.lease_token else ('cancelled' if not active else ('in_flight' if history.lease_token else ('review_required' if delivery.recipient!=recipient_for(u) else ('muted' if pref and not getattr(pref,history.item_type+'_email') else ('failed' if delivery.attempts else 'queued')))))))
    state={'status':status,'attempts':delivery.attempts,'id':delivery.id,'retryable':bool(u.role=='admin' and cfg.mail_backend=='resend' and status=='failed' and delivery.attempts<10 and delivery.created>=time.time()-20*3600),'kind':'item'}
   elif delivery:
    status=('provider_accepted' if delivery.processed_backend=='resend' else 'processed_'+delivery.processed_backend if delivery.sent and delivery.processed_backend else 'processed_unverified' if delivery.sent else 'in_flight' if delivery.lease_until and delivery.lease_until>time.time() else 'failed' if delivery.attempts else 'queued')
    from reminders import KIGALI
    eligible_kind=delivery.id.startswith('upload-') or delivery.id=='sike-daily-'+datetime.now(KIGALI).date().isoformat()
    state={'status':status,'attempts':delivery.attempts,'id':delivery.id,'retryable':bool(u.role=='admin' and cfg.mail_backend=='resend' and status=='failed' and delivery.attempts<10 and delivery.created>=time.time()-20*3600 and eligible_kind),'kind':'other'}
   result.append({'id':n.id,'message':n.message,'read':n.read,'created':n.created,'delivery':state})
  return result
 @app.get('/api/notifications/{ident}/delivery-history')
 def notification_delivery_history(ident:str,u=Depends(current),s=Depends(session_db)):
  note=s.get(Notification,ident)
  if not note or note.user_id!=u.id:raise HTTPException(404,'Notification not found')
  if not note.delivery_id:
   return {'available':False,'reason':'No delivery link was recorded for this notification; past delivery cannot be reconstructed.','events':[]}
  events=s.scalars(select(DeliveryAttempt).where(DeliveryAttempt.delivery_id==note.delivery_id).order_by(DeliveryAttempt.started.desc()).limit(100))
  rows=[{'started':x.started,'finished':x.finished,'status':x.status,'backend':x.backend,'attempt_number':x.attempt_number} for x in events]
  return {'available':bool(rows),'reason':None if rows else 'No per-attempt history was recorded; past delivery cannot be reconstructed.','events':rows}
 @app.post('/api/admin/studio-deliveries/{ident}/retry')
 def retry_studio_delivery(ident:str,bg:BackgroundTasks,u=Depends(admin),s=Depends(session_db)):
  # The caller must have their own linked notification; no cross-account lookup.
  note=s.scalar(select(Notification).where(Notification.user_id==u.id,Notification.delivery_id==ident))
  from reminders import KIGALI,DESTINATION
  if not note or not (ident.startswith('upload-') or ident=='sike-daily-'+datetime.now(KIGALI).date().isoformat()):raise HTTPException(404,'Studio notification not found')
  delivery=s.get(Delivery,ident);now=time.time()
  if (cfg.mail_backend!='resend' or not delivery or delivery.recipient!=DESTINATION or delivery.sent or not 1<=delivery.attempts<10 or
      delivery.created<now-20*3600 or delivery.created>now or (delivery.lease_until and delivery.lease_until>now)):
   raise HTTPException(409,'Delivery is not eligible for safe retry')
  audit(s,u,'Studio notification retry requested');s.commit()
  bg.add_task(flush_mail,Factory,cfg,ident)
  return {'ok':True,'message':'Retry requested; provider acceptance is not inbox delivery.'}
 @app.post('/api/admin/item-reminders/{ident}/retry')
 def retry_item_notification(ident:str,bg:BackgroundTasks,u=Depends(admin),s=Depends(session_db)):
  from item_reminders import lock_items,eligible,run_item_reminders
  lock_items(s)
  history=s.scalar(select(ItemReminderHistory).where(ItemReminderHistory.delivery_id==ident,ItemReminderHistory.user_id==u.id))
  if not history:raise HTTPException(404,'Reminder not found')
  delivery=s.get(Delivery,ident)
  if (cfg.mail_backend!='resend' or not delivery or delivery.sent or history.cancelled or
      delivery.attempts<1 or delivery.attempts>=10 or delivery.created<time.time()-20*3600 or
      (history.lease_until and history.lease_until>time.time()) or not eligible(s,history,delivery)):
   raise HTTPException(409,'Reminder is not eligible for safe retry')
  audit(s,u,'Item reminder retry requested');s.commit()
  bg.add_task(run_item_reminders,engine,cfg,None,ident)
  return {'ok':True,'message':'Retry requested; check delivery status. Provider acceptance is not inbox delivery.'}
 @app.post('/api/notifications/{ident}/read')
 def read_notification(ident:str,u=Depends(current),s=Depends(session_db)):
  n=s.get(Notification,ident)
  if not n or n.user_id!=u.id:raise HTTPException(404,'Notification not found')
  n.read=True;return {'ok':True}
 @app.post('/api/notifications/{ident}/unread')
 def unread_notification(ident:str,u=Depends(current),s=Depends(session_db)):
  n=s.get(Notification,ident)
  if not n or n.user_id!=u.id:raise HTTPException(404,'Notification not found')
  n.read=False;return {'ok':True}
 # ORIGINAL SOURCE VAULT: no editing or deletion endpoints exist. Reads are admin-only.
 @app.get('/api/catalog')
 def catalog(u=Depends(admin),s=Depends(session_db)):
  return {'sources':[document_dict(d,s) for d in s.scalars(select(Document).order_by(Document.position))], 'blocks':[block_dict(b) for b in s.scalars(select(Block).order_by(Block.id))]}
 @app.get('/api/vault/search')
 def search_vault(q:str=Query('',max_length=200),source:str='',page:int=Query(1,ge=1),u=Depends(admin),s=Depends(session_db)):
  stmt=select(Block)
  if source:stmt=stmt.where(Block.document_id==source)
  for term in q.split():stmt=stmt.where(or_(Block.title.ilike('%'+term+'%',escape='\\'),Block.raw.ilike('%'+term+'%',escape='\\')))
  total=s.scalar(select(func.count()).select_from(stmt.subquery()));items=s.scalars(stmt.order_by(Block.id).offset((page-1)*24).limit(24));return {'items':[block_dict(b) for b in items],'total':total,'page':page}
 @app.get('/api/vault/document/{ident}')
 def vault_document(ident:str,u=Depends(admin),s=Depends(session_db)):
  d=s.get(Document,ident)
  if not d:raise HTTPException(404,'Original document not found')
  return document_dict(d,s)
 @app.get('/api/vault/preview/{ident}')
 def vault_preview(ident:str,u=Depends(admin),s=Depends(session_db)):
  d=s.get(Document,ident)
  if not d or d.kind!='image':raise HTTPException(404,'Image asset not found')
  if digest_bytes(d.bytes)!=d.sha256:raise HTTPException(503,'Vault integrity check failed')
  return Response(d.bytes,media_type='image/png')
 @app.get('/api/vault/block/{ident}')
 def get_block(ident:int,u=Depends(admin),s=Depends(session_db)):
  b=s.get(Block,ident)
  if not b:raise HTTPException(404,'Original block not found')
  return block_dict(b)
 @app.get('/api/vault/integrity')
 def vault_integrity(u=Depends(admin),s=Depends(session_db)):
  results=[{'file':d.filename,'sha256':d.sha256,'valid':digest_bytes(d.bytes)==d.sha256} for d in s.scalars(select(Document).order_by(Document.position))]
  return {'valid':all(d['valid'] for d in results),'documents':results}
 @app.get('/api/download/{source}')
 def download(source:str,u=Depends(admin),s=Depends(session_db)):
  d=s.get(Document,source)
  if not d:raise HTTPException(404,'Original document not found')
  if digest_bytes(d.bytes)!=d.sha256:raise HTTPException(503,'Vault integrity check failed. Download blocked.')
  from urllib.parse import quote
  audit(s,u,'Downloaded original: '+d.filename)
  return Response(d.bytes,media_type='application/octet-stream',headers={'Content-Disposition':"attachment; filename*=UTF-8''"+quote(d.filename)})
 @app.get('/api/workspace')
 def workspace(u=Depends(current),s=Depends(session_db)):
  return {'projects':[project_dict(p) for p in s.scalars(select(Project).where(Project.user_id==u.id).order_by(Project.updated.desc()))],'tasks':[task_dict(t) for t in s.scalars(select(Task).where(Task.user_id==u.id).order_by(Task.created.desc()))],'pins':list(s.scalars(select(Bookmark.block_id).where(Bookmark.user_id==u.id,Bookmark.block_id!=None))) if u.role=='admin' else [],'content_bookmarks':list(s.scalars(select(Bookmark.content_id).where(Bookmark.user_id==u.id,Bookmark.content_id!=None)))}
 @app.get('/api/projects')
 def projects(q:str=Query('',max_length=200),stage:str='',archived:bool=False,page:int=Query(1,ge=1),u=Depends(current),s=Depends(session_db)):
  stmt=select(Project).where(Project.user_id==u.id,Project.archived==archived)
  if q:stmt=stmt.where(Project.title.ilike('%'+q+'%'))
  if stage:stmt=stmt.where(Project.status==stage)
  return {'items':[project_dict(p) for p in s.scalars(stmt.order_by(Project.updated.desc()).offset((page-1)*30).limit(30))],'total':s.scalar(select(func.count()).select_from(stmt.subquery()))}
 @app.post('/api/projects')
 def add_project(body:ProjectInput,u=Depends(current),s=Depends(session_db)):
  check_project(body);p=Project(user_id=u.id,**body.model_dump());s.add(p);s.flush();audit(s,u,'Project created: '+body.title);return {'id':p.id}
 @app.put('/api/projects/{ident}')
 def edit_project(ident:str,body:ProjectInput,u=Depends(current),s=Depends(session_db)):
  check_project(body);p=project_record(s,ident,u)
  for key,value in body.model_dump().items():setattr(p,key,value)
  p.updated=time.time();audit(s,u,'Project updated: '+body.title);return {'ok':True}
 @app.delete('/api/projects/{ident}')
 def delete_project(ident:str,u=Depends(current),s=Depends(session_db)):
  p=project_record(s,ident,u);audit(s,u,'Project deleted: '+p.title);s.delete(p);return {'ok':True}
 @app.post('/api/tasks')
 def task(body:TaskInput,u=Depends(current),s=Depends(session_db)):
  from item_reminders import lock_items
  lock_items(s)
  if not body.title.strip():raise HTTPException(400,'Task cannot be blank')
  validate_reminder_dates(body);t=Task(user_id=u.id,**body.model_dump());s.add(t);s.flush();audit(s,u,'Task created');return {'ok':True,'id':t.id}
 @app.put('/api/tasks/{ident}')
 def edit_task(ident:str,body:TaskInput,u=Depends(current),s=Depends(session_db)):
  from item_reminders import lock_items
  lock_items(s);t=s.get(Task,ident)
  if not t or t.user_id!=u.id:raise HTTPException(404,'Task not found')
  if not body.title.strip():raise HTTPException(400,'Task cannot be blank')
  validate_reminder_dates(body)
  for key,value in body.model_dump().items():setattr(t,key,value)
  from item_reminders import cancel_invalid
  cancel_invalid(s,t,'task');return {'ok':True}
 @app.patch('/api/tasks/{ident}')
 def toggle_task(ident:str,u=Depends(current),s=Depends(session_db)):
  from item_reminders import lock_items
  lock_items(s);t=s.get(Task,ident)
  if not t or t.user_id!=u.id:raise HTTPException(404,'Task not found')
  t.done=not t.done
  from item_reminders import cancel_invalid
  cancel_invalid(s,t,'task');return {'ok':True}
 @app.delete('/api/tasks/{ident}')
 def delete_task(ident:str,u=Depends(current),s=Depends(session_db)):
  from item_reminders import lock_items
  lock_items(s);t=s.get(Task,ident)
  if not t or t.user_id!=u.id:raise HTTPException(404,'Task not found')
  from item_reminders import cancel_invalid
  cancel_invalid(s,t,'task',deleted=True);s.delete(t);return {'ok':True}
 @app.post('/api/pins/{ident}')
 def pin_block(ident:int,u=Depends(admin),s=Depends(session_db)):
  if not s.get(Block,ident):raise HTTPException(404,'Original block not found')
  b=s.scalar(select(Bookmark).where(Bookmark.user_id==u.id,Bookmark.block_id==ident))
  if b:s.delete(b)
  else:s.add(Bookmark(user_id=u.id,block_id=ident))
  return {'ok':True}
 @app.get('/api/categories')
 def categories(s=Depends(session_db)):return [{'id':c.id,'name':c.name} for c in s.scalars(select(Category).order_by(Category.name))]
 @app.post('/api/admin/categories')
 def add_category(body:CategoryInput,u=Depends(admin),s=Depends(session_db)):
  name=body.name.strip()
  if not name:raise HTTPException(400,'Category name required')
  c=Category(name=name);s.add(c);s.flush();audit(s,u,'Category created: '+name);return {'id':c.id}
 @app.put('/api/admin/categories/{ident}')
 def rename_category(ident:str,body:CategoryInput,u=Depends(admin),s=Depends(session_db)):
  c=s.get(Category,ident)
  if not c:raise HTTPException(404,'Category not found')
  if not body.name.strip():raise HTTPException(400,'Name required')
  c.name=body.name.strip();audit(s,u,'Category renamed');return {'ok':True}
 @app.delete('/api/admin/categories/{ident}')
 def delete_category(ident:str,u=Depends(admin),s=Depends(session_db)):
  c=s.get(Category,ident)
  if not c:raise HTTPException(404,'Category not found')
  s.execute(update(Content).where(Content.category_id==ident).values(category_id=None));s.delete(c);audit(s,u,'Category deleted; content retained uncategorized');return {'ok':True}
 def content_list(s,public,kind,q,category,status,page):
  stmt=select(Content)
  if public:stmt=stmt.where(Content.status=='published',Content.visibility=='public')
  elif status:stmt=stmt.where(Content.status==status)
  if kind:stmt=stmt.where(Content.kind==kind)
  if category:stmt=stmt.where(Content.category_id==category)
  for term in q.split():stmt=stmt.where(or_(Content.title.ilike('%'+term+'%'),Content.body.ilike('%'+term+'%')))
  return {'items':[content_dict(c) for c in s.scalars(stmt.order_by(Content.updated.desc()).offset((page-1)*12).limit(12))],'total':s.scalar(select(func.count()).select_from(stmt.subquery())),'page':page,'page_size':12}
 @app.get('/api/public/settings')
 def public_settings(s=Depends(session_db)):return {k:setting(s,k) for k in ['site_title','studio_intro','brand_asset','registration_enabled']}
 @app.get('/api/public/content')
 def public_content(kind:str='',q:str=Query('',max_length=200),category:str='',page:int=Query(1,ge=1),s=Depends(session_db)):return content_list(s,True,kind,q,category,'',page)
 @app.get('/api/public/content/{ident}')
 def public_detail(ident:str,s=Depends(session_db)):
  c=s.get(Content,ident)
  if not c or c.status!='published' or c.visibility!='public':raise HTTPException(404,'Content not found')
  return content_dict(c)
 @app.get('/api/admin/content')
 def admin_content(kind:str='',q:str=Query('',max_length=200),category:str='',status:str='',page:int=Query(1,ge=1),u=Depends(admin),s=Depends(session_db)):return content_list(s,False,kind,q,category,status,page)
 def validate_content(s,body):
  if body.kind not in ['idea','prompt','announcement','project']:raise HTTPException(400,'Invalid content type')
  if body.status not in ['draft','published','archived'] or body.visibility not in ['public','private']:raise HTTPException(400,'Invalid publication settings')
  if not body.title.strip():raise HTTPException(400,'Title is required')
  if body.category_id and not s.get(Category,body.category_id):raise HTTPException(400,'Category not found')
 @app.post('/api/admin/content')
 def create_content(body:ContentInput,u=Depends(admin),s=Depends(session_db)):
  validate_content(s,body);c=Content(author_id=u.id,**body.model_dump());s.add(c);s.flush();audit(s,u,'New '+body.kind+' created ('+body.status+'): '+body.title);return {'id':c.id}
 @app.put('/api/admin/content/{ident}')
 def edit_content(ident:str,body:ContentInput,u=Depends(admin),s=Depends(session_db)):
  c=s.get(Content,ident)
  if not c:raise HTTPException(404,'Editable content not found')
  validate_content(s,body)
  for k,v in body.model_dump().items():setattr(c,k,v)
  c.updated=time.time();audit(s,u,'Content updated / '+body.status+': '+body.title);return {'ok':True}
 @app.delete('/api/admin/content/{ident}')
 def remove_content(ident:str,u=Depends(admin),s=Depends(session_db)):
  c=s.get(Content,ident)
  if not c:raise HTTPException(404,'Editable content not found')
  s.execute(delete(Bookmark).where(Bookmark.content_id==ident));audit(s,u,'Editable content deleted: '+c.title);s.delete(c);return {'ok':True}
 @app.post('/api/bookmarks/{ident}')
 def bookmark(ident:str,u=Depends(current),s=Depends(session_db)):
  c=s.get(Content,ident)
  if not c or (u.role!='admin' and (c.status!='published' or c.visibility!='public')):raise HTTPException(404,'Content not found')
  b=s.scalar(select(Bookmark).where(Bookmark.user_id==u.id,Bookmark.content_id==ident))
  if b:s.delete(b)
  else:s.add(Bookmark(user_id=u.id,content_id=ident))
  return {'ok':True}
 @app.get('/api/bookmarks')
 def bookmarks(u=Depends(current),s=Depends(session_db)):
  stmt=select(Content).join(Bookmark,Bookmark.content_id==Content.id).where(Bookmark.user_id==u.id)
  if u.role!='admin':stmt=stmt.where(Content.status=='published',Content.visibility=='public')
  return {'items':[content_dict(c) for c in s.scalars(stmt.order_by(Content.updated.desc()))]}
 @app.get('/api/admin')
 def overview(u=Depends(admin),s=Depends(session_db)):
  def count(model,*conditions):return s.scalar(select(func.count()).select_from(model).where(*conditions))
  return {'users':count(User),'ideas':count(Content,Content.kind=='idea'),'prompts':count(Content,Content.kind=='prompt'),'projects':count(Project),'published':count(Content,Content.status=='published'),'draft':count(Content,Content.status=='draft'),'archived':count(Content,Content.status=='archived'),'sources':count(Document),'blocks':count(Block),'sessions':count(Session,Session.expires>time.time()),'audit':[{'action':a.action,'created':a.created,'user_id':a.user_id} for a in s.scalars(select(Audit).order_by(Audit.created.desc()).limit(35))],'stage_counts':{stage:count(Project,Project.status==stage,Project.archived==False) for stage in STAGES},'mail_pending':count(Delivery,Delivery.sent==False)}
 @app.get('/api/admin/users')
 def users(q:str=Query('',max_length=200),page:int=Query(1,ge=1),u=Depends(admin),s=Depends(session_db)):
  stmt=select(User)
  if q:stmt=stmt.where(User.email.ilike('%'+q+'%'))
  return {'items':[{'id':x.id,'email':x.email,'role':x.role,'active':x.active,'verified':x.verified,'created':x.created,'display_name':(s.get(Profile,x.id).display_name if s.get(Profile,x.id) else ''),'bio':(s.get(Profile,x.id).bio if s.get(Profile,x.id) else '')} for x in s.scalars(stmt.order_by(User.created).offset((page-1)*20).limit(20))],'total':s.scalar(select(func.count()).select_from(stmt.subquery()))}
 @app.put('/api/admin/users/{ident}')
 def edit_user(ident:str,body:UserUpdate,u=Depends(admin),s=Depends(session_db)):
  lock_admin(s);target=s.get(User,ident)
  if not target:raise HTTPException(404,'User not found')
  if body.role not in ['admin','member']:raise HTTPException(400,'Invalid role')
  if ident==u.id and (body.role!='admin' or not body.active):raise HTTPException(400,'You cannot demote or suspend your own active administrator account')
  if target.role=='admin' and (body.role!='admin' or not body.active):
   n=s.scalar(select(func.count()).select_from(User).where(User.role=='admin',User.active==True))
   if n<=1:raise HTTPException(400,'The last active administrator must be preserved')
  if body.role=='admin' and not target.verified:raise HTTPException(400,'Verify the account before granting administrator access')
  target.role=body.role;target.active=body.active;target.updated=time.time();s.execute(delete(Session).where(Session.user_id==target.id));audit(s,u,'User permissions changed: '+target.email+' / '+body.role+' / '+('active' if body.active else 'suspended'));return {'ok':True}
 @app.get('/api/admin/users/{ident}/activity')
 def user_activity(ident:str,u=Depends(admin),s=Depends(session_db)):
  if not s.get(User,ident):raise HTTPException(404,'User not found')
  return {'items':[{'action':a.action,'created':a.created} for a in s.scalars(select(Audit).where(Audit.user_id==ident).order_by(Audit.created.desc()).limit(50))]}
 @app.get('/api/admin/settings')
 def settings(u=Depends(admin),s=Depends(session_db)):return {k:setting(s,k) for k in ['registration_enabled','site_title','studio_intro','brand_asset']}
 @app.put('/api/admin/settings')
 def settings_update(body:SettingsInput,u=Depends(admin),s=Depends(session_db)):
  if body.brand_asset not in ['sike-studio-red.png','sike-white-gold.png']:raise HTTPException(400,'Use an existing original brand asset')
  for k,v in body.model_dump().items():s.get(Setting,k).value=json.dumps(v)
  audit(s,u,'Platform settings updated');return {'ok':True}
 @app.post('/api/admin/mail/retry')
 def retry_mail(bg:BackgroundTasks,u=Depends(admin),s=Depends(session_db)):
  audit(s,u,'Email outbox retry requested');s.commit();bg.add_task(flush_mail,Factory,cfg);return {'ok':True}
 @app.get('/api/account/summary')
 def account_summary(u=Depends(current),s=Depends(session_db)):
  return {'database':'PostgreSQL' if engine.dialect.name=='postgresql' else 'SQLite','sources':s.scalar(select(func.count()).select_from(Document)) if u.role=='admin' else 0,'sessions':s.scalar(select(func.count()).select_from(Session).where(Session.user_id==u.id,Session.expires>time.time())),'blocks':s.scalar(select(func.count()).select_from(Block)) if u.role=='admin' else 0,'audit':[{'action':a.action,'created':a.created} for a in s.scalars(select(Audit).where(Audit.user_id==u.id).order_by(Audit.created.desc()).limit(35))]}
 @app.get('/api/export')
 def export(u=Depends(current),s=Depends(session_db)):
  data=workspace(u,s);data['profile']={'email':u.email,'display_name':s.get(Profile,u.id).display_name,'bio':s.get(Profile,u.id).bio};return JSONResponse(data,headers={'Content-Disposition':'attachment; filename="sikestudio-workspace.json"'})
 return app

def digest_bytes(data):return hashlib.sha256(data).hexdigest()
app=create_app()
