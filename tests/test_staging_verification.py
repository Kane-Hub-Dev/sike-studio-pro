"""Safe unit/integration checks; never contact Resend or a staging database."""
import hashlib
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pytest
from config import Config
from server import create_app
from scripts.staging_notification_verification import (
    ACK, PREFIX, validate_target, check_empty_marked_database, run_synthetic,
)
from reminders import DESTINATION

MARKER='unittest-only-marker-0123456789abcdefXYZ'
URL='postgresql://staging:synthetic@db.example.test/sike_staging_test?sslmode=verify-full'


def test_staging_target_fails_closed():
    assert validate_target(URL,'db.example.test',MARKER,ACK,DESTINATION).database=='sike_staging_test'
    bad=[(URL,'wrong.example.test',MARKER,ACK,DESTINATION),
         (URL,'db.example.test',MARKER,'',DESTINATION),
         (URL,'db.example.test',MARKER,ACK,'other@example.com'),
         (URL,'db.example.test','weak',ACK,DESTINATION),
         (URL.replace('sike_staging_test','production'),'db.example.test',MARKER,ACK,DESTINATION),
         (URL.replace('verify-full','require'),'db.example.test',MARKER,ACK,DESTINATION),
         (URL+'&hostaddr=127.0.0.1','db.example.test',MARKER,ACK,DESTINATION),
         ('sqlite:///test.sqlite','db.example.test',MARKER,ACK,DESTINATION)]
    for args in bad:
        with pytest.raises(ValueError):
            validate_target(*args)


def test_database_guard_requires_only_matching_marker():
    class Result:
        def __init__(self,values):self.values=values
        def __iter__(self):return iter(self.values)
        def all(self):return self.values
    class Connection:
        def __init__(self,tables,records):self.tables=tables;self.records=records
        def __enter__(self):return self
        def __exit__(self,*a):pass
        def scalars(self,stmt):return Result(self.records if 'marker_digest' in str(stmt) else self.tables)
    class Engine:
        def __init__(self,tables,records):self.tables=tables;self.records=records
        def connect(self):return Connection(self.tables,self.records)
    digest=hashlib.sha256(MARKER.encode()).hexdigest()
    check_empty_marked_database(Engine(['public.sike_staging_guard'],[digest]),MARKER)
    with pytest.raises(ValueError):check_empty_marked_database(Engine(['public.sike_staging_guard','public.users'],[digest]),MARKER)
    with pytest.raises(ValueError):check_empty_marked_database(Engine(['public.sike_staging_guard'],['x'*64]),MARKER)


def test_synthetic_runner_calls_all_paths_without_network(tmp_path):
    cfg=Config(data_dir=tmp_path,database_url='sqlite:///'+str(tmp_path/'staging.sqlite3'),public_url='https://staging.sikestudio.invalid',cookie_secure=True,mail_backend='resend',resend_api_key='synthetic-only',resend_from='Test <test@example.com>')
    app=create_app(cfg);calls=[]
    def fake_send(item,config):calls.append((item.recipient,item.subject,item.body))
    tag='sike-stage-test123'
    assert run_synthetic(app,cfg,fake_send,tag)==tag
    assert len(calls)==4
    assert all(recipient==DESTINATION and subject.startswith(PREFIX+' '+tag+' ') and body.startswith(PREFIX+' '+tag) for recipient,subject,body in calls)
    assert any('Good Morning!' in subject for _,subject,_ in calls)
    assert any('file uploaded' in subject for _,subject,_ in calls)
    assert any('agenda reminder' in subject for _,subject,_ in calls)
    assert any('task reminder' in subject for _,subject,_ in calls)


def test_staging_workflow_is_manual_and_uses_separate_names():
    from pathlib import Path
    source=Path('.github/workflows/staging-notification-verification.yml').read_text()
    assert 'workflow_dispatch:' in source and 'schedule:' not in source
    assert 'name: sike-staging' in source
    for name in ('SIKE_STAGING_DATABASE_URL','SIKE_STAGING_DATABASE_MARKER','SIKE_STAGING_RESEND_API_KEY','SIKE_STAGING_RESEND_FROM'):
        assert '${{ secrets.'+name+' }}' in source
    assert 'SIKE_DAILY_REMINDER_ENABLED' not in source
    assert 'SIKE_ITEM_REMINDERS_ENABLED' not in source
    assert 'SIKE_UPLOAD_RETRY_ENABLED' not in source


def test_synthetic_runner_on_disposable_postgres_when_configured(tmp_path):
    import os
    import uuid
    from sqlalchemy.engine import make_url
    import psycopg
    from psycopg import sql
    base=os.environ.get('SIKE_TEST_PG_URL')
    if not base:pytest.skip('Disposable PostgreSQL URL not configured')
    url=make_url(base)
    if url.host not in ('127.0.0.1','localhost') or url.username!='sike_test' or url.database!='postgres':
        pytest.fail('This test only creates a database on the local disposable CI PostgreSQL instance')
    name='sike_staging_test_'+uuid.uuid4().hex[:12]
    with psycopg.connect(base,autocommit=True) as connection:
        connection.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(name)))
    config=Config(data_dir=tmp_path,database_url=url.set(drivername='postgresql+psycopg',database=name).render_as_string(hide_password=False),public_url='https://staging.sikestudio.invalid',cookie_secure=True,mail_backend='resend',resend_api_key='synthetic-only',resend_from='Test <test@example.com>')
    app=None
    from sqlalchemy import text
    from database import engine_for
    guard_engine=engine_for(config.database_url)
    try:
        with guard_engine.begin() as connection:
            connection.execute(text('CREATE TABLE public.sike_staging_guard (marker_digest text NOT NULL)'))
            connection.execute(text('INSERT INTO public.sike_staging_guard VALUES (:digest)'),{'digest':hashlib.sha256(MARKER.encode()).hexdigest()})
        check_empty_marked_database(guard_engine,MARKER)
        app=create_app(config);calls=[]
        run_synthetic(app,config,lambda item,cfg:calls.append((item.id,item.subject)),'sike-stage-pgtest')
        assert len(calls)==4 and len({x[0] for x in calls})==4
        assert all(x[1].startswith(PREFIX) for x in calls)
        with pytest.raises(ValueError):check_empty_marked_database(guard_engine,MARKER)
    finally:
        guard_engine.dispose()
        if app:app.state.engine.dispose()
        with psycopg.connect(base,autocommit=True) as connection:
            connection.execute(sql.SQL('DROP DATABASE {} WITH (FORCE)').format(sql.Identifier(name)))
