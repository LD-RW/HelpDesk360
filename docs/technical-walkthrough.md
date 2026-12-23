# Maintaining HelpDesk360

Read [the boundaries and state machine](architecture.md) first. The core invariant is one non-null owner team and one nullable technician reference per ticket. The second invariant is that every action and every derived view must respect the actor's current scope. The third is that a pending service target cannot be silently erased by a late action.

## Source map and dependencies

| Location | Responsibility and callers |
|---|---|
| manage.py, config/wsgi.py | Management and Gunicorn entry points. Both choose config.settings |
| config/settings.py, config/urls.py | Secrets, middleware, PostgreSQL, DRF defaults, time zone, provider addresses, URL dispatch and public DB health |
| desk/models.py, migrations/ | Django schema and ordered migration history for services, queries and jobs |
| desk/identity.py | OIDC exchange, allowlist binding, DB sessions, CSRF authentication and logout |
| desk/policy.py | Role predicates, visible queryset, state names, active version, matrix and durations |
| desk/intake.py | Pair and Intake serializers, binary checks, ticket creation, target and audit helpers. Called by views and mailbox |
| desk/workflow.py | Versioned commands and state guards. Called by HTTP and authorized inbound replies |
| desk/clocks.py, desk/jobs.py | SLA updates inside ticket transactions, scheduled selection, relay, queue health and retention |
| desk/mailbox.py | RFC message parsing and duplicate suppression. Trusted input comes from management/commands/mailbox.py |
| desk/views.py, knowledge.py, reporting.py, errors.py | HTTP contracts, pagination, projections, publication, scoped aggregation and failures |
| desk/management/commands/ | seed installs reference rows, sample creates history, drill exercises a running worker, worker polls jobs, mailbox ingests stdin |
| web/api.ts, ui.tsx | Wire types, dates, HTTP and CSRF, loading, forms, pagination, brand and campus illustration |
| web/src.tsx, queue.tsx, tickets.tsx, style.css | Session bootstrap, navigation, article and reporting screens, queues, ticket forms, responsive theme |
| web/index.html, tsconfig.json, style.d.ts, package*.json | HTML entry, strict compiler settings, CSS declaration, npm commands and lock |
| tests/, web/journey.spec.ts, web/playwright.config.ts, web/load.mjs | PostgreSQL fixtures and regressions, real federated journeys and HTTPS bursts |
| pyproject.toml, uv.lock, ruff.toml | Python environment, test discovery, locked resolution, checks and formatter |
| Dockerfile, compose.yaml, ops/ | Two image builds, gateway, bootstrap, database initialization, daily archive, restore smoke and audit review |
| mkdocs.yml, ops/handbook/, ops/docs.txt | Handbook navigation, template, local diagram assets and locked documentation tools |
| .github/workflows/, docs/, CONTRIBUTING.md | CI, operating knowledge, decision history and review rules |

## Startup, shutdown and trust

ops/up sets the root directory and fails on a failed step. ops/bootstrap.py creates high-entropy local configuration and deterministic realm subjects. Read .env.example as an inventory. Values are injected by Compose. Standalone Python commands use actual environment variables. No dotenv reader runs in Django. Private files are excluded from Git and image contexts.

PostgreSQL runs ops/database.sh only on a new volume. The desk role owns the schema and has no cluster administration on a fresh pilot. Keycloak imports the desk realm, client and users. The API waits for the DB, runs migrations and seed, then execs Gunicorn with three processes and eight threads each. The worker waits for the API. The NGINX build uses npm ci, strict tsc and esbuild to produce app.js, app.css and the Inter font. A separate Python stage builds the [handbook](handbook.md) with MkDocs. NGINX serves the static output at /docs/. TLS terminates at NGINX. HTTP is private inside the Compose network. The health URL deliberately accepts internal HTTP for the container probe.

When stopping, Gunicorn handles process signals and Django releases request connections. The management worker traps SIGINT and SIGTERM, finishes its current pass and wakes from its interruptible wait. A hard stop rolls back incomplete SQL transactions. Persisted deadlines, unsent messages and PostgreSQL volumes survive restarts. Backups are renamed only after the archive listing succeeds. Preserve the local configuration for the corresponding volume.

## Data and integrity

```mermaid
erDiagram
  Team ||--o{ Category : routes
  Team o|--o{ Person : membership
  Team ||--o{ Ticket : owns
  Person ||--o{ Ticket : requests
  Person o|--o{ Ticket : assigned
  Person o|--o{ Ticket : decides
  Rule ||--o{ Ticket : applies
  Category ||--o{ Ticket : classifies
  Ticket ||--|{ Target : cycles
  Ticket ||--o{ Comment : discussion
  Ticket ||--o{ Attachment : includes
  Ticket ||--o{ Event : history
  Ticket ||--o{ Message : handoffs
  Ticket o|--o{ Mail : threads
  Ticket ||--o| Survey : rating
  Person ||--o{ Article : publishes
```

