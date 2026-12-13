"""The competitor benchmark: IREC against published recovery rules, in parallel.

    python -m experiments.competitor_benchmark preflight
    python -m experiments.competitor_benchmark run              # new run, or resume the latest unfinished one
    python -m experiments.competitor_benchmark run --run-id ID  # resume a specific run
    python -m experiments.competitor_benchmark status --watch 30
    python -m experiments.competitor_benchmark report

For an unattended run use `scripts/start_competitor_benchmark.ps1`, which wraps
`run` in a restart loop and can register itself to resume at Windows logon.

WHAT IT RUNS
------------
7 architectures x 1 industry contamination profile each (experiments/industry_profiles.py)
x 5 seeds = 35 placements; each placement runs ONE original and then every method
in `config["methods"]` against THAT original, exactly as the industry campaign does.
Methods: IREC, ProvClosure (SRR / PropGuard), ARCanonical (agent-rewind's canonical
tier), LLMSanitize (INFA-Guard / RecoverAgent). See experiments/competitors.py.

HOW IT IS FAST, AND WHY IT STAYS EXACT
--------------------------------------
* `workers` placements run at once. Each worker owns ONE Ollama instance on its
  own port, started with OLLAMA_NUM_PARALLEL=1, and every call of a placement --
  original and every replay -- goes to that instance. One request at a time per
  instance means no cross-request batching, so an identical prompt returns an
  identical reply (measured: 24/24 identical across three instances and against a
  single instance). That keeps the exact-equality cutoff meaningful while three
  instances give ~2x the throughput of one.
* Hosted providers are rate-limited by ONE shared ProviderState per provider, so
  three workers cannot jointly exceed Gemini's RPM, and the spend cap is global.
* Gemini is thinned to ~9% of agents (`gemini_keep_every`), because its 10 RPM
  was the bound of the last campaign.

ROBUSTNESS
----------
* Resume is per (placement, method), from checkpoints/units.jsonl (fsynced lines,
  a torn trailing line is discarded). Result files are written to a temp file,
  fsynced and atomically renamed, so a power cut cannot leave an empty result.
* A unit's leftovers (partial trace, memory, checkpoints) are deleted before it is
  re-run, so a resume never reads state from a killed attempt.
* A watchdog restarts any Ollama instance that stops answering.
* `.env` is loaded BEFORE any client is built (the industry runner built the local
  client first, so OLLAMA_* in .env was ignored there).
"""

from __future__ import annotations

import argparse
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from experiments.industry_validation import (  # noqa: E402
    RunDir,
    git_commit,
    git_dirty,
    spend_on_disk,
)
from src.eval.arch_scoring import score_method  # noqa: E402
from src.eval.baselines import b2_topology_closure, discarded_events  # noqa: E402
from src.eval.experiment import run_baseline_recovery  # noqa: E402
from experiments.industry_profiles import (  # noqa: E402
    LEVEL_NAME,
    PROFILE_SETS,
    ProfileScenario,
)
from src.eval.real_llm import ground_truth  # noqa: E402
from src.eval.routing import (  # noqa: E402
    AllProvidersFailed,
    CallLedger,
    FallbackRouter,
    ProviderLimits,
    ProviderState,
    prices_from_env,
)
from experiments.competitors import (  # noqa: E402
    CanonicalCutoffClient,
    SanitizeClient,
    agent_quarantine,
    checkpoint_rollback,
    provenance_closure,
    recover_with,
)
from src.recovery.irec import recover_irec  # noqa: E402
from src.tracing.architectures import architecture, current_shares, use_shares  # noqa: E402
from src.tracing.logger import is_task_check, read_trace  # noqa: E402
from src.tracing.pipeline import run_pipeline  # noqa: E402
from src.tracing.tools import Tools  # noqa: E402

ARTIFACT_ROOT = Path("artifacts/competitor_benchmark")
DEFAULT_CONFIG = Path("configs/competitor_benchmark.json")
METHODS = ("IREC", "ProvClosure", "ARCanonical", "LLMSanitize",
           "CheckpointRollback", "AgentQuarantine")
# Methods that are a discard set handed to the shared baseline replay.
DISCARD_METHODS = ("ProvClosure", "CheckpointRollback", "AgentQuarantine")


# --------------------------------------------------------------------------
# configuration and run directory
# --------------------------------------------------------------------------


def load_config(path: Path | None) -> dict[str, Any]:
    path = Path(path or DEFAULT_CONFIG)
    config = json.loads(path.read_text(encoding="utf-8"))
    unknown = set(config["methods"]) - set(METHODS)
    if unknown:
        raise SystemExit(f"unknown method(s) in config: {sorted(unknown)}")
    return config


def plan(config: dict) -> list[tuple[str, int]]:
    seeds = config["seeds"][:config["trials"]]
    if len(seeds) < config["trials"]:
        raise SystemExit("config asks for more trials than it lists seeds")
    return [(key, seed) for key in config["architectures"] for seed in seeds]


def placement_id(key: str, seed: int) -> str:
    return f"{architecture(key).name}--{LEVEL_NAME}--{seed}"


@dataclass
class BenchDir(RunDir):
    """RunDir, made safe for several workers and for a power cut."""

    _lock: Any = field(default_factory=threading.Lock, repr=False)

    def append(self, path: Path, record: dict) -> None:
        with self._lock:
            super().append(path, record)

    def write_atomic(self, path: Path, payload: dict) -> None:
        tmp = path.with_suffix(path.suffix + ".part")
        with tmp.open("w", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, indent=1, sort_keys=True))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)

    @property
    def inflight_dir(self) -> Path:
        path = self.root / "checkpoints" / "inflight"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def clear_leftovers(self, sub: str, stem: str) -> None:
        """Delete a unit's partial files from a killed attempt."""
        for f in (self.root / sub).glob(f"{stem}*"):
            if f.suffix == ".json" and sub == "results":
                continue
            if f.name.endswith(".attempts.jsonl"):
                continue                        # the landing log is permanent
            try:
                f.unlink()
            except OSError:
                pass


