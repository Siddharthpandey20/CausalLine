"""A daily limit is a 24-hour window, a call budget is a run total.

`max_calls` is a campaign budget, so it is seeded from the whole run's ledger.
`rpd` is a rolling daily limit, so it must not be: a campaign that runs for
three days would otherwise refuse a provider on day two for calls it made on
day one. The two read the same counter until the run crosses a day boundary,
which is why it went unnoticed.
"""
from __future__ import annotations

import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments.industry_validation import RunDir, spend_on_disk
from src.eval.routing import ProviderLimits, ProviderState


def _at(days_ago: float) -> str:
    return (datetime.now(timezone.utc)
            - timedelta(days=days_ago)).isoformat(timespec="seconds")


def _rec(provider: str, at: str) -> str:
    return json.dumps({"agent": "a1", "assigned_provider": provider,
                       "actual_provider": provider, "outcome": "ok", "at": at,
                       "attempts": [{"provider": provider, "usd": 0.0,
                                     "prompt_tokens": 1,
                                     "output_tokens": 1}]})


class TestTheDailyWindow(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.run = RunDir(Path(self._tmp.name) / "run")
        self.run.calls.parent.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write(self, lines: list[str]) -> None:
        self.run.calls.write_text(chr(10).join(lines) + chr(10),
                                  encoding="utf-8")

    def test_old_calls_count_to_the_budget_but_not_to_today(self) -> None:
        self._write([_rec("gemini", _at(3)), _rec("gemini", _at(2)),
                     _rec("gemini", _at(0.1))])
        spent = spend_on_disk(self.run)["gemini"]
        self.assertEqual(spent["requests"], 3)
        self.assertEqual(spent["requests_today"], 1)

    def test_a_provider_over_rpd_three_days_ago_is_still_usable(self) -> None:
        st = ProviderState(limits=ProviderLimits(name="gemini", rpd=2))
        st.requests = 5           # five all run, but four were days ago
        st.day_offset = 4
        ok, why = st.available()
        self.assertTrue(ok, why)

    def test_rpd_still_bites_within_the_window(self) -> None:
        st = ProviderState(limits=ProviderLimits(name="gemini", rpd=2))
        st.requests = 5
        st.day_offset = 2         # three of the five are inside the window
        ok, why = st.available()
        self.assertFalse(ok)
        self.assertIn("daily cap 2", why)

    def test_max_calls_counts_the_whole_run_regardless_of_age(self) -> None:
        """The campaign budget is not forgiven by the passage of time."""
        st = ProviderState(limits=ProviderLimits(name="gemini", max_calls=4))
        st.requests = 5
        st.day_offset = 5         # every call is old
        ok, why = st.available()
        self.assertFalse(ok)
        self.assertIn("call budget 4", why)

    def test_a_record_with_no_timestamp_counts_as_today(self) -> None:
        """Conservative: it spends the daily allowance rather than handing
        back quota the provider may not have. Pre-fix records have no `at`."""
        self._write([json.dumps({
            "agent": "a1", "assigned_provider": "gemini",
            "actual_provider": "gemini", "outcome": "ok",
            "attempts": [{"provider": "gemini", "usd": 0.0}]})])
        spent = spend_on_disk(self.run)["gemini"]
        self.assertEqual(spent["requests_today"], 1)

    def test_a_new_record_carries_a_timestamp(self) -> None:
        from src.eval.routing import CallRecord
        rec = CallRecord(key="k", agent="a1", assigned_provider="gemini")
        self.assertTrue(rec.at)
        datetime.fromisoformat(rec.at)       # parses


if __name__ == "__main__":
    unittest.main()