Django uses big integer keys except UUID delivery IDs. PROTECT preserves referenced people, routes and policy. CASCADE removes ticket-owned data at disposal. Target has one row per ticket, cycle and kind. A breach is its timestamp. Message additionally enforces uniqueness by ticket, recipient and reason including cycle. Message-ID is unique across accepted and held Mail. Survey has a one-to-one foreign key and score check. Heartbeat is a singleton row keyed by 1. Session data resides in django_session. No Django user password table is used.

The schema preserves team, route version and rule pointer per ticket. Categories are mutable reference rows. Change team mapping by updating the category with an incremented version through a reviewed data migration. Existing owners stay pinned. Keep old Rule rows immutable by convention. Bump VERSION and add all nine new rows before activating changed policy. seed creates missing records only. Exercise all pairs, dashboard denominators and reprioritization on pre-existing tickets. Roll back by restoring the previous active version while retaining old and new rows for references. An approval in the application only authorizes that particular change ticket.

## Request flows

### 1. Authenticate and read

App requests /api/me on mount. Missing identity displays Welcome. /auth/login redirects to the fixed realm through Authlib. The library manages state, nonce, PKCE and token validation using configured issuer, client and key endpoint. The callback rejects expired claims, an unverified email, unlisted or inactive people and mismatched subjects. identify locks the matching record during first binding. A successful callback flushes the prior session and records the person ID and refresh credential for provider logout. The browser receives a secure HttpOnly session cookie and a readable CSRF cookie from me. Session lifetime is bounded by the ID token and 30 minutes. No refresh loop extends login.

Session.authenticate resolves current grants each request and explicitly invokes DRF CSRF checks on writes. Client role tests improve navigation only. visible is a lazy queryset intersecting the security condition with ownership, support team or assigned approval. Managers may inspect permitted tickets and reports. Support alone receives internal notes. Attachments and notifications reuse the scoped queryset. Unauthorized object reads yield 404. Denied actions inside scope yield 403. A change in membership takes effect on the next request and is checked again at inbox handoff.

### 2. Create and route atomically

```mermaid
sequenceDiagram
  actor User
  participant UI as NewTicket
  participant API as tickets
  participant Service as intake.create
  participant DB as PostgreSQL
  User->>UI: Submit Network, High, Medium
  UI->>API: POST multipart with CSRF
  API->>Service: requester and data
  Service->>DB: Look up category, rule and optional approver
  Service->>Service: Verify required fields and private files
  Service->>DB: Insert ticket, bytes, two targets and audit
  DB-->>API: Commit
  API-->>UI: 201 and id
  UI->>API: GET scoped detail
```

Pair.validate binds the versioned rule with a unique indexed lookup. The support team is copied from the category. The client never chooses owner, priority, deadlines or requester. Upload processing is O(total bytes) with bounded memory for up to four files and 10 MiB total plus parser overhead. Image verification checks the declared type, suffix, format and pixel bounds. Text must decode as UTF-8 without NUL. The gateway caps the request first. Binary storage trades DB growth for atomic creation, private downloads and simple restore. To adopt object storage, introduce a private quarantine and cleanup policy with authorization and transaction failure tests.

### 3. Claim, approve, resolve and race

A detail form sends its observed version and operation. config/urls.py registers the exact ACTIONS keys. mutate chooses a serializer and handler, checks input, obtains the visible ticket with SELECT FOR UPDATE OF self, reads the clock after locking and checks the version. This implements optimistic client concurrency with a short server-side lock. Two claims of one version serialize. The loser observes a different version, returns 409 and writes no history. Refresh before deciding whether the action is still appropriate. PostgreSQL tests use two real connections because a single mocked repository cannot demonstrate this behavior.

clocks.evaluate runs before the successful action. mutate increments the row version, invokes the handler and saves the ticket in the same atomic block. Handler failures roll back all writes. A worker will still observe any outstanding deadline. Assignment validates an active owner-team technician. Approval verifies the designated actor, separation from requester and pending state. Approval unlocks assignment. A rejection stops work. Start checks both assignment and approval for live changes. The resolution code creates a public human comment and completes the current resolution. Reopen increments the cycle, retains the first response and existing history, clears the active cutoff and creates a new resolution target.

### 4. Deadlines and handoff

