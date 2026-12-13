# New (2025–2026) recovery, rollback and selective re-execution work for LLM agents, beyond the known list

Scope note: today is 2026-12-13. "Confirmed" means the arXiv abstract page was fetched and the title, authors, date and abstract claims were read. "Snippet only" means the item appeared in search results only and its details are unverified. Almost everything here is an unreviewed arXiv preprint unless a venue is named. No newer versions of the already-known items (agent-rewind/Gao, Uyar SRR, REVISE, ESC-CR, AgentRewind, RecoverAgent, etc.) were found, except one third-party GitHub reimplementation of SRR (noted below).

## Q1. Which papers and systems exist, and which are confirmed?

### Takeaway
Four new, confirmed preprints sit closest to IREC: execution-state unlearning by provenance-guided selective replay (2609.04875), dependency-guided rollback repair for poisoned agent memory (2608.10502), AgentSentry (NDSS 2027), which does counterfactual re-execution and then resumes from a purified state, and execution lineage, a DAG with identity-based replay (2605.06365). A second group covers transactions, compensation and checkpoint-restore hazards: Atomix, ACRFence, SagaLLM, STRATUS and Cordon. A third covers framework time travel and durable execution (LangGraph, Temporal) and agent caching. None of them combines all three of IREC's features: counterfactual redaction of flagged sources, a byte-identical keep test (splice or early cutoff), and multi-agent propagation.

### Cited Findings

**Group A: closest to IREC (recovery after contamination by selective replay). All confirmed.**

