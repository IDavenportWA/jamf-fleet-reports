# Changelog

All notable changes to jamf-fleet-reports. Versions follow [Semantic Versioning](https://semver.org): a patch release (1.0.**1**) only fixes things, a minor release (1.**1**.0) adds a report or option without changing existing ones, and a major release (**2**.0.0) changes how you run it or what the CSVs contain.

Each version is a tag (`v1.0.0`) and a [GitHub release](https://github.com/IDavenportWA/jamf-fleet-reports/releases).

## [Unreleased]

## [1.0.0] - 2026-12-13

First versioned release.

### Added

- **Compliance report** (`reports/compliance_report.py`): checks every managed Mac for FileVault, minimum macOS, recent check-in, SIP and firewall, and writes a per-device CSV plus a summary with the fleet compliance rate.
- **Stale devices** (`reports/stale_devices.py`): Macs that haven't checked in within a threshold, most overdue first, with the assigned user.
- **Smart group audit** (`audit/smart_group_audit.py`): smart groups with no members, and groups no policy uses.
- **Policy drift** (`audit/policy_drift.py`): snapshots every policy to a JSON baseline, then reports new, deleted and changed policies field by field.
- **Shared Jamf client** (`jamftk`): API Roles & Clients (OAuth2 client credentials), token refresh with a safety buffer, one retry on a 401, and a paginator.
- Read-only by design: nothing is written back to Jamf. Credentials load from the environment or a gitignored `.env`.
- Unit tests with no Jamf instance needed, run in CI on Python 3.10 and 3.12.

[Unreleased]: https://github.com/IDavenportWA/jamf-fleet-reports/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/IDavenportWA/jamf-fleet-reports/releases/tag/v1.0.0
