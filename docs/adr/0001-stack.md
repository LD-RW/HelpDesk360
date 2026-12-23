# 0001 — Modular monolith and typed client

Accepted · 2026-12-22 UTC

## Context and drivers
Four teams share one workflow. Five contributors need transactions, accessible forms and a reproducible deployment with little operations work.

## Options and decision
Server templates simplify builds but complicate interactive queues. Splitting services allows independent scaling but adds distributed writes. Adopt PMP 5 React with TypeScript and Django REST Framework over PostgreSQL. ORM constraints and row locks support concurrent claims where a simpler SQLite file would serialize unrelated writers.

## Consequences
Share one domain package between HTTP and scheduled processes. Ship compiled assets on the same origin. This requires two toolchains and a database even for integration tests. Keep API contracts explicit, pin dependencies and test against PostgreSQL. Store bounded attachments in the database for transactional rollback and consistent backups. Monitor database size as uploads grow.
