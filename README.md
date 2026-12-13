<h1 align="center">Jamf Fleet Reports</h1>

<p align="center">Four read-only answers to the fleet questions the Jamf console can't answer cleanly.</p>

<p align="center"><a href="https://github.com/IDavenportWA/jamf-fleet-reports/actions/workflows/test.yml"><img src="https://github.com/IDavenportWA/jamf-fleet-reports/actions/workflows/test.yml/badge.svg" alt="Tests"></a> <a href="https://github.com/IDavenportWA/jamf-fleet-reports/releases/latest"><img src="https://img.shields.io/github/v/release/IDavenportWA/jamf-fleet-reports?label=latest&color=61D1CB" alt="Latest release"></a> <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/changelog-CHANGELOG.md-555" alt="Changelog"></a> <img src="https://img.shields.io/badge/python-3.9%2B-555" alt="Python 3.9+"> <img src="https://img.shields.io/badge/Jamf%20Pro-read--only-555" alt="Read-only"></p>

**Python reports and audits for Jamf Pro: which Macs are out of compliance, which have gone quiet, which smart groups are dead weight, and which policies changed when nobody was looking.**

Running a large macOS fleet, the same questions come up every week, and Jamf's UI answers none of them cleanly. These four tools do, the same way every time, so the answers are auditable. They only read: nothing here writes back to Jamf.

Authentication uses the modern **API Roles and Clients** OAuth2 client-credentials flow, not the deprecated username and password token endpoint.

**Download:** the [latest release](https://github.com/IDavenportWA/jamf-fleet-reports/releases/latest). What changed in each version is in the [changelog](CHANGELOG.md).

```text
  Jamf Pro API           jamftk client             four tools                 output
 (OAuth2 client,  ───▶  token refresh,    ───▶  compliance_report   ───▶  CSV per device,
  read-only role)        401 retry, paging       stale_devices              summary,
                                                 smart_group_audit          JSON baseline
                                                 policy_drift
```

---

## What it answers

| Question | Tool | You get |
|---|---|---|
| Which Macs aren't encrypted, patched or checking in? | [`reports/compliance_report.py`](reports/compliance_report.py) | One CSV row per Mac and a fleet compliance rate |
| Which Macs have fallen off the map? | [`reports/stale_devices.py`](reports/stale_devices.py) | Stale Macs, longest-silent first, with the assigned user to chase |
| Which smart groups are dead weight? | [`audit/smart_group_audit.py`](audit/smart_group_audit.py) | Groups with no members, and groups no policy uses |
| Did a policy change without anyone noticing? | [`audit/policy_drift.py`](audit/policy_drift.py) | New, deleted and field-by-field changed policies since a baseline |

## The tools

### Compliance report

Checks every managed Mac against a baseline (FileVault, minimum macOS, recent check-in, SIP, firewall) and writes a per-device CSV plus a summary with the overall compliance rate.

```bash
python -m reports.compliance_report --min-os 14.0 --max-age-days 30 --out compliance.csv
```

Example output (illustrative numbers, not a real fleet):

```text
Fleet compliance report  (312 devices)
  Compliant:            287 (92.0%)
  FileVault issues:     6
  OS below 14.0         11
  Stale (> 30d):        8
  SIP disabled:         0
  Firewall off:         4
```

### Stale devices

Finds Macs that haven't checked in within a threshold, longest-silent first, with the assigned user so you know who to chase.

```bash
python -m reports.stale_devices --days 45 --out stale.csv
```

### Smart group audit

Cross-references smart groups against policy scopes to flag groups with zero members and groups no policy actually uses.

```bash
python -m audit.smart_group_audit --out smart_group_audit.csv
```

### Policy drift

Snapshots every policy's configuration to a JSON baseline, then diffs the live environment against it: new, deleted, and field-level changed policies.

```bash
# capture a known-good baseline after a change-controlled release
python -m audit.policy_drift snapshot --baseline policy_baseline.json

# later, find anything that drifted
python -m audit.policy_drift diff --baseline policy_baseline.json
```

## Quick start

1. **Create an API client in Jamf Pro:** Settings > API Roles and Clients. Give the role read access to computers, smart computer groups and policies. Note the client ID and secret.
2. **Install and configure:**

   ```bash
   git clone https://github.com/IDavenportWA/jamf-fleet-reports.git
   cd jamf-fleet-reports
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env      # then fill in your instance URL and credentials
   ```

3. **Run any tool.** Reports write CSVs to the working directory.

## Safe by design

| | |
|---|---|
| **Read-only** | Every tool reports or audits; none writes back. Remediation belongs in reviewed Jamf policies. |
| **No secrets in code** | Credentials load from the environment or `.env`, which is gitignored. |
| **No fleet data in git** | Generated CSVs and drift baselines are gitignored too. |
| **Least privilege** | The API role only needs read access to computers, smart groups and policies. |

## Design notes

- **[`jamftk/client.py`](jamftk/client.py)** wraps the Jamf Pro API: OAuth2 auth, token refresh with a safety buffer (so long pulls don't expire mid-flight), one automatic retry on a 401, and a generator-based paginator.
- Each tool is a small module on top of that client, so a new report is one file.

## Tests

```bash
python -m unittest discover -s tests -v
```

Standard-library `unittest`, no Jamf instance needed: the client is tested against a fake session (pagination, token reuse, 401 re-auth and retry, auth failure), plus the date and version parsing and the CSV helpers. CI runs them on Python 3.10 and 3.12 on every push.

## Requirements

- Python 3.9+
- A Jamf Pro instance and an API Role and Client (a free [Jamf developer account](https://developer.jamf.com/) includes a sandbox)

## Roadmap

- Configuration-profile scope in the smart group audit (policies only today)
- Optional Slack or webhook output for drift alerts on a schedule
- An Extension Attribute coverage report

## More Jamf tools

[jamf-toolkit](https://github.com/IDavenportWA/jamf-toolkit) (home of A.S.H., Agent Self-Heal) and [jamf-compliance-bridge](https://github.com/IDavenportWA/jamf-compliance-bridge) (Jamf compliance into Okta and Entra ID groups).

## License

MIT, see [LICENSE](LICENSE).

## Author

**Isaac Davenport**, IT Systems Engineer specializing in macOS fleet management and IAM
[isaacdavenportwa.dev](https://www.isaacdavenportwa.dev) · [LinkedIn](https://www.linkedin.com/in/isaacdavenportwa)
