# First launch and verification

Follow the [Windows](windows.md), [Arch](arch.md) or [Ubuntu and Debian](ubuntu.md) setup guide first. Use Ubuntu inside WSL for Windows. Run the following in the directory containing compose.yaml. If you have an existing delivery, make sure it includes mkdocs.yml and web/queue.tsx. The application and handbook are built from this checkout.

## Check the stack

```bash
ops/up
docker compose ps
curl --fail --cacert .private/cert/local.crt https://localhost:8443/health
docker compose exec -T worker python manage.py worker --check
```

The launcher is repeatable. It generates local secrets only when .env is absent, imports the local test realm, applies migrations and seeds missing reference rows. Leave .env and .private in place between runs. Expect an ok health response and a worker heartbeat with healthy True. Generated passwords and certificates are specific to this machine.

| Service | What you should see |
|---|---|
| gateway | Healthy, listening on 127.0.0.1 port 8443. Serves UI and documentation |
| identity | Running. Keycloak discovery is checked by the gateway |
| api | Healthy after migrations and reference seed |
| db | Healthy PostgreSQL 17, internal network only |
| worker | Healthy once a complete pass has run |
| backup | Running with timestamped archive files |

## Choose an initial dataset

For an empty service desk do nothing. To explore reports, run the following **before any ticket exists**. Use fictional data only.

```bash
docker compose exec -T api python manage.py sample
```

This creates 2,000 fictional cases, including 200 open and 400 security cases. Repeating it on a populated database is rejected. Do not delete existing data to load examples. To rehearse separately see [the user guide](../user-guide.md).

## Sign in

1. Run the following commands privately. Compare the certificate's SHA-256 fingerprint with the one shown in your browser. Never continue if they differ.

    ```bash
    openssl x509 -in .private/cert/local.crt -noout -fingerprint -sha256
    grep '^DEMO_PASSWORD=' .env
    ```

2. Open [the local application](https://localhost:8443/). The pilot uses a self-signed certificate. Use an isolated browser profile and approve only the matching localhost certificate for this test. Choose **University sign in** and enter **student** and the value after the equals sign. Use the sign-out icon to change roles.
3. Choose **New ticket**. Select Network, enter a title and description, choose High impact and Medium urgency, then submit. Expect a numbered P2 ticket owned by Networks. Sign out and use **tech-1** to open the same record. The full [demonstration](../user-guide.md) covers approval, work, feedback and reporting.
4. Visit [the handbook](https://localhost:8443/docs/) from the application. Search for “reopen” to check the local index. The handbook works before login.

## Stop or resume

```bash
docker compose stop
```

Stopping preserves the database and backups but pauses the worker. Use `ops/up` from the same checkout to resume and process overdue work. Do not pass the volume removal option to compose down unless you intend to permanently discard all stored records and local archives. See [recovery](../deployment.md) before changing storage or credentials.