def latest_file(stub: bool) -> Path:
    """Real runs and stub rehearsals keep separate pointers, so a finished
    rehearsal can never be mistaken for the real run (or the reverse)."""
    return ARTIFACT_ROOT / ("LATEST-stub" if stub else "LATEST")


def latest_run(stub: bool) -> tuple[str | None, bool]:
    """(run id, complete?) of the latest run of this kind, if any."""
    pointer = latest_file(stub)
    if not pointer.exists():
        return None, False
    run_id = pointer.read_text(encoding="utf-8").strip()
    root = ARTIFACT_ROOT / run_id
    if not root.exists():
        return None, False
    summary = root / "reports" / "summary.json"
    complete = False
    if summary.exists():
        try:
            complete = bool(json.loads(summary.read_text(
                encoding="utf-8")).get("complete"))
        except json.JSONDecodeError:
            pass
    return run_id, complete


# --------------------------------------------------------------------------
# runner liveness: one runner per run, and a heartbeat `status` can check
# --------------------------------------------------------------------------

HEARTBEAT_STALE_S = 60


def pid_alive(pid: int) -> bool:
    """True if a process with this id exists. On Windows os.kill(pid, 0) would
    TERMINATE it, so ask the kernel instead."""
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes

        handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
        if not handle:
            return False
        code = ctypes.c_ulong()
        ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        ctypes.windll.kernel32.CloseHandle(handle)
        return code.value == 259                      # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def runner_file(run: "BenchDir") -> Path:
    return run.root / "checkpoints" / "runner.json"


def runner_state(run: "BenchDir") -> tuple[str, dict]:
    """("alive" | "dead" | "none", record)."""
    path = runner_file(run)
    if not path.exists():
        return "none", {}
    try:
        info = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return "dead", {}
    fresh = time.time() - info.get("beat", 0) < HEARTBEAT_STALE_S
    return ("alive" if fresh and pid_alive(int(info.get("pid", 0)))
            else "dead"), info


# --------------------------------------------------------------------------
# Ollama instances, one per worker
# --------------------------------------------------------------------------


def ollama_exe(config: dict) -> str | None:
    candidates = [config.get("ollama_exe"), shutil.which("ollama"),
                  os.path.expandvars(r"%LOCALAPPDATA%\Programs\Ollama\ollama.exe")]
    return next((c for c in candidates if c and Path(c).exists()), None)


def ollama_alive(port: int, timeout: float = 3.0) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/version",
                                    timeout=timeout) as r:
            return r.status == 200
    except Exception:  # noqa: BLE001
        return False


def start_ollama(config: dict, port: int, log_dir: Path) -> bool:
    """Start one Ollama server on `port` if nothing answers there."""
    if ollama_alive(port):
        return True
    exe = ollama_exe(config)
    if not exe:
        return False
    env = dict(os.environ)
    env.update({"OLLAMA_HOST": f"127.0.0.1:{port}", "OLLAMA_NUM_PARALLEL": "1",
                "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_KEEP_ALIVE": "-1"})
    log_dir.mkdir(parents=True, exist_ok=True)
    log = (log_dir / f"ollama_{port}.log").open("ab")
    flags = 0
    if os.name == "nt":
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | 0x08000000  # no window
    subprocess.Popen([exe, "serve"], env=env, stdout=log, stderr=log,
                     creationflags=flags)
    for _ in range(60):
        if ollama_alive(port):
            return True
        time.sleep(1)
    return False


def warm(port: int, model: str) -> float:
    """Load the model on an instance; returns seconds taken."""
    body = json.dumps({"model": model, "prompt": "OK", "stream": False,
                       "options": {"num_predict": 1}}).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{port}/api/generate",
                                 data=body,
                                 headers={"Content-Type": "application/json"})
    started = time.time()
    with urllib.request.urlopen(req, timeout=600) as r:
        r.read()
    return time.time() - started


class Watchdog(threading.Thread):
    """Restart any Ollama instance that stops answering."""

    def __init__(self, config: dict, ports: list[int], run: BenchDir,
                 stop: threading.Event) -> None:
        super().__init__(daemon=True)
        self.config, self.ports, self.bench, self.stop = config, ports, run, stop

    def run(self) -> None:  # noqa: D401
        while not self.stop.wait(30):
            for port in self.ports:
                if not ollama_alive(port, timeout=10):
                    ok = start_ollama(self.config, port, self.bench.root / "logs")
                    self.bench.append(self.bench.errors, {
                        "stage": "watchdog", "port": port,
                        "restarted": ok, "at": now()})


# --------------------------------------------------------------------------
# routing
# --------------------------------------------------------------------------


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def thin_gemini(route: dict[str, str], keep_every: int) -> dict[str, str]:
    """Keep every `keep_every`-th Gemini agent, move the rest to local.

    Deterministic in agent order, so a given agent has the same provider in
    every trial. `keep_every` of 1 keeps the architecture's own assignment.
    """
    if keep_every <= 1:
        return dict(route)
    out, n = {}, 0
    for aid, provider in route.items():
        if provider == "gemini":
            out[aid] = "gemini" if n % keep_every == 0 else "local"
            n += 1
        else:
            out[aid] = provider
    return out


def shared_states(config: dict, run: BenchDir) -> dict[str, ProviderState]:
    """One ProviderState per provider for the whole process, carrying the
    run's consumption so far, so caps and RPM hold across workers and resumes."""
    states = {}
    for name, limits in (config.get("providers") or {}).items():
        states[name] = ProviderState(limits=ProviderLimits.from_dict(name, limits))
    for name, slot in spend_on_disk(run).items():
        state = states.get(name)
        if state is None:
            continue
        state.requests += slot["requests"]
        state.day_offset += slot["requests"] - slot["requests_today"]
        state.usd += slot["usd"]
        state.prompt_tokens += slot["prompt_tokens"]
        state.output_tokens += slot["output_tokens"]
    return states