- **Forgetting Without Restarting: Execution-State Unlearning for Stateful LLM Agents.** Yao, Wei, Huang, Qian, Chen, Lu, Wu, He. arXiv 2609.04875, 4 Sep 2026, cs.CR, no venue listed.
  - Mechanism: "Provenance-Guided Selective Replay". A provenance graph locates the injection point, the KV cache is cropped back to that checkpoint, and a sanitized replay regenerates the post-target suffix. The paper claims exact unlearning needs at least T−τ+1 recomputed transitions.
  - Keep vs recompute: keeps the pre-target prefix and recomputes the entire suffix, which is position-based provenance. There is no per-output check that a later output was unchanged.
  - Evaluation: single agent, three agent suites, nine baselines, three model families (Llama-3.1-8B, Qwen2.5-7B, Mistral-7B per the search snippet). Selective replay matches a full reset while recomputing up to 9x fewer tokens. A "source redaction" baseline still acts on the revoked preference in 80% of episodes.
  - Threat model: forget/revocation requests, not an adversary. No code link on the page.
  - [arXiv abs](https://arxiv.org/abs/2609.04875)
- **From Faulty Memories to Corrected Actions: Dependency-Guided Rollback Repair for Memory-Augmented Agents.** Yiqi Wang, Caili Yu, Jiaqi Zhang, Yiqun Duan, Mingkai Zheng, Zhangkai Wu, Kaize Shi, Taotao Cai. arXiv 2608.10502, v1 11 Aug 2026, v2 22 Oct 2026, cs.AI, no venue listed.
  - Mechanism: builds a typed memory-to-action graph from runtime provenance and traces downstream dependencies. Candidates with independent trusted support are kept, unsupported memory is deactivated, and only answer-relevant affected steps are replayed. Faulty memories (poisoned, stale or misattributed) are assumed to be already diagnosed.
  - Keep vs recompute: dependency- and support-based, not counterfactual output comparison.
  - Evaluation: single agent. A 150-case controlled benchmark across 3 tool domains and 4 failure types, plus a 50-case stress test adapted from LongMemEval-V2.
    - Controlled benchmark: 85.3% immediate recovery vs 77.3% for the strongest baseline (LLM-judge repair). All benign memories are preserved, with 41.8% fewer LLM calls, but recurrence is higher (26.6% vs 12.1%).
    - Adapted subset: 68.0% recovery vs 54.0%.
  - Code: github.com/xiaoqi-7/memory-rollback
  - [arXiv abs](https://arxiv.org/abs/2608.10502)
- **AgentSentry: Mitigating Indirect Prompt Injection in LLM Agents via Temporal Causal Diagnostics and Context Purification.** Tian Zhang, Yiwei Xu, Juan Wang, Keyan Guo, Xiaoyang Xu, Bowen Xiao, Quanlong Guan, Jinlin Fan, Jiawei Liu, Zhiquan Liu, Hongxin Hu. arXiv 2602.22724, v1 26 Feb 2026, v2 27 Oct 2026. Accepted at NDSS 2027.
  - Mechanism: at each tool-return boundary, the step is re-executed under a restored snapshot with the tool output (the "mediator") substituted, to see whether the pending action survives. If the action depends on the mediator, the implicated content is purified, task-relevant evidence is kept, and execution "resumes from the sanitized state".
  - A replay cache lets a tool response be replayed verbatim or swapped for a sanitized variant (search snippet).
  - Evaluation: AgentDojo, 4 suites, 3 attack families, 3 black-box LLMs. ASR 0% in the evaluated cases, utility under attack 76.10% average (+1.84 to 7.60 points over the strongest baseline), benign false positive rate 2.06–5.15%.
  - Single agent per the abstract. No code link.
  - [arXiv abs](https://arxiv.org/abs/2602.22724)
- **From Agent Loops to Deterministic Graphs: Execution Lineage for Reproducible AI-Native Work.** Josh Rosen, Seth Rosen. arXiv 2605.06365, 7 May 2026, cs.AI/cs.MA/cs.SE.
  - Mechanism: work is a DAG of artifact-producing computations with "identity-based replay". Per the search snippet, only descendants whose execution identities depend on a changed artifact are recomputed, which is build-system invalidation.
  - Evaluation: two policy-memo update tasks. DAG replay preserved the final memo exactly with zero churn on an unrelated-branch update. Only DAG replay achieved perfect upstream preservation and downstream propagation on an intermediate edit.
  - The abstract does not describe the invalidation equality rule or an early cutoff. The threat model is revision, not attack. No code link.
  - [arXiv abs](https://arxiv.org/abs/2605.06365)
- **The Log is the Agent: Event-Sourced Reactive Graphs for Auditable, Forkable Agentic Systems (ActiveGraph).** Yohei Nakajima. arXiv 2605.21997, 21 May 2026.
  - Mechanism: an append-only event log is the source of truth. It supports deterministic replay under a "determinism contract", forks at any event without re-executing the shared prefix, and lineage tracing. Components coordinate only through the shared graph (cs.MA).
  - Per the search snippet, LLM and tool responses are served from the log when a request hash matches, and strict replay flags the first diverging event.
  - Apache-2.0 code is claimed, but no URL appears on the abs page. No threat model.
  - [arXiv abs](https://arxiv.org/abs/2605.21997)
- **Sink-Scoped Control and Recovery for LLM Agents under Indirect Prompt Injection.** Geonwoo Kim, Taehyeon Yun, Dongho Kim, Yuji Lim, Moohong Min. arXiv 2612.15592, 7 Dec 2026. Accepted at ACM SAC 2027.
  - Mechanism: checks authority-bearing tool arguments and recovers rejected values by trusted-reference resolution or candidate state matching. No judge LLM is used.
  - Evaluation: ScopeBench. With supplied trusted mappings, recovery reached 100% clean and attacked utility with 0% unsafe execution. Blocking-only policies eliminated task completion.
  - Single agent. Recovery is at the level of tool-call arguments, not workflow re-execution.
  - [arXiv abs](https://arxiv.org/abs/2612.15592)

**Group B: transactions, compensation and checkpoint-restore for agent side effects.**

- **Atomix: Timely, Transactional Tool Use for Reliable Agentic Workflows** (confirmed). Mohammadi, Potamitis, Klein, Arora, Bindschaedler. arXiv 2602.14849, v1 16 Feb 2026, v2 29 May 2026.
  - Mechanism: "progress-aware transactions". Reads and effects are recorded, a transaction commits only after per-resource frontiers are complete, and on abort unreleased effects are suppressed and reversible externalized effects are compensated.
  - Fault and concurrency model, multi-agent/speculative branches. Metrics: clean recovery under injected faults, isolation, leak prevention, overhead.
  - Per the search snippet, saga compensation leaks in most of its abort scenarios.
  - [arXiv abs](https://arxiv.org/abs/2602.14849)
- **ACRFence: Preventing Semantic Rollback Attacks in Agent Checkpoint-Restore** (confirmed). Yusheng Zheng, Yiwei Yang, Wei Zhang, Andi Quinn. arXiv 2603.20625, 21 Mar 2026, CoDAIM workshop 2026.
  - The threat: after a restore, an LLM regenerates a slightly different tool call that the server treats as new. The paper calls this "Action Replay" and "Authority Resurrection".
  - The fix records irreversible tool effects and enforces replay-or-fork on restore. Only a proof-of-concept of the attacks is reported in the abstract.
  - [arXiv abs](https://arxiv.org/abs/2603.20625)
- **SagaLLM** (arXiv 2503.11951, 2025; snippet only). Applies the Saga pattern to multi-agent LLM planning: compensating actions are synthesized at workflow construction and run in reverse on failure. The venue was not verified here. [search snippet via POLAR PDF](https://arxiv.org/pdf/2610.08082)
- **STRATUS** (arXiv 2506.02009, 2025; snippet only). A multi-agent cloud SRE system that runs mitigations as transactions and reverts them through an Undo Agent if they do not improve state. The venue was not verified here. [search snippet via POLAR PDF](https://arxiv.org/pdf/2610.08082)
- **Cordon: Semantic Transactions for Tool-Using LLM Agents** (arXiv 2606.17573; snippet only). Buffers irreversible effects at the tool-dispatch boundary and validates the task before release. [arXiv PDF](https://arxiv.org/pdf/2606.17573)
- **Web agent rollback** (arXiv 2504.11788, Apr 2025; snippet only). Gives a web-navigation agent an explicit way to roll back to an earlier point in its trajectory to escape erroneous states. The title was not confirmed. [arXiv PDF](https://www.arxiv.org/pdf/2504.11788v1)
- **Snippet-only 2026 preprints, not fetched:**
  - "Can You Undo It? Reversibility Classes for AI Agent Actions" ([2611.22075](https://arxiv.org/pdf/2611.22075))
  - "Safe to Resume? Breaking Execution Continuity of Agent Execution via Rollback" ([2608.29381](https://arxiv.org/pdf/2608.29381))
  - "Agent Recovery Gone Wrong: Measuring Harm Beyond Duplicate Calls" ([2611.31554](https://arxiv.org/pdf/2611.31554))
  - "The Detour Is the Danger: Workflow Security Downgrades in LLM Agent Recovery" ([2611.33605](https://arxiv.org/pdf/2611.33605))
  - "Tracking State Footprints: How Agents Can Transact" ([2610.03140](https://arxiv.org/pdf/2610.03140))
  - "DeepRewind: Predicting and Repairing Premature Commitments in Deep Research Agents" ([2609.36344](https://arxiv.org/pdf/2609.36344))
  - "TRAP: Tool-result Replay Attack" ([2610.16333](https://arxiv.org/pdf/2610.16333))

**Group C: memory-poisoning recovery (snippet only).**

- **memorywire** ([2606.01138](https://arxiv.org/pdf/2606.01138)). The snippet reports that, on a store seeded with 30 adversarial entries, purging by recorded untrusted source was the strongest of 7 recovery procedures (RC 0.64). Content-anomaly detectors scored near the do-nothing baseline (RC 0.036).
- **MemAudit** ([2605.23723](https://arxiv.org/pdf/2605.23723)). Post-hoc auditing of poisoned memory via causal attribution. Per the snippet, it breaks down at high contamination.
- **GitHub dan0nchik/memlineage-provenance-loss** ([repo](https://github.com/dan0nchik/memlineage-provenance-loss)). A third-party reimplementation of MemLineage plus Uyar's SRR. Per the snippet, the agent re-persists the revoked malicious rule during consolidation in 11 of 16 histories, and "given the same complete history, our selective recovery and SRR are indistinguishable".

**Group D: framework time travel, durable execution and caching.**

- **LangGraph time travel** ([docs](https://docs.langchain.com/oss/javascript/langgraph/use-time-travel.md)).
  - Replay re-runs from a prior checkpoint, and fork calls `update_state` on a checkpoint and continues.
  - Checkpoints exist only at super-step boundaries.
  - Nodes after the checkpoint re-run, including LLM calls, so results may differ. There is no dependency-scoped or early-cutoff reuse.
- **Temporal LangGraph plugin** ([blog](https://temporal.io/blog/temporal-langgraph-plugin-durable-execution)). The graph runs as a Temporal Workflow and nodes as Activities, with retry and resume from durable state, aimed at crash and fault tolerance. The search returned nothing on DBOS or Restate agent integrations.
- **Agentic Plan Caching** ([2506.14852](https://arxiv.org/pdf/2506.14852); NeurIPS 2025 per the snippet). Reuses plan templates across similar tasks, with about 46–50% cost reduction (v1 and v2 numbers differ).
- **GenCache** ([2511.17565](https://arxiv.org/pdf/2511.17565v1); snippet).
- **SemanticALLI** ([2601.16286](https://arxiv.org/pdf/2601.16286v2); snippet). Caches intermediate pipeline checkpoints.
- **KVFlow** ([2507.07400](https://www.arxiv.org/pdf/2507.07400)) and **Prompt Choreography** ([2512.23049](https://arxiv.org/pdf/2512.23049)). KV-cache reuse in multi-call workflows.
- **"Request Order Matters"** ([2610.05833](https://arxiv.org/pdf/2610.05833); snippet). Reports that selective KV-cache reuse can change answers for an unchanged prompt. This bears directly on IREC's byte-identical assumption.

**Group E: counterfactual methodology.**

- **"Attributing Agent Failures to Their History Needs an Executed Counterfactual: Toward a Reporting Standard"** ([2611.05650](https://arxiv.org/pdf/2611.05650); snippet only). Argues that influence claims must be checked by altering the history and re-running. It warns that regenerating whole trajectories lets the pre-injection prefix drift.

### Inferences
- The method closest to IREC's thesis is AgentSentry. It decides influence by counterfactual re-execution with the source substituted and then continues from purified state. However, it is single-agent and online (prevention plus continuation), and it judges whether a pending action "survives" rather than testing for a byte-identical output. It is the strongest candidate for a related-work contrast and a possible baseline on the prompt-injection side.
- 2609.04875 and 2608.10502 are the closest "recovery after the fact" papers. Both decide what to keep from provenance or dependency (exposure-style), not from output change. IREC's early cutoff (keep if the re-executed reply is byte-identical) is the distinguishing feature against both.
  - 2609.04875's finding that source redaction alone still leaks behavior in 80% of episodes is a direct challenge to redaction-based approaches. IREC answers it by re-executing after redaction rather than just deleting.
  - 2608.10502 has public code, a "benign memories preserved" metric analogous to work_preserved, and an LLM-judge baseline. It is the most practical candidate for a direct experimental baseline, but only in the memory-poisoning setting.
- 2605.06365 (execution lineage) is the build-system analogue for agents, under a revision threat model. Related work only.
- Transactional and compensation work (Atomix, ACRFence, SagaLLM, STRATUS, Cordon) addresses external side effects, which IREC does not handle. These papers belong in IREC's limitations and related-work sections, not as baselines. ACRFence's observation that re-executed LLM calls differ slightly is the same non-determinism that limits IREC's early cutoff.
- LangGraph time travel and Temporal are full-suffix re-execution, which is the "recompute everything downstream" baseline IREC improves on.

### Gaps
- Full texts of 2609.04875, 2608.10502, 2605.06365 and AgentSentry were not read. Their exact equality criteria were not established, and nor was whether any of them has an output-unchanged early-cutoff rule.
- The Group B "snippet only" and Group C items were not fetched. Their authors, venues and numbers are unverified.
- SagaLLM's and STRATUS's venues were not verified.
- DBOS and Restate agent integrations: the search returned nothing.

## Q2. How comparable is each to IREC? Rejected near-misses

### Takeaway
On a strict reading, only AgentSentry and 2608.10502 are candidate experimental baselines, each in a narrower setting: single-agent IPI online, and single-agent memory repair. 2609.04875, 2605.06365, ActiveGraph, Atomix, ACRFence, SagaLLM, STRATUS and LangGraph/Temporal are related work only.

### Cited Findings
| Work | Keep/recompute rule | Equality | Threat | Multi-agent | Comparability |
|---|---|---|---|---|---|
| AgentSentry ([abs](https://arxiv.org/abs/2602.22724)) | counterfactual re-exec with tool output substituted; resume from purified state | action-survival (not byte) | IPI attack | no (per abstract) | candidate baseline / strong related work |
| Dependency-Guided Rollback Repair ([abs](https://arxiv.org/abs/2608.10502)) | dependency graph + independent trusted support; replay affected steps | not stated | poisoned/stale memory | no | candidate baseline (memory setting); code public |
| Execution-State Unlearning ([abs](https://arxiv.org/abs/2609.04875)) | provenance locates injection; recompute whole suffix | behavioural tests | forget request | no | related work (exposure-style suffix replay) |
| Execution Lineage ([abs](https://arxiv.org/abs/2605.06365)) | identity-based DAG invalidation | identity (details unread) | revision | unclear | related work (build-system analogue) |
| ActiveGraph ([abs](https://arxiv.org/abs/2605.21997)) | event-log replay / fork | request-hash match (snippet) | none | yes (shared graph) | related work (infrastructure) |
| Sink-Scoped Recovery ([abs](https://arxiv.org/abs/2612.15592)) | repair rejected tool arguments | n/a | IPI | no | related work |
| Atomix ([abs](https://arxiv.org/abs/2602.14849)) | transactions + compensation | n/a | faults/concurrency | yes | related work (side effects) |
| ACRFence ([abs](https://arxiv.org/abs/2603.20625)) | record effects, replay-or-fork | n/a | restore hazards | n/a | related work / limitation |
| LangGraph time travel ([docs](https://docs.langchain.com/oss/javascript/langgraph/use-time-travel.md)) | re-run all nodes after checkpoint | none | none | graph | equals a full-suffix baseline |

Rejected near-misses (one line each):
- Learning to Undo ([2510.14503](https://arxiv.org/abs/2510.14503)): RL rollback operator, not LLM agents.
- Agentic Plan Caching, GenCache, SemanticALLI, KVFlow, Prompt Choreography: cost and latency caching across tasks or calls, with no contamination or invalidation semantics.
- ResonAct ([2609.34701](https://arxiv.org/pdf/2609.34701)): self-healing by injecting remediation prompts for operational failures. No selective re-execution.
- Prompt-injection robotics study ([2608.00747](https://arxiv.org/abs/2608.00747)): measures natural recovery and proposes no recovery method.
- Guard-sanitizer pipeline ([2601.13186](https://arxiv.org/abs/2601.13186)): prevention, not post-detection recovery.
- MTTR-A ([2511.20663](https://arxiv.org/pdf/2511.20663)), AgentFaultBench ([2611.20711](https://arxiv.org/pdf/2611.20711)), MeshHeal ([2609.29015](https://arxiv.org/pdf/2609.29015)): fault metrics, benchmarks and networks, not selective recovery of work.

### Inferences
- IREC's novel combination is an output-equality keep test (splice or early cutoff, byte-identical), counterfactual redaction of detector-flagged sources, and multi-agent downstream propagation. None of the confirmed works has all three. The closest (AgentSentry) has counterfactual influence testing but is online, single-agent and action-level.

### Gaps
- No work was found that reports a "work preserved" metric against an "unsafe preservation" metric in the way IREC does. 2608.10502's "benign memory preservation" is the nearest analogue.

## Q3. Are there 2025–2026 surveys on agent recovery, resilience or fault tolerance?

### Takeaway
No dedicated survey on agent recovery or rollback was found. Adjacent surveys and SoKs exist: provenance and evidence tracing, self-evolving-agent safety, and multi-agent security. Their reference lists were not mined.

### Cited Findings
- "From Agent Traces to Trust: A Survey of Evidence Tracing and Execution Provenance in LLM Agents", arXiv 2606.04990 (snippet only). [PDF](https://arxiv.org/pdf/2606.04990)
- "Safety in Self-Evolving Agents: A Survey", arXiv 2610.00093 (snippet only). Per the snippet, it argues rollback completeness should be measured over all discovered descendants requiring repair. [PDF](https://arxiv.org/pdf/2610.00093)
- "SoK: When Safe Agents Fail Together: The Security of Multi Agent LLM Systems", arXiv 2609.00595 (snippet only). [PDF](https://arxiv.org/pdf/2609.00595)
- "When Messages Go Wrong: Understanding Communication Faults in LLM-Based Multi-Agent Systems", arXiv 2610.15459 (snippet). Per the snippet, a fault is recoverable only while an unaffected evidence path survives. [HTML](https://arxiv.org/html/2610.15459)
- ICML 2025, "On the Resilience of LLM-Based Multi-Agent Collaboration with Faulty Agents": a hierarchical structure lost about 5% accuracy under faulty agents vs about 24% for a chain, and challenger/inspector mechanisms recovered up to 96% of the loss (snippet). [ICML poster](https://icml.cc/virtual/2025/poster/44721)
- "Robust Multi-Agent LLMs under Byzantine Faults", EMNLP 2026 main (snippet). [ACL Anthology PDF](https://aclanthology.org/2026.emnlp-main.1960.pdf)

### Inferences
- The provenance survey (2606.04990) and the self-evolving safety survey (2610.00093) are the most likely to list further rollback and repair systems. They are worth a follow-up pass.

### Gaps
- None of the surveys was fetched, so their coverage of recovery systems is unknown.
