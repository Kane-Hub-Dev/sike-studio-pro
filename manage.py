"""Offline operational commands; backup files contain private account data."""
import argparse,os,sqlite3,subprocess
from pathlib import Path
from sqlalchemy.engine import make_url
from config import Config
p=argparse.ArgumentParser();p.add_argument('action',choices=['setup-key','backup','restore','verify-sources','migrate','daily-reminder','upload-retry','item-reminders']);p.add_argument('--output');p.add_argument('--input');p.add_argument('--confirm',action='store_true');a=p.parse_args();c=Config.env();url=make_url(c.database_url)
def backup(destination):
 target=Path(destination).resolve()
 if target.exists():raise SystemExit('Refusing to overwrite existing backup.')
 target.parent.mkdir(parents=True,exist_ok=True)
 if url.get_backend_name()=='sqlite':
  source=Path(url.database).resolve()
  if not source.exists() or source==target:raise SystemExit('Database missing or unsafe destination.')
  src=sqlite3.connect(source);dst=sqlite3.connect(target);src.backup(dst);assert dst.execute('PRAGMA integrity_check').fetchone()[0]=='ok';src.close();dst.close()
 else:
  env={**os.environ,'PGPASSWORD':url.password or ''};subprocess.run(['pg_dump','--host',url.host or 'localhost','--port',str(url.port or 5432),'--username',url.username or 'postgres','--dbname',url.database,'--format=custom','--file',str(target)],env=env,check=True)
 target.chmod(0o600);print('Verified/exported backup:',target)
if a.action=='backup':
 if not a.output:p.error('--output is required')
 backup(a.output)
elif a.action=='restore':
 if not a.input or not a.output or not a.confirm:p.error('Stop the application first; supply --input, --output for pre-restore backup, and --confirm.')
 if url.get_backend_name()!='sqlite':raise SystemExit('PostgreSQL: use pg_restore into a NEW empty database and switch DATABASE_URL; see deployment guide.')
 source=Path(a.input).resolve();target=Path(url.database).resolve()
 if source==target or not source.exists():raise SystemExit('Invalid input.')
 src=sqlite3.connect('file:'+str(source)+'?mode=ro',uri=True)
 if src.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise SystemExit('Invalid backup.')
 backup(a.output);dst=sqlite3.connect(target);src.backup(dst);src.close();dst.close();print('Restored. Restart to validate source hashes and migrations.')
elif a.action in ('daily-reminder','upload-retry','item-reminders'):
 from database import engine_for
 from reminders import run_daily,run_upload_retries
 c.validate()
 if c.production and (url.get_backend_name()!='postgresql' or c.mail_backend!='resend'):
  raise SystemExit('Production scheduled delivery requires PostgreSQL and Resend.')
 engine=engine_for(c.database_url)
 try:
  if a.action=='daily-reminder':
   queued=run_daily(engine,c)
   print('Daily reminder queued.' if queued else 'No new daily reminder due; pending outbox retried.')
  elif a.action=='item-reminders':
   from item_reminders import run_item_reminders
   count=run_item_reminders(engine,c)
   print('Item notifications created:',count)
  else:
   count=run_upload_retries(engine,c)
   print('Eligible upload deliveries processed:',count)
 finally:engine.dispose()
elif a.action=='setup-key':
 key=c.setup_key or ((c.data_dir/'.setup-key').read_text().strip() if (c.data_dir/'.setup-key').exists() else '')
 if not key:raise SystemExit('Start the application once to generate the setup key.')
 print(key)
else:
 from database import verify_files,engine_for,migrate,seed,import_legacy
 verify_files()
 if a.action=='migrate':
  c.validate();engine=engine_for(c.database_url);migrate(engine);seed(engine);import_legacy(engine,c.data_dir/'studio.sqlite3')
 print('Source validation passed; requested schema operations completed.')
