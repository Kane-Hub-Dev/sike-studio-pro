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

- Agenda items and tasks can have a Kigali-local scheduled time and/or deadline, with a default 30-minute lead (or 0, 15, 60, 1440 minutes, or off in the UI). Existing agenda items retain their stored lead. `python manage.py item-reminders` scans due unfinished work, creates account-scoped notifications and Resend outbox entries, and retries eligible item emails. Administrator item emails go to the fixed studio recipient; member item emails go only to the member's own active, verified account email. The daily and upload notices use the fixed studio recipient. Dates/lead edits, completion and deletion suppress invalid pending item emails. A permanent occurrence key prevents re-sending the same item, event time and lead, including after reopening. Alerts more than 24 hours past their target are skipped after an outage.
- `.github/workflows/item-reminders.yml` is a separate **disabled-by-default** external worker, guarded by `SIKE_ITEM_REMINDERS_ENABLED`. It requires the same database and Resend secrets as the daily workflow and targets every 15 minutes from the default branch; scheduling can be late or skipped. The item worker uses short database-serialized claims with a 120-second lease; provider calls occur after the transaction releases the advisory lock. A claim is rechecked immediately before sending. Cancellation prevents an unstarted request, but a request already in flight cannot be recalled; its actual provider response is recorded if received. A crashed worker leaves a lease that can be reclaimed after expiry. Stable provider idempotency keys reduce duplicate risk during uncertain retries. It retries item emails only with Resend, at most ten attempts and for at most 20 hours after creation; older uncertain deliveries are not retried automatically. The generic outbox flusher excludes item emails so it cannot bypass item-state checks. This requires staging review and has not been verified with a real provider or inbox. A configured lead is not proof of an active scheduler.
- Existing account notifications include uploads, daily and item reminders, read/unread and pagination. New upload, daily and item notifications link to their email status and attempt count. File-mode processing is not provider acceptance, and older notifications created before these links remain without delivery detail; historical backend information cannot be reconstructed. Accounts can independently disable in-app upload and daily digest notices and email for agenda and task reminders. In-app item reminders and the mandatory studio upload/daily emails remain enabled. Administrators may retry their own linked, eligible item, upload and current-day daily emails individually, using the original provider key. Old, exhausted, cancelled, in-flight or recipient-mismatched item deliveries are not manually replayed. The general outbox now excludes old Resend deliveries and avoids automatic SMTP retries because SMTP lacks equivalent idempotency. New delivery attempts record a start, finish, backend, attempt number and accepted/failed/processed state; cancellation is recorded separately. An unfinished attempt is unresolved, not evidence of delivery or failure. Records created before attempt logging do not have reconstructable per-attempt details.
- Scheduler execution records capture start, finish and success/failure for daily-command invocations. A run left `running` could be interrupted; a database outage before the initial record cannot be recorded in that database. The record does not prove that future executions are configured or healthy; external monitoring remains necessary. The displayed next target is only a calculation. A successful command before 06:00 means the command ran, not that a digest was sent.
- File-mode mail is a local development spool, not provider acceptance. Resend acceptance is not confirmed inbox delivery. No live Resend delivery or active production scheduler has been verified. No exact delivery time can be guaranteed.

## Manual isolated staging verification

`.github/workflows/staging-notification-verification.yml` is **manual-only** (`workflow_dispatch`) and targets the GitHub Environment `sike-staging`. It never sets or uses the three production scheduler switches. It exercises the same daily, item and upload-retry runner functions in a single guarded staging job; it does not execute the three production workflow YAML files. The daily runner receives a simulated 06:00 Kigali clock, without modifying the production schedule. The synthetic upload deliberately fails its first send before its real retry. Every outgoing subject and body starts with `[SIKE STAGING TEST]` and a unique run tag. The job expects four Resend acceptances; a human must separately check the destination inbox. A successful job is **not** proof of inbox delivery.

**Create and protect the environment first.** In GitHub repository Settings → Environments, create `sike-staging`, configure required reviewers and restrict permitted deployment branches where your GitHub plan supports those protections. The Arena GitHub integration could not create the environment (HTTP 403); an administrator must create it or grant the integration the required environment administration permission. Do not enable any production scheduler variable. GitHub's `workflow_dispatch` requires the workflow file to exist on the repository default branch before it appears for manual runs. Because this PR remains unmerged, use a separately isolated staging repository with the reviewed code/workflow if a staging run is needed now; do not merge this PR simply to run it.

In **the `sike-staging` environment**, configure these **environment secrets** through GitHub's settings, never chat, repository files, shell history or logs:

| Environment secret | Purpose |
| --- | --- |
| `SIKE_STAGING_DATABASE_URL` | Authenticated URL for a dedicated staging PostgreSQL database named `sike_staging_…`, with `sslmode=verify-full` and a trusted CA. |
| `SIKE_STAGING_DATABASE_MARKER` | Unique high-entropy marker, at least 32 characters; never reuse a production credential. |
| `SIKE_STAGING_RESEND_API_KEY` | Staging Resend API key. |
| `SIKE_STAGING_RESEND_FROM` | Verified staging sender address. |

