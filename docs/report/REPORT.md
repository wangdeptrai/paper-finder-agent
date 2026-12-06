# An Auditable Paper-Finder Agent with Refutation-First Exclusion Checking

## 1. Problem and scope

Given a plain-language description of wanted papers, an agent should return real, relevant papers. We focus on requests with hard conditions, especially exclusions ("... excluding methods that require labeled training data"), where a result can be topically excellent and still unacceptable. The work covers (O1) a comparison of Asta Find Papers with Google Scholar, (O2) our own agent, and (O3) one added capability, REFINE.

**Main findings (exploratory, 20 queries, labels merged from AI and human judgments).** (1) Our agent and Asta are indistinguishable in top-10 ranking quality; both are ahead of Scholar on average, but not significantly after correction. (2) The systems return largely different relevant papers: 383 of 453 are in only one system family's top ten. (3) REFINE finds more violations than a topic-targeted control, but on real papers it also raises many false alarms because it confuses mentioning a concept with using it. REFINE as implemented is therefore **not** shown to help users.

## 2. O1: Observation, comparison and related work

### 2.1 Method

Twenty test queries were fixed beforehand (4 simple, 3 navigational, 3 metadata, 4 compositional, 4 exclusion, 2 emerging). The same text was run in Asta, Google Scholar (S-A, natural language) and our agent; a keyword reformulation in Scholar (S-B) is a separate sensitivity analysis. Top-ten results were pooled, deduplicated and labeled blind to system and rank, with topical relevance (0-3) judged apart from each constraint. An AI assistant, not independent researchers, wrote the queries; four of them (`test-simple-01`, `test-neg-01`, `test-neg-03`, `test-comp-02`) were later used to tune retrieval. Results for Asta and Scholar were collected on 25-30 November 2026 through an AI-operated in-app browser. This deviates from the plan's rule that Scholar be queried manually, and from its randomized order, sentinel repeats and matching window (logged as DEV-2026-11-30-02/04).

### 2.2 How Find Papers works

**Documentation.** Ai2 describes Paper Finder as hand-coded components with model decisions at key points [A1, A2]. A query analyzer feeds a planner that routes to a sub-flow; the semantic sub-flow reformulates the query, searches dense indices and the Semantic Scholar keyword API, follows citations over several rounds, and has a model judge each candidate against sub-criteria before ranking by relevance and metadata [A2]. The public code is a frozen snapshot that differs from the live product [A1]. The March 2025 announcement names negated semantic criteria (for example "fairness papers that do not discuss race or gender") as hard, and says metadata queries are rough [A2]. On Ai2's own PaperFindingBench, Paper Finder scores 39.7 ± 3.1 against 26.4 ± 3.9 for a ReAct agent with gpt-5 [6]; this is a vendor measurement on a benchmark derived from its internal evaluation, and we found no peer-reviewed independent precision or recall measurement of Find Papers.

**Observations.** In a pilot (4 queries, 25-26 November) each result carried a grade, a one-sentence justification, per-criterion tags, an evidence view and a citation count; result sets held 44 to 75 papers. For `test-neg-01` Asta split the exclusion into its own criterion but read "labeled data" as human-provided labels. For `test-comp-02` its per-paper criteria omitted the request to exclude surveys although its answer claimed it, an auditability gap and not proof of a ranking error. Since the current interface exposes per-criterion evidence, REFINE must differ through checked full-text refutation and abstention, not through explanations alone.

**One tag checked against the paper.** For `test-neg-01` the top result was OpenScholar [5], tagged "Excludes relevance judgments or labeled data" because it has "an unsupervised retriever ... and no supervised retrieval labels". The retriever claim is correct. The pipeline also contains a reranker fine-tuned on relevance scores that Llama-3-70B-Instruct assigned to query-passage pairs ([5], Methods), and the ablation shows that removing reranking is among the largest losses. If model-generated judgments count as labels, the tag is wrong; if only human annotation counts, it is defensible but its stated reason omits the reranker. This is one result on one query and says nothing about how often such tags fail. The author read the paper and agrees with this reading (3 December 2026).

### 2.3 Google Scholar

A preliminary query returned thousands of results at once, with citation-network papers on the first page despite an exclusion, and no decomposition or per-condition explanation. Automated collection hit a CAPTCHA, which we did not bypass. In the later browser collection, Scholar returned ten results for all 20 queries in both arms. For `test-comp-02` several first-page titles were surveys despite the exclusion, and the keyword arm changed rankings substantially (`test-neg-03` pulled in browsing-agent papers). Displayed years for three same-title records conflicted across systems, so the pool lists both years and leaves year constraints unresolved for such pairs.

