"""Configuration loading from environment variables (and an optional .env)."""

from __future__ import annotations

import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # dotenv is optional; env vars work fine without it.
    pass


@dataclass(frozen=True)
class JamfConfig:
    """Credentials for a Jamf Pro API Role & Client."""

    base_url: str
    client_id: str
    client_secret: str

    @classmethod
    def from_env(cls) -> "JamfConfig":
        try:
            return cls(
                base_url=os.environ["JAMF_URL"],
                client_id=os.environ["JAMF_CLIENT_ID"],
                client_secret=os.environ["JAMF_CLIENT_SECRET"],
            )
        except KeyError as exc:
            raise SystemExit(
                f"Missing required environment variable: {exc}.\n"
                "Copy .env.example to .env and fill in your values, or export "
                "JAMF_URL, JAMF_CLIENT_ID, and JAMF_CLIENT_SECRET."
            )
