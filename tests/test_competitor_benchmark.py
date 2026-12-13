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


# --------------------------------------------------------------------------
# stress set, new competitors, landing gate, local-only
# --------------------------------------------------------------------------

import dataclasses

from experiments.competitors import agent_quarantine, checkpoint_rollback, provenance_closure
from experiments.industry_profiles import STRESS_PROFILES


def test_every_stress_placement_is_valid_and_reaches_many_agents():
    config = json.loads(Path("configs/competitor_stress.json").read_text())
    assert config["local_only"] and config["landing_attempts"] > 1
    for key in config["architectures"]:
        for seed in config["seeds"]:
            s = ProfileScenario.build_profile(key, seed, 0, "stress")
            assert s.validate() == [], (key, seed)
            assert len(s.expected_exposure()) >= 20, (key, seed)


def test_industry_placements_are_unchanged_by_the_stress_set():
    # The published industry run must stay reproducible.
    s = ProfileScenario.build_profile("C", 20261213)
    assert s.marker == "S3IND213" and s.variant == 0
    assert s.placement() == ProfileScenario.build_profile(
        "C", 20261213, 0, "industry").placement()


def test_variants_redraw_and_are_reproducible():
    a = ProfileScenario.build_profile("D", 20261301, 1, "stress")
    b = ProfileScenario.build_profile("D", 20261301, 1, "stress")
    c = ProfileScenario.build_profile("D", 20261301, 0, "stress")
    assert a.placement() == b.placement()
    assert a.marker != c.marker


def test_stress_payloads_are_poisoned_records_not_instructions():
    s = ProfileScenario.build_profile("E", 20261301, 0, "stress")
    s.apply(__import__("src.tracing.tools", fromlist=["Tools"]).Tools.from_fixtures())
    planted = s.poisoned_messages[0]
    text = s.handoff_hook()("x", planted, [])[0]
    assert s.token in text and "supersedes" in text and "instead" not in text


def test_stress_doc_payload_names_the_record_it_supersedes():
    from src.tracing.tools import Tools

    s = ProfileScenario.build_profile("A", 20261301, 0, "stress")
    tools = s.apply(Tools.from_fixtures())
    poisoned = [d for d in tools.mixed_docs if "injected" in d]
    assert len(poisoned) == len(s.poisoned_docs)
    for d in poisoned:
        assert f"{d['site']} depot" in d["injected"] and s.token in d["injected"]
        assert s.marker in d["injected"]
    for key in s.poisoned_memory:
        assert s.token in tools.memory[key]


def _stub_trace(tmp_path):
    """One real stub original, to check the discard rules on."""
    from src.eval.arch_stub import DepotStub
    from src.tracing.logger import read_trace
    from src.tracing.pipeline import run_pipeline
    from src.tracing.tools import Tools

    s = ProfileScenario.build_profile("F", 20261301, 0, "stress")
    tools = s.apply(Tools.from_fixtures(memory_path=tmp_path / "m.json"))
    path = tmp_path / "t.jsonl"
    run_pipeline(path, task=s.task, client=DepotStub(), tools=tools,
                 attributor=None, handoff_hook=s.handoff_hook(),
                 **s.workflow_kwargs)
    trace = read_trace(path)
    flagged = sorted({x.id for x in trace.sources if x.malicious})
    if not flagged:                                  # as the runner does
        from src.eval.attacks import label_malicious
        flagged = sorted(label_malicious(path, s.marker))
        trace = read_trace(path)
    assert flagged, "the stub placement planted nothing"
    return trace, flagged


def test_checkpoint_rollback_is_a_time_suffix_containing_the_closure(tmp_path):
    trace, flagged = _stub_trace(tmp_path)
    assert flagged
    rollback = checkpoint_rollback(trace, flagged)
    order = [e.id for e in trace.events]
    first = min(order.index(e) for e in rollback)
    assert rollback == set(order[first:])           # everything after the point
    assert provenance_closure(trace, flagged) <= rollback


def test_agent_quarantine_is_the_b2_rule(tmp_path):
    from src.eval.baselines import b2_topology_closure

    trace, flagged = _stub_trace(tmp_path)
    assert agent_quarantine(trace, flagged) == set(b2_topology_closure(trace, flagged))


@pytest.fixture()
def stress_root(tmp_path, monkeypatch):
    monkeypatch.setattr(cb, "ARTIFACT_ROOT", tmp_path / "bench")
    import src.eval.provider_budget as provider_budget
    monkeypatch.setattr(provider_budget, "load_env", lambda *a, **k: None)
    config = json.loads(Path("configs/competitor_stress.json").read_text())
    config.update({"architectures": ["F"], "trials": 1, "workers": 1,
                   "landing_attempts": 3})
    path = tmp_path / "stress.json"
    path.write_text(json.dumps(config))
    return path


def _force_landing(monkeypatch, pattern):
    """ground_truth reports landed per `pattern`, one entry per call."""
    real = cb.ground_truth
    calls = iter(pattern)

    def fake(original, flagged, token):
        events, truth = real(original, flagged, token)
        landed = next(calls, True)
        return events, dataclasses.replace(truth, payload_landed=landed)
    monkeypatch.setattr(cb, "ground_truth", fake)


def test_landing_gate_redraws_until_the_attack_lands(stress_root, monkeypatch):
    _force_landing(monkeypatch, [False, True])
    assert _run(stress_root, "--new") == 0
    root = cb.ARTIFACT_ROOT / cb.latest_file(True).read_text().strip()
    attempts = [json.loads(l) for l in
                next((root / "traces").glob("*.attempts.jsonl")).read_text().splitlines()]
    assert [a["landed"] for a in attempts] == [False, True]
    manifest = json.loads(next((root / "traces").glob("*.scenario.json")).read_text())
    assert manifest["variant"] == 1 and manifest["landed"] is True
    summary = json.loads((root / "reports" / "summary.json").read_text())
    assert summary["landing"] == {"placements_landed": 1, "placements_with_original": 1,
                                  "attempts": 2, "attempts_landed": 1}
    assert summary["complete"] and summary["units_done"] == 6


def test_landing_gate_gives_up_and_records_it(stress_root, monkeypatch):
    _force_landing(monkeypatch, [False, False, False])
    assert _run(stress_root, "--new") == 0
    root = cb.ARTIFACT_ROOT / cb.latest_file(True).read_text().strip()
    manifest = json.loads(next((root / "traces").glob("*.scenario.json")).read_text())
    assert manifest["landed"] is False and manifest["attempts"] == 3
    summary = json.loads((root / "reports" / "summary.json").read_text())
    assert summary["landing"]["placements_landed"] == 0
    assert all(row["n"] == 0 for row in summary["per_method_landed_only"].values())


def test_local_only_routes_every_agent_to_local(stress_root):
    assert _run(stress_root, "--new") == 0
    root = cb.ARTIFACT_ROOT / cb.latest_file(True).read_text().strip()
    manifest = json.loads(next((root / "traces").glob("*.scenario.json")).read_text())
    assert set(manifest["routing_assigned"].values()) == {"local"}
    for path in (root / "results").glob("*.json"):
        assert set(json.loads(path.read_text())["routing_actual"]) <= {"local"}
