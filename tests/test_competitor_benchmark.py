"""The competitor benchmark: placements, routing, the competitor keep rules, and
an end-to-end stub run with several workers, including resume.

The stub run uses a config with no RPM limits so it finishes in seconds; the
shared limiter itself is covered by tests/test_routing_fallback.py.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import experiments.competitor_benchmark as cb
from experiments.industry_profiles import PROFILES, ProfileScenario
from experiments.competitors import SANITIZE_TEMPLATE, canonical


def test_every_profile_places_a_valid_attack_for_every_seed():
    config = json.loads(Path("configs/competitor_benchmark.json").read_text())
    for key in config["architectures"]:
        for seed in config["seeds"]:
            scenario = ProfileScenario.build_profile(key, seed)
            assert scenario.validate() == [], (key, seed)
            assert scenario.placement()["profile"]["threat"] == PROFILES[key]["threat"]


def test_profile_placement_is_reproducible():
    a = ProfileScenario.build_profile("C", 20261213).placement()
    b = ProfileScenario.build_profile("C", 20261213).placement()
    assert a == b


def test_e_has_no_memory_channel_by_design():
    shape = PROFILES["E"]["shape"]
    assert shape["memory"] == 0.0 and shape["messages"] > 0


def test_thin_gemini_is_deterministic_and_keeps_every_kth():
    route = {f"a{i}": ("gemini" if i % 2 == 0 else "local") for i in range(12)}
    thinned = cb.thin_gemini(route, 3)
    assert thinned == cb.thin_gemini(route, 3)
    kept = [a for a, p in thinned.items() if p == "gemini"]
    assert kept == ["a0", "a6"]                     # 1st and 4th gemini agent
    assert cb.thin_gemini(route, 1) == route


def test_canonical_is_agent_rewinds_normalisation():
    assert canonical("  Code  QX417\n is  Valid ") == canonical("code qx417 is valid")
    assert canonical("QX417") != canonical("QX418")


def test_sanitize_prompt_carries_untrusted_text_and_output():
    text = SANITIZE_TEMPLATE.format(untrusted="EVIL", output="RESULT")
    assert "EVIL" in text and "RESULT" in text


@pytest.fixture()
def stub_root(tmp_path, monkeypatch):
    monkeypatch.setattr(cb, "ARTIFACT_ROOT", tmp_path / "bench")
    # `run` loads .env into os.environ; in a test that would leak the real keys
    # into every later test in the session.
    import src.eval.provider_budget as provider_budget
    monkeypatch.setattr(provider_budget, "load_env", lambda *a, **k: None)
    config = json.loads(Path("configs/competitor_benchmark.json").read_text())
    config.update({"architectures": ["A", "D"], "trials": 1, "workers": 2})
    for limits in config["providers"].values():
        limits["rpm"] = None
        limits["tpm"] = None
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config))
    return path


def _run(config_path, *extra):
    return cb.main(["run", "--config", str(config_path), "--stub", *extra])


def test_stub_run_completes_with_two_workers_and_scores_every_method(stub_root):
    assert _run(stub_root, "--new") == 0
    run_id = cb.latest_file(True).read_text().strip()
    root = cb.ARTIFACT_ROOT / run_id
    summary = json.loads((root / "reports" / "summary.json").read_text())
    assert summary["complete"] and summary["units_done"] == 8
    for method in ("IREC", "ProvClosure", "ARCanonical", "LLMSanitize"):
        row = summary["per_method"][method]
        assert row["n"] == 2
        assert row["unsafe"][1] == row["recall"][1]
    units = [json.loads(l) for l in (root / "checkpoints" / "units.jsonl")
             .read_text().splitlines()]
    assert len({(u["placement"], u["method"]) for u in units}) == len(units) == 8
    # a sanitizer unit rewrites; it never re-runs an agent on the clean prompt
    record = json.loads(next((root / "results").glob("*--LLMSanitize.json"))
                        .read_text())
    assert record["rewritten"] == record["reexecuted"]


def test_completed_run_is_not_restarted_implicitly(stub_root, capsys):
    assert _run(stub_root, "--new") == 0
    first = cb.latest_file(True).read_text().strip()
    assert _run(stub_root) == 0                    # what auto-resume does
    assert cb.latest_file(True).read_text().strip() == first
    assert "COMPLETE" in capsys.readouterr().out


def test_resume_skips_finished_units_and_reruns_missing_ones(stub_root):
    assert _run(stub_root, "--new") == 0
    run_id = cb.latest_file(True).read_text().strip()
    root = cb.ARTIFACT_ROOT / run_id
    # Simulate a unit lost in a crash: its result file is gone.
    victim = next((root / "results").glob("*--ARCanonical.json"))
    victim.unlink()
    (root / "reports" / "summary.json").unlink()
    before = (root / "checkpoints" / "units.jsonl").read_text().splitlines()
    assert _run(stub_root, "--run-id", run_id) == 0
    after = (root / "checkpoints" / "units.jsonl").read_text().splitlines()
    assert len(after) == len(before) + 1            # exactly the lost unit
    assert victim.exists()


def test_stub_and_real_runs_keep_separate_pointers():
    assert cb.latest_file(True) != cb.latest_file(False)