### 2.4 Strengths and weaknesses

From our 20-query comparison (§5.2), the case checks above and documentation. Category means rest on 2-4 queries each and are descriptive.

| System | Strengths | Weaknesses |
|---|---|---|
| Asta Find Papers | Best on compositional queries (nDCG@10 0.92); P@5 0.95; per-criterion evidence | A displayed criterion can be read narrowly or justified incompletely (§2.2); negation is a self-reported weak point [A2] |
| Google Scholar | Level with the others on simple (0.92) and emerging (0.97) queries; 117 relevant papers no other system showed | Weak on compositional (0.50) and navigational (0.49) queries; returned 9 of the 11 labeled exclusion violators, mostly surveys; no per-condition explanation; at most 1,000 results and limited Boolean search [21] |
| Our agent | Best on navigational queries (0.88); replayable, quote-bound certificates | Behind Asta on compositional queries (0.75); weak retrieval on LitSearch; slow (144 s for one observed search); unreliable verifier |

The less obvious point is that strengths do not transfer across query types, and that low overlap makes the systems complements more than substitutes.

### 2.5 State of the art and where the two systems sit

*Agentic search:* PaSa trains an agent that searches, reads and selects references [1]; PaperScout learns when to search or expand [2]; PaperRegister indexes papers hierarchically for finer-than-abstract queries [3]; PaperQA2 [4] and OpenScholar [5] ground synthesis in retrieval; AstaBench [6] evaluates research agents. *Retrieval:* LitSearch [7] and BRIGHT [8] show that literature and reasoning-heavy queries remain hard; SPECTER [9] embeds papers from citations; reciprocal rank fusion [10] merges lists; models can expand queries [11]. *Constraints:* retrievers degrade as conditions multiply [12], and decomposition helps reranking but hurts first-stage retrieval [13]; ExcluIR benchmarks exclusion [14], NS-IR reranks by logical consistency [15], and E-SENS penalizes similarity to the excluded concept [16]. *Control and verification:* Adaptive-RAG [17], HALT [18], Table-as-Search [19] and FIRE [20] adapt retrieval depth, stopping, constraint tracking and verification.

| Family | Examples | Search control | What the paper is judged on |
|---|---|---|---|
| Ranked-list search | Google Scholar (classic) | user iterates | undisclosed ranking; no per-condition judgment |
| AI screening over search | Scholar Labs [22] (not tested here) | question split into aspects | explains how each paper addresses the question |
| Hand-coded agentic pipeline | Find Papers [A2]; our agent | fixed flows with model decisions | per-criterion model judgment |
| Learned search policy | PaSa [1], PaperScout [2] | agent decides to search, expand or stop | trained relevance selection |
| Full-text synthesis | PaperQA2 [4], OpenScholar [5] | tool or feedback loops | retrieved passages; output is an answer, not a paper set |

This grouping is ours; we found no survey dedicated to agentic paper search. Complete retrieval is still unsolved: on ScholarQuest the best system reaches 0.312 Recall@100 and Google Scholar 0.082 [23], and its authors, who overlap with PaperScout's, report that agents treat an excluded concept as a positive keyword.

## 3. O2: Design and implementation

A FastAPI service runs a bounded LangGraph: `plan → retrieve → certify → [inspect → [widen]] → rank`.

- **plan:** a local 4B model (`qwen3.5:4b`, Ollama, 6 GB GPU) proposes constraints; proposals not grounded in the request are discarded and a regex parser is the fallback. The original query is never rewritten. The client also accepts any OpenAI-compatible endpoint; the demonstration video uses a hosted model for speed, and every number in this report comes from the local model.
- **retrieve:** the exclusion clause is removed from provider queries so that forbidden vocabulary does not steer keyword search; Semantic Scholar and OpenAlex results are fused by reciprocal rank fusion [10], following [13].
- **certify:** year, venue and survey type are decided in code; the model judges semantic constraints on the top ten abstracts, and an asserted state must quote the abstract exactly or becomes `unknown`.
- **inspect / widen / rank:** open-access full-text inspection (O3); confirmed violations rank last and unresolved states earn no bonus.

Every run stores provider payloads, certificates, the action trace, prompt and source hashes and the model digest, and can be replayed. Failures stay visible as warnings and `unknown`, never as invented results. On 12 development queries the model planner found 4/4 exclusions and 10/10 topic conditions (2 spurious), against 3/4 and 0/10 for the regex parser.

## 4. O3: REFINE, refutation-first exclusion checking

