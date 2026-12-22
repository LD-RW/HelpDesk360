# 0004 — Isolated pilot deployment

Accepted · 2026-12-22 UTC

## Context and drivers
A clean checkout must boot without campus DNS, existing credentials, SMTP or paid infrastructure. The course requires a simulated provider and test relay. Never send real mail.

## Options and decision
A hosted provider and mailbox give realistic delivery but require external accounts and authorization. Per-developer processes simplify debugging but drift across machines. Use Compose, a loopback TLS gateway, dedicated Keycloak realm with generated test credentials, PostgreSQL volumes, and separate API and worker containers from one image. Use authenticated operator input for the test mailbox, and capture delivery as a durable recipient inbox. Keep uploaded bytes with their ticket.

## Consequences
A single command can initialize local state. The trust boundary includes the host, gateway and private network. The local certificate needs explicit trust. Test identity mode, captured handoffs, single-host volumes and local backup copies limit this to an isolated rehearsal. Require a separate hardened host, trusted certificates, per-user credentials, monitored off-host backups and recovery rehearsal before any external pilot.
