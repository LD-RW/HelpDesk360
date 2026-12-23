# HelpDesk360

> **Course project and AI disclosure**
>
> HelpDesk360 is solely an SE440 course project intended to be developed through vibe coding. Codex (GPT-6.3 Astra) implemented the entire project. I did not implement it myself.

[Read the HelpDesk360 handbook on GitHub Pages](https://ld-rw.github.io/HelpDesk360/)

University IT service desk for the SE440 Software Project Management group capstone, CSP_14. This local pilot replaces ambiguous shared-mailbox ownership with team queues, versioned assignments, timed escalation, change approval and reusable support articles. A responsive React client talks to Django REST Framework and a PostgreSQL-backed worker. A local Keycloak realm simulates university login.

## Start the pilot

Choose the installation guide for [Windows with WSL 2](docs/getting-started/windows.md), [Arch and derivatives](docs/getting-started/arch.md) or [Ubuntu and Debian](docs/getting-started/ubuntu.md). Each covers prerequisites, cloning this branch, Docker permissions, startup, sign-in and troubleshooting.

With Docker Engine, Compose v2+, Buildx, Python 3.10+, OpenSSL and curl ready, run these commands in a POSIX shell at the repository root. On Windows use Ubuntu in WSL.

```sh
ops/up
curl --cacert .private/cert/local.crt https://localhost:8443/health
grep '^DEMO_PASSWORD=' .env
```

Open [the local service desk](https://localhost:8443) after verifying the local certificate as described in the [user guide](docs/user-guide.md). Choose **University sign in**, enter **student** and the locally generated password after the equals sign. Keep it private. Use fictional data only. For the optional 2,000-ticket dataset run `docker compose exec -T api python manage.py sample` before creating any tickets. Stop with `docker compose stop`. Restart with `ops/up`.

The included shared test password, self-signed TLS and simulated mail are for a single-machine rehearsal. External pilot acceptance is pending. The revised five-person scope defers inline suggestions, merge/linking and the public status page. Asset management is a later release.

## Explore the handbook

The gateway builds the searchable [MkDocs handbook](https://localhost:8443/docs/) alongside the application. Choose **Documentation** before sign-in or **Help** in the workspace. The search index, styles and diagrams are served locally.

- [Handbook source](docs/index.md) · [First launch and verification](docs/getting-started/launch.md) · [Workspace and navigation](docs/interface.md) · [Preview and edit the handbook](docs/handbook.md)
- [Installation, tutorial and demonstration](docs/user-guide.md) · [HTTP API](docs/api/README.md) · [Troubleshooting](docs/troubleshooting.md)
- [Architecture](docs/architecture.md) · [Technical walkthrough](docs/technical-walkthrough.md) · [Decision records](docs/adr/README.md)
- [Development](docs/development.md) · [Testing](docs/testing.md) · [Contributing](CONTRIBUTING.md)
- [Deployment and operations](docs/deployment.md) · [Security review](docs/security.md)
- [Roadmap](docs/roadmap.md) · [Requirements and evidence](docs/requirements.md) · [Engineering report](docs/final-report.md)
