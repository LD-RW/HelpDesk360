# HelpDesk360 engineering report

23 December 2026 UTC · SE440 CSP_14 · local pilot · branch codex/helpdesk360

## Delivery assessment

The working system replaces untracked mailbox requests with owned tickets, explicit change decisions and independently timed service obligations. The five-person implementation covers all 14 in-scope functional requirements, including the simulated mailbox, articles and surveys. FR-14, FR-15 and inline suggestions remain deferred under the proposed scope. The complete [requirements matrix](requirements.md) distinguishes local evidence, exclusions and open acceptance gates. No sponsor decision or external rollout has been recorded.

**Recommendation.** Use this build for an isolated demonstration with fictional identities. Hold a public university deployment pending security, network, privacy, user and operational acceptance. All results below are local rehearsals.

## Workspace and handbook update · 23 December

The [workspace](interface.md) adds scoped ticket totals, title and ID search, queue ordering, mobile layouts, bookmarked ticket details and navigation that preserves filters. The [MkDocs handbook](index.md) ships in the gateway and is searchable before login. Start with the [Windows](getting-started/windows.md), [Arch](getting-started/arch.md) or [Ubuntu and Debian](getting-started/ubuntu.md) guide.

- **Backend** — 24 tests passed on PostgreSQL 17, including access filtering and search beyond page one. Statement coverage reached 87.77% of 883 statements. Ruff, Django checks and migration checks passed.
- **Browser** — All 12 Playwright runs passed on EndeavourOS, with four workflows each in Chromium, Firefox and WebKit. The new regression checks that fast filter changes survive opening a ticket, reloading and going back. The handbook test checks local search, setup guides at 360 px and five diagram containers. Tagged axe scans covered intake, detail, queue and management reporting.
- **Performance** — A separate read-only run of the queue burst in web/load.mjs after adding totals returned 200 of 200 within two seconds, zero errors and p95 of 992 ms on the populated pilot. It used one technician session on loopback. The creation figures below come from the earlier rehearsal.
- **Build** — Strict TypeScript, Prettier, bundling and strict MkDocs builds passed. npm audit and a separate audit of the pinned handbook packages reported no known vulnerabilities. The application dependency review below is separate.
- **Limits** — The host is Arch-based. Fresh Windows, Ubuntu and Debian installations remain unverified. See [PR 1](https://github.com/LD-RW/HelpDesk360/pull/1) for revision-specific hosted results.

## What to demonstrate

| Implemented capability | Access and expected outcome | Boundary |
|---|---|---|
| Simulated SSO and five roles | University sign in → role-specific workspace | Local Keycloak and shared demo password |
| Ticket intake, private files, routing and priority | Student → New ticket → Network, High/Medium gives one Networks owner and P2 | Up to four private TXT/PNG/JPEG files, 10 MiB total |
| Mailbox | Operator → mailbox command → create, replay, reply or held ID | Authenticated envelope supplied by operator, no external polling |
| Queue and assignment | Tech 1 → Tickets → Assign → Start work | Current version and eligible same-team technician |
| Live changes | Approver → Pending approval → Approve or Reject | Only designated approver. Assignment follows approval |
| Public replies, notes, waiting and resolution | Support → ticket → Reply, Wait for requester or Resolve | Notes visible only to authorized support. Resolution posts a public code |
| Reprioritization, clocks and escalation | Lead → Change priority, then inspect targets and Inbox | UTC elapsed timing, historical targets preserved, captured handoffs |
| Reopen, close and survey | Requester → resolved record or survey inbox notice | Strictly before 120 h for reopen. Automatic close invites one authorized rating |
| Knowledge | Support → New article. Any user → Search | Immediate publication. No suggestion engine |
| Reporting and audit | Manager → Overview → team, category and date filters | Creation week selection, mean backlog age, per-target compliance and mean score |
| Security and retention | Restricted queues and pre-filtered reports. Worker purges closed data | 24 calendar months for primary records. Copies need approved policy |
| Deployment and recovery | ops/up, worker --check, daily backup and ops/restore-check | Local volumes and self-signed HTTPS |

See the [application guide and demonstration](user-guide.md), [HTTP examples](api/README.md) and [operating procedures](deployment.md) for each workflow.

## Architecture and design

A React and TypeScript UI uses a same-origin NGINX gateway. Django REST Framework validates requests and applies scoped queries. PostgreSQL enforces foreign keys, target and message uniqueness and transactional ticket locks. A worker reuses the same domain rules for closures and escalations. A durable inbox ends the test delivery path. The modular monolith keeps claims, decisions, audit and pending messages atomic without a broker. Private file bytes are included in the same backup. The trade-offs are database growth, polling latency and a single deployment failure domain. See [decisions 0001–0005](adr/README.md), [diagrams](architecture.md), [package inventory](development.md) and [engineering walkthrough](technical-walkthrough.md).

## Original validation record · 22 December

Application baseline 9c9d758, browser suite extended in 1222483, rule and seed version 1. The final rerun included the CI tooling and updated documentation. Tests used Linux, Python 3.13, PostgreSQL 17 and the generated local realm. See [reproduction](testing.md).

| Check | Observed result |
|---|---|
| PostgreSQL unit and integration suite | 22 passed, 865 desk statements, 108 missed, 87.51% coverage. Gate 70% |
| Concurrency | Real concurrent claims gave one 200, one 409 and one assignment event. Two workers and repeat runs produced one event per deadline and two authorized notices |
| Clock boundaries | P2 pause to 17:45, due-time equality, new cycle and one second before versus exactly at 120 h passed |
| Worker drill | Three timed synthetic tickets and five handoffs. Maximum delay 3.188 s in the seeded run and 1.906 s on a clean clone |
| Browser workflows | 6 passed across Playwright Chromium, Firefox and WebKit. Mobile intake, file-independent workflow, approval, assignment, private note isolation, waiting, requester reply, resolve, reopen, reprioritize, audit, publishing, lookup and survey |
| Accessibility | No tagged axe violations or horizontal overflow on tested intake and detail at 360 px and manager screen at 1280 px. No full AA certification |
| HTTPS benchmark | Seeded loopback run, 200 concurrent clients per class. Creation p95 735 ms, queue p95 663 ms. Both 200/200 below two seconds, zero request errors. Initial smaller run 786 and 728 ms respectively |
| Backup and restore | Restored a 208-ticket snapshot and then a 2,208-ticket archive to isolated Postgres. Latter contained 30 categories and 4,416 targets. Source ticket count matched. Daily cadence not observed for 24 h |
| Build and startup | Frozen Python install, npm ci, strict TypeScript, Prettier, esbuild, Ruff lint and format, Django check and migration drift checks passed. Compose booted six services. Clean local Git clone built from generated configuration, passed HTTPS health, timing drill and Chromium journey |
| API and CLI | Authenticated curl creation returned ID 2207. The documented console comment on a fresh record returned HTTP 200, ID 2221 and version 2. Mail CLI returned created, replay and reply. Final worker check was healthy with no unsent items |
| Dependency and security | npm audit reported zero findings. Raw pip-audit exited nonzero with CVE-2026-137940 on Pillow 13.0.0. The affected ImageMath operations are unused. The CI review prints the finding, allows only this reviewed version until 15 January 2027 or a reported fix, and fails on other findings. See [security disposition](security.md) |

The performance tool uses separate TLS connections and one authenticated session per role. It does not measure 200 independent logins, WAN latency, sustained capacity or a semester of availability. Synthetic timestamps and report counts are test fixtures. Historical sample audit data is abbreviated. Later tests added more records than the restore snapshot.

During validation, a CSRF failure on sign-out, stale provider session, rate limiting of identity assets, Gunicorn home permissions and one unreadable container source file were corrected and retested. The seed test originally omitted four restricted rows from its expected total. The corrected test asserts both restricted and visible counts. Playwright needed temporary Ubuntu ICU and XML libraries on this host. npm reported a blocked optional esbuild postinstall during clean install, but the platform binary built successfully. Node also emitted a color-setting warning. Django deploy checks W005 and W021 remain for HSTS subdomain coverage and preload, deliberately outside the local TLS scope.

## Quick start

Run from this checkout on a Docker host with Compose v2+, OpenSSL, curl and Python 3.10+. The launcher builds both images, generates local secrets and migrates and seeds the database. The current workspace already contains simulation data.

```sh
ops/up
curl --cacert .private/cert/local.crt https://localhost:8443/health
grep '^DEMO_PASSWORD=' .env
```

Open https://localhost:8443 after checking the fingerprint per the guide. Sign in as student. Submit an ordinary Network ticket. Sign out and use tech-1 to assign it, start work and post a resolution. Return as student to verify the public activity. Use manager to inspect reporting. Use `docker compose exec -T api python manage.py drill` for an accelerated closure example. Run `docker compose stop` to pause the pilot.

## History and handover

The original 2540d1f README was preserved in history. 1bd4a56 defined the roadmap and architecture. 3f7a395 locked toolchains. 9621873 introduced identity and intake. 63e5138 added serialized workflow, timers and mail. 3429ad0 added reports, knowledge and seed history. 2074a4b fixed provider logout. 7c892bb delivered the UI. 69de915 added the live drill. 9c9d758 provisioned Compose. 7f87f58 added CI, 232aa3c the user and API guides, 1222483 the expanded journeys and d7a8fb4 the handbook and traceability. The baseline review was published on the feature branch in 184078b. The queue API followed in 9efb118, pagination coverage in dfad0fe and the workspace in a699ecd. Generated credentials, installed dependencies, reports from tools and build output are ignored. Local Docker volumes contain only synthetic records. Pilot services remain running for inspection.

## Open work in priority order

1. **Required before external use.** Obtain sponsor decisions on D01–05 including target rules, security delegates, privacy and operating responsibilities. Harden identity and credential separation, obtain trusted TLS, update Pillow when patched, scan container images, restrict runtime grants, configure alert routing and independent encrypted backups. Verify retention for copies and fallback communications. An independent security review remains outstanding.
2. **Required for acceptance.** Complete representative user timings, keyboard and screen reader review, branded browser and physical phone checks, external outage rehearsal, sustained independent-user load, daily backup evidence and measured 07:00–22:00 availability. OS-specific clean-machine installation beyond this Linux environment, live email delivery, cross-host cutover and actual campus integration were not tested. No real hours, earned value or human sign-off are inferred.
3. **Optional improvements.** Add a trusted mail adapter and external delivery receipts if the pilot expands. Measure worker lag and database size before introducing batched claims, comment pagination, full-text indexing or private object storage. Add container digest automation and a standard browser runner. Consider asset management next, then revisit deferred items only with sponsor approval.
