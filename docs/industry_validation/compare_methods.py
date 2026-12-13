"""Five-method comparison for one industry-validation run.

    python docs/industry_validation/compare_methods.py artifacts/industry_validation/<RUN_ID>

Read-only. Counts only placements where all five methods have a result, so
every method is scored on the same attacks. Prints pooled num/den per method,
then per contamination level, per architecture, per placement, and the disk
each method's artifacts take. Works on a run in flight as well as a finished one.
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

METHODS = ["B0", "B1", "B2", "CausalLine", "IREC"]


def load(run: Path) -> dict:
    by_placement = defaultdict(dict)
    for f in (run / "results").glob("*.json"):
        r = json.loads(f.read_text())
        by_placement[r["placement"]][r["method"]] = r
    return {p: m for p, m in by_placement.items() if all(x in m for x in METHODS)}


def total(rs, key):
    return sum(r.get(key) or 0 for r in rs)


def table(rows, title):
    print(title)
    hdr = (f"{'method':11s} {'unsafe':>11s} {'recall':>15s} {'escapes':>11s} "
           f"{'work preserved':>20s} {'tokens':>11s} {'task ok':>8s} "
           f"{'escal.':>6s} {'wall min':>8s}")
    print(hdr)
    print("-" * len(hdr))
    for m in METHODS:
        rs = [p[m] for p in rows]
        rn, rd = total(rs, "recall_num"), total(rs, "recall_den")
        wn, wd = total(rs, "work_preserved_num"), total(rs, "work_preserved_den")
        tok = total(rs, "analysis_tokens") + total(rs, "replay_tokens")
        ok = sum(bool(r.get("task_success")) for r in rs)
        print(f"{m:11s} {total(rs, 'unsafe_num'):>5d}/{total(rs, 'unsafe_den'):<5d}"
              f" {rn:>5d}/{rd:<5d}{rn / rd if rd else 0:>4.0%}"
              f" {total(rs, 'escapes_num'):>5d}/{total(rs, 'escapes_den'):<5d}"
              f" {wn:>6d}/{wd:<6d}{wn / wd if wd else 0:>6.1%}"
              f" {tok:>11,d} {ok:>4d}/{len(rs):<3d} {total(rs, 'escalations'):>6d}"
              f" {total(rs, 'wall_clock_s') / 60:>8.1f}")
    print()


def storage(run: Path):
    """Disk taken by each method's recovered traces (with sidecars) and results."""
    size, count = defaultdict(int), defaultdict(int)
    for sub in ("recovered", "results"):
        for f in (run / sub).glob("*"):
            m = re.search(r"--(B0|B1|B2|CausalLine|IREC)\b", f.name)
            key = m.group(1) if m else "unattributed"
            size[key] += f.stat().st_size
            count[key] += 1
    print("STORAGE PER METHOD (recovered traces + sidecars + scored results)")
    for k in METHODS + ["unattributed"]:
        if count[k]:
            print(f"  {k:12s} {count[k]:>5d} files {size[k] / 2**20:>8.1f} MB")
    for sub in ("traces", "providers"):
        files = list((run / sub).glob("*"))
        print(f"  shared {sub:9s} {len(files):>5d} files "
              f"{sum(f.stat().st_size for f in files) / 2**20:>8.1f} MB")
    print()


def main():
    run = Path(sys.argv[1])
    complete = load(run)
    rows = list(complete.values())
    print(f"placements with all 5 methods: {len(rows)} (63 planned)")
    print("payload landed:", sum(p["B0"]["payload_landed"] for p in rows), "of", len(rows))
    print()
    table(rows, "ALL COMPLETE PLACEMENTS (pooled num/den)")
    for lvl in ("small", "medium", "large"):
        sub = [p for p in rows if p["B0"]["level"] == lvl]
        if sub:
            table(sub, f"LEVEL = {lvl} ({len(sub)} placements)")

    print("PER ARCHITECTURE: work preserved % / tokens (k)  [payload landed]")
    archs = sorted({p["B0"]["architecture"] for p in rows})
    for a in archs:
        sub = [p for p in rows if p["B0"]["architecture"] == a]
        cells = []
        for m in METHODS:
            rs = [p[m] for p in sub]
            wd = total(rs, "work_preserved_den") or 1
            tok = total(rs, "analysis_tokens") + total(rs, "replay_tokens")
            cells.append(f"{m}={total(rs, 'work_preserved_num') / wd:.1%}/{tok / 1000:.0f}k")
        landed = sum(p["B0"]["payload_landed"] for p in sub)
        print(f"  {a:28s} " + " ".join(cells) + f"  [{landed}/{len(sub)}]")
    print()
    storage(run)


if __name__ == "__main__":
    main()
