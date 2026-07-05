#!/usr/bin/env python3
"""Smart group audit.

Every mature Jamf environment accumulates dead weight: smart groups with zero
members, and smart groups that no policy actually scopes to. This tool surfaces
both so they can be cleaned up.

It cross-references:
  * smart computer groups        (Pro API  /api/v1/computer-groups)
  * group membership counts      (Classic  /JSSResource/computergroups/id/{id})
  * policy scoping               (Classic  /JSSResource/policies + detail)

Usage:
    python -m remediation.smart_group_audit --out smart_group_audit.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jamftk import JamfClient, JamfConfig  # noqa: E402

GROUPS_PATH = "/api/v1/computer-groups"


def scoped_group_ids(client: JamfClient) -> set[str]:
    """Return the set of computer-group IDs referenced by any policy scope."""
    referenced: set[str] = set()
    policies = client.get("/JSSResource/policies").json().get("policies", [])
    for stub in policies:
        pid = stub["id"]
        detail = client.get(f"/JSSResource/policies/id/{pid}").json().get("policy", {})
        scope = detail.get("scope", {}) or {}
        for group in scope.get("computer_groups", []) or []:
            referenced.add(str(group.get("id")))
    return referenced


def member_count(client: JamfClient, group_id: str) -> int:
    detail = client.get(f"/JSSResource/computergroups/id/{group_id}").json()
    computers = (detail.get("computer_group") or {}).get("computers", []) or []
    return len(computers)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Jamf smart groups for dead weight.")
    parser.add_argument("--out", default="smart_group_audit.csv", help="Output CSV path.")
    args = parser.parse_args()

    client = JamfClient(**vars(JamfConfig.from_env()))

    print("Collecting policy scopes...")
    referenced = scoped_group_ids(client)

    print("Auditing smart groups...")
    rows = []
    for group in client.get_paginated(GROUPS_PATH):
        if not group.get("isSmart", False):
            continue
        gid = str(group.get("id"))
        count = member_count(client, gid)
        in_scope = gid in referenced
        rows.append({
            "id": gid,
            "name": group.get("name", ""),
            "member_count": count,
            "used_in_policy_scope": in_scope,
            "flag_empty": count == 0,
            "flag_unused": not in_scope,
        })

    fieldnames = ["id", "name", "member_count", "used_in_policy_scope",
                  "flag_empty", "flag_unused"]
    with open(args.out, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    empty = sum(1 for r in rows if r["flag_empty"])
    unused = sum(1 for r in rows if r["flag_unused"])
    print(f"\nAudited {len(rows)} smart group(s).")
    print(f"  Empty (0 members):        {empty}")
    print(f"  Not used in any policy:   {unused}")
    print(f"Wrote results to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
