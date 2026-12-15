# Agenda and daily email: configuration and limits

The repository contains an **inactive-by-default** external scheduling workflow. It is not proof that a reminder is active or delivered. Do not enable it until the migration is applied to an approved database and Resend and the sender domain are verified. Never use a production database for disposable tests.

## What is implemented

- Per-account agenda records: title, description, scheduled local time, deadline, priority, status, related project and notes. API access and project associations are scoped to the signed-in account. Dates use `Africa/Kigali` local time.
- A daily digest for the configured **single active verified administrator's** agenda and unfinished existing tasks. It is addressed server-side to the requested notification recipient. Even an empty agenda produces a reminder; it does not invent tasks.
- The job creates one persistent record per Kigali day. PostgreSQL advisory locking and the date primary key prevent duplicate daily records. The outbox holds the delivery state and attempts; Resend receives the stable outbox ID as its idempotency key. Sent means the provider accepted the request, not that the inbox delivered it. A test button is restricted to administrators and queues a separate `[TEST]` message.
- A daily digest notification is created for the configured owner in the same transaction as the daily outbox entry. It says queued, not delivered.
- A scheduler run before 06:00 Kigali does not create or send today's digest. Runs after 06:00 queue once and retry only that day's pending message. An old delivery with uncertain status is **not** retried automatically the next day, because provider idempotency guarantees are time-limited.

## Enable external scheduling only after review

The workflow `.github/workflows/daily-reminder.yml` runs at 04:00 and 04:15 UTC every day (06:00 and 06:15 in Africa/Kigali) **only when** repository variable `SIKE_DAILY_REMINDER_ENABLED` is exactly `true`. GitHub scheduled workflows run from the repository's default branch. They can be delayed, skipped, disabled for inactivity, or subject to plan/minute limits: this is not a guaranteed 06:00 delivery SLA. Monitor workflow failures and configure an independent reliable scheduler with equivalent retry/alerting if exact-time delivery is critical. Render Free web services can sleep; no in-process timer is used.

Set these GitHub Actions **secrets**, not repository code or logs:

- `SIKE_SCHEDULE_DATABASE_URL`: the existing PostgreSQL connection URL with TLS required. The Actions runner must be permitted to connect. Use an isolated staging database during tests.
- `SIKE_SCHEDULE_RESEND_API_KEY`: the Resend API key.
- `SIKE_SCHEDULE_RESEND_FROM`: a verified sender address.
- `SIKE_REMINDER_OWNER_EMAIL`: login email of the one active, verified administrator whose agenda may be included. It is not the recipient setting. A missing or invalid owner fails closed; regular members cannot change either address through the API.

The workflow supplies the remaining non-secret production settings. Apply migrations and test on staging before touching production; application startup runs migrations. The scheduled command does **not** run migrations and needs the existing schema: `python manage.py daily-reminder`. Production execution rejects non-PostgreSQL and non-Resend configuration. The existing resend sender uses the stored delivery ID as the provider idempotency key. A second run safely checks the same day, but external provider failures, long outages, GitHub scheduling delay, or an unavailable database still need operational monitoring and manual review. A successful HTTP API response is not proof of inbox delivery.

In the administrator agenda screen, the test button queues an email using the current administrator's agenda and the configured mail backend; it does not activate scheduling. Check the actual external inbox and provider logs. Do not enable the workflow merely to test; use controlled staging and the manual workflow action after configuring its secrets. The development file-mail backend is a simulation, not Resend delivery.

## Background retry for upload mail

The separately invoked `python manage.py upload-retry` command retries pending upload outbox entries, without a browser session, using the existing stable Resend idempotency key. The companion `.github/workflows/upload-retry.yml` is disabled unless `SIKE_UPLOAD_RETRY_ENABLED` is explicitly set to `true`; it uses the same database and Resend secrets as the daily workflow. Its 15-minute GitHub schedule is only a target and runs from the default branch. It is not active or verified by this draft. Configure it only after staging and destination-inbox verification; monitor its failures independently.

Retries are restricted to Resend, fewer than ten attempts, and the first 20 hours after creation. Older or exhausted uncertain items are left for manual investigation, because provider idempotency keys expire. The command records execution status, not inbox delivery. A crash between provider acceptance and local commit is mitigated, not eliminated, by provider idempotency. No automatic retries are promised for SMTP, old messages or a prolonged scheduler outage. Do not turn on production scheduling before full end-to-end staging validation.

## Workspace uploads and email

Workspace uploads are stored as database blobs outside the immutable source vault. Each account has a 25 MiB limit and each file is limited to 5 MiB. Only content-validated PNG, JPEG and UTF-8 text are accepted. Administrators can inspect all uploads; other accounts can access only their own. Image previews are re-encoded, downloads are attachments, and an integrity check is performed on download. Uploads create account/admin notifications and one outbox message using a request idempotency key. Database backups must include these blobs; workspace JSON export does not include them.

PDF and DOCX are not accepted: these are complex container/document formats that can contain active content or malformed payloads. An extension or magic-byte check alone is not sufficient; a bounded, audited parser and a safe handling policy are needed before supporting them. Email contains both branded HTML and a plain-text alternative. User-supplied text is escaped in HTML.

## Limitations and unimplemented functionality

- `reminder_minutes` is stored for future use and does **not** execute agenda reminders. Ordinary task/deadline reminders, configurable lead intervals, cancellation and reminder history are not implemented. The daily external workflow does not execute individual reminders.
- Existing account notifications include uploads and support read/unread. They do not constitute the requested complete notification center: account-level preferences, individual reminder notifications, per-delivery failure details and safe per-message retry controls are not implemented. An administrator has a general outbox retry; provider idempotency expires, so uncertain old mail requires review rather than blind replay.
- Scheduler execution records capture start, finish and success/failure for daily-command invocations. A run left `running` could be interrupted; a database outage before the initial record cannot be recorded in that database. The record does not prove that future executions are configured or healthy; external monitoring remains necessary. The displayed next target is only a calculation. A successful command before 06:00 means the command ran, not that a digest was sent.
- File-mode mail is a local development spool, not provider acceptance. Resend acceptance is not confirmed inbox delivery. No live Resend delivery or active production scheduler has been verified. No exact delivery time can be guaranteed.

## CI verification

For commit `e260c97c2d70a4ba8ac4f938d3306af72b8197f8`, the GitHub Actions application test job completed successfully: 28 tests passed using SQLite and disposable PostgreSQL, with 9 warnings and no failures; JavaScript syntax checks passed. [Job result](https://github.com/Kane-Hub-Dev/sike-studio-pro/actions/runs/49451260216/job/152225038024). This describes that commit, not later changes.

The [cron-job.org FAQ](https://cron-job.org/en/faq/) describes free jobs, one-minute maximum frequency, no punctuality guarantee and HTTPS certificate verification being disabled; that TLS limitation makes sending an authentication bearer secret through it unsafe. No no-card provider has been independently verified and selected. Do not enable production scheduling based on this draft.