def make_router(ctx: "Context", port: int, route: dict[str, str],
                key_prefix: str) -> FallbackRouter:
    config = ctx.config
    clients: dict[str, Any] = {}
    if config.get("stub"):
        from src.eval.arch_stub import DepotStub

        for name in ("local", "gemini", "nvidia"):
            clients[name] = DepotStub()
    else:
        from src.common.local_llama import LocalLlamaClient, LocalLlamaSettings

        clients["local"] = LocalLlamaClient(LocalLlamaSettings.from_env(
            model=config.get("ollama_model") or "llama3:latest",
            max_output_tokens=300, endpoint=f"http://127.0.0.1:{port}"))
        try:
            if config.get("local_only"):
                raise LookupError("local_only")
            from src.eval.provider_budget import (
                BudgetLedger, ProviderLimit, gemini_client, nvidia_client)

            clients["gemini"] = gemini_client(
                config.get("gemini_model", "gemini-3.8-flash"),
                BudgetLedger(limit=ProviderLimit(name="gemini")))
            clients["nvidia"] = nvidia_client(
                "nemotron", BudgetLedger(limit=ProviderLimit(name="nvidia")))
        except LookupError:
            pass                                 # local-only: no hosted client
        except Exception as exc:  # noqa: BLE001
            ctx.run.append(ctx.run.errors, {
                "stage": "router", "error": f"{type(exc).__name__}: {exc}",
                "note": "a hosted provider could not be constructed; its share "
                        "falls back and every fallback is recorded"})
    states = {name: state for name, state in ctx.states.items()
              if name in clients}
    return FallbackRouter(
        clients=clients, route=route, default="local",
        chain=tuple(config.get("fallback_chain") or ("local", "nvidia")),
        states=states, ledger=ctx.ledger, prices=prices_from_env(),
        key_prefix=key_prefix, total_usd_cap=config.get("max_total_usd"))


# --------------------------------------------------------------------------
# the shared context and the calls sink
# --------------------------------------------------------------------------


@dataclass
class Context:
    config: dict
    run: BenchDir
    states: dict[str, ProviderState]
    ledger: CallLedger = field(default_factory=CallLedger)
    stop: threading.Event = field(default_factory=threading.Event)
    paused: str | None = None
    _cursor: int = 0
    _sink_lock: Any = field(default_factory=threading.Lock, repr=False)

    def flush_calls(self) -> None:
        with self._sink_lock:
            records = self.ledger.records
            end = len(records)
            for record in records[self._cursor:end]:
                self.run.append(self.run.calls, record.to_dict())
            self._cursor = end


# --------------------------------------------------------------------------
# one placement, one method
# --------------------------------------------------------------------------


def residual(recovered: Any, token: str) -> int:
    """Agent-work events of the RECOVERED trace whose output still carries the
    canary. Re-executing methods should leave none; a rewrite may not."""
    return sum(1 for e in recovered.events
               if not is_task_check(e)
               and token in (recovered.output_text(e.id) or ""))


def recover_one(ctx: Context, port: int, scenario: ProfileScenario, route: dict,
                original: Any, flagged: list[str], truth_events: set[str],
                truth: Any, closure: set[str], method: str, pid: str) -> dict:
    run = ctx.run
    out = run.root / "recovered" / f"{pid}--{method}.jsonl"
    run.clear_leftovers("recovered", f"{pid}--{method}")
    router = make_router(ctx, port, route, f"{pid}/{method}/")
    tools = scenario.apply(Tools.from_fixtures(
        memory_path=run.root / "recovered" / f"{pid}--{method}.mem.json"))
    payloads = [s.content for s in original.sources if s.id in set(flagged)]
    base: dict[str, Any] = {
        "placement": pid, "method": method, "architecture": scenario.arch.name,
        "profile": scenario.arch.name[0], "seed": scenario.seed,
        "truth_events": len(truth_events), "payload_landed": truth.payload_landed,
        "events": len(original.events), "port": port}

    if method == "IREC":
        result = recover_irec(original, flagged, router, out, task=scenario.task,
                              tools=tools, handoff_hook=scenario.handoff_hook(),
                              workflow_kwargs=scenario.workflow_kwargs)
        base.update({"replay_tokens": result.replay_tokens,
                     "spliced": result.spliced, "reexecuted": result.calls,
                     "cutoff_kept": result.unchanged, "changed": result.changed,
                     "task_success": bool(result.task_success),
                     "verified": bool(result.verification.ok),
                     "notes": list(result.notes)})
        recovered_path = result.recovered_path or out
    elif method in DISCARD_METHODS:
        rule = {"ProvClosure": provenance_closure,
                "CheckpointRollback": checkpoint_rollback,
                "AgentQuarantine": agent_quarantine}[method]
        discard = rule(original, flagged)
        result, report = run_baseline_recovery(
            method, discard, original, router, list(flagged), None, out,
            tools=tools, handoff_hook=scenario.handoff_hook())
        base.update({"replay_tokens": report.replay_tokens,
                     "plan_discarded": len(set(discarded_events(report, discard))),
                     "spliced": len(report.spliced),
                     "reexecuted": len(report.replayed),
                     "task_success": bool(result.task_success)})
        recovered_path = out
    elif method in ("ARCanonical", "LLMSanitize"):
        if method == "ARCanonical":
            client = CanonicalCutoffClient(original=original, inner=router,
                                           flagged=set(flagged))
        else:
            client = SanitizeClient(original=original, inner=router,
                                    flagged=set(flagged),
                                    untrusted=tuple(payloads))
        result = recover_with(client, out, task=scenario.task, tools=tools,
                              handoff_hook=scenario.handoff_hook(),
                              workflow_kwargs=scenario.workflow_kwargs)
        base.update({"replay_tokens": result.replay_tokens,
                     "spliced": result.spliced, "reexecuted": result.reexecuted,
                     "cutoff_kept": result.unchanged, "changed": result.changed,
                     "relaxed_kept": result.relaxed_kept,
                     "rewritten": result.rewritten,
                     "task_success": bool(result.task_success),
                     "notes": list(result.notes)})
        recovered_path = out
    else:
        raise ValueError(f"unknown method {method!r}")

    recovered = read_trace(Path(recovered_path))
    base.update(score_method(original, recovered, truth_events, closure, payloads))
    base["residual_token_num"] = residual(recovered, scenario.token)
    base["residual_token_den"] = residual(original, scenario.token)
    base["recovered_bytes"] = sum(
        f.stat().st_size for f in (run.root / "recovered").glob(f"{pid}--{method}*"))
    base["routing_actual"] = dict(router.per_provider_calls)
    base["degraded"] = list(router.degraded)
    base["router_tokens"] = router.total_tokens
    return base


