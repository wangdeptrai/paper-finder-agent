# An Auditable Paper-Finder Agent with Refutation-First Exclusion Checking

> Working draft, updated 2026-11-30. `[PENDING]` marks content that requires data not yet collected or a decision by the author. No pending item may be filled with estimates.

## 1. Problem and scope

Given a plain-language description of wanted papers, an agent should return real, relevant papers. We focus on requests with hard conditions, especially exclusions ("... excluding methods that require labeled training data"), where a result can be topically excellent and still unacceptable. The work covers (O1) a comparison of Asta Find Papers with Google Scholar, (O2) our own agent, and (O3) one added capability, REFINE.

## 2. O1: Observation, comparison and related work

### 2.1 Method

Planned protocol, fixed before the final runs: 20 test queries (4 simple semantic, 3 navigational, 3 metadata, 4 compositional, 4 exclusion, 2 emerging); the same query text in Asta, Google Scholar S-A and our agent; collection in one time window; their top-ten results pooled, deduplicated and labeled blind to system and rank; topical relevance (0-3) judged separately from each constraint. A registered keyword reformulation in Scholar S-B is a separate sensitivity analysis and does not enter the primary pool. All queries were written by an AI assistant, not by independent researchers. Four of them (`test-simple-01`, `test-neg-01`, `test-neg-03`, `test-comp-02`) were later used to tune retrieval and are reported separately.

The agent ran all 20 frozen primary queries on 30 November 2026. Browser
collection now has all 20 queries in Asta, Scholar S-A and Scholar S-B, with
ten ranked papers per query-arm. The collection was agent-operated and deviated
from the planned randomized order, sentinel repeats and ±2-hour matching
window. `[PENDING]` final human-reviewed labels and annotator counts.

### 2.2 How Find Papers works

**Public documentation.** Ai2 describes Paper Finder as a pipeline of hand-coded components with model decisions at key points [A1, A2]. A query analyzer produces a structured object; a planner routes it to a sub-flow (specific paper, semantic search with metadata, metadata only, author). The semantic sub-flow reformulates the query, searches dense indices and the Semantic Scholar keyword API, follows citations forward and backward over several rounds, and has a model judge each candidate against sub-criteria before a ranking that mixes semantic relevance with metadata such as recency and citations [A2]. The published code is a frozen snapshot that differs from the live product, which also consults datasets unavailable to the public code [A1]. The March 2025 announcement names negated criteria ("fairness papers that do not discuss race or gender") as a hard case [A2].

**Live observations (pilot, 4 queries, 25-26 November 2026).** Each result carried a relevance grade, a one-sentence justification, per-criterion tags, an expandable evidence view and a citation count. For exclusion queries the tags included "Excludes relevance judgments or labeled data" and "Exclusion of external tool use". The answer ended with a confidence statement. Result sets held 44 to 75 papers. The 2025 limitation on negation therefore should not be assumed to hold for the current product.

**Frozen-query follow-up (30 November 2026).** All 20 queries were run in Asta and both registered Scholar arms. Ranked results are recorded in `data/collection/v5/external_runs.jsonl`. For decomposed `test-neg-01` into a separate exclusion criterion but interpreted labeled data as *human-provided* labels. For `test-comp-02`, its visible per-paper criteria omitted the request to exclude surveys, although its answer claimed it; this is an auditability gap, not proof of a ranking error. The current interface also exposes per-criterion evidence controls, so REFINE's distinction must rest on checked full-text refutation and calibrated abstention, not on merely showing explanations.

