"""Production-origin and cookie checks with disposable data and no external mail."""
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from sqlalchemy import select
import server
from config import Config
from models import Delivery


def test_production_origin_cookies_and_email_links(tmp_path, monkeypatch):
    monkeypatch.setattr(server, 'flush_mail', lambda *args: None)
    cfg = Config(data_dir=tmp_path, database_url='sqlite:///'+str(tmp_path/'test.sqlite3'),
                 production=True, cookie_secure=True, public_url='https://sikestudio.me',
                 mail_backend='resend', resend_api_key='not-a-real-key', resend_from='Test <test@example.com>')
    app = server.create_app(cfg)
    with TestClient(app, base_url='https://sikestudio.me') as client:
        key = (tmp_path / '.setup-key').read_text().strip()
        headers = {'Origin': 'https://sikestudio.me'}
        response = client.post('/api/setup', headers=headers, json={'email':'admin@example.com','password':'long-test-password','setup_key':key})
        assert response.status_code == 200
        cookie = response.headers['set-cookie'].lower()
        assert 'secure' in cookie and 'httponly' in cookie and 'samesite=strict' in cookie
        assert response.headers['strict-transport-security']
        assert response.headers['cache-control'] == 'no-store'
        assert client.post('/api/login', headers={'Origin':'https://other.onrender.com'}, json={}).status_code == 403
        assert client.post('/api/login', headers={'Origin':'https://evil.example'}, json={}).status_code == 403
        assert client.post('/api/projects', headers=headers, json={'title':'No CSRF'}).status_code == 403
        assert client.post('/api/register', headers=headers, json={'email':'member@example.com','password':'long-test-password','display_name':'Member'}).status_code == 200
        with app.state.factory() as session:
            delivery = session.scalar(select(Delivery).order_by(Delivery.created.desc()))
            body = delivery.body
        assert 'https://sikestudio.me/#verify=' in body
        token = re.search(r'#verify=([^\s]+)', body).group(1)
        assert client.post('/api/verify', headers=headers, json={'token':token}).status_code == 200
        assert client.post('/api/forgot-password', headers=headers, json={'email':'member@example.com'}).status_code == 200
        with app.state.factory() as session:
            delivery = session.scalar(select(Delivery).order_by(Delivery.created.desc()))
            assert 'https://sikestudio.me/#reset=' in delivery.body
        assert client.get('/healthz').json()['database'] == 'connected'


def test_canonical_navigation_and_security(tmp_path):
    cfg = Config(data_dir=tmp_path, database_url='sqlite:///'+str(tmp_path/'redirect.sqlite3'),
                 production=True, cookie_secure=True, public_url='https://sikestudio.me',
                 render_host='studio-test.onrender.com', mail_backend='resend',
                 resend_api_key='not-a-real-key', resend_from='Test <test@example.com>')
    with TestClient(server.create_app(cfg), follow_redirects=False) as client:
        nav = {'host':'studio-test.onrender.com','sec-fetch-mode':'navigate','accept':'text/html'}
        for path in ('/', '/app?kind=prompt&q=one%20two&x=%2F', '/admin?x=1'):
            response = client.get(path, headers=nav)
            assert response.status_code == 308
            assert response.headers['location'] == 'https://sikestudio.me'+path
            assert response.headers['cache-control'] == 'private, no-store'
        assert client.head('/app?x=1', headers=nav).status_code == 308
        assert client.get('/healthz', headers=nav).json()['database'] == 'connected'
        assert client.get('/api/me', headers=nav).status_code == 401
        assert client.get('/assets/icon-192.png', headers=nav).status_code == 200
        assert client.get('/sw.js', headers=nav).status_code == 200
        script = client.get('/canonical.js', headers=nav)
        assert script.status_code == 200 and script.headers['cache-control'] == 'no-store'
        assert 'studio-test.onrender.com' in script.text and 'https://sikestudio.me' in script.text
        assert 'location.search+location.hash' in script.text
        assert client.get('/', headers={'host':'studio-test.onrender.com', 'sec-fetch-mode':'cors', 'accept':'text/html'}).status_code == 200
        assert client.get('/', headers={'host':'studio-test.onrender.com','accept':'text/html'}).status_code == 308
        assert client.get('/', headers={'host':'sikestudio.me','sec-fetch-mode':'navigate'}).status_code == 200
        assert client.get('/', headers={'host':'other.onrender.com','sec-fetch-mode':'navigate','x-forwarded-host':'studio-test.onrender.com'}).status_code == 200
        assert client.post('/api/login', headers={**nav,'origin':'https://studio-test.onrender.com'}, json={}).status_code == 403
        assert client.post('/api/login', headers={**nav,'origin':'https://evil.example'}, json={}).status_code == 403
        assert client.post('/api/projects', headers={'host':'sikestudio.me','origin':'https://sikestudio.me'}, json={'title':'unauthorized'}).status_code == 401


def test_invalid_redirect_config_fails_closed(tmp_path):
    import pytest
    for host, public_url in [('*.onrender.com','https://sikestudio.me'),
                             ('studio.onrender.com.evil.example','https://sikestudio.me'),
                             ('studio.onrender.com','https://studio.onrender.com'),
                             ('studio.onrender.com','https://sikestudio.me/path'),
                             ('studio.onrender.com','https://user@sikestudio.me')]:
        cfg = Config(data_dir=tmp_path, database_url='sqlite://', render_host=host, public_url=public_url)
        with pytest.raises(RuntimeError):
            cfg.validate()