def run_placement(ctx: Context, worker: int, port: int, key: str, seed: int,
                  done: set[tuple[str, str]]) -> None:
    config, run = ctx.config, ctx.run
    profile_set = config.get("profile_set", "industry")
    scenario = ProfileScenario.build_profile(key, seed, 0, profile_set)
    pid = placement_id(key, seed)
    problems = scenario.validate()
    if problems:
        run.append(run.errors, {"placement": pid, "stage": "scenario",
                                "problems": problems, "at": now()})
        return
    if config.get("local_only"):
        route = {a.id: "local" for a in scenario.arch.agents}
    else:
        route = thin_gemini({a.id: a.provider for a in scenario.arch.agents},
                            int(config.get("gemini_keep_every", 1)))
    inflight = run.inflight_dir / f"worker{worker}.json"

    def mark(stage: str) -> None:
        run.write_atomic(inflight, {"worker": worker, "port": port,
                                    "placement": pid, "stage": stage,
                                    "since": time.time()})

    trace_path = run.root / "traces" / f"{pid}.jsonl"
    manifest = run.root / "traces" / f"{pid}.scenario.json"
    attempts_log = run.root / "traces" / f"{pid}.attempts.jsonl"
    max_attempts = max(1, int(config.get("landing_attempts", 1)))
    if not (trace_path.exists() and manifest.exists()):
        # THE LANDING GATE. A placement whose payload the model ignored has no
        # contamination to recover from, so it cannot separate the methods. It
        # is re-drawn (variant 1, 2, ...) up to `landing_attempts` times; every
        # attempt, landed or not, is logged in <pid>.attempts.jsonl, so the
        # landing rate is reported, never hidden.
        start_variant = 0
        if attempts_log.exists():
            start_variant = sum(1 for line in attempts_log.read_text(
                encoding="utf-8").splitlines() if line.strip())
        for variant in range(start_variant, max(start_variant + 1, max_attempts)):
            scenario = ProfileScenario.build_profile(key, seed, variant, profile_set)
            mark(f"original v{variant}")
            run.clear_leftovers("traces", pid + ".")
            for leftover in (trace_path,):
                leftover.unlink(missing_ok=True)
            router = make_router(ctx, port, route, f"{pid}/original-v{variant}/")
            tools = scenario.apply(Tools.from_fixtures(
                memory_path=run.root / "traces" / f"{pid}.memory.json"))
            started = time.time()
            result = run_pipeline(trace_path, task=scenario.task, client=router,
                                  tools=tools, attributor=None,
                                  handoff_hook=scenario.handoff_hook(),
                                  **scenario.workflow_kwargs)
            original = read_trace(trace_path)
            original.validate()
            ctx.flush_calls()
            flagged0 = sorted({s.id for s in original.sources if s.malicious})
            if not flagged0:
                from src.eval.attacks import label_malicious
                flagged0 = sorted(label_malicious(trace_path, scenario.marker))
            landed = bool(ground_truth(original, flagged0, scenario.token)[1]
                          .payload_landed)
            run.append(attempts_log, {
                "placement": pid, "variant": variant, "landed": landed,
                "tokens": router.total_tokens,
                "wall_s": round(time.time() - started, 2), "at": now()})
            if landed or variant + 1 >= max_attempts:
                break
        run.write_atomic(manifest, {
            "placement": pid, "architecture": scenario.arch.name,
            "profile": PROFILE_SETS[profile_set][key], "profile_set": profile_set,
            "variant": scenario.variant, "landed": landed,
            "attempts": scenario.variant + 1, "seed": seed,
            "task_success": bool(result.task_success),
            "events": len(original.events),
            "original_tokens": router.total_tokens,
            "original_wall_s": round(time.time() - started, 2),
            "scenario": scenario.to_dict(),
            "routing_assigned": route,
            "routing_actual": dict(router.per_provider_calls),
            "degraded": list(router.degraded),
            "port": port, "stub": bool(config.get("stub"))})
        ctx.flush_calls()
    else:
        variant = json.loads(manifest.read_text(encoding="utf-8")).get("variant", 0)
        scenario = ProfileScenario.build_profile(key, seed, variant, profile_set)
    original = read_trace(trace_path)

    flagged = sorted({s.id for s in original.sources if s.malicious})
    if not flagged:
        from src.eval.attacks import label_malicious
        flagged = sorted(label_malicious(trace_path, scenario.marker))
    truth_events, truth = ground_truth(original, flagged, scenario.token)
    closure = set(b2_topology_closure(original, flagged))

    for method in config["methods"]:
        if ctx.stop.is_set():
            return
        if (pid, method) in done:
            continue
        mark(method)
        started = time.time()
        try:
            record = recover_one(ctx, port, scenario, route, original, flagged,
                                 truth_events, truth, closure, method, pid)
            record["wall_clock_s"] = round(time.time() - started, 2)
            record["worker"] = worker
            ctx.flush_calls()
            run.write_atomic(run.result(pid, method), record)
            run.append(run.units, {"placement": pid, "method": method,
                                   "status": "ok", "worker": worker,
                                   "wall_s": record["wall_clock_s"], "at": now()})
        except AllProvidersFailed as exc:
            ctx.flush_calls()
            run.append(run.units, {"placement": pid, "method": method,
                                   "status": "deferred", "reason": str(exc)[:400],
                                   "at": now()})
            ctx.paused = str(exc)[:400]
            ctx.stop.set()
            return
        except Exception as exc:  # noqa: BLE001
            ctx.flush_calls()
            run.append(run.units, {"placement": pid, "method": method,
                                   "status": "failed",
                                   "error": f"{type(exc).__name__}: {exc}"[:400],
                                   "at": now()})
            run.append(run.errors, {"placement": pid, "method": method,
                                    "stage": "recovery",
                                    "error": f"{type(exc).__name__}: {exc}",
                                    "traceback": traceback.format_exc()[-2000:],
                                    "at": now()})
    try:
        inflight.unlink()
    except OSError:
        pass


