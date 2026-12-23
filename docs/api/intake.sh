#!/bin/sh
# Run from repo root after login with the two cookies supplied via environment.
set -eu
base=https://localhost:8443
: "${SESSION:?Set SESSION to the sessionid cookie}"
: "${CSRF:?Set CSRF to the csrftoken cookie}"
call_desk() {
    printf 'cookie = "sessionid=%s; csrftoken=%s"\nheader = "X-CSRFToken: %s"\n' "$SESSION" "$CSRF" "$CSRF" |
        curl --config - --fail-with-body --silent --show-error --cacert .private/cert/local.crt -H "Origin: $base" "$@"
}
category=$(call_desk "$base/api/categories" | python3 -c 'import json,sys; print(next(x["id"] for x in json.load(sys.stdin) if x["name"]=="Network"))')
call_desk "$base/api/tickets" -F category="$category" -F title="Hall B offline" -F description="All laptops lost Wi-Fi" -F impact=High -F urgency=Medium
echo