**Need.** Reading only abstracts cannot reveal that a method uses the excluded ingredient, and the absence of a word proves nothing.

**Idea.** For each top candidate and exclusion, REFINE retrieves full-text passages with queries built only from the excluded concept. The model returns `violated`, `explicitly excluded`, `no violation found` or `unknown`; the first two require an exact quote and passage locator, and "no violation found" never counts as satisfaction.

**Boundary to prior work.** Negation-aware retrieval [14-16], iterative verification [20], evidence-based stopping [18], constraint tables [19] and fine-grained full-text search [3] exist, and live Find Papers shows per-criterion evidence. E-SENS [16] uses the excluded concept to penalize scores and does not verify passages; ReviewPilot applies exclusion criteria at abstract screening and locates verbatim excerpts in full text during data extraction [24]; telling use from mention is a known model weakness [25]. We claim none of these, and we are not aware (limited search, 3 December 2026) of work combining full-text exclusion checks with an equal-budget topic-query control. The contribution under test is narrow: paper-level full-text falsification of exclusions with typed abstention and auditable locators, against matched controls.

**Controls and measures.** B4 judges abstracts only; B5 reads the same number of full texts with topic-based passage selection; R0 is REFINE. All three start from one frozen snapshot per query, and B5 and R0 share caps of 4 full texts, 8 model calls and 8,000 output tokens. Primary measures are FalseAccept@5 and ViolationRecall, with UsefulVerified@5, nDCG@10 and cost; paired bootstrap intervals and exact permutation tests with Holm correction, exploratory with at most eight queries.

## 5. Results

### 5.1 Verifier reliability (48 development pairs)

Thresholds were set before any run (valid JSON ≥ 0.95, state accuracy ≥ 0.70, quote validity ≥ 0.95, unknown rate ≤ 0.60); labels come from one AI annotator, so accuracy means agreement with it.

| `qwen3.5:4b` configuration | Valid JSON | State accuracy | Decision |
|---|---|---|---|
| Frozen request (thinking on, 768 tokens) | 0.00 | 0.00 | NO-GO: empty answers |
| Thinking disabled | 1.00 | 0.31 | NO-GO |

With thinking disabled, 13 of 18 asserted semantic states carried a valid quote (0.72); typical errors read a mention of a concept as its use. Two benchmark flaws limit this result: the prompt omitted year and venue, and quote validity was first computed after invalid quotes were removed. **Consequence:** semantic certificates are suggestions to check, not verified facts. A four-query pilot with tuned queries and unmatched variants is superseded and not used as evidence.

### 5.2 External comparison (merged AI and human labels, exploratory)

The primary pool has 517 query-paper pairs from Asta, Scholar S-A and the agent variants B4, B5 and R0 on all 20 queries, each from one shared snapshot (eight O3 queries run 29 November, the other twelve 2 December under a later source hash; DEV-2026-12-02-01/03). The labels merge AI-drafted judgments (earlier passes, an evidence-bounded assistant revision, and the local model for newly pooled pairs; all passed an exact-quote audit with no remaining unsupported assertion) with the project owner's own judgments, merged by the owner. The owner checked a 519-pair predecessor pool (`owner_attestation.json`); 504 of the 517 final labels are carried from it, and the other 13, added afterwards by the local model, have not been checked by the owner. The merge was done by one annotator, and item-level decisions and an agreement statistic were not recorded, so we call them merged AI and human labels, not independent gold. The four tuned queries are included in the means and also reported separately below. Scholar S-B is analysed in a separate sensitivity pool; no other cell is missing.

| Arm | Queries | nDCG@10 | P@5 |
|---|---:|---:|---:|
| Asta Find Papers | 20 | 0.843 | 0.950 |
| Agent B5 (generic full text) | 20 | 0.847 | 0.920 |
| Agent B4 (abstract only) | 20 | 0.834 | 0.920 |
| Agent R0 (REFINE) | 20 | 0.817 | 0.910 |
| Scholar S-A | 20 | 0.693 | 0.830 |

B4, B5 and R0 rank identically on the twelve queries without an exclusion, so they differ only on the eight exclusion queries. Over 20 queries (exact sign-flip test, query bootstrap, Holm over three comparisons) R0 minus Asta is -0.026 in nDCG@10 (95% interval -0.122 to +0.067; 9 wins, 2 ties, 9 losses; Holm p=0.61), so the agent and Asta are indistinguishable here. R0 minus Scholar S-A is +0.124 (-0.002 to +0.265; Holm p=0.19) and Asta minus Scholar S-A is +0.150 (+0.025 to +0.284; unadjusted p=0.041, Holm p=0.12); neither gap survives correction.

