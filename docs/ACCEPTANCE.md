# Acceptance evidence and outstanding gates

## Executed results

- Backend: **17 passed**, 5 dependency deprecation warnings, SQLite and real local PostgreSQL 17. Last full run: 9.67 seconds. Test source included in tests/test_platform.py.
- Chromium desktop/member-mobile integration: passed; no JavaScript page errors; 390 × 844 member profile had no horizontal overflow.
- Whole-original text view and protected original logo image preview: passed in Chromium.
- SQLite CLI backup: integrity_check passed. Source validation CLI: passed.
- Original manifest: all 11 file SHA-256 values match. Legacy catalog preserves 169 blocks and their ordered IDs; tests compare exact raw text and protected download bytes.

## Twenty-point requirement coverage

These are requirement checks, NOT a claim of twenty separately named test functions.

| # | Check | Evidence |
|---|---|---|
|1|Secure first administrator bootstrap|Backend setup fixture; browser bootstrap|
|2|Member registration and verified login|Backend + browser|
|3|One-use email verification|Backend token replay + browser file-mail link|
|4|Login/logout/session handling|Backend authentication/workspace tests|
|5|Password recovery and session revocation|Backend recovery/token tests|
|6|Member denied administrator operations|Both DB engines + browser 403|
|7|No registration self-promotion|Strict input/role tests|
|8|Private ownership and member isolation|Backend two-member tests|
|9|Admin user role/suspension controls|Backend; profile/activity UI browser-tested|
|10|New content create/publish/edit → public|Both engines + full browser sequence|
|11|Public cannot see drafts/private/archived records|Backend publication tests|
|12|Prompt/category/settings changes persist|Backend content/settings/category tests|
|13|Personal project/workspace persistence through logout|Backend + member browser create|
|14|Persistence across independent engine restart|Backend restart tests on both engines|
|15|Legacy owner/data migration and repeat import|Seeded legacy migration, backup and receipt tests|
|16|All originals exact hashes/order/169 blocks|Both engines + startup hash check|
|17|Exact copy/view/protected downloads|Backend exact raw/byte tests; browser clipboard + whole-file/logo view|
|18|Private download denial and source DB guards|SQLite/PostgreSQL authorization/immutable-trigger tests|
|19|Desktop/mobile usability and real controls|Chromium workflows, no JS errors, mobile overflow check|
|20|Documented startup/operational tooling|Actual uvicorn startup; CLI source verification/SQLite backup; Docker provided but not built here|

Additional checks include CSRF/origin rejection, login rate limits, no response secret leakage, registration toggle, pagination validation and production fail-closed configuration.

## Scope limits / unexecuted external checks

- Supabase-hosted PostgreSQL has NOT been connected. Local PostgreSQL 17 is tested.
- Email verification/reset transport tested through private development .eml files, not external inboxes or a real authenticated SMTP provider.
- Docker configuration provided but image build and hosted volume restoration have NOT been executed here.
- No public deployment, domain DNS changes, TLS issuance, paid service selection, independent penetration test, load/accessibility audit or production restore drill is claimed.
- PostgreSQL backup tooling requires pg_dump/pg_restore on the operational host. Cross-engine migration of an already-populated platform database is not automated; only legacy SQLite owner/workspace import is automatic.
- Public website refreshes content on query/navigation and periodically; not a realtime push service. Public project write-ups are distinct from private board projects.
- Browser coverage is selected end-to-end workflows, not an assertion that every permutation of every control was manually exercised. Backend coverage supplies additional authorization, CRUD and persistence checks.

Before public launch complete the external gates in DEPLOYMENT.md. Preserve the original application backup and test restoration on the intended host.
