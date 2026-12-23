# Pilot deployment and operations

The target is an isolated local rehearsal. Start at the repository root with `ops/up`. [Setup and operating steps](user-guide.md) include accounts and certificate checks. Keep development databases separate. Use an independent host and identity service for any off-campus exercise.

## Topology and configuration

Docker Compose project helpdesk360-pilot publishes only 127.0.0.1:8443. NGINX terminates TLS, applies body and rate limits, serves bundled assets and forwards trusted protocol headers. Internal names resolve through Docker DNS. PostgreSQL initializes a dedicated database owner without cluster administration. The API applies migrations, installs missing seed rows and starts Gunicorn. The worker and daily backup depend on API readiness. Keycloak imports a local realm on initial container creation. A fixed subject per fictional name survives re-import. Gateway health checks both discovery and database-backed HTTP health.

| Setting | Source and use |
|---|---|
| SECRET_KEY | Random Django signing secret shared by app processes |
| POSTGRES_PASSWORD | Random desk database owner password, shared with backup and DB initialization |
| PG_ADMIN_PASSWORD | Separate PostgreSQL cluster administrator password, DB only |
| OIDC_SECRET | Confidential client secret shared with realm configuration |
| DEMO_PASSWORD | Common test password for this machine's fictional accounts |
| ORIGIN | Default https://localhost:8443. Changing just this value breaks redirects |
| OIDC_INTERNAL | Back-channel realm URL. Compose uses http://identity:8080/id/realms/desk |
| PGHOST, PGPORT, PGUSER | Django connection overrides. Local defaults 127.0.0.1, 5432, postgres. Compose uses db, 5432, desk |

Bootstrap generates the first five values in an ignored .env with mode 0600. Do not export conflicting variables in your shell. The ignored .private directory holds local certificate, key and realm JSON and must remain mode 0700. Never share it or publish Docker configuration output with expanded secrets. Rotate database credentials inside PostgreSQL first, then update .env. Rotate OIDC and demo credentials by replacing values in .env and recreating the disposable identity container after running python3 ops/bootstrap.py. Invalidate application sessions when rotating secrets. Regenerate an expired certificate by moving .private/cert to a protected archive, running ops/up and recreating the gateway. Verify the new fingerprint.

## Handbook and gateway updates

The gateway image includes the client and the [MkDocs site](handbook.md). After changing either, run `ops/up` and open [the handbook](https://localhost:8443/docs/). Confirm that searching for “reopen” returns results. To check the served files directly, run

```sh
curl --fail --cacert .private/cert/local.crt -I https://localhost:8443/docs/
curl --fail --cacert .private/cert/local.crt -I https://localhost:8443/docs/search/search_index.json
```

Both should return 200. If a build fails, check the first MkDocs warning or compiler error in the build log. Fix the source and rebuild. The handbook can be regenerated from Git and needs no database backup.

## Checks and escalation

Run these commands from the root with the stack running.

```sh
docker compose ps
curl --cacert .private/cert/local.crt https://localhost:8443/health
docker compose exec -T worker python manage.py worker --check
docker compose logs --tail 30 worker backup
docker compose exec -T backup ls -lh /backups
```

Expect healthy checks, status ok, a recent heartbeat, no late queue and a dated dump. The worker checks every ten seconds plus work time. A stale heartbeat, deadline or pending handoff 45 seconds behind fails the probe. Route unhealthy checks and queue_lag, delivery_denied or worker_failure events to the service lead and operations owner. Verify role membership before retrying with `docker compose exec -T worker python manage.py worker --once`. Escalate restricted cases only to authorized Security leads. Store no ticket body in monitoring. A log does not page a person. Configure external paging and name delegates before pilot use.

Probe login-independent health from outside campus each minute during 07:00–22:00 Asia/Amman. Separately test authenticated intake. Record successful eligible probes divided by all scheduled probes, investigate missing probes, require ≥99.5%. Rehearse loss of campus connectivity from an independent network. If service fails, record cutover time and accept requests in the restricted fallback test mailbox. Hold mail for replay and validate senders. Preserve later tickets and reconcile with the lead before reopening. No semester or external network evidence has been collected.

## Backup and recovery

The backup service runs pg_dump in custom format at startup and after each 86,400-second sleep, checks the archive directory and renames a temporary file after success. It expires old dumps after approximately seven days. Inspect timestamps daily. A stopped host misses scheduled runs. Copy archives to independently protected, encrypted storage before relying on them. Local volumes share one failure domain. A backup can contain recently disposed data. Approve copy retention with the privacy officer and run the purge on restored data before serving it.

Take an extra snapshot while the database is healthy, then verify the newest snapshot in a separate ephemeral Postgres container. The check requires a local Docker daemon and free storage. The temporary container has no network and is stopped automatically.

```sh
docker compose exec -T backup sh -ec 'umask 077; pg_dump -Fc -f /backups/desk-$(date -u +%Y%m%dT%H%M%SZ).dump desk'
ops/restore-check
docker compose exec -T db psql -U desk -c 'SELECT count(*) FROM desk_ticket'
```

Expect corresponding ticket totals if no writes intervened, 30 categories and at least two targets per ticket. For a real restore, stop writes, preserve the failed volume, recover the known-good revision and keys onto an isolated host with an empty initialized database, and restore the protected archive into that empty database with pg_restore --exit-on-error --single-transaction -U desk -d desk. Never overwrite a running pilot. Check migration compatibility, run the worker once, compare counts, sign in, post a test request and check both alert recipients before cutover. Reconcile post-snapshot intake and message identifiers with the fallback mailbox. Avoid reversing migrations without a tested reversal. Retain a record of approvals and disposal, excluding content.

## Release gate

Local compose uses Keycloak development mode, a common test password and a self-signed certificate. Do not expose it publicly. A real pilot requires a hardened provider with distinct credentials, trusted TLS, restricted admin routes, least-privilege runtime grants separate from migrations, trusted mail ingestion, off-host backups, monitored alerts, an approved retention schedule, independent access and sponsor sign-off. Pin deployment image digests after scanning the chosen platform and review upstream licenses and host capacity. See [security](security.md).
