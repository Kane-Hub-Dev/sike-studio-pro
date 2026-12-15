# Redesign source integrity baseline

Before the presentation changes, SHA-256 values for `private/sources` were checked against `source-integrity.json`; `private/catalog.json` was also hashed. Neither the original sources nor the catalog is modified by this redesign. The baseline catalog hash is:

24c0578037b07eb4c62d55f12374a0ffe0e8a61393c63fc17f12a8710cc4ac7c  private/catalog.json

The 11 files in `private/sources` are listed with their baseline hashes in the existing `source-integrity.json`. Ten of the current uploaded files match corresponding vault files byte-for-byte. The separately uploaded `sike-avatar.png` has no matching filename in the existing vault; it was not silently substituted for an existing protected original. Its baseline SHA-256 is:

b294f42b77aa80f81181050679760dbc7952a01a6ec1be73885c5c8a63241290  sike-avatar.png

The vault additionally contains `Bold White S with Golden Dot.png`, which is recorded in the existing integrity manifest. CSS changes do not alter the original render/copy logic. The service worker only caches a fixed set of public offline assets; it does not cache API responses, navigation responses, or source documents.