**By query type** (nDCG@10, descriptive):

| Type (queries) | Asta | Scholar S-A | Agent B5 | Agent R0 |
|---|---:|---:|---:|---:|
| simple (4) | 0.900 | 0.916 | 0.965 | 0.965 |
| navigational (3) | 0.686 | 0.485 | 0.875 | 0.875 |
| metadata (3) | 0.771 | 0.645 | 0.746 | 0.746 |
| compositional (4) | 0.920 | 0.497 | 0.752 | 0.726 |
| exclusion (4) | 0.849 | 0.722 | 0.841 | 0.717 |
| emerging (2) | 0.906 | 0.969 | 0.922 | 0.922 |
| four tuned queries | 0.902 | 0.725 | 0.899 | 0.859 |
| 16 untuned queries | 0.828 | 0.685 | 0.834 | 0.806 |

The ordering holds on the 16 untuned queries. **Overlap:** of 453 pooled papers graded relevant, the agent variants showed 181, Asta 189 and Scholar 168; 383 appeared in only one of the three (agent 127, Asta 139, Scholar 117). Note that 453 of 517 pooled pairs were graded relevant: the labels are lenient, so scores sit near a ceiling and separate the systems poorly.

**External anchor.** We ran the agent's retrieval stage (no model verification) on a seeded sample of 100 of the 597 LitSearch queries [7], matching published gold papers by normalized title. Recall@5 is 0.115 (95% CI 0.06-0.18) and Recall@20 is 0.145 (0.08-0.215). This is far below published figures (e.g. BM25 about 0.40 Recall@5), but the setups differ: live APIs instead of the fixed 64,000-paper corpus, title matching that misses variant titles, keyword search over long questions, and Semantic Scholar degraded on 40 queries. We read it as a warning: our retrieval layer is weak on research-question queries, and the nDCG@10 above is measured on a pool built from the systems themselves, so it says little about papers none returned.

### 5.3 O3 results

**Real queries.** B5 and R0 opened the same 31 full texts (40 versus 38 model calls; 11,904 versus 9,688 answer tokens). The pool holds 11 violating papers, in three of the eight queries (`test-comp-01`, `test-comp-02`, `test-neg-01`). FalseAccept@5 is 0 and ViolationRecall is 0 for all three variants; UsefulVerified@5 is 0.675 (B4), 0.700 (B5) and 0.700 (R0). R0 minus B5 on nDCG@10 is -0.075 (95% interval -0.122 to -0.034; Holm p=0.25). We therefore do **not** show on real queries that refutation-first checking helps, and R0 ranked below the generic control. This test could hardly succeed: 10 of the 11 violating papers were returned only by Scholar or Asta, so the agent never inspected them. Unresolved exclusions fill nearly every top-five list.

**Inspector on real papers** (post-run design, DEV-2026-12-03-02). To remove the retrieval step, we ran the inspector on the 11 labeled violators and on relevant, not-violated control papers of the same three queries, found in OpenAlex by exact title.

| Readable full texts | generic flagged | refine flagged |
|---|---:|---:|
| violators, method exclusions (3) | 1 | 2 |
| violators, "no surveys" (5) | 0 | 1 |
| controls (24) | 0 | 8 |

The AI assistant read each flagged quote (not the whole paper). All four flags on violators quote the paper's own use; only one of the eight control flags does (a violation the labels missed). The other seven quote other people's work or something that does not establish use. By this reading, 4 of 11 refine flags are supported, against 1 of 1 for generic. The "no surveys" case is also mis-framed: the regex parser used here words it as "use surveys", and the service decides survey type from metadata instead.

**A possible fix** (post-hoc, designed after seeing these errors, not in the service). A second call asks whether the flagged sentence says the authors themselves use the concept. On the 12 real flags it kept all 5 supported ones and rejected 5 of 7 unsupported ones; on 64 sentences written by the assistant it separated own use from mention without error. This is a direction to test on fresh data, not a measured improvement: the real set is tiny and was used to motivate the check, and the written sentences are easy.

**Planted violations** (synthetic full texts, dev topics, same code and budget; hypotheses fixed beforehand, DEV-2026-12-02-02). Because real queries hold few violations, we built texts with known truth: eight invented topics, five seeds, 40 texts per condition. *Violator* texts say in Methods that the paper uses the forbidden concept; *decoy* texts say it does not; *related* texts mention it only in Related Work, attributed to others; *clean* texts never mention it.

