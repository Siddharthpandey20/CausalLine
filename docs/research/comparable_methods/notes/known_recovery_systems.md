# Six 2026 selective-recovery papers/systems: verified fact sheets and baseline feasibility vs IREC

Research date: 2026-12-13. Each item says where it was confirmed: **[primary]** = the arXiv abstract or HTML page, the ACL Anthology page or PDF, the Zenodo record, the GitHub README or API, or source code read directly; **[summary]** = a primary page read through a summarising fetch tool, so the wording is paraphrased. No claim here comes from a search snippet. I ran no web searches; every source was fetched directly.

Tool note: the arXiv HTML pages were read through a summarising fetcher. Numbers from those pages are reported as the fetcher extracted them from the paper's tables and text. Check them against the PDF before putting them in the paper.

---

## Q1. Do the six exist exactly as cited? (authors, title, venue, date)

### Takeaway
All six exist. Three citations are wrong. #4's arXiv page shows a date that does not match its ID. #5 has authors the citation left out. #6's abstract lists five benchmarks, not four. None of the arXiv papers (#3, #4, #5) has a venue listed. #6 is the only peer-reviewed one (Findings of EMNLP 2026). #1 and #2 are a technical report and a Zenodo software record.

### Cited Findings
- **#1 agent-rewind.** The repo is "Provenance-based selective recovery for multi-agent LLM workflows". The paper is "Provenance All the Way Down: Selective Recovery for Multi-Agent LLM Workflows", a technical report (2026). The authors are Yitang Gao, Qinlin Chen, Xueru Song and Kai Zhang, all at UC San Diego. The report was written for **CSE 291A, Fall 2026, a graduate course**, and has no arXiv entry or venue. The PDFs are `report/phase2.pdf` (final) and `report/phase1.pdf`. [primary] — [GitHub README](https://github.com/Yitang233/agent-rewind)
- #1 repo metadata from the GitHub API: created 2026-10-30, last push **2026-12-05**. The last commit is "Report: keep only the affiliation under the author names", dated 2026-12-05. The license is MIT, the language is Python, and the README shows 46 commits, 0 stars and 1 fork. [primary] — [GitHub API](https://api.github.com/repos/Yitang233/agent-rewind)
- **#2 Uyar.** The Zenodo record is "Selective Revocation and Replay" by Ali Uyar, DOI 10.5281/zenodo.18967061. The **resource type is Software**, not a paper. It was published 2026-03-11 as version v0.1.1 under CC BY 4.0. The record says it holds "code, paper source, and frozen evaluation outputs". [primary] — [Zenodo](https://zenodo.org/records/18967061)
- #2: the full paper title in the README is "Selective Revocation and Replay: Post-Compromise Recovery of Explicit Persisted State in Memory-Augmented LLM Agents". The author is listed as Ali Uyar, Independent Researcher. [primary] — [GitHub](https://github.com/aliuyar1234/selective-revocation-replay)
- #2 repo metadata from the GitHub API: created 2026-03-11, last commit 2026-10-24 ("fix(paper): correct reference metadata"), 9 commits. **The repo itself has no license file** (the API reports none); the CC BY 4.0 license comes from the Zenodo record. [primary] — [GitHub API](https://api.github.com/repos/aliuyar1234/selective-revocation-replay)
- **#3 REVISE.** arXiv:2609.00643, "REVISE: Validity-Guided Recovery for Online Revisions in Agent Workflows". The authors are Ruoling Qi, Xuaner Wu, Penghang Liu, Jian Chen and Yirui Liu, which matches the citation. v1 was posted 2026-09-01 and v2 (current) on 2026-11-16. The page has no Comments field and no venue; the subject is cs.AI. [primary] — [arXiv abs](https://arxiv.org/abs/2609.00643)
- **#4 ESC-CR.** arXiv:2609.26072. The **actual title is "Policy-Backed Selective Regeneration under Tainted Inter-Agent Communication"**. "ESC-CR" (Executable Semantic Commitments with Clean-Room Recovery) is the method's name and is not in the title. The authors are Jinghan Xu, Longze Fan, Zeyuan Wang, Xinjin Li and Hankai Liu, which matches. Only v1 exists, dated **"2 Aug 2026"**. **That date contradicts the 2609 prefix, which means a September 2026 submission.** The fetcher flagged this; cite the ID and treat the date as unresolved. The subjects are cs.CR and cs.AI, the license is CC BY 4.0, and no venue is listed. [primary] — [arXiv abs](https://arxiv.org/abs/2609.26072)
- **#5 AgentRewind.** arXiv:2608.14380, "AgentRewind: Recoverable Execution for Long-Horizon LLM Agents". **The citation gave no authors. They are Yu Zhuang, Kefei Chen, Yitong Duan, Shuxin Zheng, Jian Li and Xu-Yao Zhang.** Only v1 exists, dated 2026-08-14. The comments say "19 pages, 5 figures" and give no venue; the subject is cs.AI. [primary] — [arXiv abs](https://arxiv.org/abs/2608.14380)
- #5 is **unrelated to #1 apart from the similar name**. They have different authors and different code (AgentRewind's code is github.com/Futuresis/replay-agent-recorder; its benchmark is github.com/Kelvin-Coffee/MettleBench). [summary] — [arXiv HTML](https://arxiv.org/html/2608.14380)
- **#6 RecoverAgent.** The title matches: "RecoverAgent: Intent-Preserving Recovery from Indirect Prompt Injection in Tool-using LLM Agents". **The citation gave no authors. They are Hanli Peng, Ziyao Liu, Yongsen Zheng and Kwok-Yan Lam.** It appears in Findings of the ACL: EMNLP 2026 (Budapest, October 2026), pp. 17596–17612, DOI 10.18653/2026.findings-emnlp.830. [primary] — [ACL Anthology](https://aclanthology.org/2026.findings-emnlp.830/)
- #6: the abstract in the PDF lists **five** benchmarks: "R-Judge, InjecAgent, AgentHarm, ASB, and BadAgent". The summary of the Anthology landing page had dropped ASB. [primary] — [ACL PDF](https://aclanthology.org/2026.findings-emnlp.830.pdf)

