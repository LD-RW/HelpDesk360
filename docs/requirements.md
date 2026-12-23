# Requirements and evidence

Source is the revised November 2026 planning baseline, PMP 4 and PMP 16. Implemented means locally demonstrated within the fictional pilot. Sponsor acceptance is separate. In this table paths are relative to desk/ for Python components. F refers to tests/test_foundation.py, O to tests/test_operations.py, P to tests/test_pilot.py and B to web/journey.spec.ts. See [run instructions](testing.md) and the [engineering report](final-report.md).

| ID | Status | Component | Acceptance evidence and limit |
|---|---|---|---|
| FR-01 M | Implemented | identity, policy, ops/bootstrap.py | F01, N05, B. Real local OIDC, five role mappings and missing/expired session rejection. Fictional allowlist only |
| FR-02 M | Implemented | intake, views, web/tickets.tsx | F02 and B. Return ID or reject invalid input without partial rows. Four files, 10 MiB total |
| FR-03 S | Implemented for test mailbox | mailbox, management/commands/mailbox | O F03 and CLI rehearsal. One ticket per ID, one authorized reply, replay and forged or unknown holds. Trusted stdin, plain text |
| FR-04 M | Implemented | policy, intake, management/commands/seed | F04, F02, N05, T01. Nine pairs, one route and two pinned deadlines. Proposed v1 |
| FR-05 M | Implemented | workflow.assign, models.Ticket | O F05/T03. Separate PostgreSQL transactions yield one 200, one 409 and one audit. Team eligibility enforced |
| FR-06 M | Implemented | workflow.transition and comment, views.detail | O F06 and B. Deny invalid states and empty code, hide internal notes, publish resolution |
| FR-07 M | Implemented | clocks, models.Target | O F07/T02 and pause_both. 17:45 example, persisted targets, completed response unchanged |
| FR-08 M | Implemented | clocks.evaluate, jobs, management/commands/drill | O F08, handoff_retry, T02, real worker drill. Two unique notices per missed target within 60 seconds in rehearsal. Captured handoff only |
| FR-09 M | Implemented | workflow.approval and assign | P F09/T04, B. Designated decision and assignment precede start. Rejection terminates |
| FR-10 M | Implemented | workflow, policy | P F10/T05, B. Owner reply and reopen one second before cutoff, preserve history |
| FR-11 S | Implemented | jobs, clocks, workflow.survey | P F11/T05 and B. Deny at cutoff even before worker, close once and rate once. Security overrides invitation |
| FR-12 S | Implemented within D02 | knowledge, web/src.tsx | P F12 and B. Publish, browse, find. No inline suggestions |
| FR-13 M | Implemented | reporting.dashboard | P F13, sample and B. Scoped open total, SLA, average age, satisfaction and creation filters |
| FR-14 S | Deferred | None | F14 deferred. Merge and relation links excluded by proposed D02 |
| FR-15 C | Deferred | None | F15 deferred. No public incidents page |
| FR-16 M | Implemented | intake.audit, reporting.audit | O F05/F08, P F09/F16, B. Actor, action, ticket, time and details on assignment, priority, approval and escalation |
| NFR-01 | Local benchmark passed | web/load.mjs | 200 parallel requests per class, ≥95% below 2 s. Shared sessions and loopback limit generalization |
| NFR-02 | Pending field evidence | compose.yaml, deployment runbook | Local independence and probes available. Need external outage drill and ≥99.5% over 07–22 pilot window |
| NFR-03 | Pilot controls verified | nginx.conf, config/settings.py, identity, policy | F01/F02, O F06, B. Secure cookies, HTTPS, CSRF and scoped private objects. Local certificate. No public export |
| NFR-04 | Review open | docs/security.md, ops/audit.py | Static review and package scans. One reviewed Pillow finding. No independent clearance or image scan |
| NFR-05 | Primary controls verified | policy, jobs.purge, views | F N05, P F11/F13. Security isolation and 24 calendar months after closure. Backup disposal approval pending |
| NFR-06 | Partial evidence | web/style.css, journey.spec.ts | WCAG A/AA axe subset passed. Full manual keyboard, assistive technology and AA sign-off outstanding |
| NFR-07 | Partial evidence | web components, browser suite | 360 and 1280 px, Chromium, Firefox and WebKit passed. Actual branded Chrome, Edge, Safari and phones pending |
| NFR-08 | Passed | tests/, .github/workflows/verify.yml | 87.77% desk statement coverage versus 70% threshold |
| NFR-09 | Local restore passed | ops/backup, ops/restore-check | Startup and daily schedule implemented. Verified 2,208-row restore. Long-running daily records and off-host storage pending |
| NFR-10 | Local pass | ops/up | Fresh local clone one-command deployment and login journey. External provisioning remains pending. See the pull request for hosted checks |

## Workspace and handbook follow-up

Queue discovery extends the visibility controls in NFR-03 and NFR-05. The PostgreSQL regression covers role-scoped totals, group filters, exact ID and title search, ordering and pagination. The [browser suite](testing.md) exercises the controls in web/queue.tsx and checks history restoration. The [handbook](index.md) extends NFR-10 with a strict image build, local search and operating system guides. Rendering instructions in a browser does not verify a clean installation on that operating system.

## Objectives and project controls

- OBJ-1 has a three-screen list → form → detail journey. Five human timings and friction notes remain open.
- OBJ-2, OBJ-3 and OBJ-4 have F05, the running drill and scoped reporting evidence. OBJ-5 needs external acceptance, accessibility review and security clearance.
- OBJ-6 needs real team timesheets and accepted milestones. No earned-value or schedule performance can be inferred from Git history. The 464-hour plan, reserves, JOD figures and benefits are estimates.
- D01 uses proposed UTC durations and reopening rules. D02 governs scope. D03 uses the proposed stack locally. D04 uses fictional restricted delegates. D05 requires team and sponsor confirmation.
- PMP 6–11 and 17–20 include human tasks such as staffing, presentations, releases, risk reviews, support coverage and sign-off. None is asserted complete by application tests. Keep acceptance evidence separate from simulations. Asset management, remote desktop, voice, chatbots, cross-department desks, native apps and advanced problem analytics remain outside scope.
