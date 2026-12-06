# REFINE (refutation-first full-text exclusion checking, ~4B local LLM): novelty positioning, reliability techniques, controlled experiment, ablations

Scope note: I opened the arXiv abstract pages listed below (not full texts, except where stated). Anything not opened is under Gaps. Project facts (invariants, budgets, matched runs) come from CLAUDE.md in the repo.

## 1. Prior work on negation/exclusion, claim verification with quotes, refutation-first prompting; is REFINE novel?

### Takeaway
Negation/exclusion is a well-documented weakness of retrievers (NevIR, ExcluIR, QUEST, NegConstraint), but these works benchmark or fix first-stage/rerank scoring. I found no opened source that does full-text, quote-grounded exclusion verification of scientific papers. That gap is the defensible niche, but "refutation-first" as a prompting idea is not new and only has modest evidence. Position REFINE as an evidence-protocol and measurement contribution, not as a new retrieval model or a proven accuracy gain.

### Cited Findings
- NevIR: benchmark of document pairs differing only by negation; most state-of-the-art IR models score no better than random ranking; cross-encoders best, then late interaction, bi-encoders and sparse worst; EACL 2024 — [arXiv 2305.07614](https://arxiv.org/abs/2305.07614)
- ExcluIR: 3,452 manually annotated exclusionary queries plus 70,293 training queries (positive/negative doc pairs); retrievers struggle, fine-tuning helps but a human gap remains; generative retrieval does better (AAAI-25 per search result) — [arXiv 2404.17288](https://arxiv.org/abs/2404.17288), [search listing](https://arxiv.org/html/2404.17288v1)
- QUEST: 3,357 entity-seeking queries with implicit set operations (intersection, union, difference), e.g. "shorebirds that are not sandpipers"; negation and conjunction queries hardest, ACL 2023 — [arXiv 2305.11694](https://arxiv.org/abs/2305.11694)
- NegConstraint (from "Logical Consistency is Vital"): queries with negative constraints; NS-IR reranks with first-order-logic-based alignment and connective constraint; code and data released — [arXiv 2505.22299](https://arxiv.org/abs/2505.22299). Dataset sizes (136/123/107 queries, 3,000 distractor docs) come only from a search-result summary, not the paper — [search result](https://arxiv.org/pdf/2505.22299)
- Search results also list a negation taxonomy paper ([2507.22337](https://arxiv.org/html/2507.22337v1)), a SIGIR'25 NevIR/ExcluIR reproducibility study that finds listwise LLM rerankers best but below humans ([2502.13506](https://arxiv.org/html/2502.13506v1)), and ComLQ ([2511.12004](https://www.arxiv.org/pdf/2511.12004)). I did not open these; treat as unverified.
- SciFact: 1.4K expert-written claims, task is to retrieve abstracts that SUPPORT or REFUTE a claim and select rationale sentences; EMNLP 2020 — [arXiv 2004.14974](https://arxiv.org/abs/2004.14974). This is the closest antecedent for "label plus rationale from the paper", but it is claim-vs-abstract, not exclusion-vs-full-text.
- Attributed QA: framework for evaluating whether LLM answers are attributable to sources; abstract mentions reproducible evaluation and an automatic metric that correlates with human judgment (the AIS name is not on that page) — [arXiv 2212.08037](https://arxiv.org/abs/2212.08037). Search snippets report AttributionBench finds automatic attribution evaluation hard (about 80% macro-F1 for fine-tuned GPT-3.5, snippet only) — [AttributionBench](https://arxiv.org/pdf/2402.15089)
- Confirmation bias: eleven LLMs propose confirming rather than falsifying tests in a rule-discovery task; prompting to consider counterexamples raised discovery rates from 42% to 56% on average — [arXiv 2604.02485](https://arxiv.org/abs/2604.02485). This is the best opened support for "falsification-oriented instructions help", but the task is a toy number-triple game, not verification.
- FVA-RAG: treats the first answer as a draft and issues falsification queries to find contradicting evidence (snippet only, not opened) — [search result](https://arxiv.org/html/2512.07015v2)
- A search snippet reports a pre-registered study finding that gains from a "Popperian" prompt measured by LLM-as-judge are fragile (not opened) — [search result](https://arxiv.org/pdf/2606.06454)

### Inferences
- Prior work shows the problem (retrievers ignore negation) but mostly in scoring models over short passages. REFINE differs on three axes: (a) the exclusion is checked against full text, (b) a state is asserted only with an exact quote at matching source depth, (c) absence of evidence stays "unresolved" and earns no bonus. The combination, not any single idea, is the plausible novelty. This is my judgement from a limited search, not proof that no prior work exists.
- "Refutation-first" is a prompt-framing/query choice (search the passage index for the excluded concept). The repo already isolates this: `generic_fulltext` and `refine` differ only in the passage query and have identical budgets. So the honest claim is "does querying for the violation beat querying for the topic, at equal budget", an ablation-sized claim.
- Suggested wording: "We study whether violation-targeted passage retrieval plus quote-bound verification improves detection of exclusion violations at fixed inspection budget with a 4B local model." Avoid: "novel", "reliable", "outperforms Asta/Scholar" unless human labels support it. CLAUDE.md already states the local verifier failed its reliability gate; the paper must say so.
- Related-work framing: negation in IR (NevIR/ExcluIR/QUEST/NegConstraint) -> claim verification with rationale (SciFact) -> attribution/quote faithfulness -> falsification prompting (limited evidence).

### Gaps
- BRIGHT and "BRIGHT-like" reasoning-intensive retrieval: not opened; cannot cite.
- No exhaustive search for scientific-paper search agents that already do exclusion checking (e.g., Asta/Paper Finder internals). A negative search result is not proof of novelty; do a dated, documented search before claiming "first".
- Did not open full texts of NevIR/ExcluIR/QUEST/NegConstraint, so no per-model numbers.

## 2. Reliability techniques for ~4B models

### Takeaway
Constrained decoding fixes format, not correctness, and can hurt answer accuracy if the schema forces an immediate answer. Self-consistency evidence for small models is mixed to negative at small scale. An NLI/fact-check cross-encoder is a feasible, cheap second verifier. Abstention via answer stability is promising but tested mostly on multiple-choice QA. Evidence directly on 4B models for this task does not exist in what I opened; test locally.

### Cited Findings
- Constrained decoding on five 0.6B-4B models, 14 tasks: schema validity went from 78.6-92.9% to 100%, semantic errors persisted ("CD's reach ends exactly where schema conformance ends") — [arXiv 2609.23742](https://arxiv.org/abs/2609.23742)
- "Constraint Tax" (Qwen2.5 0.5B/1.5B, SmolLM2-1.7B): hard answer-only schema raised validity 61.5% to 100% but cut accuracy 19.7% to 11.0%; a 3B model still showed a tax; recommendation "reason free, constrain late"; report validity, accuracy and wrong-but-valid rate separately — [arXiv 2605.26128](https://arxiv.org/abs/2605.26128)
- Majority voting (N=5) on Qwen-2.5-0.5B and Gemma-3-1B (GSM8K, MATH-500, n=200-400): self-consistency flipped correct greedy answers to wrong on 3-10.5% of prompts; always-SC dominated by gating; authors limit claims to N=5, <=1B, math — [arXiv 2611.11201](https://arxiv.org/abs/2611.11201)
- "Second Guess": adds an "I don't know" option and checks answer stability; four open models 2B-8B, four multiple-choice benchmarks; 10.81% composite risk improvement — [arXiv 2605.25394](https://arxiv.org/abs/2605.25394)
- MiniCheck-FT5 (770M): fact-checking against grounding documents at roughly GPT-4 accuracy, claimed 400x cheaper; LLM-AggreFact benchmark; EMNLP 2024; code at Liyan06/MiniCheck — [arXiv 2404.10774](https://arxiv.org/abs/2404.10774)
- Search snippets (unopened) say consistency signals are not reliable standalone abstention scores — [search result](https://arxiv.org/pdf/2607.08065)

### Inferences
- Repo already uses quote validation (`evidence.py`) as a hard post-hoc filter; this is a stronger, task-specific reliability layer than schema decoding. Keep it. If adding schema decoding, let the model write quote/reasoning first, then the label field last.
- Feasible in days: (1) a MiniCheck or DeBERTa-NLI cross-encoder as an independent second opinion on (quote, exclusion statement) pairs, with agreement required for "violated"; (2) k=3 sampled votes only on borderline cases, never to upgrade UNKNOWN; (3) abstain (UNKNOWN) when quote validation fails or votes disagree. All three can only make the system more conservative, which suits the evidence invariants.
- Because small-model self-consistency can flip correct answers, evaluate it as an ablation instead of assuming it helps.
- A DeBERTa-NLI model is not named in anything I opened; MiniCheck is the verified option. Whether NLI models handle scientific exclusion statements ("does not use X") is untested here.

### Gaps
- No opened evidence on 4B-scale (Qwen3.5-4B) verification, NLI cross-encoders on scientific exclusion, or calibration of quote-grounded labels.
- Did not open DeBERTa NLI model cards or conformal prediction papers.

## 3. Controlled experiment without noisy labels: planted violators

### Takeaway
Create ground truth by construction. Take papers where the exclusion status is known or edit passages to insert a known violation, then measure detection recall/precision per method at fixed budget. This avoids dependence on AI or human relevance labels.

### Cited Findings
- No source opened describes this exact protocol. It borrows the minimal-pair idea of NevIR (documents differing only by negation) — [arXiv 2305.07614](https://arxiv.org/abs/2305.07614) — and SciFact-style rationale labels — [arXiv 2004.14974](https://arxiv.org/abs/2004.14974).

### Inferences (design proposal, mine, not from a source)
- Counterfactual insertion: pick N full-text papers confirmed (by regex/human check) not to mention concept X. Create paired copies: clean, and "planted" with one inserted sentence at a random depth (body, methods, late section) stating the paper uses X, in several surface forms (explicit, paraphrase, abbreviation, in a table caption, negated decoy such as "we do not use X"). The negated decoys measure false positives.
- Naturally known violators: papers whose abstract does not mention X but whose body does (find by exact string search in TEI), used with an exclusion query for X. Ground truth is a string match plus a short human spot check of ~50 cases.
- Conditions at identical inspection budget: abstract-only; generic_fulltext (topic query); refine (excluded-concept query); optional oracle (full text given). Metrics: recall of planted violations, precision on clean and decoy copies, rate of UNKNOWN/UNREADABLE, locator exactness (quote verified and located in the planted sentence), budget slots used. Report bootstrap CIs and per-position/surface-form breakdown.
- Sizing: ~100-200 papers x 3 variants is feasible with a local 4B model in days. Use dev queries only; freeze the planting script and seeds before running.
- Caveat to state: planted sentences are easier or odder than natural text, so this measures detection under retrieval depth and budget, not real-world prevalence.

### Gaps
- No known public benchmark of "paper uses X" exclusion with full-text ground truth was found in what I opened.

## 4. Ablations that make a null/negative result valuable

### Takeaway
Because the repo already holds retrieval and abstract judgments fixed (snapshot/matched runs) and budgets identical, any difference is attributable to the passage query and verification protocol. A null result is informative if the ablations show where the pipeline loses violators.

### Inferences (proposals)
- Funnel analysis: for each planted/known violator, record whether it was (1) retrieved into top N, (2) readable, (3) given an inspection slot, (4) the violating passage in the retrieved passages, (5) model asserted violated, (6) quote validated. Attributes loss to a stage; a null overall effect still yields "bottleneck is passage retrieval/readability, not the verifier".
- Passage query ablation: stripped topic vs excluded concept vs both vs random passages (control for "any full text helps").
- Verifier ablation: 4B model alone, quote-validation off/on, + NLI/MiniCheck agreement, + k=3 vote, schema-constrained vs free-then-label; report wrong-but-valid rate separately (per Constraint Tax).
- Oracle verifier: give the gold passage to the model to separate retrieval failure from reading failure.
- Budget sweep: recall vs inspection slots 1..K, to show where refine and generic converge.
- Model size: 4B vs a larger endpoint (the repo supports an OpenAI-compatible endpoint), reported as a side analysis.
- Pre-register hypotheses and thresholds in DEVIATION_LOG.md before running; report null and negative results with CIs.

### Gaps
- No evidence collected on expected effect sizes; power depends on pilot variance.

## 5. What NOT to do

- Do not tune prompts, thresholds or voting rules on test queries; use `data/queries/dev_queries.jsonl`. Report the four already-tuned test queries separately (per CLAUDE.md).
- Do not claim semantic verification is reliable; the repo's own reliability gate failed. Do not claim novelty of "refutation-first prompting" in general: the opened evidence shows only modest gains from falsification-style instructions in a toy task ([2604.02485](https://arxiv.org/abs/2604.02485)).
- Do not present AI labels as human labels; do not use LLM-as-judge as the sole evidence for gains (snippet-level warning, unverified: [2606.06454](https://arxiv.org/pdf/2606.06454)).
- Do not add self-consistency or hard JSON schemas as assumed improvements; evidence for small models is mixed to negative ([2611.11201](https://arxiv.org/abs/2611.11201), [2605.26128](https://arxiv.org/abs/2605.26128)).
- Do not let any new verifier upgrade UNKNOWN/NO_VIOLATION_FOUND to a positive state; keep the evidence invariants and equal budget caps.
- Do not run old scripts that overwrite frozen/pilot files; new results go under `artifacts/v5/` with dated DEVIATION_LOG entries.
- Do not cite BRIGHT or the unopened papers listed under Gaps until read.
- Do not generalize planted-violator results to natural prevalence.
