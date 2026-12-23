# Local engineering setup

[User guide](user-guide.md) covers the full stack. For a fast edit/test loop use Python 3.13, uv 0.11, Node 24 with npm, OpenSSL and Docker Engine with Compose v2 or later. Commands assume a POSIX shell at the checkout root and a free port 55439.

```sh
uv sync --frozen --python 3.13
. .venv/bin/activate
export SECRET_KEY=$(openssl rand -hex 32)
export OIDC_SECRET=$(openssl rand -hex 32)
export POSTGRES_PASSWORD=$(openssl rand -hex 32)
export PGPORT=55439
docker run --rm -d --name hd360-test-db -p 127.0.0.1:55439:5432 -e POSTGRES_PASSWORD -e POSTGRES_DB=desk postgres:17
until docker exec hd360-test-db pg_isready -U postgres -h 127.0.0.1; do sleep 1; done
python manage.py migrate --noinput
python manage.py seed
(cd web && npm ci && npm run check && npm run build)
```

The test database runs separately from Compose. Django test setup needs permission to create test_desk. Never point automated tests at a live database. Migrations create tables, seed adds missing reference data and repeated seed leaves existing configuration alone. Use `python manage.py sample` once on an empty ticket table. For authentication, use the Compose gateway in a different terminal with none of these variables exported. The development server alone has neither TLS nor a realm. Rebuild with `ops/up` after changing code. End the temporary test run with `docker stop hd360-test-db`. This permanently discards that temporary database. Close that shell.

Python runtime and test dependencies are listed in pyproject.toml and resolved from PyPI in uv.lock. Frontend packages and integrity hashes are in web/package-lock.json. Use uv add or npm install in the appropriate directory, review transitive changes and run all checks. Inspect package licenses with `uv pip list`, distribution metadata and npm manifests before adding a dependency. Container sources are in compose.yaml and the two Dockerfiles. See [testing](testing.md) and [technical walkthrough](technical-walkthrough.md).

## Contributing changes

Create a feature branch from the reviewed baseline. Write a regression test for a defect, make a focused change and use a Conventional Commit such as `fix(queue): restore filters after navigation`. For schema changes test both upgrade and rollback on disposable data. Update [requirements](requirements.md), [decisions](adr/README.md), [roadmap](roadmap.md) and the affected user or API instructions. Run the [test suite](testing.md) and the [strict handbook build](handbook.md). Include test results, accessibility and security impact, rollback steps and remaining limitations in the pull request. Keep generated files and private information out of Git. See CONTRIBUTING.md in the repository for review rules.

## Direct package inventory

Snapshot from installed distribution metadata and web/package-lock.json and the handbook environment on 23 December 2026. Use the locks for the full dependency graph, integrity hashes and source URLs. Recheck licenses on upgrades, including transitive libraries and container layers. This inventory is not redistribution clearance.

| Registry | Packages and resolved versions | Declared license |
|---|---|---|
| PyPI | Django 5.2.20, djangorestframework 3.18.3, Authlib 1.10.0, python-dateutil 4.0.0 | BSD-3-Clause |
| PyPI | psycopg and psycopg-binary 3.3.10 | LGPL-3.0-only |
| PyPI | Pillow 13.0.0 | MIT-CMU |
| PyPI | gunicorn 27.0.1, pytest 9.2.0, pytest-cov 7.1.0, Ruff 0.17.8 | MIT |
| PyPI | requests 2.34.2, pip-audit 2.10.1 | Apache-2.0 |
| PyPI | pytest-django 4.14.0, httpx 0.29.0 | BSD-3-Clause |
| PyPI | MkDocs 1.6.1 | BSD-2-Clause |
| PyPI | mkdocs-material 9.8.3 | MIT |
| npm | @fontsource-variable/inter 5.3.2 | OFL-1.1 |
| npm | mermaid 13.0.0 | MIT |
| npm | react and react-dom 19.3.1, prettier 3.10.3, esbuild 0.28.2 | MIT |
| npm | @types/react 19.3.4, @types/react-dom 19.3.0, @types/node 26.6.12 | MIT |
| npm | lucide-react 1.95.0 | ISC |
| npm | typescript 7.1.2, @playwright/test 1.66.1 | Apache-2.0 |
| npm | @axe-core/playwright 4.14.1 | MPL-2.0 |

The built handbook includes the [Inter license](assets/inter-license.txt), [Mermaid license](assets/mermaid-license.txt) and [Mermaid dependency notices](assets/mermaid-notices.txt). The build copies these from the locked npm packages.
