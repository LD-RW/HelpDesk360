# Troubleshooting a pilot

From the repository root, start with these read-only checks. Keep console output private and redact cookies, URLs with query strings, user information and secrets before reporting a defect.

```sh
git status --short --branch
docker version
docker compose config -q
docker compose ps -a
docker compose logs --tail 40 api worker identity gateway backup
curl --cacert .private/cert/local.crt https://localhost:8443/health
```

If config complains about missing variables before first boot, run ops/up. The other checks assume the local files and running services already exist.

## Installation and containers

| Symptom | Diagnose | Resolve and verify |
|---|---|---|
| Docker socket denied or daemon unavailable | Check the Server section of `docker version` and the selected context with `docker context show` | Start the intended engine and restore approved account access. Do not make the socket world-writable. Repeat the version check. |
| Port already allocated | On Linux run `ss -ltn sport = :8443` or inspect `docker ps` | Stop only a known conflicting test stack. Use the configured localhost address because OIDC redirects and TLS must match. Run ops/up and curl health. |
| Registry timeouts, missing wheels or npm build errors | Run `docker compose --progress plain build` where supported, `uv --version`, `node --version` and check DNS and disk space with `df -h .` | Restore trusted registry connectivity. Use Python 3.13 and the locked toolchain. Run `uv sync --frozen` and `(cd web && npm ci && npm run build)`. Avoid editing locks to bypass a failed download. |
| Secrets missing, short or mismatched | Check only variable names with `cut -d= -f1 .env`. Look for shell overrides. | For a first run without data, move an empty template aside and let ops/up generate new values. With existing volumes recover the corresponding original secrets. Verify configuration with `docker compose config -q`. |
| Invalid certificate or redirect loop | Compare `openssl x509 -in .private/cert/local.crt -noout -dates -fingerprint -sha256` with browser certificate and system time | Use https://localhost:8443 exactly. Renew expired keys as in [deployment](deployment.md). Never ignore a fingerprint mismatch. Confirm curl health with the CA file. |
| 502, 503 or gateway startup timeout | Inspect API and Keycloak logs, then `docker compose exec -T api python manage.py check`. Verify internal DNS with `docker compose exec -T api getent hosts db identity` | Wait for realm import and migrations. Fix unhealthy dependencies before restarting the gateway. Ensure local volume mounts are readable by container users. Rebuild with ops/up and check all six services. |
| Database authentication fails | Compare the intended database volume and local configuration. Try `docker compose exec -T db pg_isready -U desk` | Restore matching PG credentials. When intentionally rotating use a coordinated DB password change and environment update. Confirm a real query through /health. |
| Schema missing or migration conflict | Run `docker compose run --rm --no-deps api python manage.py showmigrations` while db is running | Back up first. Check out the revision corresponding to the schema. Review the migration plan, apply forward migrations with `docker compose run --rm --no-deps api python manage.py migrate --noinput`, then ops/up. Never fake a migration to silence a conflict. |
| sample refuses existing tickets | Read the warning and check the manager totals | Use the current records or a fresh, separately named project per the [guide](user-guide.md). Confirm counts before creating more records. |

## Browser and API

- **Sign-in fails or returns 401.** Check discovery via `curl --cacert .private/cert/local.crt https://localhost:8443/id/realms/desk/.well-known/openid-configuration`. Confirm the exact origin, correct time, active seeded account and corresponding local password. A changed provider subject requires an authorized identity review. Sign out and use a fresh private profile. A 30-minute session expires by design. Success shows the signed-in navigation.
- **403 on logout or writes.** Enable first-party cookies. Use same-origin HTTPS and a fresh session and CSRF pair. Check that the proxy forwards Host and HTTPS and permits same-origin referrers. Try the documented curl example. If only one operation fails, verify role and ownership. Never disable CSRF.
- **404 after reporting a security incident.** This is expected for an uncleared reporter. Confirm the creation ID with the authorized Security lead through the approved private channel. For ordinary records check the requester, team, assigned approver and page number. Verify with the correct fictional account.
- **400 or 413.** Inspect field errors. Supply a current category ID and exact impact and urgency spellings. Remove extra files, reduce total size and use the allowed formats. Reject renamed binary data. Verify that a rejected request did not create a ticket. For 429, wait for the gateway limit to recover and check for an accidental request loop.
- **409 or action missing.** Refresh the detail. Another actor may have claimed it or the cutoff may have elapsed. Verify approval before assignment, assignment before start and In progress before resolution. A resolved case needs a new cycle before more work. Successful writes change the version. Never automatically replay a stale command.
- **No matching results or wrong totals.** Clear filters and press Apply filters. Check ticket creation week, team, visibility and the difference between targets, tickets and survey responses. The sample baseline applies only before other writes. Search articles by a shorter literal substring. Verify with one known ticket.
- **Email held or replayed.** List held IDs with `docker compose exec -T api python manage.py mailbox --held`. Compare original Message-ID, authenticated sender, single From and exact In-Reply-To with the authorized thread. Plain text only. Correct a held message after review with a new unique ID. Do not duplicate accepted intake. Confirm a single comment in Activity.

## Reliability and recovery

- **Late inbox message or survey.** Run `docker compose exec -T worker python manage.py worker --check` and `docker compose logs --tail 60 worker`. Confirm the ticket is still eligible, time is synchronized, recipient active and security membership unchanged. Review any delivery_denied event before changing membership. Restart the worker with `docker compose restart worker` if stopped. Use the drill command after recovery. Expect five handoffs in the timing bound. An inbox does not deliver SMTP mail.
- **Slow queues or growing backlog.** Check `docker stats --no-stream`, deadlines, disk space and `docker compose exec -T db psql -U desk -c 'SELECT state,count(*) FROM pg_stat_activity GROUP BY state'`. Check for lock waits and runaway clients. Reduce competing test load, investigate query plans on a copy, then rerun the synthetic load test on a disposable stack. Do not run it against real users.
- **Stale or missing archives.** Check `docker compose logs --tail 30 backup` and `docker compose exec -T backup ls -lh /backups`. Verify database access and space. Restart backup only after correction. Require a complete dated file, a successful ops/restore-check and matched counts. Use [the recovery procedure](deployment.md) for a failed release.
- **Browser executable missing or shared libraries unavailable.** In web run `npx playwright install --with-deps chromium firefox webkit` on a supported runner. A distribution fallback can lack the matching ICU or XML ABI. Prefer a supported test host. Confirm with npm test. Avoid substituting incompatible library symlinks.
- **Python tests fail to connect.** Run `docker ps --filter name=hd360-test-db` and confirm the environment in the same shell as [development setup](development.md). The isolated database needs a role permitted to create a test database. The pilot intentionally lacks that privilege.

Record the requirement, version, time, steps, expected result, actual result, severity, owner and retest in the private issue tracker. Use the shared mailbox fallback during sustained service failure and reconcile before resuming normal intake.
