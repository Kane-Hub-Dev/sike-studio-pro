"""Exercise an upgrade from the existing pre-agenda schema on disposable SQLite."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect,select,func
from database import engine_for,migrate,seed
from models import Block,Document


def test_upgrade_existing_vault_to_agenda_schema(tmp_path):
    engine=engine_for('sqlite:///'+str(tmp_path/'upgrade.sqlite3'))
    cfg=Config('alembic.ini');cfg.set_main_option('script_location',str(Path('migrations').resolve()))
    with engine.begin() as connection:
        cfg.attributes['connection']=connection
        command.upgrade(cfg,'0002_vault_guards')
    seed(engine)
    migrate(engine)
    assert {'agenda_items','daily_reminders','workspace_uploads','scheduler_runs','item_reminder_history'}.issubset(inspect(engine).get_table_names())
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(Block))==169
        assert connection.scalar(select(func.count()).select_from(Document))==11
    seed(engine)
    engine.dispose()


def test_upgrade_leases_preserves_attempted_recipient(tmp_path):
    from sqlalchemy import text
    engine=engine_for('sqlite:///'+str(tmp_path/'old-notifications.sqlite3'))
    cfg=Config('alembic.ini');cfg.set_main_option('script_location',str(Path('migrations').resolve()))
    with engine.begin() as conn:
        cfg.attributes['connection']=conn;command.upgrade(cfg,'0006_item_reminders')
    seed(engine)
    with engine.begin() as c:
        for uid,role in [('a','admin'),('m','member')]:
            c.execute(text("INSERT INTO platform_users(id,email,password,role,verified,active,created,updated) VALUES (:id,:email,'hash',:role,1,1,1,1)"),{'id':uid,'email':uid+'@example.com','role':role})
        for ident,uid,attempts in [('fresh','a',0),('uncertain','a',1),('private','m',0)]:
            c.execute(text("INSERT INTO mail_outbox(id,recipient,subject,body,sent,attempts,created) VALUES (:id,:email,'s','b',0,:attempts,1)"),{'id':ident,'email':uid+'@example.com','attempts':attempts})
            c.execute(text("INSERT INTO notifications(id,user_id,message,read,created) VALUES (:id,:uid,'n',0,1)"),{'id':'n-'+ident,'uid':uid})
            c.execute(text("INSERT INTO item_reminder_history(id,user_id,item_type,item_id,event_type,event_at,reminder_minutes,notification_id,delivery_id,cancelled,created) VALUES (:id,:uid,'task','t','deadline','2040-01-01T10:00',30,:note,:id,0,1)"),{'id':ident,'uid':uid,'note':'n-'+ident})
    migrate(engine)
    with engine.connect() as c:
        rows=dict(c.execute(text('SELECT id,recipient FROM mail_outbox')).all())
        assert rows=={'fresh':'sike.studiohub@gmail.com','uncertain':'a@example.com','private':'m@example.com'}
        assert {'lease_token','lease_until'}.issubset({col['name'] for col in inspect(c).get_columns('item_reminder_history')})
        assert c.scalar(select(func.count()).select_from(Block))==169
    engine.dispose()


def test_existing_item_preference_migrates_to_both_types(tmp_path):
    from sqlalchemy import text
    engine=engine_for('sqlite:///'+str(tmp_path/'preference-upgrade.sqlite3'))
    cfg=Config('alembic.ini');cfg.set_main_option('script_location',str(Path('migrations').resolve()))
    with engine.begin() as c:
        cfg.attributes['connection']=c;command.upgrade(cfg,'0007_reminder_leases')
    seed(engine)
    with engine.begin() as c:
        c.execute(text("INSERT INTO platform_users(id,email,password,role,verified,active,created,updated) VALUES ('a','a@example.com','hash','admin',1,1,1,1)"))
        c.execute(text("INSERT INTO notification_preferences(user_id,item_email) VALUES ('a',0)"))
    migrate(engine)
    with engine.connect() as c:
        row=c.execute(text("SELECT item_email,agenda_email,task_email,upload_in_app,daily_in_app FROM notification_preferences WHERE user_id='a'" )).one()
        assert tuple(row)==(0,0,0,1,1)
        assert 'delivery_attempts' in inspect(c).get_table_names()
        assert c.scalar(select(func.count()).select_from(Block))==169
    engine.dispose()
