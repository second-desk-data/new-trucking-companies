#!/usr/bin/env python3
"""Tests for the New Trucking Companies MCP tools.

The live filings API needs a real key, so the API seam (_api_get)
is stubbed: these tests pin the wrapper's own behavior — the
trucking category (and the CDL need segment) on every call, the
per-state count aggregation, honest error reporting when a state
call fails, input rejection before any call, and the missing-key
error. One live check runs only when FILINGS_API_KEY is set.

Run: python3 -m unittest discover -s tests -v   (from the repo root)
"""

import asyncio
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))))

import mcp_server as srv  # noqa: E402

COUNTS = {"AK": 3, "CO": 40, "CT": 25, "FL": 60, "IA": 18,
          "LA": 22, "NY": 55, "OR": 12, "PA": 70}


class StubFetch:
    def __init__(self, handler):
        self.calls = []
        self.handler = handler

    def __call__(self, path, params, key):
        self.calls.append((path, dict(params), key))
        return self.handler(path, params)


def by_state_counts(path, params):
    return {"count": COUNTS[params["state"]], "limit": 1,
            "offset": 0, "results": [], "scope": {"type": "all"}}


class NewTruckingCompanies(unittest.TestCase):
    def test_category_fixed_and_params_pass(self):
        stub = StubFetch(by_state_counts)
        out = srv.new_trucking_companies_impl("k", state="fl",
                                              days=30, limit=10,
                                              fetch=stub)
        self.assertEqual(out["count"], 60)
        path, params, key = stub.calls[0]
        self.assertEqual(path, "/v1/businesses")
        self.assertEqual(params["category"], "trucking-and-transport")
        self.assertEqual(params["state"], "FL")
        self.assertEqual(params["age_days"], 30)
        self.assertEqual(params["limit"], 10)
        self.assertNotIn("need", params)

    def test_bad_state_rejected_before_any_call(self):
        stub = StubFetch(by_state_counts)
        out = srv.new_trucking_companies_impl("k", state="TX",
                                              fetch=stub)
        self.assertEqual(out["error"], "bad_state")
        self.assertEqual(stub.calls, [])

    def test_bad_days_rejected(self):
        out = srv.new_trucking_companies_impl(
            "k", days=0, fetch=StubFetch(by_state_counts))
        self.assertEqual(out["error"], "bad_days")


class HiringCdl(unittest.TestCase):
    def test_category_and_need_both_sent(self):
        stub = StubFetch(by_state_counts)
        srv.trucking_companies_hiring_cdl_impl("k", state="PA",
                                               fetch=stub)
        _, params, _ = stub.calls[0]
        self.assertEqual(params["category"], "trucking-and-transport")
        self.assertEqual(params["need"], "likely-hiring-cdl-drivers")


class CountByState(unittest.TestCase):
    def test_aggregates_all_nine_states(self):
        stub = StubFetch(by_state_counts)
        out = srv.trucking_count_by_state_impl("k", days=45,
                                               fetch=stub)
        self.assertEqual(len(stub.calls), 9)
        self.assertEqual(out["counts_by_state"], COUNTS)
        self.assertEqual(out["total"], sum(COUNTS.values()))
        self.assertEqual(out["days"], 45)
        self.assertNotIn("errors", out)
        for _, params, _ in stub.calls:
            self.assertEqual(params["category"],
                             "trucking-and-transport")
            self.assertEqual(params["limit"], 1)

    def test_failed_state_reported_not_zeroed(self):
        def flaky(path, params):
            if params["state"] == "FL":
                return {"error": "daily_quota_exceeded"}
            return by_state_counts(path, params)

        stub = StubFetch(flaky)
        out = srv.trucking_count_by_state_impl("k", fetch=stub)
        self.assertNotIn("FL", out["counts_by_state"])
        self.assertEqual(out["errors"], {"FL": "daily_quota_exceeded"})
        self.assertEqual(out["total"],
                         sum(v for s, v in COUNTS.items() if s != "FL"))
        self.assertIn("total_note", out)


class KeyHandling(unittest.TestCase):
    def test_missing_key_is_an_error(self):
        saved = os.environ.pop("FILINGS_API_KEY", None)
        try:
            key, err = srv._require_key(None)
        finally:
            if saved is not None:
                os.environ["FILINGS_API_KEY"] = saved
        self.assertIsNone(key)
        self.assertEqual(err["error"], "missing_api_key")


class Registry(unittest.TestCase):
    def test_three_tools_registered(self):
        tools = asyncio.run(srv.mcp.list_tools())
        self.assertEqual(sorted(t.name for t in tools),
                         ["new_trucking_companies",
                          "trucking_companies_hiring_cdl",
                          "trucking_count_by_state"])


@unittest.skipUnless(os.environ.get("FILINGS_API_KEY"),
                     "no live key in the environment")
class LiveApi(unittest.TestCase):
    def test_live_trucking_count(self):
        out = srv.trucking_count_by_state_impl(
            os.environ["FILINGS_API_KEY"], days=3650)
        self.assertNotIn("errors", out)
        self.assertGreater(out["total"], 0)


if __name__ == "__main__":
    unittest.main()
