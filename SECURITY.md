# Security policy

## Supported version

Version 0.4.x receives security fixes while this repository is under active development.

## Reporting

Report a suspected vulnerability privately to the repository owner. Include affected route/version, reproduction steps, tenant impact, and whether private athlete data may have been exposed. Do not attach real player data unless a secure channel has been agreed.

## Required production controls

- Terminate OIDC and TLS at a reviewed identity proxy. The proxy must remove client-supplied identity headers before setting `X-OmniPitch-Subject`.
- Set `OMNIPITCH_ENV=production`, `OMNIPITCH_TRUSTED_AUTH_PROXY=true`, `OMNIPITCH_SEED_SYNTHETIC_FIXTURE=false`, and strong non-default secrets.
- Restrict CORS to the deployed frontend. Use secure, same-site cookies if sessions replace bearer tokens and apply CSRF protection to cookie-authenticated mutations.
- Keep PostgreSQL, Redis, and object storage on private networks. Do not expose MinIO’s console publicly.
- Enforce workspace membership on every metadata query and every signed artifact request. Keep the adversarial-ID integration tests in the release gate.
- Stage uploads outside public roots; reject remote URLs, traversal, oversized descriptors/files, unexpected schemas, unsafe archives, pickle/model execution, and hash mismatches.
- Encrypt backups and storage, rotate credentials, audit import/export/deletion/permissions, test restores, and document backup expiry after deletion.
- Do not send private athlete records to an LLM or third party without explicit permission and contract.

## Threat model highlights

| Threat | Control |
|---|---|
| Cross-tenant ID guessing | Resource lookup is followed by membership authorization; failures use a non-disclosing 404 |
| Forged development identity | Development subjects are prohibited in production; trusted header only behind verified proxy |
| SSRF/file traversal | Import API accepts only internal object keys; worker resolves below staging root and verifies hashes |
| Expensive query/compute abuse | Bounded frame windows/pages, rollout caps, job queue, attempt limits, and role checks |
| Stored script injection | Report fields are HTML-escaped; frontend renders text through React |
| Data resurrection after deletion | Immediate soft hide, queued tracking purge, audit tombstone, documented backup expiry |
| Untrusted model artifact | JSON coefficients only for the included baseline; no pickle loading |

## Not security claims

The Compose defaults are for a loopback development machine. They are not a hardened production deployment or an uptime/compliance certification.
