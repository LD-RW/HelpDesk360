# HelpDesk360

University IT service desk for the SE440 Software Project Management group capstone, CSP_14. This local pilot replaces ambiguous shared-mailbox ownership with team queues, versioned assignments, timed escalation, change approval and reusable support articles. A responsive React client talks to Django REST Framework and a PostgreSQL-backed worker. A local Keycloak realm simulates university login.

## Start the pilot

Use a POSIX shell with Docker Engine, Docker Compose v2+, Python 3.10+, OpenSSL and curl installed. From the repository root run

```sh
ops/up
curl --cacert .private/cert/local.crt https://localhost:8443/health
grep '^DEMO_PASSWORD=' .env
```

Open [the local service desk](https://localhost:8443) after verifying the local certificate as described in the [user guide](docs/user-guide.md). Choose **University sign in**, enter **student** and the locally generated password after the equals sign. Keep it private. Use fictional data only. For the optional 2,000-ticket dataset run `docker compose exec -T api python manage.py sample` before creating any tickets. Stop with `docker compose stop`. Restart with `ops/up`.

The included shared test password, self-signed TLS and simulated mail are for a single-machine rehearsal. External pilot acceptance is pending. The revised five-person scope defers inline suggestions, merge/linking and the public status page. Asset management is a later release.

## Find your way

- [Installation, tutorial and demonstration](docs/user-guide.md) · [HTTP API](docs/api/README.md) · [Troubleshooting](docs/troubleshooting.md)
- [Architecture](docs/architecture.md) · [Technical walkthrough](docs/technical-walkthrough.md) · [Decision records](docs/adr/README.md)
- [Development](docs/development.md) · [Testing](docs/testing.md) · [Contributing](CONTRIBUTING.md)
- [Deployment and operations](docs/deployment.md) · [Security review](docs/security.md)
- [Roadmap](docs/roadmap.md) · [Requirements and evidence](docs/requirements.md) · [Engineering report](docs/final-report.md)
