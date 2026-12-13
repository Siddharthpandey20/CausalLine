# Competitor benchmark: IREC against published recovery rules

Branch `exp/competitor-benchmark`. The industry campaign
(`RESULTS_20261211T075604Z-b4537e6d.md`) compared IREC with our own baselines
B0/B1/B2/CausalLine. This benchmark compares IREC with the **published**
recovery rules the related-work search found
(`docs/research/comparable_methods/IREC_COMPARABLE_METHODS.md`), on the same
seven industry architectures, at a size that runs in about an hour.

B0, B1, B2 and CausalLine are **not** re-run here; their numbers stay in the
industry campaign. The full-restart cost is still reported, read off the
original runs' token counts (a restart re-issues the original workflow).

---

## 1. Run it

```powershell
.venv\Scripts\python -m experiments.competitor_benchmark preflight     # 0 fail = ready
.\scripts\start_competitor_benchmark.ps1                               # start; resumes by itself
.venv\Scripts\python -m experiments.competitor_benchmark status --watch 30   # another terminal
```

That is all. The runner starts its own Ollama instances, loads `.env` itself,
and resumes the latest unfinished run whenever it is started again.

| want to | command |
|---|---|
| resume after a crash, reboot or power cut | run the start script again (or `python -m experiments.competitor_benchmark run`) |
| resume automatically at Windows logon | `.\scripts\start_competitor_benchmark.ps1 -InstallAutoResume` (remove with `-UninstallAutoResume`) |
| see progress and time left once | `python -m experiments.competitor_benchmark status` |
| rebuild the results table from disk | `python -m experiments.competitor_benchmark report` |
| start a second, separate run | `.\scripts\start_competitor_benchmark.ps1 -New` |
| rehearse without models | `python -m experiments.competitor_benchmark run --stub --new` |

Results land in `artifacts/competitor_benchmark/<RUN_ID>/` with the same layout
as the industry campaign, plus `reports/summary.md`. Commit a finished run with
`git add -f`, as for the industry campaign.

---

## 2. What runs

**7 architectures × 1 industry attack profile × 5 seeds = 35 placements;
× 4 methods = 140 recovery units.** Each placement runs one original, and every
method recovers from that same trace with the same oracle detector verdict.

### Methods

| method | rule | where it comes from | decides by |
|---|---|---|---|
| **IREC** | redact flagged sources; keep an output if the prompt is byte-identical (splice) or the re-executed reply is byte-identical (cutoff) | ours | influence (observed counterfactual) |
| **ProvClosure** | re-execute every event downstream of where a flagged source entered, at event level | Uyar's Selective Revocation and Replay; PropGuard's reachable replay; Taser | exposure (provenance) |
| **ARCanonical** | IREC's two rules, but equality after agent-rewind's canonical normalisation (collapse whitespace, case-fold) | agent-rewind's `canonical` cutoff tier (`cutoff.py`) | influence, with relaxed equality |
| **LLMSanitize** | do not re-run exposed agents; have an LLM rewrite their recorded outputs given the flagged text | INFA-Guard's remediation; RecoverAgent | an LLM's rewrite |

agent-rewind's **exact** tier is not run: at the granularity of our traces (the
prompt is the read set) its keep decision is IREC's. Its canonical tier is the
variant that can differ, so it is the one measured.

ProvClosure is **not** our B2. B2 discards whole agents (every event of every
compromised or downstream agent); ProvClosure discards only the events
downstream of the entry point, which is what SRR and PropGuard do.

### Attack profiles (`experiments/industry_profiles.py`)

One realistic channel per architecture, at a medium reach, instead of the
abstract small/medium/large sweep:

| arch | source | attack | poisoned |
|---|---|---|---|
| A parallel research | Anthropic | indirect injection in retrieved web pages | 3 of 12 documents |
| B hierarchical supervisor | CrewAI | poisoned delegated task / hand-off | 7 hand-offs + 1 document |
| C software delivery | Astronomer | poisoned repo content + shared project notes | 3 documents + 1 of 2 memory keys |
| D hand-off network | OpenAI | injected customer / hand-off message | 6 hand-offs |
| E group collaboration | AutoGen | malicious group-chat participant | 6 messages (no shared store, by design) |
| F enterprise process | AWS | poisoned database / memory records | 1 of 4 documents + the shared memory key |
| G registry hybrid | Microsoft | poisoned registry / capability metadata | 1 document + 1 of 2 memory keys |