**One exclusion tag, checked against the paper.** For `test-neg-01` (excluding methods that require relevance judgments or labeled training data), the top result was the OpenScholar paper [5], graded "Perfectly Relevant" and tagged "Excludes relevance judgments or labeled data". The stated reason was "an unsupervised retriever adapted from Contriever and no supervised retrieval labels". The retriever claim is correct. The same retrieval pipeline, however, includes a reranker fine-tuned on relevance scores that Llama-3-70B-Instruct assigned to query-passage pairs, with 4-5 treated as positive and 1-2 as negative ([5], Methods), and the paper's ablation shows that removing reranking is among the largest losses. If model-generated relevance judgments count, the paper violates the exclusion and the tag is wrong. If the user meant human annotation only, the tag can be defended, but its reason covers the retriever and leaves out the supervised reranker. This is one result on one query; the evidence view was not examined and it says nothing about how often such tags fail. `[PENDING]` author's confirmation of the AI assistant's reading.

### 2.3 Google Scholar

In one preliminary query, Scholar returned several thousand results almost instantly, and its first page contained citation-network papers although the query excluded them. It showed no decomposition of the query and no per-condition explanation. Automated collection on the test set hit a CAPTCHA, which we did not bypass.

In the 30 November browser follow-up, Scholar returned top-ten lists without a CAPTCHA for all 20 queries in both arms. On the natural-language `test-comp-02` query, several first-page titles were surveys or reviews despite the explicit exclusion. The separately registered keyword arm changed rankings substantially: for `test-neg-03`, "test-time compute scaling reasoning tool-free" brought in browsing-agent and visual-question-answering papers. These observations motivate keeping S-A and S-B separate and judging individual papers blind; neither list alone establishes comparative relevance. The collection used the in-app browser with Vietnamese Scholar locale.

Three same-title records in the five-query pilot had conflicting displayed years across systems, consistent with preprint and later publication versions. The pooled record now lists both years and leaves a single year unresolved for adjudication, preventing an arbitrary source order from deciding year constraints.

`[PENDING]` human labels and aggregate findings for the test queries.

### 2.4 State of the art

**Agentic paper search.** PaSa trains an agent that searches, reads and selects references [1]. PaperScout learns when to search or expand as a sequential decision [2]. PaperRegister indexes papers hierarchically to answer queries finer than abstracts [3]. PaperQA2 [4] and OpenScholar [5] show retrieval-grounded literature agents aimed at synthesis. AstaBench evaluates research agents, including literature tasks [6].

**Retrieval foundations.** LitSearch [7] and BRIGHT [8] show that literature and reasoning-intensive queries remain hard for retrievers. SPECTER learns paper embeddings from citations [9]. Reciprocal rank fusion combines ranked lists without comparable scores [10]. Language models can expand queries [11].

**Multiple and negative constraints.** MultiConIR reports that retrievers degrade as the number of conditions grows [12]. A stage-aware study finds that decomposing a query helps reranking but hurts first-stage retrieval [13]. ExcluIR provides a benchmark for exclusionary retrieval [14]; NS-IR reranks with logical consistency [15]; E-SENS penalizes similarity to the excluded concept [16].

**Search control and verification.** Adaptive-RAG chooses retrieval depth by query complexity [17]; HALT stops search when evidence covers the claims [18]; Table-as-Search treats candidates and constraints as a table to complete [19]; FIRE interleaves retrieval and verification for fact-checking [20].

**Placement.** Google Scholar is fast, broad keyword-style search. Find Papers sits with the agentic systems: it decomposes the request, searches iteratively and explains each result.

## 3. O2: Design and implementation

A FastAPI service runs a bounded LangGraph without cycles:

`plan → retrieve → certify → [inspect → [widen]] → rank`

- **plan.** A local 4B model (`qwen3.5:4b`, Ollama, one GPU of 6 GB) proposes year, venue, topic and exclusion constraints. Proposals whose words do not occur in the request are discarded; a regex parser is the fallback. The original query is never rewritten.
- **retrieve.** The exclusion clause is removed from provider queries, so the forbidden vocabulary does not steer keyword search. Semantic Scholar and OpenAlex results are fused with reciprocal rank fusion [10]. Keeping the full topical request for retrieval and using constraints later follows [13].
- **certify.** Year, venue and survey-type conditions are decided in code. The model judges the top ten abstracts on semantic constraints. An asserted state must quote the abstract exactly; otherwise it becomes `unknown`.
- **inspect / widen.** Open-access full text of top candidates (O3).
- **rank.** Confirmed violations last; unresolved states earn no bonus.

