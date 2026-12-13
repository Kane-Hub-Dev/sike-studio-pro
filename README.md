# SIKE STUDIO PRO — multi-user platform

FastAPI + SQLAlchemy + Alembic + vanilla JavaScript. SQLite locally; PostgreSQL (including Supabase-hosted PostgreSQL) for production. Authentication belongs to FastAPI; there is no competing Supabase Auth system.

## Start locally (Python 3.11+)

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn server:app --host 0.0.0.0 --port 8010
```
Open **http://localhost:8010**. In a second terminal in the same environment run `python manage.py setup-key`. Choose Sign in and claim the first administrator using that private key, your email and a password of at least 12 characters. There is no default password. Do not expose an unclaimed instance publicly. The bootstrap administrator is verified by possession of the server key; members must verify their email.

Development email is written to `private/mail/*.eml` (or `$SIKE_DATA_DIR/mail`). Open the verification/recovery link there. This is **not external email delivery**. In production, use the Resend HTTPS API (`MAIL_BACKEND=resend`) on hosts that block SMTP, or SMTP on hosts that permit it. Never serve the private directory as static files.

### Docker

Copy `.env.example` to `.env`, then `docker compose up --build -d`. Visit port 8010. Retrieve the one-time key with `docker compose exec studio python manage.py setup-key`. The named `studio-data` volume persists the database/mail. Do not use `docker compose down -v` unless deliberately deleting all runtime data.

## Product boundaries

- Public: only deliberately published public ideas/prompts/announcements/project write-ups.
- Verified members: personal projects, notes, tasks, profile, notifications, bookmarks, password/session controls and exports. Never another member's workspace.
- Administrators: real metrics, content/category management, account roles/suspensions, activity and settings, plus SIKE ORIGINAL SOURCE VAULT.
- Vault: 11 exact uploaded files, including original logos; 169 legacy blocks and IDs. Whole-file view/copy, block view/copy, search, original-format protected downloads. Original bytes are never an editable content record. Startup verifies source SHA-256 and ordered block equality; database triggers reject original updates/deletes.
- Public project write-ups and personal production-board projects are intentionally distinct. Personal notes do not become public by moving a card to Published.
- Rich Markdown is sanitized; editable/public text is escaped. All account-backed records use APIs/database, not browser localStorage.

## Operations and evidence

See [deployment, backups and domain](docs/DEPLOYMENT.md), [acceptance evidence](docs/ACCEPTANCE.md), [audit](docs/AUDIT.json), and `source-integrity.json`.

Backend tests: install `requirements-dev.txt`, then `pytest -q tests/test_platform.py`. Set `SIKE_TEST_PG_URL` to an expendable PostgreSQL server URL to test PostgreSQL; the test user needs CREATEDB and tests create/drop disposable databases. Never point tests at a live production database.

No hosting, DNS, real Supabase connection, or external inbox delivery is included or claimed. Runtime accounts, keys, databases, credentials and development mail are excluded from the distributable.
