#!/usr/bin/env python3
"""Policy drift detection.

Snapshots every Jamf policy's configuration to a JSON baseline, then diffs the
live environment against that baseline on later runs. Answers the question that
Jamf's UI cannot: "what changed, and when did someone change it?"

Workflow:
    # Capture a known-good baseline (e.g. after a change-controlled release):
    python -m remediation.policy_drift snapshot --baseline baseline.json

    # Later, detect anything that drifted from it:
    python -m remediation.policy_drift diff --baseline baseline.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jamftk import JamfClient, JamfConfig  # noqa: E402

# Fields that change on their own and would create noisy false positives.
VOLATILE_KEYS = {"id", "self_service_icon"}


def fetch_policies(client: JamfClient) -> dict[str, dict]:
    """Return {policy_id: policy_config} for every policy in the environment."""
    stubs = client.get("/JSSResource/policies").json().get("policies", [])
    policies: dict[str, dict] = {}
    for stub in stubs:
        pid = str(stub["id"])
        detail = client.get(f"/JSSResource/policies/id/{pid}").json().get("policy", {})
        policies[pid] = _strip_volatile(detail)
    return policies


def _strip_volatile(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _strip_volatile(v) for k, v in obj.items() if k not in VOLATILE_KEYS}
    if isinstance(obj, list):
        return [_strip_volatile(v) for v in obj]
    return obj


def diff_dicts(baseline: Any, current: Any, path: str = "") -> list[str]:
    """Return a flat list of human-readable differences between two structures."""
    changes: list[str] = []
    if isinstance(baseline, dict) and isinstance(current, dict):
        for key in baseline.keys() | current.keys():
            sub = f"{path}.{key}" if path else key
            if key not in current:
                changes.append(f"  - removed {sub}")
            elif key not in baseline:
                changes.append(f"  + added   {sub}")
            else:
                changes.extend(diff_dicts(baseline[key], current[key], sub))
    elif baseline != current:
        changes.append(f"  ~ changed {path}: {baseline!r} -> {current!r}")
    return changes


def cmd_snapshot(client: JamfClient, args: argparse.Namespace) -> int:
    policies = fetch_policies(client)
    Path(args.baseline).write_text(json.dumps(policies, indent=2, sort_keys=True))
    print(f"Snapshotted {len(policies)} policies to {args.baseline}")
    return 0


def cmd_diff(client: JamfClient, args: argparse.Namespace) -> int:
    baseline_path = Path(args.baseline)
    if not baseline_path.exists():
        raise SystemExit(f"Baseline not found: {args.baseline}. Run 'snapshot' first.")

    baseline = json.loads(baseline_path.read_text())
    current = fetch_policies(client)

    drift_found = False
    for pid in sorted(baseline.keys() | current.keys(), key=lambda x: int(x)):
        if pid not in current:
            print(f"[DELETED] policy {pid} ({baseline[pid].get('general', {}).get('name', '?')})")
            drift_found = True
        elif pid not in baseline:
            print(f"[NEW]     policy {pid} ({current[pid].get('general', {}).get('name', '?')})")
            drift_found = True
        else:
            changes = diff_dicts(baseline[pid], current[pid])
            if changes:
                name = current[pid].get("general", {}).get("name", "?")
                print(f"[DRIFT]   policy {pid} ({name}):")
                print("\n".join(changes))
                drift_found = True

    if not drift_found:
        print("No drift detected. Live environment matches the baseline.")
    return 1 if drift_found else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Detect drift in Jamf policy configuration.")
    sub = parser.add_subparsers(dest="command", required=True)

    snap = sub.add_parser("snapshot", help="Capture a baseline of all policies.")
    snap.add_argument("--baseline", default="policy_baseline.json")

    dif = sub.add_parser("diff", help="Diff the live environment against a baseline.")
    dif.add_argument("--baseline", default="policy_baseline.json")

    args = parser.parse_args()
    client = JamfClient(**vars(JamfConfig.from_env()))

    if args.command == "snapshot":
        return cmd_snapshot(client, args)
    return cmd_diff(client, args)


if __name__ == "__main__":
    raise SystemExit(main())