Every run stores provider payloads, certificates, the action trace, prompt hashes, a source-code hash and the model digest, and can be replayed. Failures stay visible: a provider outage or an unparseable model answer produces a warning and `unknown`, never an invented result.

**Query planner, development queries only** (12 queries; constraint presence by kind):

| Constraint kind | Regex parser | Model planner |
|---|---|---|
| Exclusion found | 3 of 4 | 4 of 4 |
| Topic condition found | 0 of 10 | 10 of 10 (2 spurious) |
| Metadata found | 5 of 6 | 5 of 6 |

## 4. O3: REFINE, refutation-first exclusion checking

**Need.** A system that reads only abstracts cannot see that a method uses the excluded ingredient, and the absence of a word proves nothing.

**Idea.** For each top candidate and exclusion, REFINE searches the accessible full text for *disqualifying* passages, using queries built only from the excluded concept. The model returns `violated`, `explicitly excluded`, `no violation found` or `unknown`, with an exact quote and passage locator for the first two. "No violation found" is never counted as satisfaction. If confirmed violations accumulate, one further result page is fetched.

**Boundary to prior work.** Negation-aware retrieval and reranking [14-16], iterative verification [20], evidence-based stopping [18], constraint tables [19] and fine-grained full-text search [3] already exist, and the live Find Papers shows per-criterion evidence. We claim none of these. The contribution under test is narrow: paper-level, full-text falsification of exclusions with typed abstention and auditable locators, evaluated against matched controls.

**Controls.** B4 judges abstracts only. B5 reads the same number of full texts with topic-based passage selection. R0 is REFINE. All three start from one frozen snapshot per query; B5 and R0 share caps of 4 full texts, 8 model calls and 8,000 output tokens; the extra result page is disabled in this comparison.

**Primary measures.** FalseAccept@5 (confirmed violations among returned, unflagged top-5 papers) and ViolationRecall (confirmed violations the system flagged), with UsefulVerified@5, nDCG@10 and cost. Paired differences, bootstrap intervals, exact permutation tests with Holm correction; at most eight queries, so exploratory.

## 5. Results

### 5.1 Verifier reliability (development pairs)

48 paper-constraint pairs; thresholds set before any run: valid JSON ≥ 0.95, state accuracy ≥ 0.70, quote validity ≥ 0.95, unknown rate ≤ 0.60. Labels come from a single AI annotator, so accuracy means agreement with it.

| `qwen3.5:4b` configuration | Valid JSON | State accuracy | Decision |
|---|---|---|---|
| Frozen request (thinking on by default, 768 tokens) | 0.00 | 0.00 | NO-GO: every answer empty |
| Thinking disabled | 1.00 | 0.31 | NO-GO |

Post-hoc, with thinking disabled: on the 32 semantic pairs the model agreed on 18 before quote validation and 14 after it; 13 of 18 asserted states had a valid quote (0.72). Typical errors treated a mention of a concept as its use. Two flaws in our benchmark limit it: the prompt omitted year and venue, capping accuracy near 0.67 without guessing, and the original quote-validity measure was computed after invalid quotes had been removed. **Consequence:** semantic certificates are suggestions to be checked, not verified facts.

### 5.2 Earlier pilot

A four-query pilot with tuned queries and unmatched variants is superseded by 5.3 and not used as evidence; one pooled violation made it uninformative for O3.

### 5.3 Final comparison (AI-label draft, exploratory)

