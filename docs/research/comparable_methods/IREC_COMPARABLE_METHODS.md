# Agent-rewind already owns IREC's keep rule

IREC's keep rule has already been published as an engineering artifact. Agent-rewind is a UC San Diego CSE 291A technical report (Gao, Chen, Song, Zhang, 2026) with MIT-licensed code. It reuses a step when every recorded read still hashes the same, and it stops invalidation when a rerun step's writes hash the same as before. Exact Merkle-hash equality is its default ([GitHub README](https://github.com/Yitang233/agent-rewind); [engine.py](https://raw.githubusercontent.com/Yitang233/agent-rewind/main/agent_rewind/engine.py)). The idea also goes back further, to RETRO's predicates and shepherded re-execution ([RETRO, OSDI 2010](https://people.csail.mit.edu/nickolai/papers/kim-retro.pdf)) and to build-system early cutoff ([Build Systems à la Carte](https://www.microsoft.com/en-us/research/uploads/prod/2018/03/build-systems-a-la-carte.pdf)). The paper therefore cannot present splice plus byte-identical early cutoff as new. Five claims remain open to IREC, and none of them is the rule itself:

- the intervention is source-level redaction of detector-flagged sources, rather than marking a faulty producer step dirty;
- unsafe preservation is measured against per-(source, event) ground truth, which none of the roughly 20 confirmed comparators reports;
- the evaluation covers 59–70 agents across 7 architectures and 3 providers, against agent-rewind's 24 steps or fewer on one local model;
- IREC is compared head-to-head with both counterfactual leave-one-out attribution and topology-closure restarts;
- the "exposure is not influence" thesis is tested quantitatively.

For the experiments, this report recommends five baselines, all small decision rules over traces the harness already records: agent-rewind's selective policy (exact and canonical), Uyar's descendant-closure revocation, PropGuard's reachable-replay remediation, INFA-Guard's LLM rewrite of infected outputs, and optionally dependency-guided rollback repair on the memory channel. On the group's own unpublished campaign, IREC leads B1/B2 by only 0–2 points on most architectures. An agent-rewind-exact baseline will very likely tie IREC, and the paper should say so up front rather than be caught by a reviewer.

Citation key used throughout:

| Tag | Meaning |
|---|---|
| **[P]** | Confirmed from a primary source: the abstract page, the PDF, the README, or source code read directly. |
| **[S]** | A primary page read through a summarising fetcher. Numbers should be checked against the PDF before they go in the paper. |
| **[snip]** | Seen only in a search-result snippet. Do not cite in the paper until it has been opened. |

## Three families of comparators, and only one decides which past work to keep

The literature from 2025 and 2026 sorts into three families, and they differ on the axis IREC cares about: after detection, does the method decide per output whether earlier work survives?

### Family 1: multi-agent containment defenses

These are GNN-detect-then-remediate systems, and all of them act at agent or agent-round granularity using topology or LLM judgment.

- **G-Safeguard** (ACL 2025) **prunes the outgoing edges of flagged agents** ([arXiv](https://arxiv.org/html/2502.11127v1); [ACL Anthology](https://aclanthology.org/2025.acl-long.359)) [P].
- **INFA-Guard** (arXiv 2601.14667) **replaces attacker agents** and has a GPT-4o guard **rewrite infected agents' replies** to "remove malicious contexts", per agent per dialogue round ([arXiv HTML](https://arxiv.org/html/2601.14667)) [P]. Its EMNLP 2026 listing is [snip].
- **PropGuard** (arXiv 2605.16346, 8 May 2026) is the closest in pipeline shape. An LLM diagnoses agent-round nodes, applies an operation to each zero-in-degree harmful source (instruction suppression, memory sanitization, tool-output regeneration or response regeneration), and then **replays every node reachable from the sources in temporal order** with GPT-4o-mini ([arXiv HTML](https://arxiv.org/html/2605.16346)) [P].

None of them tests whether exposure became influence. Per the text that was read, PropGuard regenerates exposed-but-uninfluenced work rather than keeping it. That is exactly the gap in IREC's thesis, but it is unconfirmed: the last roughly 31k characters of PropGuard's HTML and its Appendix D.2 were not read.

### Family 2: single-agent counterfactual guards

These run counterfactual re-execution, but they gate the next action rather than deciding which past outputs to keep.

- **AgentSentry** (NDSS 2027; arXiv 2602.22724) re-executes at tool-return boundaries with the tool output substituted under a restored snapshot. It records whether the pending proposal survives, purifies the implicated content and resumes. It reports **0% ASR**, **76.10% utility under attack** and a **2.06–5.15% benign false-positive rate** on AgentDojo ([arXiv](https://arxiv.org/abs/2602.22724)) [P, abstract level].
- **AttriGuard** (USENIX Security 2026; arXiv 2603.10749) runs a teacher-forced shadow replay under attenuated observations and judges survival with a **"fuzzy survival criterion"** ([arXiv](https://arxiv.org/abs/2603.10749)) [P, abstract level].

Both are single-agent and online, and neither uses byte equality.

### Family 3: selective recovery for LLM agents

This is IREC's real neighbourhood. Its members decide, after the fact, which recorded work to keep and which to recompute. Every member except agent-rewind decides by exposure, meaning provenance, dependency or taint, with no output-equality cutoff.

- **Uyar's Selective Revocation and Replay** BFS-revokes every persisted descendant of an oracle-selected root ([recover.py](https://raw.githubusercontent.com/aliuyar1234/selective-revocation-replay/main/src/recover.py)) [P].
- **REVISE** (arXiv 2609.00643) intersects structural diffs with field-level read sets and "recomputes or blocks rather than guessing" ([arXiv HTML](https://arxiv.org/html/2609.00643)) [S].
- **ESC-CR** (arXiv 2609.26072) taints every untrusted message when attribution is ambiguous and regenerates from a clean-room allowlist ([arXiv HTML](https://arxiv.org/html/2609.26072)) [S].
- **Execution-State Unlearning** (arXiv 2609.04875) crops the KV cache to the injection point and recomputes the whole suffix ([arXiv](https://arxiv.org/abs/2609.04875)) [P, abstract].
- **Dependency-Guided Rollback Repair** (arXiv 2608.10502) keeps memory candidates that have independent trusted support and replays affected steps ([arXiv](https://arxiv.org/abs/2608.10502)) [P, abstract].

The table below places every confirmed candidate on the axes that matter for comparison.

| Method | Keep/recompute basis | Equality test | Setting | Code | Verified |
|---|---|---|---|---|---|
| **agent-rewind** (Gao et al., UCSD tech report 2026) | reads re-hash equal → reuse; writes re-hash equal → early cutoff | exact Merkle hash (default); optional `canonical` | multi-agent; faults + injection (TAMAS) | MIT, stdlib + numpy | [P] README, engine.py, cutoff.py; report PDF **unread** |
| **Uyar SRR** (Zenodo 2026) | descendant closure of root | none | single agent, persisted memory | public, no repo license (Zenodo CC BY 4.0) | [P] code |
| **PropGuard** (arXiv 2605.16346) | graph reachability from diagnosed sources | none (regenerate) | MAS, chain/tree/star/random | none linked | [P] partial; tail **unread** |
| **INFA-Guard** (arXiv 2601.14667) | GNN flags; LLM rewrite of infected replies | LLM judgment | MAS, per round | github.com/yjzscode/INFA-Guard | [P] |
| **G-Safeguard** (ACL 2025) | prune flagged agents' outgoing edges | n/a | MAS | github.com/wslong20/G-safeguard | [P] |
| **REVISE** (arXiv 2609.00643) | Δ ∩ field-level read sets → descendants | none described | benign revisions, DAG | anonymized artifact only | [S] |
| **ESC-CR** (arXiv 2609.26072) | taint + evidence verification, clean-room regen | none | 2-role MAS (planner→coder) | none | [S] |
| **Rollback Repair** (arXiv 2608.10502) | dependency graph + independent trusted support | not stated | single agent, memory | github.com/xiaoqi-7/memory-rollback | [P] abstract |
| **Exec-State Unlearning** (arXiv 2609.04875) | recompute entire suffix after injection point | behavioural tests | single agent, revocation | none | [P] abstract |
| **AgentSentry** (NDSS 2027) | counterfactual re-exec at tool boundary | action survival | single agent, IPI, online | none | [P] abstract |
| **AttriGuard** (USENIX Sec 2026) | shadow replay per tool call | fuzzy survival | single agent, IPI, online | none | [P] abstract |
| **AgentRewind** (Zhuang et al., arXiv 2608.14380) | agent-chosen rewind; regenerate suffix | none | single agent, benign errors | linked, not inspected | [S] |
| **RecoverAgent** (Findings EMNLP 2026) | online rewrite before tool call | LLM judge | single agent, IPI | none found | [P] PDF |

Two items are easily confused. "AgentRewind" (arXiv 2608.14380, Zhuang, Chen, Duan, Zheng, Li, Zhang) is **unrelated to agent-rewind** apart from the name ([arXiv HTML](https://arxiv.org/html/2608.14380)) [S]. Spell out both in the paper.

## Agent-rewind matches IREC's rule; the distinct contribution lies elsewhere

Agent-rewind's engine docstring states the rule: "A step of the prior run is reused when it is not dirty, its code is unchanged and every recorded read still hashes the same in the store being rebuilt; otherwise it is rerun." The code checks `all(cutoff.hash(store, branch, p) == h for p, h in old.reads)` ([engine.py](https://raw.githubusercontent.com/Yitang233/agent-rewind/main/agent_rewind/engine.py)) [P, source].

Early cutoff is on by default. After a dirty step reruns, only writes whose hash changed spread invalidation to later readers ([engine.py](https://raw.githubusercontent.com/Yitang233/agent-rewind/main/agent_rewind/engine.py)) [P, source]. The default equality tier is an exact Merkle hash of the raw JSON. A second tier, `canonical`, sorts keys, collapses whitespace, case-folds strings and rounds floats. Its own docstring warns that "a canonical match that is not a true match is a false cutoff" ([cutoff.py](https://raw.githubusercontent.com/Yitang233/agent-rewind/main/agent_rewind/cutoff.py)) [P, source].

The mapping onto IREC is direct. "Reads still verify" is IREC's splice (the recomposed prompt is byte-identical). "Rerun writes hash equal" is IREC's early cutoff (the re-executed reply is byte-identical).

Agent-rewind is stronger than IREC on four engineering axes:

- **Read precision.** Reads are tracked at four depths (agent, step, artifact, field) over a versioned namespace tree, so a step can be reused even when an unrelated field of its input changed. IREC would re-execute in that case.
- **Side effects.** Effects are reconciled by intent, with compensation for compensable effects and an outbox for irreversible ones.
- **Speculative replay** cuts decode cost.
- **A trust/release gate** holds **0/30 fault cells with unauthorized actions**, against 5 without it ([README](https://github.com/Yitang233/agent-rewind)) [P].

Its own README also reports where it falls short. Trust-aware audits catch 8/15 fault cells against 15/15 for always-verify, the gate recovers only 2/5 in the injection scenario, and code repair reaches 9/10 against 10/10 for restart ([README](https://github.com/Yitang233/agent-rewind)) [P].

### What remains distinct for IREC

Each of the following claims rests on the notes, not on assumption.

**1. The intervention differs.** Agent-rewind's recovery methods "are told which result is faulty", and its policies only decide which steps start dirty ([README](https://github.com/Yitang233/agent-rewind)) [P]. IREC instead redacts detector-flagged *sources* from every prompt that contained them and lets the recomposed prompts determine what reruns. This is a modest distinction: at message granularity, dirtying the first reader of a source and redacting the source converge. Present it as a difference in where the intervention is applied, not as a new algorithm.

**2. The measurement differs.** None of the comparators reports unsafe preservation against per-(source, event) ground truth. Their nearest metrics are listed below; all of them measure end-task safety or self-described error categories, not per-output keep/discard correctness.

| Method | Nearest metric | Source | Tag |
|---|---|---|---|
| agent-rewind | "false cutoffs" (canonical tier only) and unauthorized-action counts | [README](https://github.com/Yitang233/agent-rewind) | [P] |
| PropGuard | source-recovery recall/F1, plus agent-level ASR and MDSR | [arXiv HTML](https://arxiv.org/html/2605.16346) | [P] |
| INFA-Guard | ASR and MDSR at round 3 | [arXiv HTML](https://arxiv.org/html/2601.14667) | [P] |
| REVISE | "zero stale outputs and zero stale effects" across 15,939 executions | [arXiv HTML](https://arxiv.org/html/2609.00643) | [S] |
| Rollback Repair | "all benign memories preserved" | [arXiv](https://arxiv.org/abs/2608.10502) | [P] |

**3. The scale differs.** Agent-rewind's workloads are 14, 24, 5 and 6 steps, run on Qwen2.5-7B-Instruct on one laptop ([README](https://github.com/Yitang233/agent-rewind)) [P]. The group's harness runs 59–70 agents across 7 architectures, mixing local llama3 8B, Gemini and NVIDIA-hosted models.

**4. The comparison set differs.** No comparator puts an exact-replay rule head-to-head with a leave-one-out counterfactual attributor (CausalLine) and with topology-closure restarts (B1/B2) under the same ground truth.

### Discrepancies to resolve before quoting agent-rewind

The group's existing inventory (`docs/research/RELATED_WORK_AND_SOURCES.md`) records agent-rewind's W2 result as **5.0** steps rerun and its speculative-replay check as **74/74** matches. The README fetched on 2026-12-13 says **4.7/24** steps rerun (against 12.2 for rollback and 22.5 for restart) and **81/81** text-identical replayed calls ([README](https://github.com/Yitang233/agent-rewind)) [P]. The repo was last pushed on 2026-12-05 ([GitHub API](https://api.github.com/repos/Yitang233/agent-rewind)) [P], so the README changed between the two reads. Quote numbers from `report/phase2.pdf`, which nobody has read yet, and cite the commit hash.

## Five baselines that fit the harness in under a week

The harness already provides B0 (full restart), B1 and B2 (scope-based partial restarts, where B2 is agent-level topology closure) and CausalLine (counterfactual attribution). The gaps are a published *selective-replay* competitor, a published *event-level exposure closure*, and a published *similarity-repair* foil.

All five baselines below are reimplementations of decision rules over existing event traces, not ports of the original code. The paper must say this. The effort estimates are inferences from the notes.

| Rank | Baseline | Published anchor | Rule to implement | Trace fields required | Effort | Expected outcome & why it matters |
|---|---|---|---|---|---|---|
| 1 | **AR-exact** and **AR-canonical** | agent-rewind `selective` ([engine.py](https://raw.githubusercontent.com/Yitang233/agent-rewind/main/agent_rewind/engine.py); [cutoff.py](https://raw.githubusercontent.com/Yitang233/agent-rewind/main/agent_rewind/cutoff.py)) | Seed dirty = events whose prompts contain a flagged source. Reuse an event if not dirty and every read hash matches. On rerun, propagate only writes whose hash changed. Canonical variant: hash after key sort, whitespace collapse, case-fold and float rounding | per-event read set as (upstream event/source id, content hash); per-event write/output hash; prompt-template version (agent-rewind's "code unchanged") | 1–2 days | AR-exact will likely **tie IREC** at message granularity. That is the honest result to report. AR-canonical is the valuable ablation: the per-pair ground truth can count its false cutoffs as **unsafe preservations**, which agent-rewind could only name. |
| 2 | **Descendant closure** (event-level) | Uyar SRR ([recover.py](https://raw.githubusercontent.com/aliuyar1234/selective-revocation-replay/main/src/recover.py)) | BFS over dependency edges from the flagged sources; invalidate and recompute every descendant; no cutoff. Root selection is oracle-driven in the original, which matches the oracle detector | source→first-reader edges; event `parent`/`derived_from` edges | ~0.5 day | Zero unsafe by construction, and work preserved somewhere between B2 and IREC. It turns the exposure strawman into **citable prior work**. Note the generalisation beyond memory-write events. |
| 3 | **Reachable replay** | PropGuard remediation ([arXiv HTML](https://arxiv.org/html/2605.16346)) | Regenerate each flagged source node, then replay every node reachable from it, in temporal order, at agent-round granularity | as above, plus agent-round grouping and timestamps | 0.5–1 day (shares code with #2) | The strongest *published MAS* version of "discard everything downstream". Report it as PropGuard's remediation policy *without* its trained diagnoser, because the detector is an oracle. **Blocked on verification** of whether PropGuard spares benign reachable nodes. If it does, the rule changes. |
| 4 | **LLM rewrite of infected outputs** | INFA-Guard ([arXiv HTML](https://arxiv.org/html/2601.14667)) | For every output reachable from a flagged source, ask a guard LLM to "remove malicious contexts" and keep the rewrite; replace the attacker agent's outputs | reachable set (from #2); output text; an extra LLM call per reachable output | 1–2 days plus token budget | The similarity-repair foil. It should show **non-zero unsafe preservation**, which makes IREC's exact-equality argument concrete. Scoring caveat: a rewrite can strip the canary token without removing the influence, so canary-based ground truth may under-count. Score it in scripted mode first. |
| 5 (optional) | **Dependency-guided rollback repair** | arXiv 2608.10502 ([arXiv](https://arxiv.org/abs/2608.10502); [code](https://github.com/xiaoqi-7/memory-rollback)) | Memory channel only: deactivate flagged memory; keep downstream candidates that have independent trusted support; replay answer-relevant affected steps | memory read/write events, plus a per-event "independent trusted support" annotation the harness does not yet have | 2–3 days | Has public code and a benign-preservation metric. It covers only the poisoned-memory slice and needs a support oracle, so run it only if time allows. |

Three candidates should not be built:

- **G-Safeguard edge pruning** is a forward defense. It also discards the flagged agent's benign outputs, so it is dominated by B1. Cite it instead.
- **REVISE** collapses to the descendant closure (#2) unless the harness logs field-level reads. It also has a benign-revision threat model, so it belongs in related work as structural prior art.
- **ESC-CR, AgentRewind, RecoverAgent, AgentSentry and AttriGuard** solve different problems: code-generation release checking, benign rewinding, online rewriting, and online single-agent gating.

Before estimating rank 1 precisely, check whether the trace stores per-event read sets with content hashes. `src/common/content.py` already content-addresses text as `"c" + sha256(text)[:16]`. That suggests hashed reads can be derived cheaply, but this was not checked against the trace schema.

### The group's own results raise the stakes

These are the group's own **unpublished** results from campaign run `20261211T075604Z-b4537e6d`, 315/315 recovery units.

| Method | Unsafe | Recall | Escapes | Work preserved | Tokens |
|---|---|---|---|---|---|
| B0 | 0/771 | 771/771 | 0 | 54.7% | 1.11M |
| B1 | 0/771 | 771/771 | 0 | 78.2% | 428k |
| B2 | 0/771 | 771/771 | 0 | 78.6% | 432k |
| CausalLine | 0/771 | 771/771 | 0 | 56.7% | 1.96M |
| IREC | 0/771 | 771/771 | 0 | **80.3%** | **335k** |

IREC's lead over B1/B2 is **0–2 points** on most architectures, **+4–6 on D** and **+7 on E**. Four caveats limit what these numbers show:

- The payload landed in only **43/63** placements, and in **2/9 on D**. Placements where the model ignored the payload have nothing to preserve unsafely.
- Task success is **0/63** for every method, because the original runs fail the task check.
- CausalLine escalated twice in every placement, probably a task-check artifact (unconfirmed). This depresses its work-preserved figure.
- **429 provider fallbacks** were recorded.

So the "IREC beats counterfactual attribution" result is currently confounded, and the "IREC beats topology" result is small. Adding AR-exact will probably absorb most of IREC's margin. Adding descendant closure and reachable replay will show where exposure-based published methods sit.

## Draft related-work paragraphs

These paragraphs use only confirmed or summary-confirmed sources. The classical citations come from the group's verified inventory. Adapt them freely.

**Intrusion recovery and incremental computation.** Selective re-execution after compromise has a long history in systems. Taser taints processes from a detected intrusion and selectively replays legitimate operations, but its dependency-based taint over-approximates ([Taser, SOSP 2005](https://www.eecg.utoronto.ca/~ashvin/publications/sosp-2005.pdf)). RETRO records an action history graph, re-executes the dependents of an attack action, and skips or halts re-execution once inputs or state match the original ([RETRO, OSDI 2010](https://people.csail.mit.edu/nickolai/papers/kim-retro.pdf)). WARP and AIRE extend this to web applications and to interconnected services ([WARP](https://dspace.mit.edu/handle/1721.1/73667); [AIRE](https://dspace.mit.edu/handle/1721.1/91473)). Build systems formalise the same idea as verifying traces and *early cutoff*: an unchanged rebuilt output stops propagation ([Mokhov et al.](https://www.microsoft.com/en-us/research/uploads/prod/2018/03/build-systems-a-la-carte.pdf)). IREC carries this tradition to LLM agents, where the main obstacle is that re-execution is not deterministic.

**Containment in multi-agent LLM systems.** A recent line of work detects malicious agents on the communication graph and then remediates by topology. G-Safeguard prunes flagged agents' outgoing edges ([Wang et al., ACL 2025](https://aclanthology.org/2025.acl-long.359)). INFA-Guard separates attackers from infected agents, replaces the former and rewrites the latter's replies with an LLM ([Zhou et al.](https://arxiv.org/html/2601.14667)). PropGuard diagnoses source nodes, corrects them, and replays the reachable downstream interactions in temporal order ([Yan et al.](https://arxiv.org/html/2605.16346)). These systems report agent-level attack success and task-level defense success. They decide what to discard by reachability or LLM judgment at agent-round granularity and do not test whether an exposed output was influenced. We adopt their reachable-replay and rewrite policies as baselines and score them per (source, event).

**Counterfactual guards for single agents.** AgentSentry re-executes at tool-return boundaries with the tool output substituted, purifies mediator-sensitive content and resumes ([Zhang et al., NDSS 2027](https://arxiv.org/abs/2602.22724)). AttriGuard attributes each tool call through shadow replay under attenuated observations with a fuzzy survival criterion ([He et al., USENIX Security 2026](https://arxiv.org/abs/2603.10749)). Both use counterfactual re-execution to gate the *next* action of one agent online. IREC uses it to decide which *past* outputs of many agents survive, and it keeps an output only on byte equality.

**Selective recovery for LLM agents.** The closest work is agent-rewind ([Gao et al., tech. report 2026](https://github.com/Yitang233/agent-rewind)). It records hashed reads over a namespace tree, reuses steps whose reads still verify, and applies early cutoff on unchanged write hashes, exact by default. IREC's keep rule is equivalent at message granularity, and we evaluate an agent-rewind-style baseline directly. Other systems decide by provenance alone:

- Selective Revocation and Replay revokes every persisted descendant of a suspicious root in a single memory-augmented agent ([Uyar 2026](https://zenodo.org/records/18967061)).
- Dependency-guided rollback repair keeps memory with independent trusted support ([Wang et al.](https://arxiv.org/abs/2608.10502)).
- Execution-state unlearning recomputes the entire suffix after an injection point ([Yao et al.](https://arxiv.org/abs/2609.04875)).
- REVISE intersects revision diffs with field-level read sets for benign user revisions ([Qi et al.](https://arxiv.org/abs/2609.00643)).
- Clean-room regeneration under tainted inter-agent messages (ESC-CR) taints all visible untrusted messages when attribution is ambiguous ([Xu et al.](https://arxiv.org/abs/2609.26072)).

None of these reports how often a kept output was in fact contaminated.

**Transactions and side effects.** Atomix makes tool use transactional with progress-aware commit and compensation ([Mohammadi et al.](https://arxiv.org/abs/2602.14849)). ACRFence shows that a restored agent can regenerate a slightly different, irreversible tool call ([Zheng et al.](https://arxiv.org/abs/2603.20625)). Framework time travel in LangGraph re-runs every node after a checkpoint ([LangGraph docs](https://docs.langchain.com/oss/javascript/langgraph/use-time-travel.md)). IREC does not model external side effects. We treat these systems as complementary and list side effects as a limitation.

## Conclusion

The novelty claim has to move from mechanism to evidence. Splice plus exact early cutoff is a 2010s systems idea that agent-rewind has already transplanted to multi-agent LLM workflows. What nobody has shown is the following:

- under per-(source, event) ground truth, at 59–70 agents and across three providers, an exact-replay rule preserves as much or more work than both counterfactual attribution and topology restarts, with zero unsafe preservations;
- relaxing the equality (agent-rewind's own `canonical` tier, or INFA-Guard-style rewriting) produces measurable unsafe preservations.

That second experiment is the most valuable thing the group can add in the time left. It turns agent-rewind's self-described "false cutoff" into a measured safety cost, and it gives the "exposure is not influence" thesis a quantitative opponent rather than a strawman.

A defensible novelty statement reads: *"IREC's keep rule is not new: it is the verifying-trace and early-cutoff rule of build systems and RETRO, and agent-rewind independently applies it to multi-agent LLM workflows. Our contribution is (i) driving it by source-level redaction of detector-flagged sources, (ii) the first evaluation that scores recovery per (source, event) against ground truth for unsafe preservation and recall, (iii) at 59–70 agents across seven architectures and three providers, and (iv) a head-to-head comparison against leave-one-out counterfactual attribution, topology-closure restarts and published exposure-closure, reachable-replay and LLM-rewrite policies."* Claim (iv) holds only once baselines 1–4 are run.

These items must be verified before submission:

- **PropGuard's full text**, on whether benign reachable nodes are exempted from replay. If they are, the Family 1 gap narrows.
- **Agent-rewind's `report/phase2.pdf`**: its soundness claims, its false-cutoff counts, the TAMAS "Byzantine agent" mapping, and the 4.7 vs 5.0 and 81/81 vs 74/74 number drift.
- **ESC-CR's v1 date.** The page shows 2 Aug 2026, which contradicts the 2609 prefix. Cite the ID only.
- **INFA-Guard's final-version headline numbers**, which differ between versions, and its EMNLP 2026 listing.
- **The exact survival criteria in AgentSentry and AttriGuard.**
- **Whether REVISE's closure stops at a recomputed but unchanged node.** If it does, REVISE also has early cutoff.
- **The equality rule in Execution Lineage** ([arXiv 2605.06365](https://arxiv.org/abs/2605.06365)).
- **Snippet-only items** that must be opened before citing: the SoK "path closure and recovery" wording ([arXiv 2609.00595](https://arxiv.org/abs/2609.00595)), "Influence Is Not Authority" ([arXiv 2608.29942](https://arxiv.org/pdf/2608.29942)), and "Request Order Matters" on KV-cache reuse changing answers ([arXiv 2610.05833](https://arxiv.org/pdf/2610.05833)). The last two are useful for the limitations section.

Finally, Execution-State Unlearning reports that a source-redaction baseline still acts on the revoked preference in **80% of episodes** ([arXiv](https://arxiv.org/abs/2609.04875)) [P, abstract]. That is redaction *without* re-execution. The paper should cite it and explain that IREC re-executes after redaction precisely because deleting a source alone does not remove its effects.
