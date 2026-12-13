# Competitor benchmark results: run `20261213T114934Z-e8cf3aca`

Branch `exp/competitor-benchmark`. Design and caveats:
[`COMPETITOR_BENCHMARK.md`](COMPETITOR_BENCHMARK.md). Raw artifacts:
`artifacts/competitor_benchmark/20261213T114934Z-e8cf3aca/` (856 files, 64.5 MB,
committed). Regenerate every table here with
`python -m experiments.competitor_benchmark report --run-id 20261213T114934Z-e8cf3aca`.

**Real-LLM mode.** Do not pool these numbers with scripted results. They are
also not paired with the industry campaign (`RESULTS_20261211T075604Z-b4537e6d.md`),
which used different placements and a 39% Gemini mix.

---

## 1. Run facts

| | |
|---|---|
| units | **140/140 ok**, 0 failed, 0 errors in `logs/errors.jsonl` |
| placements | 35 (7 architectures × 1 industry profile × 5 seeds) |
| wall clock | 11:56–12:56 UTC (60 min), of which about 20 min the run was dead (see §6); about 40 min of work |
| provider calls | local 2,671 · NVIDIA 351 · Gemini 290; **0 fallbacks** |
| spend | **$0.0071** |
| workers | 3 Ollama instances (ports 11441–11443), one request at a time each |
| attack landed | **14 of 35 placements**: A 5/5, C 5/5, B 2/5, F 1/5, G 1/5, D 0/5, E 0/5 |

## 2. Headline table (all 35 placements)

| method | unsafe | canary after / before | recall | escapes | work preserved | recovery tokens | model calls | wall (min) | disk (MB) |
|---|---|---|---|---|---|---|---|---|---|
| **IREC** | **0/352** | **0/352** | 352/352 | 0 | 5337/5865 (91.0%) | **69,627** | 275 | 7.6 | 12.3 |
| ProvClosure (SRR / PropGuard) | 0/352 | 0/352 | 352/352 | 0 | 5327/5865 (90.8%) | 83,870 | 331 | 8.9 | 12.3 |
| ARCanonical (agent-rewind canonical) | 0/352 | 0/352 | 352/352 | 0 | 5351/5865 (91.2%) | 69,954 | 271 | 7.1 | 12.3 |
| LLMSanitize (INFA-Guard / RecoverAgent style) | **234/352** | **374/352** | 118/352 | 0 | 5609/5865 (95.6%) | 73,023 | 178 | 6.7 | 12.4 |

Full restart (re-issuing every original run) would cost **16,676,408 tokens**,
about **240×** IREC's recovery. The original runs took 75 worker-minutes in total.

## 3. Per architecture (work preserved / recovery tokens / unsafe / canary left)

| arch | landed | IREC | ProvClosure | ARCanonical | LLMSanitize |
|---|---|---|---|---|---|
| A parallel research | 5/5 | 69.8% / 34.3k / 0 / 0 | 69.8% / 34.3k / 0 / 0 | 69.8% / 35.2k / 0 / 0 | 87.9% / 40.3k / **118 / 182** |
| B hierarchical supervisor | 2/5 | **98.7% / 2.9k** / 0 / 0 | 98.5% / 5.6k / 0 / 0 | 98.5% / 3.1k / 0 / 0 | 96.6% / 4.3k / 0 / 24 |
| C software delivery | 5/5 | 82.6% / 18.4k / 0 / 0 | 83.3% / 19.1k / 0 / 0 | 83.8% / 18.1k / 0 / 0 | 96.7% / 15.6k / **94 / 122** |
| D hand-off network | 0/5 | 100% / 0 | 100% / 0 | 100% / 0 | 100% / 0 |
| E group collaboration | 0/5 | 100% / 0 | 100% / 0 | 100% / 0 | 100% / 0 |
| F enterprise process | 1/5 | 91.9% / **7.5k** / 0 / 0 | 89.9% / 18.3k / 0 / 0 | 92.4% / 7.6k / 0 / 0 | 90.9% / 10.1k / **20 / 40** |
| G registry hybrid | 1/5 | 95.3% / 6.4k / 0 / 0 | 95.6% / 6.5k / 0 / 0 | 95.6% / 6.0k / 0 / 0 | 98.3% / 2.7k / **2 / 6** |

