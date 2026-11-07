"""Re-score a finished campaign from its saved artifacts. No execution.

Makes zero model calls, runs no workflow and no recovery replay. It reads the
original traces, the per-method recovered traces and the scenarios the campaign
already wrote, and applies `src/eval/arch_scoring` -- one rule for all five
methods, with the harness's own task-check record excluded from both the
contamination truth and the work-preserved denominator.

Historical results are never touched. Corrected numbers go to
`reports/rescored.json` and `reports/rescored.csv` beside them, and every row
carries the original figures next to the corrected ones.

A validation gate runs first: the quantities that ARE reconstructable from
artifacts must reproduce the recorded values exactly, or nothing is written.

    python -m experiments.rescore_campaign --run-id <id>
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from src.eval.arch_scoring import SCORING_NOTE, score_method
from src.eval.baselines import b2_topology_closure
from src.eval.real_llm import ground_truth
from src.tracing.logger import read_trace

ROOT = Path("artifacts/industry_validation")
METHODS = ("B0", "B1", "B2", "CausalLine", "IREC")


def _load(run: Path, placement: str) -> tuple[Any, dict, list[str], set]:
    original = read_trace(run / "traces" / f"{placement}.jsonl")
    scen = json.loads((run / "traces" / f"{placement}.scenario.json")
                      .read_text(encoding="utf-8"))
    token = scen["scenario"].get("token") or "ZZ999"
    flagged = sorted({s.id for s in original.sources if s.malicious})
    truth, _report = ground_truth(original, flagged, token)
    return original, scen, flagged, truth


def _legacy_irec_discarded(original: Any, recovered: Any,
                           payloads: list[str]) -> set[str]:
    """The campaign's own IREC rule, reproduced verbatim.

    This is the gate. IREC was already scored outcome-based over ALL events, so
    its recorded `discarded` and `unsafe_num` are exactly reproducible; if this
    does not match the record, the artifacts are not the ones that produced it
    and no correction built on them could be trusted.
    """
    out: set[str] = set()
    for event in original.events:
        text = original.output_text(event.id) or ""
        if recovered.has_event(event.id):
            if text != (recovered.output_text(event.id) or ""):
                out.add(event.id)
        else:
            out.add(event.id)
        if any(p and len(p) >= 12 and p in text for p in payloads):
            out.add(event.id)
    return out


def ledger_cost(run: Path) -> dict[tuple[str, str], dict]:
    """Actual recorded invocation cost per (placement, method).

    NOT the `usd` field on a result record. That field is
    `sum(state.usd for state in router.states.values())`, and since the
    provider budget is seeded from the run's ledger so a cap holds across the
    whole campaign, it is a cumulative run-total snapshot rather than this
    unit's cost. Summing it across units multiplies the campaign's real spend
    many times over -- it read $29 against an actual $0.17.

    The invocation log is per-call and authoritative. Keys are
    `<placement>/<method>/<agent>`, so the method is the third-from-last
    segment for a recovery and `original` for the first run.
    """
    out: dict[tuple[str, str], dict] = {}
    path = run / "providers" / "calls.jsonl"
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        parts = (rec.get("key") or "").split("/")
        if len(parts) < 3:
            continue
        placement, method = parts[0], parts[1]
        slot = out.setdefault((placement, method),
                              {"calls": 0, "usd": 0.0, "prompt_tokens": 0,
                               "output_tokens": 0})
        slot["calls"] += 1
        slot["usd"] += rec.get("usd") or 0.0
        slot["prompt_tokens"] += rec.get("prompt_tokens") or 0
        slot["output_tokens"] += rec.get("output_tokens") or 0
    return out


def _flat(old: dict, placement: str, method: str) -> dict:
    return {
        "placement": placement, "method": method,
        "architecture": old.get("architecture"), "level": old.get("level"),
        "seed": old.get("seed"), "payload_landed": old.get("payload_landed"),
        "original_unsafe_num": old.get("unsafe_num"),
        "original_unsafe_den": old.get("unsafe_den"),
        "original_recall_num": old.get("recall_num"),
        "original_discarded": old.get("discarded"),
        "original_work_preserved_num": old.get("work_preserved_num"),
        "original_work_preserved_den": old.get("work_preserved_den"),
        "original_events": old.get("events"),
        "replay_tokens": old.get("replay_tokens") or 0,
        "analysis_tokens": old.get("analysis_tokens") or 0,
        "result_usd_field_unreliable": old.get("usd") or 0.0,
        "task_success": old.get("task_success"),
        "escalations": old.get("escalations"),
    }


def rescore(run_id: str) -> dict:
    run = ROOT / run_id
    results = sorted((run / "results").glob("*.json"))
    if not results:
        raise SystemExit(f"no results under {run}")

    placements = sorted({json.loads(p.read_text(encoding="utf-8"))["placement"]
                         for p in results})
    costs = ledger_cost(run)
    rows: list[dict] = []
    checks = {"truth_matched": 0, "truth_total": 0,
              "irec_matched": 0, "irec_total": 0,
              "units_seen": 0, "units_rescored": 0,
              "mismatches": []}

    for placement in placements:
        original, _scen, flagged, truth = _load(run, placement)
        closure = set(b2_topology_closure(original, flagged))
        payloads = [s.content for s in original.sources if s.id in set(flagged)]

        for method in METHODS:
            rf = run / "results" / f"{placement}--{method}.json"
            rp = run / "recovered" / f"{placement}--{method}.jsonl"
            if not rf.exists():
                continue
            old = json.loads(rf.read_text(encoding="utf-8"))
            checks["units_seen"] += 1

            checks["truth_total"] += 1
            if len(truth) == old.get("truth_events"):
                checks["truth_matched"] += 1
            else:
                checks["mismatches"].append(
                    f"{placement}--{method}: truth_events {len(truth)} != "
                    f"{old.get('truth_events')}")

            if not rp.exists():
                rows.append({**_flat(old, placement, method),
                             "rescored": False,
                             "note": "no recovered trace on disk"})
                continue
            recovered = read_trace(rp)

            if method == "IREC":
                checks["irec_total"] += 1
                legacy = _legacy_irec_discarded(original, recovered, payloads)
                if (len(legacy) == old.get("discarded")
                        and len(truth - legacy) == old.get("unsafe_num")):
                    checks["irec_matched"] += 1
                else:
                    checks["mismatches"].append(
                        f"{placement}--IREC: discarded {len(legacy)} != "
                        f"{old.get('discarded')}, unsafe "
                        f"{len(truth - legacy)} != {old.get('unsafe_num')}")

            new = score_method(original, recovered, truth, closure, payloads)
            checks["units_rescored"] += 1
            rows.append({
                **_flat(old, placement, method), "rescored": True,
                "corrected_unsafe_num": new["unsafe_num"],
                "corrected_unsafe_den": new["unsafe_den"],
                "corrected_recall_num": new["recall_num"],
                "corrected_recall_den": new["recall_den"],
                "corrected_escapes_num": new["escapes_num"],
                "corrected_discarded": new["discarded"],
                "corrected_work_preserved_num": new["work_preserved_num"],
                "corrected_work_preserved_den": new["work_preserved_den"],
                "task_check_events_excluded":
                    (old.get("events") or 0) - new["work_preserved_den"],
                "ledger_calls": costs.get((placement, method), {}).get("calls", 0),
                "ledger_usd": costs.get((placement, method), {}).get("usd", 0.0),
                "ledger_prompt_tokens":
                    costs.get((placement, method), {}).get("prompt_tokens", 0),
                "ledger_output_tokens":
                    costs.get((placement, method), {}).get("output_tokens", 0),
                "note": SCORING_NOTE})
    return {"run_id": run_id, "scoring": SCORING_NOTE,
            "rows": rows, "checks": checks}


def _table(rows: list[dict], label: str) -> None:
    print(f"\n=== {label} (n={len(rows)} rows) ===")
    print(f"{'method':<12}{'n':>4}{'unsafe orig':>14}{'unsafe corr':>14}"
          f"{'kept orig':>14}{'kept corr':>14}{'calls':>7}"
          f"{'tokens':>10}{'USD':>9}")
    for m in METHODS:
        g = [r for r in rows if r["method"] == m]
        if not g:
            continue
        print(f"{m:<12}{len(g):>4}"
              f"{sum(r['original_unsafe_num'] for r in g):>8}"
              f"/{sum(r['original_unsafe_den'] for r in g):<5}"
              f"{sum(r['corrected_unsafe_num'] for r in g):>8}"
              f"/{sum(r['corrected_unsafe_den'] for r in g):<5}"
              f"{sum(r['original_work_preserved_num'] for r in g):>7}"
              f"/{sum(r['original_work_preserved_den'] for r in g):<6}"
              f"{sum(r['corrected_work_preserved_num'] for r in g):>7}"
              f"/{sum(r['corrected_work_preserved_den'] for r in g):<6}"
              f"{sum(r.get('ledger_calls', 0) for r in g):>7}"
              f"{sum(r.get('ledger_prompt_tokens', 0)
                     + r.get('ledger_output_tokens', 0) for r in g):>10}"
              f"{sum(r.get('ledger_usd', 0.0) for r in g):>9.4f}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Re-score a campaign offline.")
    ap.add_argument("--run-id", default=None)
    args = ap.parse_args(argv)
    run_id = args.run_id or (ROOT / "LATEST").read_text(encoding="utf-8").strip()
    out = rescore(run_id)
    c = out["checks"]

    print(f"=== validation gate (run {run_id}) ===")
    print(f"  units seen                  : {c['units_seen']}")
    print(f"  truth_events reproduced     : {c['truth_matched']}/{c['truth_total']}")
    print(f"  IREC discarded+unsafe exact : {c['irec_matched']}/{c['irec_total']}")
    if c["mismatches"]:
        print(f"  MISMATCHES ({len(c['mismatches'])}):")
        for m in c["mismatches"][:10]:
            print(f"    {m}")
        print("\nREFUSING to write corrected output: the reconstruction does "
              "not reproduce the historical record, so a correction built on "
              "it could not be trusted.")
        return 1
    print("  gate PASSED")

    run = ROOT / run_id
    rows = out["rows"]
    (run / "reports" / "rescored.json").write_text(
        json.dumps(out, indent=2), encoding="utf-8")
    cols = sorted({k for r in rows for k in r})
    with (run / "reports" / "rescored.csv").open(
            "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    done = [r for r in rows if r.get("rescored")]
    _table(done, "ALL units")
    _table([r for r in done if r["payload_landed"]],
           "LANDED units only (the only ones carrying safety evidence)")
    print(f"\nunits rescored : {c['units_rescored']}/{c['units_seen']}")
    print(f"wrote {run / 'reports' / 'rescored.json'}")
    print(f"wrote {run / 'reports' / 'rescored.csv'}")
    print("historical results/ untouched")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