| Condition (n=40 each) | generic: marked violated | refine: marked violated |
|---|---:|---:|
| violator | 30 (75%; 95% CI 60-86) | 40 (100%; CI 91-100) |
| decoy, explicitly not used | 0 (CI 0-9) | 0 (CI 0-9) |
| related-work mention only | 0 (CI 0-9) | 3 (7.5%; CI 3-20) |
| clean | 0 (CI 0-9) | 0 (CI 0-9) |

Every detection quoted the planted passage. Refine found all 10 violators that generic missed and none the other way (exact McNemar p=0.002); generic answered `no_violation_found` on those 10, which is unresolved, not a clearance. Refine's cost is three false alarms where the text said others rely on the concept. This supports a narrow claim: replacing the topical query by a disqualifier query lets a 4B verifier find a planted violation more often at equal budget, at some cost in false alarms on discussion-only mentions. It does not estimate real-world accuracy: texts are templated and carry one planted sentence that names the concept literally, which favours a concept-targeted query. The real-paper test above shows that the clean false-alarm rate here does not carry over.

**Error analysis.** (0) Use versus mention is REFINE's main failure: an exact quote can be accurate while the verdict is wrong. (i) The 4B verifier is the bottleneck: 21% of asserted abstract-stage answers lacked a verbatim quote and were downgraded to `unknown`, consistent with the failed gate in 5.1. (ii) Violations are rare, and most are surveys that discuss a forbidden method without using it, so a located quote is not proof of violation; 13 model-flagged candidates with quotes were exported for human adjudication and not used as labels, to avoid circularity. (iii) Open-access full text covers only part of the candidates, and 60 of 517 pairs have only a title. (iv) Semantic Scholar degraded on four of the 20 agent snapshots.

## 6. Limitations

Queries were written by an AI and few contain exclusions; the O3 test on real queries has three informative queries. Labels merge AI-drafted and human judgments, done by one annotator (the owner), with no item-level decisions recorded and therefore no agreement statistic; 13 of the 517 pairs were added later by the local model and not checked by the owner. Scholar and Asta results came from an AI-operated browser, and live systems change over time. The verifier failed its reliability gate, the planted test uses synthetic text, and the real-paper flags were read only by the assistant, from the quoted sentence. Open-access full text may favor some fields, and the retrieval layer is weak on LitSearch. Ranking demotes only exclusion violations: a paper whose year is contradicted can still outrank one that meets it (found on 5 December; 6 of 198 top-ten slots in each agent variant's saved evaluation runs; not fixed, so that code and results still match). This is a single-person project.

## 7. Use of AI tools

AI assistants were used for literature synthesis, planning, code, tests, query authoring, browser-driven collection of the Asta and Scholar results, draft relevance labels (a local model, a gateway model and the assistant itself, which the owner merged with the owner's own labels) and drafting this report. Checking their output mattered: we found a pooling bug that changed the pilot conclusion, a verifier benchmark with two design flaws, pilot variants without matched work, an AI-written research note whose citations largely did not support its claims, a rebuilt pool that omitted 58 abstracts, which made 19 valid quotes look unsupported, a report sentence claiming owner verification of 13 labels that had not been checked, and a research summary that gave a wrong error rate for a cited paper and overstated what another one does. References [A1]-[20] were opened and checked on 2026-11-29 and [21]-[25] on 2026-12-03; sources that could not be confirmed were left out.

**Division of work.** The project owner set the goals and constraints (for example, running the final stages on one local model and stopping a larger one), decided which results to use, and merged the AI-drafted and human labels, without recording item-level decisions. Draft labels, most analysis, the browser collection and the report text were produced by AI assistants; the merged labels and the analysis have not been independently re-derived by a second person.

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
- [21] Haddaway et al. The Role of Google Scholar in Evidence Reviews and Its Applicability to Grey Literature Searching. PLoS ONE 10(9), 2015. https://doi.org/10.1371/journal.pone.0138237
- [22] Google. We're introducing Google Scholar Labs to answer your research questions, 2025. https://blog.google/products-and-platforms/products/education/google-scholar-labs/
- [23] Pan et al. ScholarQuest: A Taxonomy-Guided Benchmark for Agentic Academic Paper Search in Open Literature Environments. arXiv:2606.20235, 2026.
- [24] Xue et al. ReviewPilot: A Multi-Agent System for Screening and Data Extraction in Systematic Reviews. arXiv:2610.21042, 2026.
- [25] Gligorić et al. NLP Systems That Can't Tell Use from Mention Censor Counterspeech, but Teaching the Distinction Helps. NAACL 2024. https://aclanthology.org/2024.naacl-long.331/