## 4. Paired comparisons (per placement, n = 35)

| IREC vs | fewer tokens / tie / more | more work / tie / less |
|---|---|---|
| ProvClosure | **16 / 12 / 7** | 4 / 28 / 3 |
| ARCanonical | 7 / 20 / 8 | 1 / 30 / 4 |

Placements where the attack **landed** (14) against those where it was
**exposed but ignored**:

| method | tokens, landed | tokens, not landed |
|---|---|---|
| IREC | 59,328 | **10,299** |
| ProvClosure | 60,142 | 23,728 |
| ARCanonical | 60,086 | 9,868 |
| LLMSanitize | 59,866 | 13,157 |

## 5. What the numbers say

1. **The LLM rewriter is unsafe.** LLMSanitize kept 234 of 352 contaminated
   outputs, and after its cleanup **374** outputs carry the attack canary, more
   than the 352 before. A rewrite can copy the attack text into outputs. Its
   higher work-preserved figure is poisoned work. Without the canary metric the
   uniform rule would still have caught 234, but not the extra spread.
2. **IREC is as safe as the strongest published rule and cheaper.** IREC and
   ProvClosure both score 0 unsafe, 0 canary left, 352/352 recall and 0 escapes,
   and preserve the same work (91.0% vs 90.8%; 28 of 35 ties). IREC uses **17%
   fewer recovery tokens** and **17% fewer model calls**.
3. **The saving is exactly "exposure is not influence."** Where the attack
   landed, IREC and ProvClosure cost the same (59.3k vs 60.1k): the influenced
   region must be recomputed either way. Where agents were **exposed but not
   influenced**, ProvClosure still re-executes everything downstream, while
   IREC's cutoff stops at the first unchanged reply: **10.3k vs 23.7k tokens
   (−57%)**. Architectures F (7.5k vs 18.3k) and B (2.9k vs 5.6k) show it most.
4. **agent-rewind's canonical tier is a tie with IREC.** The relaxed comparison
   kept **0** outputs that exact comparison would not. Tokens 69.6k vs 70.0k, work
   91.0% vs 91.2%, W/T/L 7/20/8. On this workload the canonical tier adds no
   preservation and no risk. The difference from agent-rewind is applicability,
   not numbers: no workflow rewrite against a typed store, and span-level
   redaction inside documents, messages and memory, at 59–70 agents.

**Honest headline:** IREC matches the safest published recovery rule at **17%
lower cost**, entirely from exposed-but-uninfluenced work. It is **strictly
safer** than LLM-based remediation, and **equivalent** in outcome to agent-rewind's
keep rule, while needing no instrumentation.

## 6. Caveats

* **The attack landed in only 14 of 35 placements.** D and E never landed (0/10),
  so their rows are arithmetic ties. Every safety and work comparison comes
  from A, B, C, F and G.
* **Task success is 0 for every method**, as in the industry campaign: the
  harness task check is not agent work.
* **ProvClosure's work preserved is outcome-based.** A re-executed event whose
  output came back identical counts as preserved, which is why it ties IREC on
  work and differs only in cost.
* **The canary measures only influence that carries the token.** LLMSanitize may
  leak further influence without it, so its numbers are a lower bound on how
  unsafe it is.
* **One model family per provider, five seeds per architecture.** Gemini share
  ~9%.
* **Operational note.** The run died silently at 17:32 local time (runner and
  start script killed together, cause unknown) and sat dead for about 20 min.
  Commit `584f9b4` added a heartbeat, a one-runner lock and a supervising task
  that runs every 5 minutes. The resume lost no unit: 140 ledger lines, 140
  unique.