Set these **environment variables** in the same environment:

| Environment variable | Exact value |
| --- | --- |
| `SIKE_STAGING_DATABASE_HOST` | Exact PostgreSQL hostname from the staging URL, without port. |
| `SIKE_STAGING_SAFETY_ACK` | `I_CONFIRM_ISOLATED_STAGING` |
| `SIKE_STAGING_DESTINATION_ACK` | `sike.studiohub@gmail.com` |

GitHub resolves the `secrets`/`vars` context by name and can fall back to repository or organization scope if an environment value is missing. The workflow cannot prove the origin of a resolved value. **Before dispatching, remove or rename any repository/organization secrets and variables with these staging names**, and verify that all four secrets and all three variables exist in `sike-staging`. Environment protection and secret isolation are administrative prerequisites, not something this YAML can attest.

**Provision a dedicated empty PostgreSQL database.** Independently confirm it is a completely separate staging database, not a production database or production clone. Name it `sike_staging_` followed by lowercase letters, digits or underscores. Using a trusted database client connected specifically to that staging database, create its only table with `CREATE TABLE public.sike_staging_guard (marker_digest text NOT NULL);` and insert **only the lowercase SHA-256 digest** of the unique staging marker using `INSERT INTO public.sike_staging_guard(marker_digest) VALUES ('<marker-sha256>');`, replacing the placeholder with that digest. Store the original marker as the environment secret above. The guard must contain exactly one row. Do not copy this marker into any production database. The harness checks the database name, exact host, authenticated connection, `sslmode=verify-full`, marker digest and that the guard is the only table/view before it runs migrations or writes synthetic data. Those checks are defense in depth, not proof that an administrator chose a non-production database.

Dispatch the staging workflow after approval. It creates a synthetic administrator, agenda item, task and text upload in the dedicated database and does **not** delete them. Normal application startup also seeds the unchanged protected source vault into this database, so use a staging database trusted to hold those originals. It is one-shot: a subsequent run requires another freshly provisioned empty marked staging database. Verify the four `[SIKE STAGING TEST]` messages in the authorized studio inbox and document the result separately; no inbox access is built into the workflow. Only after full review and staging/inbox verification should an operator consider production configuration. The schedule can be delayed; exact 06:00 arrival is not guaranteed.

The three existing production workflow switches (`SIKE_DAILY_REMINDER_ENABLED`, `SIKE_ITEM_REMINDERS_ENABLED`, `SIKE_UPLOAD_RETRY_ENABLED`) must remain disabled during staging. Production configuration later requires the existing `SIKE_SCHEDULE_DATABASE_URL`, `SIKE_SCHEDULE_RESEND_API_KEY`, `SIKE_SCHEDULE_RESEND_FROM`, and (for daily mail) `SIKE_REMINDER_OWNER_EMAIL`. Never copy production values into the staging environment.

## Delivery history semantics

For new item messages, the attempt record is committed with the claim before a provider call; for other outbox messages a database-backed lease and attempt record are likewise committed before the call. A `started` entry with no finish means the outcome is unknown, including an interrupted worker; it does not mean the provider rejected or accepted it. Only a successful Resend response records `provider_accepted`, not inbox delivery. SMTP/file processing is labeled separately. Cancellation is a distinct event, not a fabricated send attempt. No recipient, message body, API key or exception text is stored in attempt history. The notification history endpoint is account-scoped. Legacy records without a delivery link or attempt rows explicitly report that history is unavailable rather than inventing it.

## Recipient transition and migration

Migration `0007` changes the recipient of **never-attempted** administrator item emails to the fixed studio recipient. Previously attempted messages retain their original recipient and are marked for review rather than automatically resent with a different payload under an existing idempotency key. Member reminders remain scoped to the member's verified email. Apply migrations to isolated staging and verify backup/restoration before any deployment. Do not reinterpret an old processed message without a recorded backend as provider acceptance.

## CI verification

For commit `06127b5992e19025f8a4e8713242ec8c67edd552`, GitHub Actions reported 40 passing tests and successful SQLite/disposable PostgreSQL and JavaScript checks. [Job result](https://github.com/Kane-Hub-Dev/sike-studio-pro/actions/runs/49455146638/job/152238172267). This does not establish the result of later commits.


For commit `e260c97c2d70a4ba8ac4f938d3306af72b8197f8`, the GitHub Actions application test job completed successfully: 28 tests passed using SQLite and disposable PostgreSQL, with 9 warnings and no failures; JavaScript syntax checks passed. [Job result](https://github.com/Kane-Hub-Dev/sike-studio-pro/actions/runs/49451260216/job/152225038024). This describes that commit, not later changes.

The [cron-job.org FAQ](https://cron-job.org/en/faq/) describes free jobs, one-minute maximum frequency, no punctuality guarantee and HTTPS certificate verification being disabled; that TLS limitation makes sending an authentication bearer secret through it unsafe. No no-card provider has been independently verified and selected. Do not enable production scheduling based on this draft.
