"""Shared glue for the report and remediation scripts.

Each script used to repeat the same three things: build a client from the
environment, walk every policy's detail record, and write a list of dicts to
CSV. They live here so the scripts stay focused on their own logic.
"""

from __future__ import annotations

import csv
from typing import Iterable, Iterator

from .client import JamfClient
from .config import JamfConfig


def client_from_env() -> JamfClient:
    """A JamfClient built from JAMF_URL, JAMF_CLIENT_ID and JAMF_CLIENT_SECRET."""
    cfg = JamfConfig.from_env()
    return JamfClient(cfg.base_url, cfg.client_id, cfg.client_secret)


def iter_policy_details(client: JamfClient) -> Iterator[tuple[str, dict]]:
    """Yield ``(policy_id, policy_detail)`` for every policy in the environment.

    The Classic API only lists stubs, so this is one request per policy.
    """
    stubs = client.get("/JSSResource/policies").json().get("policies", [])
    for stub in stubs:
        pid = str(stub["id"])
        detail = client.get(f"/JSSResource/policies/id/{pid}").json().get("policy", {})
        yield pid, detail


def write_csv(path: str, rows: Iterable[dict], fieldnames: list[str]) -> None:
    """Write dict rows to ``path`` with a header row."""
    with open(path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
