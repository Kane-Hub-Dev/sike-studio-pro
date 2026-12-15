# Agenda and daily email: configuration and limits

The repository contains an **inactive-by-default** external scheduling workflow. It is not proof that a reminder is active or delivered. Do not enable it until the migration is applied to an approved database and Resend and the sender domain are verified. Never use a production database for disposable tests.

## What is implemented

- Per-account agenda records: title, description, scheduled local time, deadline, priority, status, related project and notes. API access and project associations are scoped to the signed-in account. Dates use `Africa/Kigali` local time.
- A daily digest for the configured **single active verified administrator's** agenda and unfinished existing tasks. It is addressed server-side to the requested notification recipient. Even an empty agenda produces a reminder; it does not invent tasks.
- The job creates one persistent record per Kigali day. PostgreSQL advisory locking and the date primary key prevent duplicate daily records. The outbox holds the delivery state and attempts; Resend receives the stable outbox ID as its idempotency key. Sent means the provider accepted the request, not that the inbox delivered it. A test button is restricted to administrators and queues a separate `[TEST]` message.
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

## Known incomplete requirements

The repository did not previously have an upload feature. Secure file storage, authenticated file links, and upload notifications have **not** been implemented. Individual task/deadline reminders, configurable reminder intervals, configurable daily time, notification-type preferences, a full notification center with manual retries and a formatted HTML email are also not implemented. `reminder_minutes` is stored for future use and does not schedule a notification. Existing account notifications remain available. No native-install or live Resend test has been performed. The daily workflow and production email are not active until an operator configures and verifies them.
