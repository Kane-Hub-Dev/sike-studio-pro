# Controlled release — canonical SIKE STUDIO domain

This is a preparation plan, not evidence of a deployment. Keep production traffic unchanged until the staging and preflight gates below are complete and approved. Never run disposable tests on the production database.

## Render environment configuration

Set these in Render's environment/secret settings, not in source files, logs or frontend code:

| Variable | Required production value or source |
| --- | --- |
| `PUBLIC_BASE_URL` | `https://sikestudio.me` (no trailing path) |
| `SIKE_RENDER_HOST` | The **exact existing** Render service hostname, for example `your-service.onrender.com`, without scheme, port, slash or path. The real hostname is not recorded in this repository; look it up in Render. It must be a single `*.onrender.com` hostname. |
| `DATABASE_URL` | Existing production Neon PostgreSQL connection string, from the secret manager; URL-encode credentials and require TLS per Neon guidance. Never print or commit it. Use a separate, disposable database for staging. |
| `SIKE_PRODUCTION` | `1` |
| `SIKE_COOKIE_SECURE` | `1` |
| `MAIL_BACKEND` | `resend` |
| `RESEND_API_KEY` | Existing valid server-side Resend secret, from the secret manager. |
| `RESEND_FROM` | A sender address on a domain verified with Resend, e.g. `SIKE STUDIO <no-reply@sikestudio.me>` if that domain/address is authorized. |

Use persistent restricted `SIKE_DATA_DIR` storage as described in `DEPLOYMENT.md`. Preserve the existing administrator and database; do not bootstrap a second administrator or change its password as part of cutover. For a genuinely new instance only, use a high-entropy `SIKE_SETUP_KEY` kept in server secrets and claim the initial administrator privately; remove the variable after bootstrap. Never expose the setup key.

## Redirect and security behavior

With `SIKE_RENDER_HOST` explicitly configured, GET/HEAD browser navigations to that exact Host receive a `308` to `PUBLIC_BASE_URL` with path and query retained. Browsers normally retain fragments across redirects; fragments are not sent to the server. The response is `private, no-store`. `/healthz`, `/api` and `/api/*`, assets and service-worker/script requests are not redirected. POST and other writes are never redirected; existing origin and CSRF checks remain enforced. No wildcard CORS is added. Host selection uses the request Host, not `X-Forwarded-Host`; ensure Render preserves the original Host. HTTPS termination and HTTP-to-HTTPS enforcement remain the hosting layer's responsibility. Other domains, including `www`, are not redirected by this code; configure separately if desired.

An early, non-cached `/canonical.js` check handles a previously installed Render-host service worker that internally follows the 308 without moving the address bar. It moves the browser before the normal frontend scripts initialize. A long-running old tab or an old client with a different cached shell may not immediately receive the new check: ask users to refresh/close old tabs, and verify installed-app behavior during rollout. Origin validation still rejects Render-origin writes in production. A Render-host installed PWA is a separate browser origin and does not automatically become a canonical-domain installation; users may need to install again. No production or device cutover has been tested here.

## Preflight and rollout

1. Check current backups and the actual revision/configuration; record the current deploy and rollback owner. Confirm no unknown schema changes; application startup runs Alembic upgrade and source seeding automatically. Review pending migrations on an isolated staging copy first; do not assume a code rollback can reverse schema changes.
2. Verify `sikestudio.me` DNS in Render and confirm the certificate is issued and trusted before enabling the permanent redirect. Retain email DNS records. Configure Render to forward the actual Host and use `/healthz` for health checks. Confirm the listening port matches the service. Limit trusted forwarded proxy addresses; do not trust arbitrary forwarded headers.
3. Deploy the same release to an isolated staging service and separate staging database using its own test canonical origin and Render hostname. Verify startup/migrations, roles, projects/tasks, source integrity, sign-in and email flows. No production records should be created or deleted for this test. Confirm the staging mail sender and recipient are controlled.
4. Take an encrypted PostgreSQL backup and provider snapshot; perform a restore drill into a **new isolated database**, verify integrity and access, and retain the previous deploy and its configuration. See `DEPLOYMENT.md`; the database connection string is sensitive. Pause writes or use a consistent backup strategy appropriate to the recovery point objective.
5. During the approved window, set the environment values above, deploy the reviewed revision with one initial worker, and confirm health. Do not reset, recreate or seed a replacement production database. Bootstrap is not appropriate for an existing administrator.
6. From a browser, verify old Render-host direct navigation and refresh land on `https://sikestudio.me` with path/query intact, and `/healthz` still returns 200 without redirect. Test with an existing old-host worker as well as a clean browser. Confirm unauthorized cross-origin writes remain rejected and authenticated actions originate at the canonical host.
7. Confirm PostgreSQL connectivity and `/healthz`; source-integrity endpoint and all original files/blocks; sign-in, existing admin access, and—using specifically authorized controlled test accounts—registration, verification, and password recovery in a real external inbox. Confirm service-worker updates with a prior installed version, Android Chrome installation, and iOS Safari's manual Share → Add to Home Screen instructions. Verify role boundaries and monitoring. Do not claim any of these production checks passed until actually observed.

## Rollback

If preflight or health/security checks fail, halt rollout. Route traffic back to the prior verified release and its prior configuration; keep the prior database and snapshot intact. If the schema has changed, first determine compatibility with the prior app. Do **not** run destructive downgrades or recreate the production Neon database. If restoration is necessary, stop writes, restore the verified backup to a **new** database, validate it independently, and switch the connection only under an approved recovery plan; preserve the old database for investigation. Coordinate any data reconciliation for writes after the backup. Browser-cached 308s, installed PWAs, cookies and service workers can outlive a deploy, so verify both origins after rollback and communicate recovery instructions. A 308 should only be enabled after the canonical host is ready.

## Local evidence and outstanding gates

The repository tests exercise exact-host navigation, both hostnames, health exclusions, path/query preservation, cross-origin/CSRF restrictions and invalid configuration using disposable SQLite. A Chromium test used a local TLS tunnel and synthetic hostnames to verify redirect, refresh, canonical API requests, and a previously installed local worker; it did not contact either real hosting endpoint. Live DNS, certificates, Render configuration, Neon, external Resend delivery and real-device installation remain unverified.
