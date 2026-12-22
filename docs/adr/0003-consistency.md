# 0003 — Serialized workflow and durable escalation

Accepted · 2026-12-22 UTC

## Context and drivers
A late response, stale claim and delayed worker can race. A crash must preserve notification intent and past deadlines.

## Options and decision
In-memory timers are cheap but lose state. A separate broker supports greater throughput but complicates atomic commit. Lock the ticket first, check expected version, then update its targets, history and database outbox atomically. Workers use the same lock order. Model escalation as a breach timestamp on a unique target so work can continue. Capture test handoffs by unique delivery ID.

## Consequences
Short transactions serialize individual tickets. Keep network I/O outside them. Poll indexed deadlines, recheck on mutations and monitor lag. Disk and polling load grow with history. Real delivery would need an idempotent external relay and fresh authorization at dispatch. Test with independent database connections and injected UTC instants.
