from pathlib import Path
import json,hashlib,sqlite3,time,shutil
from sqlalchemy import create_engine,event,select,text,inspect
from sqlalchemy.orm import sessionmaker
from alembic import command
from alembic.config import Config as AlembicConfig
from models import *
from config import ROOT

def engine_for(url):
 engine=create_engine(url,pool_pre_ping=True,**({'connect_args':{'check_same_thread':False,'timeout':20}} if url.startswith('sqlite') else {'pool_size':5,'max_overflow':5,'pool_recycle':1200,'connect_args':{'prepare_threshold':None}}))
 if url.startswith('sqlite'):
  @event.listens_for(engine,'connect')
  def pragmas(c,_):c.execute('PRAGMA foreign_keys=ON');c.execute('PRAGMA journal_mode=WAL')
 return engine

def verify_files(root=ROOT):
 manifest=json.loads((root/'source-integrity.json').read_text())
 for name,expected in manifest.items():
  p=root/'private/sources'/name
  if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:raise RuntimeError('SOURCE INTEGRITY FAILURE: '+name)
 return manifest

def backup_sqlite(path,destination):
 destination=Path(destination);destination.parent.mkdir(parents=True,exist_ok=True)
 src=sqlite3.connect(path);dest=sqlite3.connect(destination);src.backup(dest)
 if dest.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise RuntimeError('Backup integrity check failed')
 src.close();dest.close();return destination

def migrate(engine):
 # Back up and verify existing SQLite before any versioned schema operations.
 if engine.dialect.name=='sqlite':
  p=Path(engine.url.database)
  if p.exists() and p.stat().st_size:backup_sqlite(p,p.parent/'backups'/('before-migration-'+str(time.time_ns())+'.sqlite3'))
 cfg=AlembicConfig(str(ROOT/'alembic.ini'));cfg.set_main_option('script_location',str(ROOT/'migrations'))
 with engine.begin() as connection:
  cfg.attributes['connection']=connection;command.upgrade(cfg,'head')

def seed(engine,root=ROOT):
 manifest=verify_files(root);cat=json.loads((root/'private/catalog.json').read_text())
 with sessionmaker(engine).begin() as s:
  if not s.get(Role,'admin'):s.add_all([Role(name='admin',permissions=json.dumps(['admin','publish','vault','manage_users'])),Role(name='member',permissions=json.dumps(['own_workspace','public_read']))]);s.flush()
  for k,v in {'registration_enabled':True,'site_title':'Sike Studio','studio_intro':'','brand_asset':'sike-studio-red.png','bootstrap_complete':False}.items():
   if not s.get(Setting,k):s.add(Setting(key=k,value=json.dumps(v)))
  order=[x['file'] for x in cat['sources']]+[name for name in manifest if name not in [x['file'] for x in cat['sources']]]
  by_file={x['file']:x for x in cat['sources']}
  for pos,name in enumerate(order):
   x=by_file.get(name);ident=x['id'] if x else 'asset-'+str(pos);raw=x['raw'] if x else '';data=(root/'private/sources'/name).read_bytes();d=s.get(Document,ident)
   if d:
    if d.sha256!=manifest[name] or d.bytes!=data or d.filename!=name or d.raw!=raw or d.position!=pos:raise RuntimeError('DATABASE VAULT INTEGRITY FAILURE: '+name)
   else:s.add(Document(id=ident,filename=name,label=x['label'] if x else name,kind=x['kind'] if x else 'image',position=pos,sha256=manifest[name],bytes=data,raw=raw))
  s.flush()
  for b in cat['blocks']:
   old=s.get(Block,b['i'])
   if old:
    if any(getattr(old,k)!=b[v] for k,v in [('raw','raw'),('title','title'),('parent','parent'),('level','level'),('words','words'),('document_id','src'),('kind','kind')]):raise RuntimeError('IMMUTABLE BLOCK MISMATCH '+str(b['i']))
   else:s.add(Block(id=b['i'],document_id=b['src'],kind=b['kind'],title=b['title'],parent=b['parent'],level=b['level'],words=b['words'],raw=b['raw']))

def import_legacy(engine,path):
 path=Path(path)
 if not path.exists():return {'skipped':'Legacy database not found'}
 backup=backup_sqlite(path,path.parent/'backups'/('legacy-import-'+str(time.time_ns())+'.sqlite3'))
 data=sqlite3.connect(backup);data.row_factory=sqlite3.Row;fingerprint=hashlib.sha256(backup.read_bytes()).hexdigest()
 with sessionmaker(engine).begin() as s:
  if s.get(MigrationReceipt,fingerprint):return {'skipped':'Already imported'}
  tables={r[0] for r in data.execute("SELECT name FROM sqlite_master WHERE type='table'")}
  if 'users' not in tables:return {'skipped':'Not a legacy single-owner database'}
  owner=data.execute('SELECT * FROM users LIMIT 1').fetchone()
  if not owner:return {'skipped':'Legacy database has no owner or owned records'}
  u=s.scalar(select(User).where(User.email==owner['email']))
  if not u:
   u=User(id='legacy-owner',email=owner['email'],password=owner['password'],role='admin',verified=True,active=True,created=owner['created'],updated=owner['created']);s.add(u);s.flush();s.add(Profile(user_id=u.id,display_name='Studio owner',bio=''))
  if u.role!='admin':raise RuntimeError('Legacy owner conflicts with an existing non-admin account. Manual review required.')
  counts={}
  for table,model in [('projects',Project),('tasks',Task)]:
   count=0
   if table in tables:
    for row in data.execute('SELECT * FROM '+table):
     r=dict(row);old=s.get(model,r['id'])
     if old:
      if old.user_id!=u.id:raise RuntimeError('Legacy record ID ownership collision')
      continue
     if model==Project:s.add(Project(**r,user_id=u.id,progress=0,archived=False))
     else:s.add(Task(**{**r,'done':bool(r['done'])},user_id=u.id))
     count+=1
   counts[table]=count
  if 'pins' in tables:
   for row in data.execute('SELECT block FROM pins'):
    if not s.scalar(select(Bookmark).where(Bookmark.user_id==u.id,Bookmark.block_id==row['block'])):s.add(Bookmark(user_id=u.id,block_id=row['block']))
  if 'audit' in tables:
   for row in data.execute('SELECT * FROM audit'):
    action='Legacy: '+row['action']
    if not s.scalar(select(Audit).where(Audit.user_id==u.id,Audit.action==action,Audit.created==row['created'])):s.add(Audit(user_id=u.id,action=action,created=row['created']))
  s.add(Audit(user_id=u.id,action='Legacy owner migrated to administrator; old sessions revoked'))
  s.add(MigrationReceipt(fingerprint=fingerprint));setting=s.get(Setting,'bootstrap_complete');setting.value='true'
 data.close();return counts
