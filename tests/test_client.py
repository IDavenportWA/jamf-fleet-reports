import unittest

import requests

from jamftk.client import JamfAuthError, JamfClient


class FakeResponse:
    def __init__(self, status=200, payload=None):
        self.status_code = status
        self._payload = payload or {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


class FakeSession:
    """Records calls; answers token requests and replays queued API responses."""

    def __init__(self, responses, token_status=200):
        self.responses = list(responses)
        self.token_status = token_status
        self.token_calls = 0
        self.requests = []

    def post(self, url, data=None, timeout=None):
        self.token_calls += 1
        return FakeResponse(self.token_status, {"access_token": f"t{self.token_calls}", "expires_in": 1200})

    def request(self, method, url, params=None, headers=None, json=None, timeout=None):
        self.requests.append({"params": params, "auth": headers["Authorization"]})
        return self.responses.pop(0)


def client(session):
    return JamfClient("https://example.jamfcloud.com/", "id", "secret", session=session)


class Pagination(unittest.TestCase):
    def test_walks_every_page_until_total(self):
        session = FakeSession([
            FakeResponse(payload={"totalCount": 3, "results": [{"id": 1}, {"id": 2}]}),
            FakeResponse(payload={"totalCount": 3, "results": [{"id": 3}]}),
        ])
        ids = [r["id"] for r in client(session).get_paginated("/api/v1/computers-inventory", page_size=2)]
        self.assertEqual(ids, [1, 2, 3])
        self.assertEqual([r["params"]["page"] for r in session.requests], [0, 1])
        self.assertEqual(session.requests[0]["params"]["page-size"], 2)

    def test_stops_on_empty_page(self):
        session = FakeSession([FakeResponse(payload={"totalCount": 0, "results": []})])
        self.assertEqual(list(client(session).get_paginated("/api/v1/x")), [])

    def test_token_is_reused_across_pages(self):
        session = FakeSession([
            FakeResponse(payload={"totalCount": 2, "results": [{"id": 1}]}),
            FakeResponse(payload={"totalCount": 2, "results": [{"id": 2}]}),
        ])
        list(client(session).get_paginated("/api/v1/x", page_size=1))
        self.assertEqual(session.token_calls, 1)


class Auth(unittest.TestCase):
    def test_401_reauthenticates_and_retries_once(self):
        session = FakeSession([FakeResponse(401), FakeResponse(payload={"ok": True})])
        resp = client(session).get("/api/v1/x")
        self.assertEqual(resp.json(), {"ok": True})
        self.assertEqual(session.token_calls, 2)
        self.assertEqual([r["auth"] for r in session.requests], ["Bearer t1", "Bearer t2"])

    def test_second_401_raises(self):
        session = FakeSession([FakeResponse(401), FakeResponse(401)])
        with self.assertRaises(requests.HTTPError):
            client(session).get("/api/v1/x")

    def test_token_failure_raises_auth_error(self):
        with self.assertRaises(JamfAuthError):
            client(FakeSession([], token_status=401)).get("/api/v1/x")


if __name__ == "__main__":
    unittest.main()