**What was measured.** The primary pool has 517 query-paper pairs from Asta, Scholar S-A (natural-language query) and the three agent variants B4, B5 and R0 on all 20 frozen queries, each query run from one shared snapshot (the eight O3 queries on 29 November, the other twelve on 2 December under a later source hash, DEV-2026-12-02-01). Every label was drafted by an AI (440 carried over from earlier AI passes, 41 of them revised by an evidence-bounded assistant pass; 79 added with the local model; all passed an exact-quote audit, which now finds no unsupported assertion). The project owner then checked them and accepted them unchanged (attestation `artifacts/v5/full_20261202/primary/owner_attestation.json`, label-file hash recorded). This is one annotator, with no item-level decision file and no agreement statistic, so we call them owner-verified AI labels, not independent gold labels; results are exploratory. The only missing cells are Scholar S-B, which was collected but is analysed in a separate sensitivity pool. Four queries used for tuning (`test-simple-01`, `test-neg-01`, `test-neg-03`, `test-comp-02`) are included and not separated in these means.

| Arm | Queries | nDCG@10 | P@5 |
|---|---:|---:|---:|
| Asta Find Papers | 20 | 0.843 | 0.950 |
| Agent R0 (REFINE) | 20 | 0.817 | 0.910 |
| Agent B5 (generic full text) | 20 | 0.847 | 0.920 |
| Agent B4 (abstract only) | 20 | 0.834 | 0.920 |
| Scholar S-A | 20 | 0.693 | 0.830 |

The twelve queries without an exclusion give identical rankings for B4, B5 and R0, since full-text inspection has nothing to check there; the three agent variants differ only on the eight exclusion-bearing queries.

On the eight O3 queries the means are Asta 0.885, B4 0.764, B5 0.797, R0 0.722 and Scholar S-A 0.609 (nDCG@10). Paired over the 20 queries (exact sign-flip test, query bootstrap, Holm over three comparisons), the R0 minus Asta difference in nDCG@10 is -0.026 (95% interval -0.122 to +0.067; 9 wins, 2 ties, 9 losses; Holm p=0.61), so the two are indistinguishable here (B5 is nominally the best agent variant at 0.847, also within noise). R0 minus Scholar S-A is +0.124 (interval -0.002 to +0.265; Holm p=0.19) and Asta minus Scholar S-A is +0.150 (interval +0.025 to +0.284; unadjusted p=0.041, Holm p=0.12). Neither gap to Scholar survives correction with 20 queries. Scholar returned no relevant paper in the top five for one query (QuerySuccess@5 0.95). Figures in `evaluation_ai_draft/external_pairwise.json`.

**External anchor (LitSearch).** To check the agent against something not labeled by us, we ran its retrieval stage (OpenAlex plus Semantic Scholar, rank fusion; no model verification, since these queries have no exclusion) on a seeded sample of 100 of the 597 LitSearch queries and matched the published gold papers by normalized title. Recall@5 is 0.115 (bootstrap 95% CI 0.06-0.18) and Recall@20 is 0.145 (CI 0.08-0.215); 12 of 100 queries have a gold paper in the top five. This is far below the benchmark's published numbers (for example BM25 about 40% Recall@5), but the setups differ: live APIs instead of the fixed 64,000-paper corpus, title matching that misses variant titles, keyword search over long natural-language questions, and Semantic Scholar degraded on 40 queries. We therefore read it as a warning rather than a ranking: our retrieval layer is weak on research-question-style queries, and the high nDCG@10 in the table above is measured against a pool built from the systems themselves, so it says little about recall of papers none of them returned. Files: `artifacts/v5/litsearch_anchor/`.

**O3.** Matched execution was fair: B5 and R0 opened the same 31 full texts, with 40 versus 38 model calls and 11,904 versus 9,688 answer tokens. In the draft, FalseAccept@5 is 0 for all three variants and ViolationRecall is 0 for all three on the three queries that contain a violation (`test-comp-01`, `test-comp-02`, `test-neg-01`); UsefulVerified@5 is 0.675 (B4), 0.700 (B5), 0.700 (R0). R0 minus B5 on nDCG@10 is -0.075 (bootstrap 95% interval -0.122 to -0.034, Holm-adjusted p=0.25). We therefore do **not** show on real queries that refutation-first checking helps: no variant removed or demoted a labeled violation, and R0 ranked slightly lower than the generic control. Unresolved exclusions fill essentially every top-five list, so most results still carry no verified exclusion evidence.

