#!/usr/bin/env python3
"""Stale device report.

Finds managed Macs that haven't checked in within a threshold and writes them
to CSV, newest-stale first. These are the devices that quietly drag a fleet's
compliance rate down: still counted, no longer reporting.

Usage:
    python -m reports.stale_devices --days 45 --out stale.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jamftk import JamfClient, JamfConfig  # noqa: E402
from jamftk.util import parse_jamf_datetime  # noqa: E402

INVENTORY_PATH = "/api/v1/computers-inventory"
SECTIONS = ["GENERAL", "USER_AND_LOCATION"]


def main() -> int:
    parser = argparse.ArgumentParser(description="Report Macs that have not checked in recently.")
    parser.add_argument("--days", type=int, default=30, help="Staleness threshold in days.")
    parser.add_argument("--out", default="stale_devices.csv", help="Output CSV path.")
    args = parser.parse_args()

    client = JamfClient(**vars(JamfConfig.from_env()))
    now = datetime.now(timezone.utc)

    stale = []
    for record in client.get_paginated(INVENTORY_PATH, params={"section": SECTIONS}):
        general = record.get("general") or {}
        location = record.get("userAndLocation") or {}
        last_contact = parse_jamf_datetime(general.get("lastContactTime"))
        if last_contact is None:
            age = None
        else:
            age = (now - last_contact).days
            if age < args.days:
                continue
        stale.append({
            "id": record.get("id", ""),
            "name": general.get("name", ""),
            "last_contact": general.get("lastContactTime", ""),
            "days_since_contact": "" if age is None else age,
            "assigned_user": location.get("username", ""),
            "email": location.get("email", ""),
        })

    # Never-checked-in devices (age None) sort last; otherwise oldest first.
    stale.sort(key=lambda r: r["days_since_contact"] if r["days_since_contact"] != "" else -1,
               reverse=True)

    fieldnames = ["id", "name", "last_contact", "days_since_contact", "assigned_user", "email"]
    with open(args.out, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(stale)

    print(f"Found {len(stale)} device(s) stale for {args.days}+ days.")
    print(f"Wrote results to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