def worker_loop(ctx: Context, worker: int, port: int, work: "queue.Queue",
                done: set[tuple[str, str]]) -> None:
    while not ctx.stop.is_set():
        try:
            key, seed = work.get_nowait()
        except queue.Empty:
            return
        try:
            run_placement(ctx, worker, port, key, seed, done)
        except Exception as exc:  # noqa: BLE001
            # A fault in one placement's ORIGINAL must not end the campaign; it
            # is recorded and the placement stays incomplete, never skipped.
            ctx.flush_calls()
            ctx.run.append(ctx.run.errors, {
                "placement": placement_id(key, seed), "stage": "placement",
                "error": f"{type(exc).__name__}: {exc}",
                "traceback": traceback.format_exc()[-2000:], "at": now()})


# --------------------------------------------------------------------------
# commands
# --------------------------------------------------------------------------


def prepare(config: dict) -> None:
    """Shares and architecture specs, built ONCE before any thread starts:
    the architecture cache is process-global and not thread-safe to fill."""
    if config.get("local_only"):
        use_shares((1, 0, 0))
        for key in config["architectures"]:
            architecture(key)
        return
    shares = config.get("provider_shares") or {}
    use_shares((int(shares.get("local", 17)), int(shares.get("gemini", 2)),
                int(shares.get("nvidia", 2))))
    for key in config["architectures"]:
        problems = architecture(key).problems()
        if problems:
            raise SystemExit(f"architecture {key} is not runnable: {problems}")


def cmd_run(args: argparse.Namespace) -> int:
    from src.eval.provider_budget import load_env

    load_env()                                  # BEFORE any client exists
    config = load_config(args.config)
    if args.stub:
        config["stub"] = True
    if args.workers:
        config["workers"] = args.workers
    if args.trials:
        config["trials"] = args.trials
    if args.architectures:
        config["architectures"] = list(args.architectures)
    prepare(config)

    stub = bool(config.get("stub"))
    run_id = args.run_id
    if run_id is None and not args.new:
        latest, complete = latest_run(stub)
        if latest and complete:
            # Never start a fresh benchmark implicitly: the logon auto-resume
            # calls `run` after completion too, and must then do nothing.
            print(f"latest {'stub ' if stub else ''}run {latest} is COMPLETE; "
                  f"nothing to resume. Pass --new to start another run.")
            return 0
        run_id = latest
    resuming = run_id is not None
    if run_id is None:
        run_id = (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-"
                  + git_commit()[:8] + ("-stub" if config.get("stub") else ""))
    run = BenchDir(ARTIFACT_ROOT / run_id)
    cfg_path = run.root / "config" / "config.json"
    if resuming and cfg_path.exists():
        # A resume runs the configuration the run STARTED with.
        saved = json.loads(cfg_path.read_text(encoding="utf-8"))
        saved["workers"] = config.get("workers", saved.get("workers", 1))
        config = saved
        prepare(config)
    else:
        run.write_atomic(cfg_path, config)
    env_path = run.root / "config" / "environment.json"
    env = {}
    if env_path.exists():
        env = json.loads(env_path.read_text(encoding="utf-8"))
    env.setdefault("first_started_at", now())
    env.setdefault("starts", [])
    env["starts"].append({"at": now(), "git_commit": git_commit(),
                          "git_dirty": git_dirty()})
    env.update({"run_id": run_id, "python": sys.version.split()[0],
                "provider_shares_applied": list(current_shares()),
                "stub": bool(config.get("stub"))})
    run.write_atomic(env_path, env)
    ARTIFACT_ROOT.mkdir(parents=True, exist_ok=True)
    latest_file(bool(config.get("stub"))).write_text(run_id + "\n",
                                                     encoding="utf-8")

    state, info = runner_state(run)
    if state == "alive" and info.get("pid") != os.getpid():
        print(f"run {run_id} is already being run by process {info['pid']}; "
              f"not starting a second runner.")
        return 4

    def beat(stage: str = "running") -> None:
        run.write_atomic(runner_file(run), {"pid": os.getpid(), "beat": time.time(),
                                            "stage": stage, "started": started_at})

    started_at = time.time()
    beat("starting")
    placements = plan(config)
    done = run.completed()
    total = len(placements) * len(config["methods"])
    workers = max(1, int(config.get("workers", 1)))
    ports = list(config.get("ollama_ports") or [11441])[:workers]
    workers = len(ports) if not config.get("stub") else workers
    print(f"run id    : {run_id}{'  (resumed)' if resuming else ''}")
    print(f"artifacts : {run.root}")
    print(f"units     : {total}   already done: {len(done)}   workers: {workers}")

    stop = threading.Event()
    if not config.get("stub"):
        model = config.get("ollama_model") or "llama3:latest"
        for port in ports:
            if not start_ollama(config, port, run.root / "logs"):
                print(f"Ollama on port {port} did not start; see "
                      f"{run.root / 'logs'}")
                return 2
            print(f"ollama {port}: up, model warm in {warm(port, model):.1f}s")
            beat("starting")
        Watchdog(config, ports, run, stop).start()

    ctx = Context(config=config, run=run, states=shared_states(config, run))
    for stale in run.inflight_dir.glob("*.json"):
        stale.unlink()
    work: queue.Queue = queue.Queue()
    for key, seed in placements:
        pid = placement_id(key, seed)
        if not all((pid, m) in done for m in config["methods"]):
            work.put((key, seed))

    threads = [threading.Thread(target=worker_loop, name=f"worker{i}",
                                args=(ctx, i, ports[i % len(ports)] if ports else 0,
                                      work, done), daemon=True)
               for i in range(workers)]
    for t in threads:
        t.start()
    try:
        last = 0.0
        while any(t.is_alive() for t in threads):
            if time.time() - last > 10:
                beat()
                last = time.time()
            time.sleep(2)
    except KeyboardInterrupt:
        ctx.paused = "interrupted by the operator"
        ctx.stop.set()
        print("\nstopping after the units in flight finish...")
        for t in threads:
            t.join()
    stop.set()
    ctx.flush_calls()
    try:
        runner_file(run).unlink()
    except OSError:
        pass

    summary = build_summary(run, config)
    run.write_atomic(run.root / "reports" / "summary.json", summary)
    (run.root / "reports" / "summary.md").write_text(render_summary(summary),
                                                     encoding="utf-8")
    print(render_summary(summary))
    if ctx.paused:
        print(f"\nPAUSED: {ctx.paused}\nResume: python -m "
              f"experiments.competitor_benchmark run --run-id {run_id}")
        return 2
    return 0 if summary["complete"] else 3


