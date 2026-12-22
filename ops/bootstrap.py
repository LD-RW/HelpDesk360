"""Generate local-only Compose configuration once. Never print credentials."""

import json
import os
import secrets
import subprocess
import uuid
from pathlib import Path

root = Path(".private")
root.mkdir(exist_ok=True, mode=0o700)
root.chmod(0o700)
cert = root / "cert"
cert.mkdir(exist_ok=True)
if not (cert / "local.crt").exists():
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:3072",
            "-nodes",
            "-days",
            "90",
            "-subj",
            "/CN=localhost",
            "-addext",
            "subjectAltName=DNS:localhost,IP:127.0.0.1",
            "-keyout",
            str(cert / "local.key"),
            "-out",
            str(cert / "local.crt"),
        ],
        check=True,
        stderr=subprocess.DEVNULL,
    )
env = Path(".env")
keys = [
    "PG_ADMIN_PASSWORD",
    "SECRET_KEY",
    "OIDC_SECRET",
    "POSTGRES_PASSWORD",
    "DEMO_PASSWORD",
]
if not env.exists():
    with os.fdopen(
        os.open(env, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
    ) as stream:
        for key in keys:
            print(key + "=" + secrets.token_hex(32), file=stream)
values = dict(
    line.split("=", 1)
    for line in env.read_text().splitlines()
    if line and not line.startswith("#")
)
if any(len(values.get(key, "")) < 32 for key in keys):
    raise SystemExit("Missing or short local secrets in .env")
names = [
    "student",
    "staff",
    "manager",
    "security-manager",
    "approver",
    "security-approver",
]
names.extend(f"tech-{i}" for i in range(1, 21))
names.extend(f"lead-{i}" for i in range(1, 5))
realm = {
    "realm": "desk",
    "enabled": True,
    "bruteForceProtected": True,
    "accessTokenLifespan": 1800,
    "clients": [
        {
            "clientId": "desk",
            "enabled": True,
            "secret": values["OIDC_SECRET"],
            "redirectUris": ["https://localhost:8443/auth/callback"],
            "standardFlowEnabled": True,
            "directAccessGrantsEnabled": False,
            "attributes": {"pkce.code.challenge.method": "S256"},
        }
    ],
    "users": [
        {
            "username": name,
            "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, name + ".campus.test")),
            "email": name + "@campus.test",
            "firstName": "Pilot",
            "lastName": name.title(),
            "enabled": True,
            "emailVerified": True,
            "credentials": [
                {
                    "type": "password",
                    "value": values["DEMO_PASSWORD"],
                    "temporary": False,
                }
            ],
        }
        for name in names
    ],
}
# The unprivileged Keycloak container must read this mount. Its parent stays 0700.
path = root / "desk-realm.json"
path.write_text(json.dumps(realm))
path.chmod(0o644)
