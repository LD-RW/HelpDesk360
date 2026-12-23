# HelpDesk360 delivery roadmap

Baseline is the November 2026 revised mid-report, PMP 4, 5 and 12–18. The initial repository (2540d1f) contains only a project description. The more specific five-person scope governs. All sponsor decisions D01–05 remain proposals. This implementation uses fictional accounts and test communications only.

| Phase | Depends on | Tasks and evidence needed to close |
| --- | --- | --- |
| [x] 1 Foundations | PostgreSQL, test identity | Map five roles, seed versioned routes, validate intake and private files. F01/02/04 and all nine pairs must pass with no partial writes. |
| [x] 2 Operations | 1 | Serialize claims and transitions, persist clocks and outbox, authorize threaded mail. F03/05–08 must cover conflicts, pause, deadlines, replay and retry. |
| [x] 3 Pilot features | 2 | Gate changes, reopen, auto-close, survey, publish articles, filter reports and audit. F09–13/16 and security isolation must pass. |
| [x] 4 Interface | 1–3 | Deliver five responsive journeys, test typed build and browser interactions including mobile. |
| [x] 5 Delivery | 1–4 | Wire TLS, Keycloak, DB, worker, backup and CI. Rehearse clean start, login, restore and check coverage, load and accessibility. |
| [x] 6 Handover | 1–5 | Verify guide, trace tests, review risks and document release evidence and gaps. |
| [ ] External acceptance | 6 | Sponsor decisions, independent network and outage exercise, 5 timed participants under 60 s in ≤3 screens, browser/AA review, security clearance, daily backup evidence, semester availability ≥99.5% 07–22 Amman, named on-call and sign-off. |

Keep the web client in web/, Django entry points and configuration in config/, the transactional domain and management commands in desk/, checks in tests/, deployment assets in ops/ and decisions in docs/adr/. Review each phase against the test IDs before checking it off.

## Risks and boundaries

- R1/2/6/11. Pin UTC targets and serialize state changes under PostgreSQL. Test exact equality, concurrent actors and new cycles.
- R4/9. Filter by scope before serialization and aggregation. Limit private uploads and minimize stored mail.
- R3/5/7/10/12. Use independent identity, captured deliveries with replay protection, worker health and restore drills. Fallback to the shared test inbox during outages.
- R8/13/14. Prioritize the approved journeys and reproducible seed. Reserve real participant and device checks for acceptance.
- Defer FR-14 in full, FR-15 and inline suggestions per D02. No native clients, other departments, CMDB, telephony, remote control, chatbot or problem analytics. Asset inventory is a later release. Course governance, hours, dates and approvals require real team evidence.

## Increment evidence

- Phase 1 API checks passed against PostgreSQL 17. Five foundation tests exercise subject binding, expired sessions, CSRF, nine rules, restricted visibility for every seeded identity and upload rollback. Provider and gateway verification belongs to phase 5.
- Phase 2 passed 11 cumulative tests on PostgreSQL. Two connections produced one 200 and one 409. Dual workers, an exact-deadline response, pause/resume and forged or replayed mail passed. Test relay handoff is the sent timestamp in the recipient inbox.
- Phase 3 passed 17 cumulative PostgreSQL tests with 87.62% statement coverage. Sample totals are 2,000 tickets, 200 open, 400 restricted and 1,600 visible to the ordinary manager.
- Phase 4 passed TypeScript, formatting and production bundling. The 360 px to desktop journey with axe scans passed on Chromium, Firefox and WebKit. Actual Safari and Edge remain external checks.
- Phase 5 local rehearsal passed on a clean clone, independent database restore, three browser engines and 200 concurrent requests per class. Hosted checks passed on the original PR baseline. External gates remain open. See the final report for audit and evidence limits.
- Phase 6 local review and handover are recorded in [the engineering report](final-report.md). That baseline covered 22 backend tests and six engine journeys. No sponsor or public deployment action was taken.

## Interface and documentation follow-up

| Work | Dependency and acceptance |
|---|---|
| [x] Ticket discovery | Apply owner and security scope before search, counts, group filters and ordering. Check combined filters on PostgreSQL. |
| [x] Workspace | Use the existing client and role contracts. Verify queue, history, mobile layout, forms and reporting in browsers. |
| [x] Handbook | Build all topics with MkDocs strict mode, include Windows, Arch and Debian/Ubuntu onboarding. Check search, diagrams, links and HTTPS integration. |

The [latest validation record](final-report.md) covers 24 backend tests and twelve browser runs. The OS instructions still need fresh Windows and Debian-family installations.
