#!/usr/bin/env python3
"""Fleet compliance report.

Pulls computer inventory from Jamf Pro and checks each managed Mac against a
configurable baseline:

  * FileVault 2 enabled and boot volume fully encrypted
  * OS version at or above a minimum
  * Checked in within the last N days
  * System Integrity Protection (SIP) enabled
  * Application firewall enabled

Writes a per-device CSV and prints a summary with the overall compliance rate.

Usage:
    python -m reports.compliance_report --min-os 14.0 --max-age-days 30 \
        --out compliance.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

# Allow running as a script from the repo root without installing the package.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jamftk import JamfClient, JamfConfig  # noqa: E402
from jamftk.util import meets_minimum_version, parse_jamf_datetime  # noqa: E402

INVENTORY_PATH = "/api/v1/computers-inventory"
SECTIONS = ["GENERAL", "OPERATING_SYSTEM", "DISK_ENCRYPTION", "SECURITY"]


def evaluate(record: dict, *, min_os: str, max_age_days: int) -> dict:
    """Return a flat row of compliance findings for one computer."""
    general = record.get("general") or {}
    os_info = record.get("operatingSystem") or {}
    disk = record.get("diskEncryption") or {}
    security = record.get("security") or {}

    boot = disk.get("bootPartitionEncryptionDetails") or {}
    fv_state = boot.get("partitionFileVault2State", "UNKNOWN")
    filevault_ok = fv_state == "ENCRYPTED"

    os_version = os_info.get("version", "0")
    os_ok = meets_minimum_version(os_version, min_os)

    last_contact = parse_jamf_datetime(general.get("lastContactTime"))
    if last_contact is None:
        age_days = None
        checkin_ok = False
    else:
        age_days = (datetime.now(timezone.utc) - last_contact).days
        checkin_ok = age_days <= max_age_days

    sip_ok = security.get("sipStatus") == "ENABLED"
    firewall_ok = bool(security.get("firewallEnabled"))

    compliant = all([filevault_ok, os_ok, checkin_ok, sip_ok, firewall_ok])

    return {
        "id": record.get("id", ""),
        "name": general.get("name", ""),
        "os_version": os_version,
        "os_ok": os_ok,
        "filevault_state": fv_state,
        "filevault_ok": filevault_ok,
        "last_contact_days": "" if age_days is None else age_days,
        "checkin_ok": checkin_ok,
        "sip_ok": sip_ok,
        "firewall_ok": firewall_ok,
        "compliant": compliant,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a Jamf fleet compliance report.")
    parser.add_argument("--min-os", default="14.0", help="Minimum acceptable macOS version.")
    parser.add_argument("--max-age-days", type=int, default=30,
                        help="Max days since last check-in before non-compliant.")
    parser.add_argument("--out", default="compliance_report.csv", help="Output CSV path.")
    args = parser.parse_args()

    client = JamfClient(**vars(JamfConfig.from_env()))

    rows = []
    section_params = [("section", s) for s in SECTIONS]
    for record in client.get_paginated(
        INVENTORY_PATH,
        params={"sort": "general.name:asc", "section": SECTIONS},
    ):
        rows.append(evaluate(record, min_os=args.min_os, max_age_days=args.max_age_days))

    if not rows:
        print("No computers returned from inventory.")
        return 1

    fieldnames = list(rows[0].keys())
    with open(args.out, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    total = len(rows)
    compliant = sum(1 for r in rows if r["compliant"])
    rate = compliant / total * 100

    print(f"Fleet compliance report  ({total} devices)")
    print(f"  Compliant:            {compliant} ({rate:.1f}%)")
    print(f"  FileVault issues:     {sum(1 for r in rows if not r['filevault_ok'])}")
    print(f"  OS below {args.min_os:<8}     {sum(1 for r in rows if not r['os_ok'])}")
    print(f"  Stale (> {args.max_age_days}d):        {sum(1 for r in rows if not r['checkin_ok'])}")
    print(f"  SIP disabled:         {sum(1 for r in rows if not r['sip_ok'])}")
    print(f"  Firewall off:         {sum(1 for r in rows if not r['firewall_ok'])}")
    print(f"\nWrote {total} rows to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
