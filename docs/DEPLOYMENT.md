# Production, migration, backup and domain guide

## Hosting choice remains open

Use a Python/container service with durable storage, or a VPS. Cloudflare Pages alone cannot run this backend. No provider purchase or deployment has been performed. Free service limits, sleep behavior and disk durability must be checked before selection. Supabase's free PostgreSQL plan is an optional production database, not an authentication replacement.

1. Provision an empty PostgreSQL database. Obtain connection details through the provider dashboard. Use a direct or session-pooler connection compatible with migrations, not transaction pooling during schema updates. URL-encode password characters; require TLS with `?sslmode=require`. Use provider-specific CA verification where available.
2. Keep DATABASE_URL, email API keys and SMTP credentials only in server secrets. Never put a Supabase service-role key or database URL in frontend code. There is no browser database client.
3. Set SIKE_PRODUCTION=1, SIKE_COOKIE_SECURE=1, PUBLIC_BASE_URL to the canonical HTTPS site URL, and MAIL_BACKEND=resend with RESEND_API_KEY and RESEND_FROM on hosts that block SMTP (such as Render Free). The Resend API uses HTTPS. Alternatively, use MAIL_BACKEND=smtp with valid SMTP settings on a host that permits SMTP. Authenticate the sending domain with the email provider's required DNS records. Production fails closed without HTTPS and a configured email transport. Test an actual external inbox before opening registration.
4. Mount a persistent private data volume even with PostgreSQL (setup key, mail fallback metadata, operational files). Restrict OS permissions. Keep immutable private/sources and catalog in the application artifact. Health check: GET /healthz.
5. Start one worker during initial migration/bootstrap. The app upgrades Alembic revisions and imports immutable source records. Set a high-entropy SIKE_SETUP_KEY as a secret environment variable before first launch, then claim the first administrator before opening public registration. Remove that environment variable after claim. Keep the key private.
6. Configure reverse proxy HTTPS and trusted forwarded proxy addresses using the server's `--forwarded-allow-ips` option, limited to your actual proxy. Do not blindly trust arbitrary forwarded headers. Add infrastructure request limits, monitoring, disk quotas, patching and alerts.

## PostgreSQL / Supabase permissions

Migrations require schema/table/trigger creation permissions. The database role used by FastAPI must retain application-table access; no anonymous browser role should receive table access. The vault migration enables RLS and revokes Supabase anon/authenticated access if those roles exist; source guards also prevent UPDATE/DELETE/TRUNCATE. Review all other provider permissions and network rules. A database superuser can disable triggers: immutability is an application/DB protection, not a defense against an authorized infrastructure administrator. No independent penetration test is claimed.

## Existing owner / SQLite upgrade

Stop the old app, take an offline copy, and retain it separately. The old `private/studio.sqlite3` is detected when the platform database is initialized. A timestamped SQLite online backup is created and checked before legacy import. Existing owner credentials migrate to administrator; private projects/tasks/pins migrate idempotently using an import receipt. Do not run old and new applications against the same live database. The test suite exercises seeded legacy import, repeat initialization, and preservation of workspace data. Switching a populated SQLite platform to PostgreSQL is **not automatic cross-engine data migration**: export/import with a reviewed migration plan and test restoration first. Keep the original database until acceptance.

## Backup and restore

Store encrypted copies outside the application host. Backups contain password hashes, email addresses, personal workspace data and token hashes. Also archive the immutable application sources and environment configuration securely (not in public backups).

SQLite backup while running: `python manage.py backup --output /secure/path/platform-YYYYMMDD.sqlite3`. The online backup API runs integrity_check and refuses overwrite. Restore with the server STOPPED: `python manage.py restore --input /secure/path/backup.sqlite3 --output /secure/path/pre-restore.sqlite3 --confirm`. This first backs up the current DB. Restart and run health/vault/role/workspace checks.

PostgreSQL: install the matching PostgreSQL client tools. `python manage.py backup --output /secure/path/platform.dump` invokes pg_dump custom format. Inspect and verify restoration into a NEW empty test database using pg_restore before relying on a backup. To restore, stop writes, create a new database, restore with `pg_restore --no-owner --dbname "$RESTORE_DATABASE_URL" backup.dump`, configure DATABASE_URL for the restored database, and restart. Preserve the previous database for rollback. Do not print credentials in shared logs. Provider snapshots are supplemental, not the only backup.

No destructive automatic downgrade is provided. Before any future schema change: verified backup, test restoration, migration on a copy, application acceptance, then production maintenance window.

## sikestudio.me

After hosting is chosen, add sikestudio.me and optionally www through that host, then set the required DNS A/AAAA/CNAME records. Preserve existing mail MX/TXT/SPF/DKIM/DMARC records and review DNSSEC before changing nameservers. Activate TLS; redirect HTTP to HTTPS and choose one canonical hostname. PUBLIC_BASE_URL must match that canonical origin for verification/reset links and CSRF checks. For the explicit Render-host application redirect and controlled release checklist, see [CONTROLLED-RELEASE.md](CONTROLLED-RELEASE.md). Cloudflare may proxy the Python host, but Pages cannot substitute for it. DNS ownership, routing and certificates have not been tested here.

## Remaining release gates

Real external-inbox verification through the selected email transport; real PostgreSQL/host connection and provider permissions; production restore drill; DNS/TLS; operational monitoring and independent security review. No silent paid dependency is required by the code.