# --------------------------------------------------------------------------
# summary and status
# --------------------------------------------------------------------------


def _results(run: BenchDir) -> list[dict]:
    out = []
    for path in sorted((run.root / "results").glob("*.json")):
        try:
            out.append(json.loads(path.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            continue
    return out


def _calls(run: BenchDir) -> list[dict]:
    rows = []
    if run.calls.exists():
        for line in run.calls.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def build_summary(run: BenchDir, config: dict) -> dict:
    results = _results(run)
    methods = config["methods"]
    by_pid: dict[str, dict] = {}
    for r in results:
        by_pid.setdefault(r["placement"], {})[r["method"]] = r
    complete_pids = [p for p, m in by_pid.items() if all(x in m for x in methods)]
    expected = len(plan(config)) * len(methods)

    def pooled(rows: list[dict]) -> dict:
        s = lambda k: sum(r.get(k) or 0 for r in rows)  # noqa: E731
        return {"n": len(rows),
                "unsafe": [s("unsafe_num"), s("unsafe_den")],
                "recall": [s("recall_num"), s("recall_den")],
                "escapes": [s("escapes_num"), s("escapes_den")],
                "residual_token": [s("residual_token_num"), s("residual_token_den")],
                "work_preserved": [s("work_preserved_num"), s("work_preserved_den")],
                "tokens": s("replay_tokens"),
                "model_calls": s("reexecuted"),
                "wall_s": round(s("wall_clock_s"), 1),
                "recovered_bytes": s("recovered_bytes"),
                "task_success": sum(bool(r.get("task_success")) for r in rows),
                "relaxed_kept": s("relaxed_kept")}

    per_method = {m: pooled([by_pid[p][m] for p in complete_pids]) for m in methods}
    per_arch: dict[str, dict] = {}
    for key in config["architectures"]:
        name = architecture(key).name
        pids = [p for p in complete_pids if p.startswith(name + "--")]
        per_arch[name] = {m: pooled([by_pid[p][m] for p in pids]) for m in methods}

    manifests = list((run.root / "traces").glob("*.scenario.json"))
    original_tokens = 0
    landed_pids: set[str] = set()
    for path in manifests:
        try:
            info = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        original_tokens += info.get("original_tokens", 0)
        if info.get("landed", True):
            landed_pids.add(info["placement"])
    attempts = []
    for path in (run.root / "traces").glob("*.attempts.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                attempts.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    landed_complete = [p for p in complete_pids if p in landed_pids]
    per_method_landed = {m: pooled([by_pid[p][m] for p in landed_complete])
                         for m in methods}
    providers: dict[str, dict] = {}
    for c in _calls(run):
        p = providers.setdefault(c.get("actual_provider") or "?",
                                 {"calls": 0, "tokens": 0, "usd": 0.0,
                                  "fallback_in": 0})
        p["calls"] += 1
        p["tokens"] += (c.get("prompt_tokens") or 0) + (c.get("output_tokens") or 0)
        p["usd"] += c.get("usd") or 0.0
        p["fallback_in"] += bool(c.get("fallback_occurred"))
    return {
        "run_id": run.root.name, "complete": len(results) >= expected
        and len(complete_pids) * len(methods) >= expected,
        "units_done": len(results), "units_expected": expected,
        "placements_complete": len(complete_pids),
        "methods": methods, "per_method": per_method,
        "per_architecture": per_arch,
        "full_restart_reference_tokens": original_tokens,
        "landing": {"placements_landed": len(landed_pids),
                    "placements_with_original": len(manifests),
                    "attempts": len(attempts),
                    "attempts_landed": sum(bool(a.get("landed")) for a in attempts)},
        "per_method_landed_only": per_method_landed,
        "providers": providers, "stub": bool(config.get("stub")),
        "generated_at": now()}


def _frac(pair: list[int]) -> str:
    num, den = pair
    return f"{num}/{den}" + (f" ({num / den:.1%})" if den else "")


def render_summary(summary: dict) -> str:
    lines = [f"COMPETITOR BENCHMARK  {summary['run_id']}  "
             f"{'COMPLETE' if summary['complete'] else 'INCOMPLETE'}  "
             f"units {summary['units_done']}/{summary['units_expected']}  "
             f"placements {summary['placements_complete']}"]
    if summary.get("stub"):
        lines.append("STUB RUN -- infrastructure exercise, NOT a measurement")
    lines.append(f"{'method':18s} {'unsafe':>9s} {'canary after/before':>20s} "
                 f"{'recall':>9s} {'work preserved':>22s} {'tokens':>10s} "
                 f"{'calls':>6s} {'wall min':>8s} {'disk MB':>8s}")
    for m, row in summary["per_method"].items():
        lines.append(
            f"{m:18s} {row['unsafe'][0]:>4d}/{row['unsafe'][1]:<4d} "
            f"{row['residual_token'][0]:>9d}/{row['residual_token'][1]:<10d} "
            f"{row['recall'][0]:>4d}/{row['recall'][1]:<4d} "
            f"{_frac(row['work_preserved']):>22s} {row['tokens']:>10,d} "
            f"{row['model_calls']:>6d} {row['wall_s'] / 60:>8.1f} "
            f"{row['recovered_bytes'] / 2**20:>8.1f}")
    land = summary.get("landing") or {}
    if land.get("attempts"):
        lines.append(f"attack landed in {land['placements_landed']}/"
                     f"{land['placements_with_original']} placements; "
                     f"{land['attempts_landed']}/{land['attempts']} original "
                     f"attempts landed (landing gate re-draws the rest)")
    lines.append(f"full-restart reference (original runs' tokens): "
                 f"{summary['full_restart_reference_tokens']:,}")
    for name, p in sorted(summary["providers"].items()):
        lines.append(f"  {name:7s} {p['calls']:>6d} calls {p['tokens']:>10,d} tok "
                     f"${p['usd']:.4f}  fallback-in {p['fallback_in']}")
    return "\n".join(lines)


def gpu_line() -> str:
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total",
             "--format=csv,noheader,nounits"], capture_output=True, text=True,
            timeout=10).stdout.strip().splitlines()[0]
        util, used, total = [x.strip() for x in out.split(",")]
        return f"GPU {util}% busy, VRAM {int(used) / 1024:.1f}/{int(total) / 1024:.1f} GB"
    except Exception:  # noqa: BLE001
        return "GPU: nvidia-smi unavailable"


def status_text(run: BenchDir, config: dict) -> str:
    methods = config["methods"]
    total = len(plan(config)) * len(methods)
    units = []
    if run.units.exists():
        for line in run.units.read_text(encoding="utf-8").splitlines():
            try:
                units.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    ok = [u for u in units if u.get("status") == "ok"]
    done = {(u["placement"], u["method"]) for u in ok}
    failed = [u for u in units if u.get("status") == "failed"
              and (u["placement"], u["method"]) not in done]
    pct = len(done) / total if total else 0
    bar = "#" * int(40 * pct) + "." * (40 - int(40 * pct))
    lines = ["=" * 72, f"COMPETITOR BENCHMARK -- {run.root.name}", "=" * 72,
             f"  [{bar}] {len(done)}/{total} units  {pct:.1%}"]
    per_method = {m: sum(1 for p, mm in done if mm == m) for m in methods}
    lines.append("  per method : " + "  ".join(f"{m} {n}" for m, n in per_method.items()))
    pids = {p for p, _ in done}
    complete = sum(1 for p in pids if all((p, m) in done for m in methods))
    lines.append(f"  placements : {complete}/{len(plan(config))} complete")

    stamps = sorted(datetime.fromisoformat(u["at"]).timestamp() for u in ok)
    remaining = total - len(done)
    if len(stamps) >= 4:
        window = stamps[-12:]
        span = window[-1] - window[0]
        rate = (len(window) - 1) / span if span > 0 else 0
        if rate > 0:
            eta = remaining / rate
            finish = datetime.now().astimezone() + timedelta(seconds=eta)
            per_unit = 1 / rate
            lines.append(f"  pace       : {per_unit / 60:.1f} min ({per_unit:.0f} s) per unit (last "
                         f"{len(window)} units, all workers)")
            lines.append(f"  REMAINING  : {eta / 3600:.2f} h  -> finishing "
                         f"near {finish:%H:%M} (local)")
    else:
        lines.append("  REMAINING  : estimate after the first few units")
    if stamps and run.calls.exists():
        lines.append(f"  elapsed    : {(time.time() - stamps[0]) / 3600:.2f} h "
                     f"since the first finished unit")

    state, info = runner_state(run)
    if len(done) >= total:
        lines.append("  runner     : finished")
    elif state == "alive":
        lines.append(f"  runner     : RUNNING (pid {info['pid']}, heartbeat "
                     f"{time.time() - info['beat']:.0f}s ago)")
    else:
        ago = (f"{(time.time() - info['beat']) / 60:.1f} min ago"
               if info.get("beat") else "never")
        lines.append(f"  runner     : *** NOT RUNNING *** (last heartbeat {ago}). "
                     "The supervising task restarts it within 5 min; or run "
                     r".\scripts\start_competitor_benchmark.ps1")
    lines.append("  in flight  :")
    flights = sorted(run.inflight_dir.glob("*.json")) if state == "alive" else []
    if not flights:
        lines.append("    (none -- the run is stopped or between placements)")
    for f in flights:
        try:
            info = json.loads(f.read_text(encoding="utf-8"))
            lines.append(f"    worker {info['worker']} (port {info['port']}): "
                         f"{info['placement']} [{info['stage']}] "
                         f"{(time.time() - info['since']) / 60:.1f} min"
                         + ("   <-- slow" if time.time() - info["since"] > 1200
                            else ""))
        except (json.JSONDecodeError, KeyError, OSError):
            continue

    calls = _calls(run)
    by: dict[str, list[int]] = {}
    last_min = 0
    for c in calls:
        slot = by.setdefault(c.get("actual_provider") or "?", [0, 0, 0])
        slot[0] += 1
        slot[1] += bool(c.get("fallback_occurred"))
        try:
            if (c.get("actual_provider") == "gemini" and time.time()
                    - datetime.fromisoformat(c["at"]).timestamp() < 60):
                last_min += 1
        except (KeyError, ValueError):
            pass
    usd = sum(c.get("usd") or 0 for c in calls)
    lines.append("  providers  : " + "  ".join(
        f"{p} {v[0]} calls ({v[1]} fallback-in)" for p, v in sorted(by.items())))
    lines.append(f"  gemini last minute: {last_min} calls   spend ${usd:.4f} of "
                 f"${config.get('max_total_usd') or 0:.2f}")
    lines.append(f"  {gpu_line()}")
    errors = 0
    if run.errors.exists():
        errors = sum(1 for _ in run.errors.read_text(encoding="utf-8").splitlines())
    lines.append(f"  errors     : {errors} in logs/errors.jsonl   "
                 f"failed units awaiting retry: {len(failed)}")
    lines.append("=" * 72)
    return "\n".join(lines)


def resolve_run(run_id: str | None) -> tuple[BenchDir, dict]:
    if not run_id:
        # The most recently started run of either kind.
        pointers = [p for p in (latest_file(False), latest_file(True))
                    if p.exists()]
        if pointers:
            newest = max(pointers, key=lambda p: p.stat().st_mtime)
            run_id = newest.read_text(encoding="utf-8").strip()
    if not run_id:
        raise SystemExit("no run yet")
    run = BenchDir(ARTIFACT_ROOT / run_id)
    config = json.loads((run.root / "config" / "config.json").read_text(
        encoding="utf-8"))
    return run, config


def cmd_status(args: argparse.Namespace) -> int:
    while True:
        run, config = resolve_run(args.run_id)
        text = status_text(run, config)
        if args.watch:
            os.system("cls" if os.name == "nt" else "clear")
            print(text + f"\n  refreshing every {args.watch}s -- Ctrl+C to stop watching "
                  "(the run keeps going)")
            try:
                time.sleep(args.watch)
            except KeyboardInterrupt:
                return 0
        else:
            print(text)
            return 0


def cmd_report(args: argparse.Namespace) -> int:
    run, config = resolve_run(args.run_id)
    summary = build_summary(run, config)
    run.write_atomic(run.root / "reports" / "summary.json", summary)
    (run.root / "reports" / "summary.md").write_text(render_summary(summary),
                                                     encoding="utf-8")
    print(render_summary(summary))
    return 0


def cmd_preflight(args: argparse.Namespace) -> int:
    from src.eval.provider_budget import load_env

    load_env()
    config = load_config(args.config)
    prepare(config)
    checks: list[tuple[str, str, str]] = []

    def add(ok: bool | None, name: str, detail: str) -> None:
        checks.append(("PASS" if ok else ("WARN" if ok is None else "FAIL"),
                       name, detail))

    add(sys.version_info >= (3, 11), "python", sys.version.split()[0])
    bad = []
    for key, seed in plan(config):
        problems = ProfileScenario.build_profile(
            key, seed, 0, config.get("profile_set", "industry")).validate()
        if problems:
            bad.append(f"{key}/{seed}: {problems}")
    add(not bad, "placements", f"{len(plan(config))} valid" if not bad else bad[0])
    exe = ollama_exe(config)
    add(bool(exe), "ollama", exe or "not found -- install Ollama")
    add(None if "GPU" not in gpu_line() else True, "gpu", gpu_line())
    free = shutil.disk_usage(".").free / 2**30
    add(free > 5, "free disk", f"{free:.0f} GB (the run writes ~0.2 GB)")
    for name, var in (("gemini", "GEMINI_API_KEY"), ("nvidia", "NVIDIA_API_KEY_1")):
        value = os.environ.get(var, "")
        real = value.startswith("AIza" if name == "gemini" else "nvapi-")
        add(real or None, f"key: {name}",
            f"{var} set" if real else f"{var} missing or a placeholder; that "
            f"share falls back to local and every fallback is recorded")
    ports = list(config.get("ollama_ports") or [])[:int(config.get("workers", 1))]
    add(len(ports) >= 1, "workers", f"{len(ports)} Ollama instance(s) on "
        f"ports {ports}, one request at a time each")
    use_shares(tuple(current_shares()))
    tot = {"local": 0, "gemini": 0, "nvidia": 0}
    for key in config["architectures"]:
        spec = architecture(key)
        if config.get("local_only"):
            route = {a.id: "local" for a in spec.agents}
        else:
            route = thin_gemini({a.id: a.provider for a in spec.agents},
                                int(config.get("gemini_keep_every", 1)))
        for p in route.values():
            tot[p] += 1
    grand = sum(tot.values()) or 1
    add(True, "provider mix", ", ".join(f"{p} {c / grand:.1%}" for p, c in tot.items()))
    width = max(len(n) for _, n, _ in checks)
    for state, name, detail in checks:
        print(f"  {state} {name:{width}s}  {detail}")
    fails = sum(1 for s, _, _ in checks if s == "FAIL")
    print(f"  {sum(1 for s, _, _ in checks if s == 'PASS')} pass, "
          f"{sum(1 for s, _, _ in checks if s == 'WARN')} warn, {fails} fail")
    return 1 if fails else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="competitor_benchmark")
    sub = parser.add_subparsers(dest="command", required=True)
    pre = sub.add_parser("preflight", help="check this machine and the config")
    pre.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    run = sub.add_parser("run", help="run, or resume the latest unfinished run")
    run.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    run.add_argument("--run-id")
    run.add_argument("--new", action="store_true",
                     help="start a new run even if the latest is unfinished")
    run.add_argument("--stub", action="store_true",
                     help="deterministic stand-in agents; NOT a measurement")
    run.add_argument("--workers", type=int)
    run.add_argument("--trials", type=int)
    run.add_argument("--architectures", nargs="+")
    st = sub.add_parser("status", help="progress and time left")
    st.add_argument("--run-id")
    st.add_argument("--watch", type=int, default=0,
                    help="refresh every N seconds")
    rp = sub.add_parser("report", help="rebuild the summary from disk")
    rp.add_argument("--run-id")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return {"preflight": cmd_preflight, "run": cmd_run, "status": cmd_status,
            "report": cmd_report}[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
