# Jamf Fleet Reports

[![test](https://github.com/IDavenportWA/jamf-fleet-reports/actions/workflows/test.yml/badge.svg)](https://github.com/IDavenportWA/jamf-fleet-reports/actions/workflows/test.yml)
[![release](https://img.shields.io/github/v/release/IDavenportWA/jamf-fleet-reports?label=release)](https://github.com/IDavenportWA/jamf-fleet-reports/releases/latest)
[![changelog](https://img.shields.io/badge/changelog-keep_a_changelog-blue)](CHANGELOG.md)

Python automation for **Jamf Pro** fleet operations: compliance reporting, stale
device detection, smart group auditing, and policy drift detection. Built from
the day-to-day realities of running large macOS fleets, where the reports you
actually need don't exist natively in the Jamf console.

Authentication uses the modern **API Roles & Clients** OAuth2 client-credentials
flow, not the deprecated username/password token endpoint.

## Why this exists

Managing a fleet at scale, the recurring questions are always the same: *Which
Macs aren't encrypted? Which have fallen off the map? Which smart groups are dead
weight? Did a policy change without anyone noticing?* Jamf's UI answers none of
these cleanly. These four tools do, and they run the same way every time so the
answers are auditable.

## Tools

### `reports/compliance_report.py`
Checks every managed Mac against a baseline (FileVault, minimum OS, recent
check-in, SIP, firewall) and writes a per-device CSV plus a summary with the
overall compliance rate.

```bash
python -m reports.compliance_report --min-os 14.0 --max-age-days 30 --out compliance.csv
```
Example output (illustrative numbers):
```
Fleet compliance report  (312 devices)
  Compliant:            287 (92.0%)
  FileVault issues:     6
  OS below 14.0         11
  Stale (> 30d):        8
  SIP disabled:         0
  Firewall off:         4
```

### `reports/stale_devices.py`
Finds Macs that haven't checked in within a threshold, newest-stale first, with
the assigned user so you know who to chase.

```bash
python -m reports.stale_devices --days 45 --out stale.csv
```

### `audit/smart_group_audit.py`
Cross-references smart groups against policy scopes to flag groups with zero
members and groups no policy actually uses.

```bash
python -m audit.smart_group_audit --out smart_group_audit.csv
```

### `audit/policy_drift.py`
Snapshots all policy configuration to a JSON baseline, then diffs the live
environment against it, reporting new, deleted, and field-level-changed policies.

```bash
# capture a known-good baseline after a change-controlled release
python -m audit.policy_drift snapshot --baseline baseline.json

# later, detect anything that drifted
python -m audit.policy_drift diff --baseline baseline.json
```

## Setup

1. **Create an API client in Jamf Pro:** Settings → API Roles and Clients. Give
   the role read access to computers, smart computer groups, and policies. Note
   the client ID and secret.

2. **Install and configure:**
   ```bash
   git clone https://github.com/IDavenportWA/jamf-fleet-reports.git
   cd jamf-fleet-reports
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env      # then fill in your instance URL and credentials
   ```

3. **Run any tool.** Reports write CSVs to the working directory. Nothing in this
   toolkit modifies your Jamf environment - every tool is read-only.

## Design notes

- **`jamftk/client.py`** wraps the Jamf Pro API with OAuth2 auth, transparent
  token refresh (with a safety buffer so long pulls don't expire mid-flight),
  one automatic retry on a 401, and a generator-based paginator.
- **Read-only by design.** These tools report and audit; they never write back.
  Remediation is left to reviewed Jamf policies, where it belongs.
- **No secrets in code.** Credentials load from environment / `.env`, which is
  gitignored.

## Versions

Releases are tagged `vX.Y.Z` on the [releases page](https://github.com/IDavenportWA/jamf-fleet-reports/releases); what changed in each one is in the [changelog](CHANGELOG.md).

## Requirements

- Python 3.9+
- A Jamf Pro instance and an API Role & Client (a free
  [Jamf developer account](https://developer.jamf.com/) provides a sandbox)

## Tests

```bash
python -m unittest discover -s tests -v
```

Stdlib `unittest`, no Jamf instance needed: the client is tested against a fake session (pagination, token reuse, 401 re-auth and retry, auth failure), plus the date/version parsing and CSV helpers. CI runs them on Python 3.10 and 3.12 on every push.

## Roadmap

- Configuration-profile scope in the smart group audit (currently policies only)
- Optional Slack / webhook output for drift alerts on a schedule
- Extension attribute coverage report

## License

MIT - see [LICENSE](LICENSE).

## Author

**Isaac Davenport** - IT Systems Engineer specializing in macOS fleet management and IAM
[isaacdavenportwa.dev](https://www.isaacdavenportwa.dev) · [LinkedIn](https://www.linkedin.com/in/isaacdavenportwa)
