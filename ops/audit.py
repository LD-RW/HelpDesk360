"""Report every finding. Block unknown findings and stale risk reviews."""

import json
import subprocess
import sys
from datetime import date

audit = subprocess.run(
    [sys.executable, "-m", "pip_audit", "--local", "--format", "json"],
    capture_output=True,
    text=True,
    check=False,
)
if audit.returncode not in (0, 1) or not audit.stdout:
    sys.exit(audit.stderr or "Dependency audit unavailable")
packages = json.loads(audit.stdout)["dependencies"]
blocked = False
found = 0
for package in packages:
    if "skip_reason" in package:
        sys.exit("Unable to audit " + package["name"])
    for issue in package["vulns"]:
        found += 1
        entry = (package["name"], package["version"], issue["id"])
        print(*entry, issue["description"])
        # The pilot only verifies PNG/JPEG. ImageMath is unreachable. See docs/security.md.
        reviewed = (
            entry == ("pillow", "13.0.0", "CVE-2026-137940")
            and date.today() <= date(2027, 1, 15)
            and not issue["fix_versions"]
        )
        if reviewed:
            print("Reviewed as unreachable until 2027-01-15. Recheck before release.")
        else:
            blocked = True
if blocked or (audit.returncode and not found):
    sys.exit("Resolve findings or audit failure before merge.")
