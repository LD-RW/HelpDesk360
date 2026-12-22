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