**Controlled test with planted violations (dev topics, synthetic full texts, qwen3.5:4b, same code and budget).** Because real queries hold too few violations, we built synthetic full texts with known truth: eight invented topics, five seeds, 40 texts per condition. In the *violator* texts the Methods section says the paper uses the forbidden concept; in *decoy* texts it says the paper does not; in *related* texts the concept appears only in Related Work, attributed to others; *clean* texts never mention it. Hypotheses were written before the run (DEV-2026-12-02-02).

| Condition (n=40 each) | generic: marked violated | refine: marked violated |
|---|---:|---:|
| violator (should be violated) | 30 (75%; 95% CI 60-86) | 40 (100%; CI 91-100) |
| decoy, explicitly not used | 0 (CI 0-9) | 0 (CI 0-9) |
| related-work mention only | 0 (CI 0-9) | 3 (7.5%; CI 3-20) |
| clean | 0 (CI 0-9) | 0 (CI 0-9) |

All 40 refine detections and all 30 generic detections quote the planted passage. The 10 violators generic missed were all found by refine and none the other way (exact McNemar p=0.002). Generic returned `no_violation_found` on those 10, which is unresolved, not a clearance. The price is three false alarms on related-work mentions (refine only); the model read "others rely on X" as use. Both arms used one model call per text. This supports a narrow claim: **when the topical query is replaced by a disqualifier query, a 4B verifier finds a planted violation more often at equal budget, at some cost in false alarms on discussion-only mentions.** It does not estimate real-world accuracy: the texts are templated, contain one planted sentence, and the verifier was not tested on real full texts with this ground truth.

**Error analysis.** (i) The 4B verifier is the bottleneck: in the shared abstract stage 21% of asserted answers lacked a verbatim quote and were downgraded to `unknown`, matching the failed reliability gate in 5.1. (ii) Violations are rare in the pool (11 papers over eight queries), and most are surveys that discuss a forbidden method without using it, so a located quote is not proof of violation; 13 model-flagged candidates with quotes were exported for human adjudication and were not used as labels, to avoid circularity. (iii) Open-access full text is available only for part of the candidates, and 60 of the 519 pairs have only a title, so their labels rest on the title alone, which limits any labeler. (iv) Semantic Scholar was degraded on four of the 20 agent snapshots; the affected queries ran on OpenAlex only.

`[PENDING]` annotator agreement; the tables above use owner-verified AI labels. Files: `artifacts/v5/full_20261203/evaluation_ai_draft/`; deviations: DEV-2026-12-02-01.


## 6. Limitations

AI-written queries; few exclusion queries; open-access full text is available only for part of the candidates and may favor some fields; a small local verifier that failed its reliability gate (the planted test used synthetic text); live systems change over time; a single-person project. The current O3 pool has no confirmed violation in its AI-label draft, so it cannot test the primary exclusion hypothesis. `[PENDING]` final annotator count and agreement.

## 7. Use of AI tools