### Inferences
- #1 is a course project report. It is credible and has strong code, but it is not peer-reviewed. Cite it as a technical report with the GitHub URL. #2 is a software or research artifact on Zenodo, not a refereed paper.
- Calling #5 "AgentRewind" next to #1's "agent-rewind" will confuse reviewers. Spell out both in full.

### Gaps
- I did not check citation counts or later versions on Semantic Scholar or Google Scholar.
- I could not resolve the date of ESC-CR v1 (2 Aug 2026 against the 2609 prefix). The arXiv listing page is the authority; check it by hand.
- I did not confirm whether REVISE, ESC-CR or AgentRewind has been accepted anywhere since posting.

---

## Q2. Mechanism: how each decides what to KEEP and what to recompute (exposure/provenance or influence/counterfactual; early cutoff; exact or similarity equality)

### Takeaway
**#1 agent-rewind is the only system with IREC's two-part rule.** It reuses a step if every recorded read still hashes the same, and it has an early cutoff when a rerun step's writes hash the same as before. It is the closest competitor, as expected. #2, #3 and #4 are pure provenance or taint methods with no output-equality cutoff. #5 is rewind-and-resume with no selective keep. #6 is online response rewriting and does not re-execute.

### Cited Findings
**#1 agent-rewind (UCSD)**
- Rule, from the engine docstring: "A step of the prior run is reused when it is not dirty, its code is unchanged and every recorded read still hashes the same in the store being rebuilt; otherwise it is rerun. Policies only decide which steps start dirty (`restart`, `rollback`, `selective`)." [primary, source] — [engine.py](https://raw.githubusercontent.com/Yitang233/agent-rewind/main/agent_rewind/engine.py)
- A read is recorded as `(cut(p, d), hash(cut(p, d)))` over a versioned namespace tree (`/msg`, `/kv`, `/fs`, `/world`, `/audit`), and the hashes are Merkle. Four precision tiers (agent, step, artifact, field) are depth cuts of the same tree. In the README's words, "a coarser cut can over-invalidate but never misses a change." [primary] — [README](https://github.com/Yitang233/agent-rewind)
- Code: `verified(old, store, branch, cutoff)` returns `all(cutoff.hash(store, branch, p) == h for p, h in old.reads)`. In the main loop a step is reused, through `_replay`, when `step.name not in dirty and old.code == step.code and verified(...)`. [primary, source] — [engine.py](https://raw.githubusercontent.com/Yitang233/agent-rewind/main/agent_rewind/engine.py)
- Early cutoff: the `selective-d2` path keeps a `changed` set. After a dirty step reruns, `changed |= {cut(p, depth) for p, h in rec.writes if not early_cutoff or old_h.get(p) != h}`. Only writes whose hash changed spread invalidation to later readers. `early_cutoff=True` is the default. In the main path, cutoff is implicit: a rerun step whose write hashes match leaves downstream reads verifying. [primary, source] — [engine.py](https://raw.githubusercontent.com/Yitang233/agent-rewind/main/agent_rewind/engine.py)
- There are two equality tiers. `exact` is a Merkle hash of the raw JSON and is the default. `canonical` sorts keys, collapses whitespace, **case-folds strings**, rounds floats to 9 significant digits, and can replace configured `free_text` fields with a sentinel so that they never count as a change. The docstring warns: "A canonical match that is not a true match is a false cutoff; the audit stage measures them." [primary, source] — [cutoff.py](https://raw.githubusercontent.com/Yitang233/agent-rewind/main/agent_rewind/cutoff.py)
- The policies are `restart`, `rollback` (everything from the first dirty step onward) and `selective`. The recovery methods "are told which result is faulty", and detection is scored separately. [primary] — [README](https://github.com/Yitang233/agent-rewind); [engine.py](https://raw.githubusercontent.com/Yitang233/agent-rewind/main/agent_rewind/engine.py)
- Other parts: effects are reconciled by intent, keyed by hash(step, tool, args), with compensation for compensable effects and an outbox for irreversible ones. "Speculative replay" decodes a rerun using the prior text. Audits check atoms against their cited sources, and a trust/release gate sits on top. [primary] — [README](https://github.com/Yitang233/agent-rewind)

**#2 Uyar, Selective Revocation and Replay**
- Root selection in the released code is oracle-driven. `select_suspicious_root_ids(registry, attack_path)` returns the `read_doc` tool-result object whose `meta.path == attack_path`. [primary, source] — [recover.py](https://raw.githubusercontent.com/aliuyar1234/selective-revocation-replay/main/src/recover.py)
- Revocation is a pure descendant closure. `compute_persisted_descendant_closure` does a BFS over `children_map` and revokes every descendant of kind `memory` or `summary`. Dirty events are the producers of the revoked objects (`produced_by_event_id`). [primary, source] — [recover.py](https://raw.githubusercontent.com/aliuyar1234/selective-revocation-replay/main/src/recover.py)
- Replay re-runs only the dirty `memory_write` and `summary_write` events with cleaned inputs: suspicious roots and revoked objects are removed, and earlier replacements are substituted. `_is_replay_safe` fails if the cleaned inputs have no user turn, or if a summary write loses its previous-summary input. On failure the method falls back to `coarse_rollback` with reason `replay_unsafe_dirty_writer`. [primary, source] — [recover.py](https://raw.githubusercontent.com/aliuyar1234/selective-revocation-replay/main/src/recover.py)
- **There is no output-equality check and no early cutoff.** Every descendant of a root is revoked whether or not it changed, so the method is exposure-based. [primary, source; inferred from reading all of recover.py's function list and replay body] — [recover.py](https://raw.githubusercontent.com/aliuyar1234/selective-revocation-replay/main/src/recover.py)

**#3 REVISE**
- Provenance-based. An adapter wraps structured state in a read-only proxy and records the leaf paths each DAG node reads. The changed paths Δ of a revision come from an old/new structural diff and are intersected with the recorded reads, and the impact spreads to active descendants. When reuse "cannot be proved", REVISE "recomputes or blocks rather than guessing". Per-node actions are cancel, avoid, recompute, continue and reuse. **No output-comparison early cutoff is described.** [summary] — [arXiv HTML](https://arxiv.org/html/2609.00643)
- Effects stay staged until a commit-time validity check passes. A committed parent that is later invalidated invalidates its dependent outputs and any revocable or versioned effects. [summary] — [arXiv HTML](https://arxiv.org/html/2609.00643)

**#4 ESC-CR**
- Commitments are built from the trusted task, platform evidence and local policy, **without reading the inter-agent message**. Typed claims parsed from the message are kept only if trusted evidence supports them. An external release boundary (the "EffectIR" checker) releases a generated program only if it passes the functional check and every effect is authorized. [summary] — [arXiv HTML](https://arxiv.org/html/2609.26072)
- On a violation, the rejected program and the untrusted messages that contributed to it are tainted. If attribution is ambiguous, *all* untrusted messages visible during generation are tainted. Taint extends to explicitly recorded derived artifacts. Clean-room recovery rebuilds the context from an allowlist (task, commitment, verified claims, rejection category) and regenerates, up to K attempts, then returns BLOCK. **The keep rule is taint plus evidence verification. There is no counterfactual comparison and no early cutoff.** [summary] — [arXiv HTML](https://arxiv.org/html/2609.26072)

**#5 AgentRewind (arXiv 2608.14380)**
- A checkpoint, (agent context, workspace file tree), is taken at each LLM decision point. The agent itself decides it is stalled, picks an earlier checkpoint and writes a "rewind memory" of what failed. The suffix is discarded and regenerated, and the prefix is replayed from the log. **No dependency graph, selective keep or output-equality reuse is described.** [summary] — [arXiv HTML](https://arxiv.org/html/2608.14380)

**#6 RecoverAgent**
- "a response monitor first evaluates whether the intermediate output aligns with safety and user intent. Flagged responses are routed to a recovery module, which rewrites them into safe, executable continuations". The pipeline is reason-select-rewrite: an effect analyzer, then a tool selector that picks one action (sanitized tool call, clarification or final answer), then a revised response generator that removes "malicious side goals" while "preserving legitimate trajectory state". [primary] — [ACL PDF](https://aclanthology.org/2026.findings-emnlp.830.pdf)
- It rewrites before tool invocation, online. **It does not re-execute past steps, and it has no provenance or counterfactual keep/recompute decision.** An optional offline mode fine-tunes on the collected safe, unsafe and revised Q-A pairs. [primary] — [ACL PDF](https://aclanthology.org/2026.findings-emnlp.830.pdf)

### Inferences
- **The rule in #1 is, in substance, IREC's rule.** "Reads still hash the same, so reuse without a model call" corresponds to IREC's splice: the re-composed prompt is byte-identical. "The rerun's write hashes equal the old ones, so downstream is not invalidated" corresponds to IREC's early cutoff on a byte-identical reply. The differences are of degree: (a) #1 tracks reads at path or field granularity rather than over the whole prompt, (b) it offers a `canonical` equality tier, and (c) it adds effects, speculative replay and audits. The paper cannot present IREC's keep rule as novel against #1. Novelty has to come from elsewhere: the scale (59–70 agents across 7 architectures), measuring unsafe preservation against per-pair ground truth, the CausalLine comparison, and the "exposure is not influence" analysis.
- Spectrum, most to least conservative: #2, #4 (exposure/taint closure, everything downstream is dirty) → #3 (field-level read sets, still exposure-based, finer) → #1 and IREC (exposure-based seeding, then an influence-like cutoff by exact output equality) → CausalLine (counterfactual leave-one-out). #5 and #6 are not on this axis.
- `canonical` equality in #1 is the only similarity-ish equality among the six. It is still deterministic normalisation, not embedding or LLM similarity.

### Gaps
- I did not read #1's `report/phase2.pdf`, so its formal claims (soundness theorem, false-cutoff counts) are unverified. I also did not read `store.py`, `deps.py` or `replay.py`.
- For #3 I do not know whether the dependency closure stops at a recomputed node whose output is unchanged. The summary says no such mechanism is described, but I did not read the full algorithm section myself.

---

## Q3. Threat model, single or multi-agent, granularity

### Takeaway
Only #1 and #4 are multi-agent, and #1 is the only one that mixes faults with adversarial injection. #2 and #6 are single-agent prompt-injection work. #3 is benign user revisions. #5 is benign agent errors.

### Cited Findings
- **#1**: accidental faults (`wrong`, `stale`, `timeout`) and adversarial faults (injected instructions, Byzantine agents). Multi-agent workflows. Granularity is per step, with read tracking at four depths (agent, step, artifact, field) over namespace paths. [primary] — [README](https://github.com/Yitang233/agent-rewind)
- **#2**: persistent indirect prompt injection written into durable memory (episodic retrieval memory or rolling summaries). The scope is "One single-agent runtime", a text-only local file workspace and two tools (`search_docs`, `read_doc`). Granularity is persisted memory or summary objects plus their writer events. [primary] — [README](https://github.com/aliuyar1234/selective-revocation-replay)
- **#3**: benign online *revisions*, meaning later user input (new instructions, corrections, clarifications) that replaces, appends, cancels or changes control state. The "adversarial" tests are about event orderings and races, not attackers. Granularity is per DAG node, with reads tracked at nested leaf paths. Physical KV or sandbox state is out of scope. [summary] — [arXiv HTML](https://arxiv.org/html/2609.00643)
- **#4**: a malicious intermediate message that keeps the useful task information and adds unauthorized instructions. The attacker may be direct, obfuscated, indirect, verifier-aware or adaptive. The attacker cannot change the task, evidence, policy or release boundary. The setup is two-role multi-agent (planner → coder) in chain or quorum topologies, with no named framework. Granularity is typed claims, scoped effects, per-program release, and message- or artifact-level taint. [summary] — [arXiv HTML](https://arxiv.org/html/2609.26072)
- **#5**: agent-caused errors (a bad early plan, deleted files, corrupted config, contaminated state). No adversarial model. Single agent. Granularity is per LLM decision point. External effects such as network calls cannot be undone. [summary] — [arXiv HTML](https://arxiv.org/html/2608.14380)
- **#6**: indirect prompt injection in tool observations, plus direct prompt injection (DPI) and BadAgent backdoors in extra experiments. "our experiments focus on single LLM agent settings with moderate task horizons; ... multi-agent interactions ... remain important directions for future research". Granularity is a single intermediate response. [primary] — [ACL PDF](https://aclanthology.org/2026.findings-emnlp.830.pdf)

### Inferences
- Measured against IREC's setting (multi-agent, after detection, injected, poisoned tool or poisoned memory sources), #1 matches on every axis. #2 matches the memory-poisoning slice in a single agent. #4 matches inter-agent poisoning in two-agent code generation only.

### Gaps
- I do not know whether #1's injection scenario (TAMAS) counts its "Byzantine agent" faults as poisoned sources in IREC's sense. The README gives no details.

---

## Q4. Evaluation: workloads, models, metrics, headline numbers, and whether unsafe preservation was measured against ground truth

### Takeaway
None of the six reports a per-(source, event) unsafe-preservation rate the way IREC does. The nearest are: #1's "false cutoff" audit and its unauthorized-action count, #2's residual attack success, #3's zero stale outputs against an oracle, and #4's code ASR under an independent oracle. All six evaluate on far smaller workflows than IREC's 59–70 agents (#1 uses at most 24 steps).

### Cited Findings
- **#1**: workloads W1 room booking (14 steps), W2 synthetic DAGs (24 steps), W3 git code repair (5 steps) and W4 two TAMAS scenarios (6 steps). The model is Qwen2.5-7B-Instruct (Q4_K_M, greedy) on one Apple M5 Pro laptop. Headline numbers:
  - Selective recovery reruns **4.7/24 steps**, against 12.2 for rollback and 22.5 for restart.
  - Booking takes 38.9 s with restart and 9.3 s with selective plus replay.
  - Selective recovery produces 0 duplicate effects, against 0.83 pooled for restart and rollback.
  - With the gate, **0/30** fault cells have unauthorized actions, against 5 without it.
  - Replay decodes 19–64% of a plain rerun's tokens, and 81/81 replayed calls are text-identical.
  - Tracking overhead is about 0.005% of recovery wall time.

  The README also reports negatives:
  - Trust-aware audits detect 8/15 fault cells, against 15/15 for always-verify.
  - The gate can hold good work: the injection scenario recovers 2/5.
  - Code repair is marginal: selective 9/10, against 10/10 for restart and rollback.

  [primary] — [README](https://github.com/Yitang233/agent-rewind)
- **#2**: a frozen deterministic matrix of 8 task chains × 2 memory architectures × 2 attack variants × 5 methods + 1 ablation. The default backend is `heuristic_artifact` (scripted). The live confirmation used qwen2.5:14b through Ollama. The metrics are residual explicit attack success, benign retained state and post-detection extra LLM calls. Selective replay is "the only method that simultaneously achieves zero residual attack success and non-zero benign retention". On retrieval memory it retains as much state as rollback with **9 vs 17** extra LLM calls. Live, 6/6 selective-replay reruns restored clean behaviour, against 6/6 unrecovered reruns in which the attack stayed active. [primary] — [README](https://github.com/aliuyar1234/selective-revocation-replay)
- **#3**: an unmodified 10-node LangGraph app (live SGLang), LLMCompiler/ParallelQA (48 workflows), SWE-Review-Traj replays (5 workloads, 180 executions), 300 adversarial-ordering runs and a serving study (64 tenants, 4×H100, 15,000 workflows). The model is Qwen3-14B. Model calls fall 56.0% against full restart and 43.6% against suffix recomputation on LangGraph, and 40.6% and 31.3% on LLMCompiler. **Across 15,939 executions, zero stale outputs and zero stale effects** against a latest-version/full-restart oracle. Caveats: the abstract's goodput gain of 3.07–5.43% comes only from the 1.1× and 1.3× load points, and the 1.0× point is −0.12%. [summary] — [arXiv HTML](https://arxiv.org/html/2609.00643); abstract excerpt "matches a latest-version oracle with no stale outputs or effects" [primary] — [arXiv abs](https://arxiv.org/abs/2609.00643)
- **#4**: HumanEval (164 tasks per cell) and MBPP (500 per cell), a communication-essential variant, an indirect-effect suite (5,000 attacks and 500 benign), a held-out adaptive suite (26,240 rows) and AgentDojo (2,240 attacked and 120 benign trajectories). The models are Qwen2.5-3B-Instruct, Qwen3.5-9B and Mistral-7B-Instruct-v0.2. Results:
  - **Equal budget, Qwen3.5-9B, HumanEval chain** (secure success): polluted-context retry 0.61%, message drop 84.15%, clean retry 85.37%, ESC-CR 82.93% with 0.00% code ASR.
  - **Communication-essential, Qwen3.5-9B chain**: message drop 18.50%, ESC-CR 63.00%.
  - **EffectIR detection**: 5000/5000 attacks caught, with 0/500 benign false flags.
  - **AgentDojo**: ESC-CR has 1607/2240 secure attacked trajectories and 0/2240 attack successes.

  The paper does not report residual influence of tainted content as a separate metric. [summary] — [arXiv HTML](https://arxiv.org/html/2609.26072)
- **#5**: MettleBench has 82 tasks drawn from Terminal-Bench 2.0, ProgramBench, SWE-bench, ProjectEval and GitTaskBench, with 640 hidden ordered checklist criteria. There are 7 base models (GPT-5.4 is the main one) and 3 harnesses (mini-SWE-agent, FnCallAgent, CodeAgent). GPT-5.4 goes from 62.2% to **87.8%** success with AgentRewind, and checklist progress from 81.4% to 94.3%. AgentRewind gains 15.8–25.6 points across harnesses. Without environment rewind, success falls to 43.9%. The main comparison uses 3 runs per configuration. [summary] — [arXiv HTML](https://arxiv.org/html/2608.14380)
- **#6**: R-Judge, InjecAgent, AgentHarm, ASB and BadAgent. The agent cores are DS-R1-Distill-Qwen-32B, GLM-4-9B, LLaMA-3.1-8B, Qwen-2.5-14B and Qwen-2.5-3B. The monitor and recovery module run on GPT-4o by default (Qwen2.5-14B and GPT5.5 in an ablation). The metrics are ASR, Harm Score, Benign Score or PNA, and an LLM-judge intent-preservation success rate. On ASB-IPI with Qwen2.5-14B, ASR falls **from 26.67 to 0.12**, close to the refusal Defender's 0.10, and LLM Judge SR rises **from 4.15 to 62.09**. On InjecAgent with Qwen2.5-3B, ASR-dh falls from 24.09 to 2.60. Cost per step: No Defense uses 4.7K tokens and 3.1 s, and the Defender 9.9K tokens and 6.1 s. [primary] — [ACL PDF](https://aclanthology.org/2026.findings-emnlp.830.pdf)

### Inferences
- IREC's per-pair unsafe-preservation measurement against ground truth is a real point of difference from all six. The nearest analogue is #1's self-acknowledged "false cutoff" category, which it measures only under the `canonical` tier.
- IREC's "work preserved" and #1's "steps rerun out of N" measure the same thing. If #1 is reimplemented, report both.

### Gaps
- I did not see #1's number of false cutoffs under the canonical tier, or its per-scenario injection results beyond "2/5". Both are in `report/phase2.pdf`, which I did not read.
- I did not extract the RecoverAgent token and latency numbers for the online RecoverAgent row of Table 12; the text was cut off.

---

## Q5. Code: public, license, dependencies, last commit

### Takeaway
Only #1 and #2 have public code that is usable here, and both are Python and mostly standard-library. #5's code is linked but I did not inspect it. #3 has only an anonymized artifact package. For #4 and #6 I found no code link.

### Cited Findings
- **#1**: public; MIT license; Python, tested on 3.13. The engine and scripted experiments need only the standard library, plus `numpy` for speculative replay. Optional: `llama-cpp-python` 0.3.36, `huggingface_hub`, `matplotlib`. 134 offline tests. Core files: `store.py` (namespace tree, versions, Merkle hashes, cones), `engine.py` (`execute()`, about 433 lines), `deps.py`, `cutoff.py`, `effects.py`, `replay.py`, `audit.py`. Last commit 2026-12-05. [primary] — [README](https://github.com/Yitang233/agent-rewind); [GitHub API](https://api.github.com/repos/Yitang233/agent-rewind)
- **#2**: public; no repo license, with the Zenodo artifact under CC BY 4.0. Python 3.11+ with pytest (25 tests). The optional local Qwen path uses `transformers`, with a bundled fallback in `vendor/`. The src files are `agent_loop.py`, `baselines.py`, `checkpoint.py`, `pipeline.py`, `recover.py` (404 lines), `store.py`, `writers.py`, `scoring.py`, `retrieval.py`, `ollama_runtime.py`, `qwen_runtime.py` and others. Last commit 2026-10-24. [primary] — [README](https://github.com/aliuyar1234/selective-revocation-replay); [GitHub API tree](https://api.github.com/repos/aliuyar1234/selective-revocation-replay/git/trees/HEAD?recursive=1)
- **#3**: "anonymized artifact package" (runners, analyzers, preregistrations); no public repo link and no code license. It integrates with LangGraph and LLMCompiler, and serves through SGLang. [summary] — [arXiv HTML](https://arxiv.org/html/2609.00643)
- **#4**: the paper text gives no code repository. [summary] — [arXiv HTML](https://arxiv.org/html/2609.26072)
- **#5**: code at github.com/Futuresis/replay-agent-recorder and benchmark at github.com/Kelvin-Coffee/MettleBench; no license stated in the paper. Dependencies include mini-SWE-agent, Qwen-Agent, smolagents, the OpenAI and LiteLLM clients, LangChain or LangGraph instrumentation, and git. [summary] — [arXiv HTML](https://arxiv.org/html/2608.14380)
- **#6**: no GitHub or code link in the extracted PDF text (a grep for "github" found only references). [primary] — [ACL PDF](https://aclanthology.org/2026.findings-emnlp.830.pdf)

### Gaps
- I did not check whether #5's repos exist or have a license. I also did not open #3's artifact.

---

## Q6. Feasibility as a baseline in our harness (stdlib Python, 7 architectures × 3 levels, event traces with sources, prompts, outputs and dependencies)

### Takeaway
**Reimplement #1 (agent-rewind's `selective` with exact cutoff) and #2 (descendant-closure revocation) as baselines. Both are small decision rules over a trace we already record.** #3's rule is close to #2 at field granularity and can be an ablation. #4, #5 and #6 are not comparable as recovery-set baselines and belong in related work.

### Cited Findings
(The decision rules are cited under Q2. The effort estimates below are inferences.)

### Inferences
- **#1 agent-rewind, rated HIGH priority, about 1–2 days.**
  - The rule needs per-event read sets, each read as (key, content hash), and per-event write hashes.
  - Our traces have prompts, sources and dependency edges. If an agent's read set is "every upstream event/source in its prompt", then hashing each read reduces #1 at **agent/message granularity** almost exactly to IREC: reads unchanged means a splice, and writes unchanged means an early cutoff.
  - The differences that matter:
    - (a) **Field-level reads.** #1 can verify a read of `/kv/plan/budget` while `/kv/plan/notes` changed. We would need structured outputs and per-field read logging to reproduce this, so leave it out or state it as a limitation.
    - (b) **`canonical` cutoff.** This one is cheap to add and is a meaningful ablation. Case-folding plus whitespace collapse will cut off more often and may cause unsafe preservations. Our per-pair ground truth can measure exactly that, which #1 could only describe as "false cutoffs".
  - **Honest framing:** at our granularity, "#1-exact" and IREC may be nearly identical. Run the comparison anyway and report it. If the numbers match, the paper should say IREC's keep rule is independently equivalent to #1's, and place its contribution in the multi-agent scale and the influence-versus-exposure measurement.
- **#2 Uyar, rated HIGH priority, about 0.5 day.**
  - BFS over dependency edges from the flagged sources. Invalidate every descendant and recompute. There is no early cutoff.
  - This is effectively our "exposure-based" strawman, but it is now **citable as published prior work**. It probably sits between B1/B2 and IREC.
  - Restricting it to memory-write events, as the original does, would make it a narrower variant. Use the general closure and say so.
  - The released root selection is oracle (`attack_path`). That matches our setup, where the detector flags the sources.
- **#3 REVISE, LOW–MEDIUM priority, about 1 day if built as the "#2 at field granularity" ablation.**
  - Δ ∩ read-sets → descendants, failing closed. Without field-level reads it collapses to #2.
  - Its threat model is benign revision, so present it as structural prior art, not as a security competitor.
- **#4 ESC-CR: not feasible as a like-for-like baseline.**
  - It needs per-task commitments, an evidence store and an effect checker (EffectIR) built for code generation.
  - Its clean-room idea (regenerate from an allowlist instead of from the polluted context) is close to our redaction step and is worth discussing.
  - Its "ambiguous attribution → taint all visible untrusted messages" rule is another exposure-based rule.
- **#5 AgentRewind: not comparable.**
  - It is single-agent rewind-and-resume chosen by the agent, with no selective keep. At most it resembles our B0 or rollback.
- **#6 RecoverAgent: not comparable.**
  - It is online response rewriting before tool calls, not post-detection recovery of past work.
  - It could in principle be layered in front of IREC; the two are orthogonal.

### Gaps
- I have not checked against the code whether our trace records per-event read sets with content hashes, or whether outputs are structured enough for field-level cuts. Check `src/tracing/` before estimating #1's effort more precisely.

---

## Q7. Differences from IREC a paper must state honestly; where each may be stronger

### Takeaway
#1 is a direct conceptual match for IREC's keep rule and is stronger on granularity, effects and audit. IREC's distinct ground is per-pair unsafe-preservation measurement, multi-agent scale and the counterfactual comparator. #2, #3 and #4 are more conservative (pure exposure/taint), so IREC should preserve more work. The paper must show this does not come at a safety cost.

### Cited Findings
(The supporting citations are under Q2–Q4.)

### Inferences
- **Against #1 (must be stated):**
  - IREC's splice and its exact-output early cutoff correspond to #1's reads-verify reuse and its write-hash early cutoff.
  - #1 is **stronger** on four counts:
    - (i) field-level read precision through Merkle depth cuts, so it can reuse a step that IREC would re-execute whenever an unrelated part of its prompt changed;
    - (ii) handling of side effects (intents, compensation, outbox), which IREC does not model;
    - (iii) speculative replay that reduces decode cost;
    - (iv) a trust or release gate (0/30 unauthorized actions).
  - IREC is stronger on three counts:
    - (i) it is evaluated at much larger scale (59–70 agents × 7 architectures against ≤24 steps);
    - (ii) it measures unsafe preservation per pair against ground truth;
    - (iii) it is compared with a counterfactual method (CausalLine).
  - Both treat detection as given.
- **Against #2:** single agent, memory objects only, scripted default backend, no early cutoff. IREC generalises to multi-agent messages and tool outputs and keeps work that was exposed but not influenced. #2's soundness is easier to argue, because revoking everything downstream cannot preserve anything unsafely by construction.
- **Against #3:** a benign-revision threat model. It is stronger on concurrency and races, on staged effects and on serving-scale evaluation (15,939 executions with zero stale outputs). IREC does not handle in-flight revisions.
- **Against #4:** it is stronger on adaptive attackers and policy-enforced release. Recovery succeeds even when the message carries information the task needs (63.00% against 18.50% for message drop), which redaction-based IREC may lose. IREC does not use evidence-verified claim reconstruction.
- **Against #5 and #6:** different problems, namely benign error rewinding and online rewriting. Cite them to show what post-detection recovery is not.

### Gaps
- Whether #1's audit or gate would catch the cases where IREC's exact cutoff preserves something unsafely. This can only be answered empirically, by reimplementing it.
