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
