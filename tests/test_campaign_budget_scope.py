"""A provider budget must hold across the campaign, not per placement.

`build_router` is called once per placement and once per recovery -- about 378
times for the full 63-placement matrix -- and each call built fresh
`ProviderState` objects starting at zero. So the configured "max 350 Gemini
calls" was really "350 per placement", and the campaign had spent 1776 Gemini
calls against that cap before anyone noticed. `FallbackRouter.spend()` sums its
own states, so the $5 total cap had exactly the same hole, and neither survived
a stop/resume.

The run's invocation log is the only authority that outlives both a rebuilt
router and a killed process, so the counters are seeded from it.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments.industry_validation import RunDir, spend_on_disk


def _record(provider: str, usd: float = 0.001, n: int = 1) -> str:
    return json.dumps({
        "agent_id": "a1", "assigned_provider": provider,
        "actual_provider": provider, "outcome": "ok",
        "attempts": [{"provider": provider, "usd": usd,
                      "prompt_tokens": 10, "output_tokens": 5}
                     for _ in range(n)]})


class TestSpendOnDisk(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.run = RunDir(Path(self._tmp.name) / "run")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_no_ledger_yet_is_empty_not_an_error(self) -> None:
        self.assertEqual(spend_on_disk(self.run), {})

    def test_it_counts_attempts_per_provider(self) -> None:
        self.run.calls.parent.mkdir(parents=True, exist_ok=True)
        self.run.calls.write_text(
            _record("gemini") + chr(10) + _record("gemini") + chr(10)
            + _record("local", usd=0.0) + chr(10), encoding="utf-8")
        spent = spend_on_disk(self.run)
        self.assertEqual(spent["gemini"]["requests"], 2)
        self.assertEqual(spent["local"]["requests"], 1)
        self.assertAlmostEqual(spent["gemini"]["usd"], 0.002)

    def test_a_retried_call_counts_every_attempt(self) -> None:
        """A cap is about calls MADE, so two attempts on one provider is two."""
        self.run.calls.parent.mkdir(parents=True, exist_ok=True)
        self.run.calls.write_text(_record("gemini", n=3) + chr(10),
                                  encoding="utf-8")
        self.assertEqual(spend_on_disk(self.run)["gemini"]["requests"], 3)

    def test_a_truncated_tail_does_not_crash(self) -> None:
        """A killed process can leave half a line behind."""
        self.run.calls.parent.mkdir(parents=True, exist_ok=True)
        self.run.calls.write_text(
            _record("gemini") + chr(10) + '{"agent_id": "a2", "att',
            encoding="utf-8")
        self.assertEqual(spend_on_disk(self.run)["gemini"]["requests"], 1)

    def test_a_blank_provider_name_is_skipped(self) -> None:
        """A call no provider served carries an empty name; it is nobody's
        budget. Observed once in the live run, from a pre-fix failure."""
        self.run.calls.parent.mkdir(parents=True, exist_ok=True)
        self.run.calls.write_text(json.dumps({
            "assigned_provider": "gemini", "actual_provider": "",
            "outcome": "failed",
            "attempts": [{"provider": "", "usd": 0.0}]}) + chr(10),
            encoding="utf-8")
        self.assertEqual(spend_on_disk(self.run), {})


if __name__ == "__main__":
    unittest.main()