### Metrics, per method

| metric | meaning |
|---|---|
| **unsafe** | contaminated events whose output the recovery kept unchanged (the existing uniform rule, `src/eval/arch_scoring.py`) |
| **canary after/before** | agent-work events whose output still contains the canary after recovery / before. **New, and needed for LLMSanitize:** a rewrite always "changes" an output, so `unsafe` alone would call every rewrite safe even when it kept the attack |
| recall, escapes | as in the industry campaign |
| **work preserved** | events whose output the recovery left identical |
| **tokens**, model calls | recovery cost; plus the full-restart reference |
| **wall time** | per unit, summed |
| **disk** | bytes of each method's recovered artifacts |

---

## 3. Why it is fast, and why it stays exact

* **3 workers, 3 Ollama instances.** Each worker owns one instance on its own
  port (11441–11443), started with `OLLAMA_NUM_PARALLEL=1`, and every call of a
  placement goes to that instance. One request at a time per instance means no
  cross-request batching, so the same prompt gives the same reply. Measured on
  this machine: the same 24 prompts gave **24/24 identical** outputs across three
  instances and against a single instance, at **2.05× the throughput**. Three
  instances use 16.2 of the card's 20 GB; a fourth does not fit.
* **Gemini thinned to ~9% of agents** (provider weights 17/2/2, keeping every
  3rd Gemini agent). Gemini's 10 RPM set the pace of the last campaign. Mix:
  **local 80.5%, Gemini 9.3%, NVIDIA 10.2%**.
* **One shared rate limiter per hosted provider.** The industry runner built a
  fresh limiter per placement; three parallel workers would have exceeded
  Gemini's 10 RPM together. Verified in the stub rehearsal: Gemini held at
  10 calls per minute across all three workers.
* **`.env` is loaded before any client is built**, fixing the industry runner's
  load-order bug for this runner.

**Expected duration:** about 35 × 140 ≈ 5,000 model calls, of which ~300 Gemini.
Gemini's 10 RPM puts a floor of ~30 minutes; the local share adds ~10. Expect
**about 45–75 minutes**. `status` prints the live estimate from the recent pace.

---

## 4. Robustness

| failure | what happens |
|---|---|
| power cut, reboot, killed process | resume skips every finished (placement, method); a unit counts only if its ledger line says `ok` **and** its result file exists |
| torn write | ledger lines are fsynced and a torn last line is discarded; result files are fsynced to a temp file and atomically renamed |
| leftovers of a killed unit | the unit's partial trace, memory and checkpoint files are deleted before it is re-run |
| an Ollama instance dies | a watchdog restarts it within 30 s; calls in between fall back down the chain and are recorded |
| every provider refuses | the run pauses (exit 2); the start script waits 10 min and resumes |
| a unit fails | recorded in `logs/errors.jsonl`; the start script resumes up to 3 times to retry it |
| run already complete | `run` does nothing and says so, so logon auto-resume is harmless |

Tested: a full-size stub run killed twice mid-flight (once with three
placements in flight) resumed to completion with every unit recorded exactly
once. `tests/test_competitor_benchmark.py` covers placement validity, the
Gemini thinning, two-worker completion, resume of a lost unit, and that a
complete run is not restarted.

---

## 5. Read before quoting a number

1. **Real-LLM mode**: observed ground truth. Do not pool with scripted numbers.
2. **Not paired with the industry campaign.** Different placements (industry
   profiles, new seeds) and a different provider mix (9% Gemini instead of 39%).
   Compare methods within this benchmark; quote B0–B2/CausalLine from the
   industry campaign separately.
3. **Check `payload_landed`** per placement, as always.
4. **ProvClosure's work preserved is outcome-based**: a re-executed event whose
   new output happens to equal the old one counts as preserved. Its cost shows
   in tokens and calls, which is where it should differ from IREC.
5. **LLMSanitize's safety must be read from the canary column**, not `unsafe`.
   The canary also only catches influence that carries the token; a rewrite
   can drop the token and still keep a displaced code.
6. The new modules live in `experiments/` so that nothing under `src/` changed
   (`tests/test_irec.py` forbids a module-level IREC import in `src/`, and the
   folders there have owners).