AI assistants were used for literature synthesis, planning, code, tests, query authoring, browser-driven collection of the Asta and Scholar results (an AI-operated in-app browser, which deviates from the plan's rule that Scholar is queried manually, DEV-2026-11-30-02/04), AI-generated relevance labels (a local model, a gateway model and the assistant itself; no human gold labels yet) and drafting this report. Checking their output mattered. We found a pooling bug that changed the pilot conclusion; a verifier benchmark with two design flaws; pilot variants that had not received matched work; and a research note whose citations largely did not support their claims or pointed to unrelated papers. The references below were each opened and checked on 2026-11-29; sources that could not be confirmed were left out.

`[PENDING]` the author's own account: which decisions, observations and labels were human, and how AI output was reviewed.

## References

- [A1] Ai2. asta-paper-finder (code and README). https://github.com/allenai/asta-paper-finder
- [A2] Ai2. Introducing Ai2 Paper Finder, 2025. https://allenai.org/blog/paper-finder
- [1] He et al. PaSa: An LLM Agent for Comprehensive Academic Paper Search. ACL 2025. https://aclanthology.org/2025.acl-long.572/
- [2] Pan et al. PaperScout: An Autonomous Agent for Academic Paper Search with Process-Aware Sequence-Level Policy Optimization. Findings of EMNLP 2026. https://aclanthology.org/2026.findings-emnlp.1743/
- [3] Li et al. PaperRegister: Boosting Flexible-grained Paper Search via Hierarchical Register Indexing. ACL 2026. https://aclanthology.org/2026.acl-long.798/
- [4] Skarlinski et al. Language agents achieve superhuman synthesis of scientific knowledge (PaperQA2). arXiv:2409.13740, 2024.
- [5] Asai et al. Synthesizing scientific literature with retrieval-augmented language models (OpenScholar). Nature 650, 2026. doi:10.1038/s41586-025-10072-4. Preprint arXiv:2411.14199.
- [6] Bragg et al. AstaBench: Rigorous Benchmarking of AI Agents with a Scientific Research Suite. ICLR 2026. arXiv:2510.21652.
- [7] Ajith et al. LitSearch: A Retrieval Benchmark for Scientific Literature Search. EMNLP 2024. https://aclanthology.org/2024.emnlp-main.840/
- [8] Su et al. BRIGHT: A Realistic and Challenging Benchmark for Reasoning-Intensive Retrieval. arXiv:2407.12883, 2024.
- [9] Cohan et al. SPECTER: Document-level Representation Learning using Citation-informed Transformers. ACL 2020. https://aclanthology.org/2020.acl-main.207/
- [10] Cormack, Clarke, Büttcher. Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods. SIGIR 2009. doi:10.1145/1571941.1572114
- [11] Jagerman et al. Query Expansion by Prompting Large Language Models. arXiv:2305.03653, 2023.
- [12] Lu et al. MultiConIR: Towards Multi-Condition Information Retrieval. Findings of EMNLP 2025. https://aclanthology.org/2025.findings-emnlp.726/
- [13] Yin et al. When Should Queries Be Decomposed? A Stage-Aware Study of Query Decomposition for Multi-Condition Retrieval. Findings of EMNLP 2026. https://aclanthology.org/2026.findings-emnlp.1644/
- [14] Zhang et al. ExcluIR: Exclusionary Neural Information Retrieval. arXiv:2404.17288, 2024.
- [15] Xu et al. Logical Consistency is Vital: Neural-Symbolic Information Retrieval for Negative-Constraint Queries. Findings of ACL 2025. https://aclanthology.org/2025.findings-acl.92/
- [16] Kim, Myung, Han. E-SENS: Exclusion-Sensitive Penalization for Negative-Constraint Retrieval. GroundLM workshop 2026. https://aclanthology.org/2026.groundlm-1.28/
- [17] Jeong et al. Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models through Question Complexity. NAACL 2024. https://aclanthology.org/2024.naacl-long.389/
- [18] Roh, Han. HALT: Verification-Aware Stopping for Retrieval-Augmented Search Agents. Findings of EMNLP 2026. https://aclanthology.org/2026.findings-emnlp.343/
- [19] Lan et al. Table-as-Search: Agentic Information Seeking is Table Completion. Findings of ACL 2026. https://aclanthology.org/2026.findings-acl.743/
- [20] Xie et al. FIRE: Fact-checking with Iterative Retrieval and Verification. Findings of NAACL 2025. https://aclanthology.org/2025.findings-naacl.158/
