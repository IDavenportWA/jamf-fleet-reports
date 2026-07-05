"""Jamf Pro API client with OAuth2 client-credentials auth and auto-refresh.

Uses the modern API Roles & Clients flow (``/api/oauth/token``) rather than the
deprecated username/password token endpoint. Supports both the Jamf Pro API
(``/api/v1``, ``/api/v2``) and the Classic API (``/JSSResource``) for endpoints
that have not yet been ported.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Iterator, Optional

import requests

logger = logging.getLogger(__name__)


class JamfAuthError(Exception):
    """Raised when authentication with Jamf Pro fails."""


class JamfClient:
    """Thin, dependency-light wrapper over the Jamf Pro API."""

    # Refresh the token this many seconds before it actually expires so a
    # long-running paginated pull never dies mid-flight on an expired token.
    _EXPIRY_BUFFER_SECONDS = 30

    def __init__(
        self,
        base_url: str,
        client_id: str,
        client_secret: str,
        *,
        timeout: int = 30,
        session: Optional[requests.Session] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self._client_id = client_id
        self._client_secret = client_secret
        self._timeout = timeout
        self._session = session or requests.Session()
        self._token: Optional[str] = None
        self._token_expiry: float = 0.0

    # -- Authentication ---------------------------------------------------

    def _authenticate(self) -> None:
        url = f"{self.base_url}/api/oauth/token"
        data = {
            "grant_type": "client_credentials",
            "client_id": self._client_id,
            "client_secret": self._client_secret,
        }
        try:
            resp = self._session.post(url, data=data, timeout=self._timeout)
            resp.raise_for_status()
        except requests.RequestException as exc:
            raise JamfAuthError(f"Failed to obtain access token: {exc}") from exc

        payload = resp.json()
        self._token = payload["access_token"]
        self._token_expiry = time.monotonic() + int(payload["expires_in"])
        logger.debug("Obtained Jamf access token (expires in %ss)", payload["expires_in"])

    def _token_valid(self) -> bool:
        return (
            self._token is not None
            and time.monotonic() < self._token_expiry - self._EXPIRY_BUFFER_SECONDS
        )

    def _auth_header(self) -> dict[str, str]:
        if not self._token_valid():
            self._authenticate()
        return {"Authorization": f"Bearer {self._token}"}

    # -- Core request -----------------------------------------------------

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[dict[str, Any]] = None,
        headers: Optional[dict[str, str]] = None,
        json_body: Optional[dict[str, Any]] = None,
    ) -> requests.Response:
        url = f"{self.base_url}{path}"
        merged: dict[str, str] = {"Accept": "application/json"}
        merged.update(self._auth_header())
        if headers:
            merged.update(headers)

        resp = self._session.request(
            method, url, params=params, headers=merged,
            json=json_body, timeout=self._timeout,
        )

        # One retry on 401 in case the token was revoked server-side.
        if resp.status_code == 401:
            logger.info("Received 401; re-authenticating and retrying once.")
            self._token = None
            merged.update(self._auth_header())
            resp = self._session.request(
                method, url, params=params, headers=merged,
                json=json_body, timeout=self._timeout,
            )

        resp.raise_for_status()
        return resp

    def get(self, path: str, **kwargs: Any) -> requests.Response:
        return self._request("GET", path, **kwargs)

    # -- Pagination helper (Pro API) --------------------------------------

    def get_paginated(
        self,
        path: str,
        *,
        params: Optional[dict[str, Any]] = None,
        page_size: int = 100,
    ) -> Iterator[dict[str, Any]]:
        """Yield every record from a paginated Pro API endpoint.

        The Jamf Pro API returns ``{"totalCount": N, "results": [...]}`` and
        expects a zero-based ``page`` plus ``page-size`` query param.
        """
        params = dict(params or {})
        page = 0
        fetched = 0
        total: Optional[int] = None

        while True:
            page_params = {**params, "page": page, "page-size": page_size}
            payload = self.get(path, params=page_params).json()
            if total is None:
                total = payload.get("totalCount", 0)
            results = payload.get("results", [])
            if not results:
                break
            yield from results
            fetched += len(results)
            if total is not None and fetched >= total:
                break
            page += 1
