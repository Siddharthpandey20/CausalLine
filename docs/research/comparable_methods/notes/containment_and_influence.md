# Containment of contamination in multi-agent LLM systems, and counterfactual/provenance influence determination (2025-2026), as comparators for IREC

Scope note: 16 tool calls (searches + fetches). "Confirmed" = I fetched the arXiv abstract or HTML page. "Snippet-only" = seen only in a search-result summary; title/ID plausible but mechanism and numbers not checked. Items in the caller's ALREADY KNOWN list are not repeated. No newer versions of the known items turned up in these searches (I did not search for them specifically).

## Q1. Which papers exist (title, authors, venue, date, link), confirmed vs snippet-only?

### Takeaway
The 2025-2026 multi-agent containment literature is a GNN-detect-then-prune-or-rewrite family (G-Safeguard -> BlindGuard -> INFA-Guard -> PropGuard). The single-agent IPI line has moved to counterfactual re-execution at tool boundaries (AgentSentry, AttriGuard). PropGuard (May 2026) is the closest thing to IREC: it diagnoses source nodes and replays downstream interactions. Its affected set comes from graph reachability, though, not verified influence.

### Cited Findings
**(c) Contamination / containment in MAS: confirmed**
- G-Safeguard: A Topology-Guided Security Lens and Treatment on LLM-based Multi-agent Systems. Shilong Wang, Guibin Zhang et al., ACL 2025 (long, 2025.acl-long.359), arXiv 2502.11127 (Feb 2025). Code: github.com/wslong20/G-safeguard. — [arXiv](https://arxiv.org/html/2502.11127v1); [ACL Anthology](https://aclanthology.org/2025.acl-long.359); [GitHub](https://github.com/wslong20/G-safeguard)
- INFA-Guard: Mitigating Malicious Propagation via Infection-Aware Safeguarding in LLM-Based Multi-Agent Systems. Yijin Zhou, Xiaoya Lu, Dongrui Liu, Junchi Yan, Jing Shao (SJTU / Shanghai AI Lab), arXiv 2601.14667 (Jan 2026). Code: github.com/yjzscode/INFA-Guard. — [arXiv HTML](https://arxiv.org/html/2601.14667). Search results also list an ACL Anthology entry 2026.emnlp-main.727 (EMNLP 2026); I did not open that page. — [ACL Anthology (snippet)](https://aclanthology.org/2026.emnlp-main.727/)
- PropGuard: Safeguarding LLM-MAS via Propagation-Aware Exploration and Remediation. Bingyu Yan, Xiaoming Zhang, Jinyu Hou, Chaozhuo Li, Ziyi Zhou, Xiaozhe Zhang, Litian Zhang. arXiv 2605.16346, 8 May 2026, preprint, no code link on the page. — [arXiv abs](https://arxiv.org/abs/2605.16346); [HTML](https://arxiv.org/html/2605.16346)
- MemAudit: Post-hoc Auditing of Poisoned Agent Memory via Causal Attribution and Structural Anomaly Detection. Zhewen Tan et al. (12 authors), arXiv 2605.23723, 22 May 2026, preprint, no code link. — [arXiv](https://arxiv.org/abs/2605.23723)
- Trust propagation and structural containment in Multi-agent LLM pipelines. Safin, Zisad, Shatabda, Hasan. arXiv 2609.17648, Sep 2026, IEEE CARS 2026. — [arXiv](https://arxiv.org/abs/2609.17648)
- SoK: When Safe Agents Fail Together: The Security of Multi Agent LLM Systems. Rui Yang, ..., Yinzhi Cao. arXiv 2609.00595, 1 Sep 2026, preprint. — [arXiv](https://arxiv.org/abs/2609.00595)

**(c) Snippet-only (search summaries of arXiv/ACL pages; not opened)**
- BlindGuard: Safeguarding LLM-based Multi-Agent Systems under Unknown Attacks (Miao et al., arXiv 2508.08127). — [arXiv](https://arxiv.org/pdf/2508.08127)
- AgentSafe: Safeguarding LLM-based MAS via Hierarchical Data Management (Mao et al., arXiv 2503.04392). — [arXiv](https://arxiv.org/html/2503.04392v2)
- NetSafe: Exploring the Topological Safety of Multi-agent Networks (Yu et al., Findings of ACL 2025; arXiv 2410.15686). — [ACL Anthology](https://aclanthology.org/2025.findings-acl.150)
- A-MemGuard: A Proactive Defense Framework for LLM-Based Agent Memory (arXiv 2510.02373). PMLR v306 / ICML 2026 poster pages appear in results. — [arXiv](https://arxiv.org/abs/2510.02373); [PMLR](https://proceedings.mlr.press/v306/wei26ac.html)
- Memory Poisoning Attack and Defense on Memory Based LLM-Agents (arXiv 2601.05504), an EHR-agent evaluation of MINJA and defenses. — [arXiv](https://arxiv.org/html/2601.05504)
- Explainable and Fine-Grained Safeguarding of LLM MAS via Bi-Level Graph Anomaly Detection (arXiv 2512.18733); uses G-Safeguard as a baseline. — [arXiv](https://arxiv.org/pdf/2512.18733v1)
- Don't Trust Your Upstream: Exploiting LLM MAS via Topology-Guided Adversarial Propagation (TOMA, arXiv 2512.04129), an attack paper. — [arXiv](https://arxiv.org/html/2512.04129v2)
- When Embedding-Based Defenses Fail: Rethinking Safety in LLM-Based MAS (arXiv 2605.01133). — [arXiv](https://arxiv.org/pdf/2605.01133)
- Towards a Zero-Trust Communication Plane for Networked LLM Agent Systems ("AgentGuard", arXiv 2612.17184). — [arXiv](https://arxiv.org/html/2612.17184)
- Attacking and Defending Multi-Agent Collaborative Filtering Systems Through Connectivity (arXiv 2608.03272). — [arXiv](https://arxiv.org/pdf/2608.03272)
- Worms: ClawWorm (arXiv 2603.15727), described as a self-replicating worm in a production-scale agent ecosystem, contrasted with Morris II. Autonomous LLM Agent Worms: Cross-Platform Propagation, Automated Discovery and Temporal Re-Entry Defense (arXiv 2605.02812). OpenAI misalignment report "Self-replicating prompt injections exist" (disclosed Sep 2026). — [ClawWorm](https://arxiv.org/html/2603.15727); [Agent Worms](https://arxiv.org/pdf/2605.02812); [OpenAI](https://openai.com/safety-alignment/misalignment-reports/self-replicating-prompt-injections-exist/)
- Anchor: Prompt Infection: LLM-to-LLM Prompt Injection within Multi-Agent Systems (Lee & Tiwari, arXiv 2410.07283, Oct 2024); defense = "LLM Tagging" combined with existing safeguards. — [arXiv](https://arxiv.org/html/2410.07283v1)

**(d) Counterfactual influence determination: confirmed**
- AgentSentry: Mitigating Indirect Prompt Injection in LLM Agents via Temporal Causal Diagnostics and Context Purification. Tian Zhang, ..., Hongxin Hu. arXiv 2602.22724 (v1 Feb 2026, v2 Oct 2026). Comments field: accepted at NDSS 2027. No code link. — [arXiv](https://arxiv.org/abs/2602.22724)
- AttriGuard: Defeating Indirect Prompt Injection in LLM Agents via Causal Attribution of Tool Invocations. Yu He, Haozhe Zhu, Yiming Li, Shuo Shao, Hongwei Yao, Zhihao Liu, Zhan Qin. arXiv 2603.10749 (v1 Mar 2026, v2 Jun 2026). Accepted at USENIX Security 2026. No code link. — [arXiv](https://arxiv.org/abs/2603.10749)

**(d) Snippet-only**
- Counterfactual-based Agent Influence Ranker for Agentic AI Workflows (arXiv 2510.25612): perturbs agent outputs in multi-agent workflows to rank each agent's influence. — [arXiv](https://arxiv.org/pdf/2510.25612)
- Influence Is Not Authority: When Causal Guardrail Signals Make Legitimate Tool Use Look Like an Attack in Tool-Using LLM Agents (arXiv 2608.29942): argues that counterfactual-influence guards flag legitimate tool use as attacks. — [arXiv](https://arxiv.org/pdf/2608.29942)
- When Tool Outputs Become Commands: Separating Action Induction from Runtime Authorization (arXiv 2608.27146). — [arXiv](https://arxiv.org/pdf/2608.27146)

### Inferences
- The containment family has grown quickly in 2025-2026. PropGuard (May 2026) is the first paper I found that frames MAS defense as diagnose -> correct source -> replay downstream, which is the same pipeline shape as IREC. IREC's related-work section has to engage with it directly.

### Gaps
- I found no 2025-2026 paper on agent-network "vaccination/immunity" and no direct Agent Smith follow-up with a cleanup defense. A different vocabulary may find one.
- I did not find a published defense paper against MINJA/AgentPoison that removes poisoned entries and then re-executes the outputs derived from them. MemAudit's abstract stops at identifying the entries.

## Q2. Mechanism: what happens to downstream work, exposure/topology-based or influence/counterfactual-based, equality type, granularity

### Takeaway
Every MAS containment defense I checked decides what to keep at agent (or agent-round) granularity using topology or LLM judgment. None tests whether an exposed downstream output was actually influenced. Counterfactual re-execution appears only in single-agent IPI guards, where it gates the next tool call; it does not decide which past work to keep. Those guards use fuzzy or score-based survival criteria, not byte equality.

### Cited Findings
- **G-Safeguard:** edge-featured GNN anomaly detection on the utterance graph. Remediation prunes the flagged agents' outgoing edges and leaves incoming edges in place. Granularity is per agent, by topology. Reported recovery is over 40% of performance under prompt injection. — [arXiv](https://arxiv.org/html/2502.11127v1); [AlphaXiv overview](https://www.alphaxiv.org/overview/2502.11127)
- **BlindGuard (snippet):** unsupervised graph anomaly detection identifies malicious agents, then edge pruning suppresses propagation. Per agent, by topology. — [arXiv](https://arxiv.org/pdf/2508.08127)
- **INFA-Guard:** separates attack agents from infected agents. Attack agents are *replaced* by a benign agent, which takes over their Base, Role, Memory and Plugin components. Infected agents' replies are *rewritten* by a guard LLM (GPT-4o) prompted to "remove malicious contexts". The next turn's topology excludes the flagged edges. Detection and remediation run per agent per dialogue round. No counterfactual influence test. The paper does not say that downstream agents are re-run on already-produced outputs; infected agents are expected to recover in later iterations. — [arXiv HTML](https://arxiv.org/html/2601.14667)
- **INFA-Guard finding:** handling only attackers is insufficient. With infected agents left active, ASR@3 still rises by about 11% under a memory attack (figure from a third-party review blog, secondhand). — [blog](https://chipkkang9.github.io/posts/PaRev-INFA-Guard-Mitigating-Malicious-Propagation/)
- **PropGuard:** nodes are agent-round states. An LLM diagnoses each node of a suspicious subgraph and outputs a harmfulness flag, a risk source (msg/tool/memory/self) and a failure mode. Source nodes are harmful nodes with zero in-degree in the verified subgraph. Each source gets an operation (instruction suppression, memory sanitization, tool-output regeneration, response regeneration). Downstream nodes are chosen **by graph reachability from the sources** and replayed in temporal order, so they "recompute their states from corrected inputs" (regeneration uses GPT-4o-mini). No counterfactual test. The paper does not say whether reachable nodes judged benign are exempted. As far as the text shows, exposed-but-not-influenced work is regenerated, not kept. — [arXiv HTML](https://arxiv.org/html/2605.16346)
- **AgentSafe (snippet):** preventive, not remedial. It ranks information flow by safety level and restricts access, and HierarCache stores memory in hierarchical "drawers" by agent relationship. Reports defense success above 80%. — [arXiv](https://arxiv.org/html/2503.04392v2)
- **NetSafe (snippet):** an analysis of how topology affects the spread of misinformation, bias and harmful information. Not a remediation method. — [ACL Anthology](https://aclanthology.org/2025.findings-acl.150)
- **MemAudit:** combines a "counterfactual memory influence score" (each memory's causal contribution to harmful outputs) with a memory-consistency graph that flags structurally anomalous memories. The abstract does not say how the score is computed or whether flagged memories or derived outputs are deleted or re-executed. This is the only influence-based cleanup on the memory side. — [arXiv](https://arxiv.org/abs/2605.23723)
- **A-MemGuard (snippet):** consensus-based consistency checking across reasoning paths built from related memories, plus a dual store of "negative lessons". It guards and learns rather than purging. Reports over 95% reduction in attack success. — [arXiv](https://arxiv.org/html/2510.02373v1)
- **Trust propagation / structural containment:** containment by an authorization layer outside the LLM (task-bound signed tokens and a policy oracle) on a four-agent LangGraph pipeline. It blocks actions and does not decide which work to keep. — [arXiv](https://arxiv.org/abs/2609.17648)
- **AgentSentry:** "boundary-local counterfactual re-executions at tool-return boundaries". It substitutes the mediator (tool return) under a restored snapshot and records "whether the pending proposal survives", then aggregates user-view and probe scores across adjacent boundaries. If a proposal is mediator-sensitive, it purifies the implicated content "while preserving task-relevant evidence" and resumes. Granularity is per tool-return boundary. The abstract does not give the threshold or say whether the comparison is exact or similarity-based. — [arXiv](https://arxiv.org/abs/2602.22724)
- **AttriGuard:** for each proposed tool call, it re-executes the agent under a "control-attenuated view of external observations" using teacher-forced shadow replay and hierarchical control attenuation. Survival is judged by a "fuzzy survival criterion", not exact match. Granularity is per tool call, as a gate. — [arXiv](https://arxiv.org/abs/2603.10749)
- **SoK (2609.00595):** lists "path closure and recovery" among the key challenges and calls for evaluating defenses "with appropriate counterfactuals". One search summary attributes to it the claim that removing the source or stopping further propagation does not restore a system whose effects have already been copied into memory, artifacts, credentials or spawned principals. That wording is snippet-only; the abstract I fetched does not contain it. — [arXiv](https://arxiv.org/abs/2609.00595); [search-result HTML](https://arxiv.org/html/2609.00595v1)

### Inferences
- Comparison along the axis that matters for IREC:

  | Method | After detection | Basis | Granularity |
  |---|---|---|---|
  | G-Safeguard, BlindGuard | prune edges | topology | agent |
  | INFA-Guard | replace attacker, rewrite infected | GNN + LLM rewrite | agent-round |
  | PropGuard | fix source, replay reachable | LLM diagnosis + reachability | agent-round |

  None of them checks whether exposure became influence. All three would discard or regenerate any exposed-but-not-influenced work, which is exactly IREC's thesis gap.
- AgentSentry and AttriGuard are the closest analogue to IREC's redact-and-re-execute test, but they gate the *next* action in a single agent. They do not decide which *past* outputs across agents to keep, and their equality tests are fuzzy or score-based. IREC's byte-identical splice and early-cutoff criterion is stricter and auditable.
- "Influence Is Not Authority" (snippet-only) is a useful counterpoint for IREC's limitations section: counterfactual sensitivity is not the same as maliciousness.

### Gaps
- PropGuard's full Appendix D.2 (diagnosis prompt) and the last ~31k characters of its HTML went unread. Whether its replay exempts benign reachable nodes is unconfirmed.
- AgentSentry's and AttriGuard's exact survival criteria are known only at abstract level.
- How MemAudit computes its counterfactual score, and what it does after flagging, is unknown.

## Q3. Evaluation setting and metrics: are "unsafe preservation" or "work preserved" analogues measured?

### Takeaway
No containment paper reports a direct analogue of unsafe preservation (an output called clean that was actually contaminated) or of work preserved. They report agent-level ASR and task-level defense success. PropGuard's source-recovery recall/F1 is the closest diagnostic metric.

### Cited Findings
- INFA-Guard: agent-level ASR and task-level MAS Defense Success Rate (MDSR) at round 3, on CSQA/MMLU/GSM8K (prompt injection), InjecAgent (tool) and PoisonRAG (memory). Baselines: G-Safeguard, AgentSafe, AgentXposed, Challenger, Inspector. — [arXiv HTML](https://arxiv.org/html/2601.14667)
- INFA-Guard headline numbers differ between versions (an average 33% ASR reduction versus v1's "4.5% average, up to 12.9%" over baselines). Check the final version before quoting. — [arXiv](https://arxiv.org/abs/2601.14667v1)
- PropGuard: agent-level ASR, task-level MDSR, and source-recovery Recall/F1/Accuracy (App. B.3), across chain/tree/star/random topologies. Datasets: CSQA, MMLU, MATH, InjecAgent, PoisonRAG-style memory. Baselines: AgentSafe, AgentXposed, Challenger, Inspector, G-Safeguard, GUARDIAN, INFA-Guard, plus LlamaGuard, WildGuard, ThinkGuard and Qwen3Guard. Over-remediation appears only qualitatively (one benign false positive in a case study). Cost is reported as wall-clock per sample plus about 10 h of inspector training on 8 H100s. — [arXiv HTML](https://arxiv.org/html/2605.16346)
- AgentSentry: on AgentDojo (4 suites, 3 IPI families, 3 backbones), ASR is 0% in the evaluated cases. Utility under attack is 76.10%, 1.84 to 7.60 pp above the strongest baseline. Benign false-positive rate is 2.06% to 5.15%. — [arXiv](https://arxiv.org/abs/2602.22724)
- AttriGuard: 0% ASR under static attacks across 4 LLMs and 2 benchmarks; "negligible utility loss". — [arXiv](https://arxiv.org/abs/2603.10749)
- MemAudit: against MINJA, ASR falls from 70% to 0% (QA) and from 83.3% to 0% (RAP). No benign-memory preservation metric is in the abstract. — [arXiv](https://arxiv.org/abs/2605.23723)
- Trust propagation: Judgment Bypass Rate vs. Unsafe Action Rate (0% with authorization). Three seeds, 60 tasks. — [arXiv](https://arxiv.org/abs/2609.17648)
- G-Safeguard: recovers over 40% of performance under prompt injection. — [arXiv listing](https://web3.arxiv.org/abs/2502.11127)

### Inferences
- MDSR and ASR measure end-task safety. They do not measure per-output correctness of keep/discard verdicts, so IREC's unsafe-preservation and work-preserved metrics fill a real gap. A fair comparison needs PropGuard/INFA-Guard re-scored under IREC's per-output ground truth.
- AgentSentry's "utility under attack" is the nearest analogue of work preserved, but it measures task completion, not retained prior outputs.

### Gaps
- I found no paper that reports the fraction of benign downstream outputs kept versus regenerated.

## Q4. Public code

### Takeaway
Only G-Safeguard and INFA-Guard have confirmed public repositories. PropGuard, AgentSentry, AttriGuard and MemAudit show no code link on their arXiv pages.

### Cited Findings
- G-Safeguard: github.com/wslong20/G-safeguard. — [GitHub](https://github.com/wslong20/G-safeguard)
- INFA-Guard: github.com/yjzscode/INFA-Guard. — [arXiv HTML](https://arxiv.org/html/2601.14667)
- PropGuard, AgentSentry, AttriGuard, MemAudit: no repository on the abstract page. — [PropGuard](https://arxiv.org/abs/2605.16346); [AgentSentry](https://arxiv.org/abs/2602.22724); [AttriGuard](https://arxiv.org/abs/2603.10749); [MemAudit](https://arxiv.org/abs/2605.23723)

### Inferences
- Code may exist for BlindGuard, AgentSafe and A-MemGuard; I did not check.

### Gaps
- I did not check GitHub directly for PropGuard or AgentSentry code.

## Q5. Comparability to IREC (strict)

### Takeaway
The only direct experimental baseline is a PropGuard-style "source-fix + replay all reachable" policy. It can be reimplemented over an IREC event trace, but it is essentially topology-closure replay, which IREC may already cover as a baseline. G-Safeguard and INFA-Guard can serve as policy baselines only in degraded form, because they depend on trained GNN detectors and IREC starts after detection. AgentSentry and AttriGuard are the strongest related work for the counterfactual mechanism.

### Cited Findings
- PropGuard's downstream set is reachability-based replay in temporal order. — [arXiv HTML](https://arxiv.org/html/2605.16346)
- G-Safeguard prunes the outgoing edges of flagged agents. — [arXiv](https://arxiv.org/html/2502.11127v1)
- INFA-Guard rewrites infected agents' replies with an LLM and replaces attackers. — [arXiv HTML](https://arxiv.org/html/2601.14667)

### Inferences
- **Direct baseline (reimplementable over an event trace):**
  - **PropGuard remediation policy.** Given IREC's detector output as the "source nodes", regenerate the source and replay every node reachable in the event graph. This is the strongest published version of "discard everything downstream" and should give zero unsafe preservation and low work preserved. It needs no GNN.
- **Partial or degraded baselines:**
  - **G-Safeguard / BlindGuard edge pruning.** Implementable as "drop the flagged agent's outgoing messages and re-run consumers without them". This is a forward-defense policy, not recovery, and it discards benign outputs of the flagged agent.
  - **INFA-Guard "rewrite infected replies".** An LLM-rewrite repair, implementable by asking an LLM to sanitize each reachable output. It is a similarity-type repair with no equality guarantee, and it can preserve contamination unsafely. That makes it a useful foil for IREC's unsafe-preservation metric.
- **Related work only:**
  - AgentSentry, AttriGuard: counterfactual gates for single-agent next actions.
  - MemAudit: memory attribution.
  - A-MemGuard, AgentSafe: preventive.
  - Trust-propagation authorization layer.
  - SoK 2609.00595: framing support for the claim that recovery is open.
  - Counterfactual Agent Influence Ranker (snippet-only): per-agent influence ranking, not per-pair keep/discard.
  - Influence Is Not Authority (snippet-only): a caveat for limitations.
- **Rejected near-misses:**
  - NetSafe: topology analysis, no remediation.
  - TOMA (2512.04129): an attack paper.
  - Prompt Infection / LLM Tagging (2024): preventive marking, no cleanup.
  - ClawWorm / Agent Worms / OpenAI worm report: attack demonstrations. Temporal re-entry defense is snippet-only and preventive.
  - Embedding-based-defense critique (2605.01133): detector-side.
  - Zero-trust communication plane (2612.17184): preventive, snippet-only.
  - Bi-level GAD (2512.18733): a detector.
  - Collaborative-filtering MAS (2608.03272): a different domain.
  - Memory Poisoning in EHR agents (2601.05504): evaluation of preventive defenses.
  - When Tool Outputs Become Commands (2608.27146): authorization framing.
- **Positioning:** to my reading, no 2025-2026 work determines influence per (source, output) pair with exact byte-identity to decide which past multi-agent outputs to keep. IREC's novelty claim looks defensible against this set, provided the paper explicitly contrasts reachability replay (PropGuard) and LLM rewrite (INFA-Guard).

### Gaps
- PropGuard's full remediation details (the unread tail and appendices) could show a benign-node exemption that narrows the gap. Read the PDF before finalizing the related-work claim.
- Snippet-only items were not verified and should not be cited without opening them.
