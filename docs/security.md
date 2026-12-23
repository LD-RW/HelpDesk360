# Security review for the local pilot

Use fictional data only. Review against OWASP Top 10 (2021 categories) on 2026-12-22 UTC. This is a code and test review, not an independent assessment or release sign-off.

| Area | Control and evidence | Remaining work |
|---|---|---|
| A01 access | desk/policy.py limits ownership, team, assigned approval and security membership. Restricted tests cover every seeded identity and derived reports. Comments are separately filtered. | Review real delegates and remove departed users. No export route exists. |
| A02 cryptographic failures | Gateway TLS, secure session and CSRF cookies. Local keys generated outside Git. | Replace local certificate and development identity. Encrypt disks and remote copies. HSTS covers this host only. |
| A03 injection | ORM parameters, DRF fields, React text rendering, no rich HTML or shell interpolation of ticket data. | Review every new filter and file format. |
| A04 design | Row locks, version checks, durable delivery and adversarial timing tests. | Simulated mailbox depends on a trusted operator. Confirm incident response routing. |
| A05 configuration | Only loopback exposed. No DEBUG, gateway limits and CSP. Non-root application and non-superuser DB owner. | Harden provider and isolate gateway trust. Deployment checks W005/W021 remain intentional because subdomain ownership and preload are outside local scope. |
| A06 dependencies | Lockfiles, npm audit and pip-audit. See below. | Schedule updates and scan OS images before deployment. |
| A07 identity | OIDC authorization code with PKCE, state, nonce, signed ID token, verified email allowlist and bound subject. Session expiry, CSRF and back-channel logout. | Anyone with the local demo password can use any demo role. Never reuse these credentials. |
| A08 integrity | Frozen dependencies, transactional writes and verified archive restore. | Protect main, require review, sign releases and pin images and actions to reviewed digests. |
| A09 monitoring | Transactional audit, sanitized failure events, heartbeat and lag probes. | Provision external alerting, tamper-resistant logs and outage evidence. |
| A10 server-side requests | Provider addresses configured by operator. No ticket-driven remote fetch. | Restrict outbound network and protect configuration. |

## Dependency disposition

The Python audit identified [CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) in Pillow 13.0.0. The advisory concerns ImageMath division or modulo. The application never calls ImageMath. desk/intake.py restricts parsing to PNG and JPEG and verifies dimensions, MIME and extension. A PNG positive case and disguised TIFF rejection are tested. No patched build was reported by the audit. ops/audit.py prints the full finding and allows this exact package, version and advisory in CI until 15 January 2027 or a reported fix, whichever comes first. Keep the full finding visible, review any changes to image processing and update when available. The npm audit reported zero findings. Neither result covers system images. Files are served as downloads, with no antivirus scanner. Do not open untrusted files outside an isolated environment.

## Data handling

Only the approved identity fields, operational keys, timestamps and fictional ticket data belong here. Do not paste credentials into tickets, articles or logs. Operator imports retain Message-ID and disposition for held mail. Keep the original in the protected test mailbox for review. Access is rechecked before inbox handoff and when reading it. A student reporting a restricted incident receives only a creation ID. They cannot follow it, receive restricted details or provide a rating. Handle communication through an authorized security delegate. Weekly backup expiry can extend copy lifetime beyond primary deletion. Approve disposal procedures before live use.

## Workspace and documentation

Queue totals use the same access filter as the underlying rows. Keep filters, search and sorting downstream of this check. Browser history can retain ticket IDs and search terms. Use fictional data, sign out between accounts and close shared browser profiles.

The static handbook, its search index and all assets under /docs/ are readable before sign-in. Review Markdown, raw HTML, diagrams, scripts and the build hook like application source. Never include real case details, private configuration or credentials. The documentation path permits the theme's inline scripts and styles. The application path keeps its separate policy. Both use the same origin, so an untrusted script in the handbook could act with a signed-in user's privileges.