For each eligible target, due = cycle start + versioned duration + accumulated eligible delays. A support internal note leaves clocks unchanged. A public support reply completes the response. Entering Waiting stamps only unbreached outstanding clocks with future deadlines. A requester reply restores work and shifts each paused due time by the same elapsed interval. A lead can recompute eligible targets outside Waiting with the latest rule. evaluate records overdue targets before and after reprioritization, preserving completed or breached history. Exact equality is late. The reopen cutoff is 120 elapsed hours. Closing locks the same ticket and checks the current state and cutoff.

```mermaid
sequenceDiagram
  participant W as Worker
  participant DB as PostgreSQL
  participant C as clocks.evaluate
  participant I as Inbox
  W->>DB: Find due tickets and lock one
  W->>C: Recheck live state and time
  C->>DB: Save breach, event and unique pending messages
  DB-->>W: Commit
  W->>DB: Lock pending UUID and recheck recipient
  W->>DB: Set sent once
  I->>DB: Query sent messages in current scope
```

tick polls every ten seconds plus processing. The partial due index avoids scanning completed targets. Each pass selects outstanding deadlines and due closures, then locks tickets individually and rechecks. It separately locks each unsent message. A crash between these transactions leaves pending intent. A later run retries. A revoked recipient remains pending and makes lag visible. Operators must review assignments and authorization. There is no external mail delivery guarantee. To add a real relay, lease a batch, send outside the lock with the existing UUID as idempotency key, record acknowledgement and test timeouts and duplicate callbacks.

### 5. Thread mail safely

The mailbox command reads at most 128 KiB plus a sentinel byte. receive parses one plain text message. get_or_create reserves its unique ID inside an atomic block. Validate the trusted envelope separately from From. For a new message, call the same intake service. For a reply, look up the parent in the actor's visible records, lock the ticket and use the same comments command. A forged or unmatched reply leaves only a held ID and timestamp. Concurrent replay waits on uniqueness. New invalid IDs cannot be reserved. Do not expose the command as a public mail endpoint. A future adapter needs authenticated delivery metadata, MIME policy and an operator-held original.

### 6. Reports, knowledge and client state

PageNumberPagination limits queue, inbox, audit and article pages to 20. Queue reads use joined references and prefetched targets. The server computes the five totals over the authorized queryset before applying the selected group, search, exact state and priority. A full HD number selects one primary key. A title fragment uses case-insensitive substring matching. Priority order uses ascending ticket ID to break ties. Counts and substring searches can cost more than the page itself on large queues. Rendering costs O(page rows + target history). Detail loads the whole activity stream, a potential limit for long cases. Reporting filters the scoped queryset first. A selected local date becomes a half-open Monday-to-Monday creation interval. Audit selection follows ticket creation week. SQL counts each target as met, missed or pending. Already due outstanding targets count as missed even before the worker runs. Survey averages omit missing ratings. Aggregation cost grows with matching rows. Article substring search scans text. Add PostgreSQL full-text indexing only after measuring a need.

React reads the view and ticket number from the URL fragment. For example, `#Tickets?group=open&priority=P2` selects open P2 work. Opening a ticket from that list carries the query into the detail route. Reload, Back and Forward restore the selection while signed in. The browser sends queue parameters to the scoped API and the server checks each detail request independently. Form drafts are held only in memory. useData ignores results from a view that has unmounted or changed paths. Forms show API errors and disable the submitting fieldset. Successful detail actions refetch the record. There is no polling on the screen. For stale decisions refresh and reapply deliberately. Never silently repeat non-idempotent POSTs. Date rendering explicitly selects Asia/Amman. Styles collapse columns, wrap navigation and retain visible focus at small widths.

## Extension and diagnostic path

1. Reproduce with a fictional fixture in tests. Decide who may see the new data and include a denied case, direct access, derived data and failure rollback.
2. Introduce a migration for stored fields, review SQL and add constraints. Use a serializer and a narrow ACTIONS handler for new changes. Keep the ticket-first lock order. Add corresponding audit details without duplicating ticket content.
3. Extend web/api.ts, the relevant form and browser test. Verify keyboard operation, constrained widths, error recovery and stale versions. Update [API](api/README.md), guide and trace matrix.
4. Run [all checks](testing.md). Inspect query plans on synthetic data before indexing or partitioning. Future scale risks include large file volumes, unbounded comment history, offset pagination, worker catch-up batches and repeated scans. Bound batches and monitor lag before adding infrastructure.
5. Record a new ADR for a material change. [ADR 1](adr/0001-stack.md) compares a service split and templates, [ADR 2](adr/0002-access.md) covers provider choices, [ADR 3](adr/0003-consistency.md) explains the broker alternative and [ADR 4](adr/0004-local-pilot.md) records the deployment trade-off. Run the restore drill and review [operations](deployment.md) before release.
