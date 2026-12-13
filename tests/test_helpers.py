import csv
import os
import tempfile
import unittest

from jamftk.helpers import iter_policy_details, write_csv


class FakeClient:
    def __init__(self, routes):
        self.routes = routes

    def get(self, path):
        payload = self.routes[path]
        return type("R", (), {"json": lambda self: payload})()


class Helpers(unittest.TestCase):
    def test_iter_policy_details_fetches_each_stub(self):
        fake = FakeClient({
            "/JSSResource/policies": {"policies": [{"id": 7}, {"id": 9}]},
            "/JSSResource/policies/id/7": {"policy": {"general": {"name": "Chrome"}}},
            "/JSSResource/policies/id/9": {"policy": {"general": {"name": "Office"}}},
        })
        got = [(pid, d["general"]["name"]) for pid, d in iter_policy_details(fake)]
        self.assertEqual(got, [("7", "Chrome"), ("9", "Office")])

    def test_write_csv_writes_header_and_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "out.csv")
            write_csv(path, [{"id": 1, "name": "MBP-001"}], ["id", "name"])
            with open(path, newline="") as fh:
                self.assertEqual(list(csv.reader(fh)), [["id", "name"], ["1", "MBP-001"]])


if __name__ == "__main__":
    unittest.main()
