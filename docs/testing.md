# Test strategy and reproduction

Use [development setup](development.md) first. Run these from the root in the activated, isolated test shell.

```sh
ruff check
ruff format --check
python manage.py check
python manage.py makemigrations --check
python -m pytest -q --cov=desk --cov-fail-under=70
python manage.py check --deploy
pip-audit --local
python ops/audit.py
(cd web && npm run check && npm run build && npm audit)
```

Ruff covers Python formatting, imports and static analysis. TypeScript uses strict mode. Pytest creates and destroys a PostgreSQL test database. Fixtures bootstrap fictional users and an injected instant. Foundation tests cover authorization and intake. Operations tests use two threads, a barrier and distinct connections for real contention. Pilot tests compare explicit report totals and clock boundaries. Statement coverage includes desk commands and migrations. A result below 70% fails. Run one case with e.g. `python -m pytest -k f07 -vv`. Deployment warnings and the raw pip-audit nonzero finding are recorded in [security review](security.md). The reviewed CI gate prints that finding and stops on new, fixable or expired findings.

In a fresh terminal use a disposable pilot. These commands insert persistent synthetic records. Run sample before creating any tickets or omit it for an already populated stack.

```sh
ops/up
docker compose exec -T api python manage.py sample
docker compose exec -T api python manage.py drill
cd web
npm ci
npx playwright install --with-deps chromium firefox webkit
npm test
node load.mjs
cd ..
ops/restore-check
```

Playwright's dependency installer can request OS package privileges on supported Linux hosts. Use a dedicated Ubuntu test runner. The suite uses the generated local password and ignores only browser certificate errors for this self-signed local stack. It checks mobile intake and detail at 360×800, then decisions, work, pause/resume, resolution, reopening, reprioritization and audit at 1280×900. A second journey uses the Docker drill, publishes and searches an article and submits an invited survey. A third journey combines group, exact ID, priority and sort controls, reloads a detail and returns to the filtered queue. The fourth opens the signed-out handbook, searches for “reopen”, checks each mobile setup page and verifies the five rendered diagram containers without external requests. Expect four tests per engine, twelve in total. Axe runs WCAG 2.0/2.1 A/AA rules on four application screens and tests horizontal overflow. Test failures produce local diagnostic snapshots under web/test-results. Never publish them without redaction. Run a single engine with `npm test -- --project=firefox`. WebKit is useful engine coverage. Actual Safari and Edge and keyboard/screen reader assessment remain required.

The drill creates three historical tickets with deadlines five seconds ahead, then checks five captured handoffs and a 60-second maximum against the running worker. load.mjs uses a real trusted local certificate and two OIDC sessions. It opens 200 concurrent HTTPS requests with separate connections for creation, then another 200 for queue reads. It excludes login and client rendering. The script fails if fewer than 190 per class finish under two seconds or any error occurs. Compare cold and warm runs separately, record platform, seed, revision and contention. Measure unique-user sessions and sustained load separately before rollout. The default startup backup may predate the sample. Follow [deployment](deployment.md) to refresh and compare it.

CI in .github/workflows/verify.yml runs static checks, a PostgreSQL suite, frontend verification, a [strict MkDocs build](handbook.md), Compose smoke, timed dispatch, restore, browser journeys and dependency checks on pushes and PRs. Load runs separately to avoid measuring a shared runner. Use the pull request checks for the result on each revision.

## Human acceptance record

For each of at least five representative volunteers record an anonymous participant code, browser, viewport, start at signed-in ticket list, elapsed time to receipt, screens, success and friction. Target under 60 seconds and at most three screens. Use no real requests. Check tab order, visible focus, labels, error recovery, screen reader announcements, zoom and contrast across login, intake, queue, work, survey and reporting. Repeat on current Chrome, Edge, Safari and Firefox. Attach evidence, revision, dates and open defect severity, owner and retest results to the release review. Sponsor decisions and availability measurements are separate gates.
