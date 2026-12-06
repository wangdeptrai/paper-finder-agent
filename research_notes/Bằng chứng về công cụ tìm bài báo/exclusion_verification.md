# Exclusion / negation constraint verification, especially against full text (prior work vs. REFINE)

Notes dated 2026-12-03. REFINE here means: for each top candidate and exclusion, retrieve full-text passages with queries built only from the excluded concept; an LLM returns violated / explicitly excluded / no violation found / unknown with a required exact quote; compared with a topic-query full-text control at equal budget; evaluated with planted violations.

Reading depth: "[opened]" = the page or PDF was fetched in this session (mostly abstract pages or HTML read through a summarising fetch tool; re-check numbers before quoting them in a paper). "[snippet]" = seen only in a search-result summary; treat as unverified. This was a limited search, not a systematic review.

## 1. Which works address negation/exclusion constraints, and do any use full text?

### Takeaway
Negation/exclusion in retrieval is a crowded area in 2024-2026, but the opened works act on query embeddings, first-stage scores or rerank scores over passages or short documents. I found none that checks an exclusion against the full text of scientific papers with a quote-bound state, although Ai2 Paper Finder, systematic-review screeners and PaperQA2 each already contain parts of that pipeline.

### Cited Findings
Benchmarks
- NevIR (EACL 2024): ranks two documents differing only by negation; many state-of-the-art IR models do no better than random; cross-encoders best, then late interaction, then bi-encoders and sparse. [opened] — [arXiv 2305.07614](https://arxiv.org/abs/2305.07614)
- NevIR reproducibility/extension: listwise LLM rerankers did best but stayed below humans; only cross-encoders and listwise LLM rerankers did reasonably on both NevIR and ExcluIR; fine-tuning on one did not reliably transfer to the other. [opened] — [arXiv 2502.13506](https://arxiv.org/abs/2502.13506)
- ExcluIR: 3,452 manually annotated exclusionary queries, 70,293 training queries with positive/negative documents; existing retrievers struggle; a gap to humans remains after training. [opened] — [arXiv 2404.17288](https://arxiv.org/abs/2404.17288); published in AAAI proceedings [snippet] — [AAAI OJS](https://ojs.aaai.org/index.php/AAAI/article/view/33451/35606)
- Coverage Under Contradiction / CoverageBench-Negate (CIKM 2026, 5 pages): 63,372 original/edited document pairs. An LLM negates a nugget, localises the verbatim supporting span, rewrites only that span, then passes deterministic checks and an LLM judge. An out-of-family judge (Gemma-4-31B) confirmed all three criteria on only 78% of pairs; on a 120-pair human audit, annotators rated "edited document no longer supports the original" at 88% and 58%. BM25 preferred the original in about 84% of tiny-edit pairs; dense retrievers stayed near chance. It evaluates first-stage retrievers only, not verifiers. [opened, PDF text] — [arXiv 2610.37162](https://arxiv.org/pdf/2610.37162)
- ComLQ: complex logical queries including negation, with a metric (LSNC@K) for top-K results violating negation conditions. [snippet] — [AAAI OJS](https://ojs.aaai.org/index.php/AAAI/article/view/40706)
- AutoResearchBench: agentic scientific-literature discovery that depends on detailed paper content; best models about 9.39% accuracy (Deep Research) and 9.31% IoU (Wide Research, collect all papers meeting conditions). It is not specifically an exclusion benchmark. [opened, abstract] — [arXiv 2604.25256](https://arxiv.org/abs/2604.25256)

Methods
- NS-IR / NegConstraint (ACL 2025): neuro-symbolic first-order-logic alignment and connective constraints to rerank for negative-constraint queries; releases the NegConstraint dataset. [opened] — [arXiv 2505.22299](https://arxiv.org/abs/2505.22299)
- E-SENS (arXiv, Aug 2026): training-free; GPT-4o mini splits a query into target and "trap" intents; score = original similarity minus beta times trap similarity. The LLM does not score or inspect documents. On ExcluIR, beta=0.10 reduces average violation by 0.074-0.106 with recall change between -0.0009 and +0.0014. It states that a document-level penalty cannot separate passing mentions from real violations and suggests passage- or span-level verification as future work. The fetch noted an inconsistency about how beta was chosen and no statistical uncertainty. [opened] — [arXiv 2608.30130](https://arxiv.org/html/2608.30130v1)
- EXCISE (arXiv, Aug 2026): late-interaction query-side method (detect excluded span, re-embed top-100, demote); ExcluIR success@10 from 0.058 to 0.691 on one backbone; releases X-Bench (1,860 exclusion queries, three tiers, GPT-4.1 generated). Authors note it cannot recover gold documents missed by first-stage retrieval. [opened, first 100k characters only] — [arXiv 2608.05497](https://arxiv.org/html/2608.05497v1)
- DEO: training-free positive/negative sub-query embedding optimisation, evaluated on NegConstraint and NevIR. [snippet] — [arXiv 2603.09185](https://arxiv.org/pdf/2603.09185)
- CoDeR: dense retrieval separating topical relevance from constraint compatibility, including exclusion. [snippet] — [arXiv 2606.13204](https://arxiv.org/abs/2606.13204)

Systems that read paper text and judge criteria
- Ai2 Paper Finder: splits semantic criteria into sub-criteria judged separately by an LLM from title, abstract and matched search snippets (labelled with section titles, so body text can enter); the blog names exclusions such as "fairness papers that do not discuss race or gender" as a known weakness, as well as criteria spread across different parts of a paper. [opened] — [Ai2 blog](https://allenai.org/blog/paper-finder)
- ReviewPilot (arXiv, Oct 2026): systematic-review agent with inclusion and exclusion criteria; title/abstract screening plus full-text eligibility; extraction requests verbatim excerpts and page numbers from up to 400,000 characters of PDF text and marks a field "verified" if an excerpt is located. The authors state that locating an excerpt shows textual presence, not semantic support. Reported gains do not establish performance on unseen reviews (prompts refined on the evaluation pools). [opened, searched PDF text] — [arXiv 2610.21042](https://arxiv.org/pdf/2610.21042)

### Inferences
Closeness to REFINE (my judgement):

| Work | Exclusion | Full text | Quote | Query built from excluded concept | Equal-budget control |
|---|---|---|---|---|---|
| NevIR, ExcluIR, NegConstraint/NS-IR, CoverageBench-Negate | yes | no (passage/doc scoring) | no | no | no |
| E-SENS, EXCISE, DEO | yes | no | no | yes in a sense (trap/excluded intent used as a score penalty) | no |
| Ai2 Paper Finder | weak, self-reported | snippets only | not stated | not stated | no |
| ReviewPilot-style screeners | yes (screening criteria) | yes | yes (extraction; located by string search) | no (whole text sent to model) | no |
| PaperQA2 ContraCrow (section 2) | no (claim contradiction) | yes (chunks) | no exact-quote requirement described | no | no |

- Using the excluded concept as a separate retrieval signal is NOT new (E-SENS's trap query, EXCISE's excluded-span detection). The difference is purpose: they penalise scores, REFINE fetches evidence for a verifier.
- Quote-then-locate is NOT new (ReviewPilot does it; it cites a commercial tool offering evidence quotes with exclusion reasons).
- The defensible niche is the combination plus the controlled comparison (excluded-concept passage query vs. topic query at equal inspection budget, same verifier). That is an ablation-sized empirical claim, not a new task or architecture.
- E-SENS's stated future work (passage/span verification to separate mentions from violations) is the most direct published motivation for REFINE.
- Do not write "first"; write "we are not aware of", with the search date and scope.

### Gaps
- No exhaustive search of OpenReview or ACL Anthology; the OpenReview-targeted query returned nothing on point.
- Full texts of NevIR, ExcluIR and NS-IR were not read, so per-model numbers are omitted.
- Internals of current Asta, Elicit, Undermind and similar commercial tools on exclusions are not documented in anything I opened.
- QUEST (set-difference queries) was not reopened in this session; see the earlier project note `refine_novelty.md`.
- Publications dated after the search index (late 2026) may be missing.

## 2. Which works do disconfirming / refutation-oriented evidence retrieval for constraint checking?

### Takeaway
Retrieving evidence against a statement is established in fact checking and scientific contradiction detection (negated-claim queries, separate support and contradiction pipelines, full-text contradiction agents). I found none that applies it to checking a user's exclusion constraint on candidate papers.

### Cited Findings
- "Contradiction to Consensus" (arXiv 2602.18693): collects evidence for both the original and the negated form of a claim from Wikipedia, PubMed and Google, then an LLM verifies on the aggregate. [opened, abstract] — [arXiv 2602.18693](https://arxiv.org/abs/2602.18693)
- Contradiction-aware biomedical QA (arXiv 2603.17580): argues dense retrievers over-rank agreeing passages and miss refutations, so support and contradiction retrieval are decoupled. SciFact proxy (188 claims): adversarial multi-query dense retrieval gave contradiction MRR 0.023, the final BM25+filter variant 0.750. Official TREC BioGen 2025 human-judged strict contradiction precision was only 5.00%. The trap itself is not measured directly and the fetch flagged placeholder references, so treat with caution. [opened] — [arXiv 2603.17580](https://arxiv.org/html/2603.17580)
- PaperQA2 ContraCrow: retrieves full-text chunks per claim and returns reasoning, a Likert score and cited chunks (no exact-quote requirement described). On 93 biology papers it flagged 6.85% of 3,180 claims; experts agreed with 70% of 100 sampled flags. [opened, first 100k characters] — [arXiv 2409.13740](https://arxiv.org/html/2409.13740v2)
- FVA-RAG: falsification queries to find counter-evidence; reported falsification rate 24.5% to 29.3% with a counter-evidence-enriched corpus. [snippet] — [arXiv 2512.07015](https://arxiv.org/pdf/2512.07015v2)
- COUNTERREFINE: follow-up queries for supporting and conflicting evidence after a draft answer. [snippet] — [arXiv 2603.16091](https://arxiv.org/pdf/2603.16091)
- An older study found a BERT retriever erred more when retrieving refuting evidence for false claims than supporting evidence for true claims. [snippet] — [arXiv 2112.07618](https://www.arxiv.org/abs/2112.07618)
- SciFact: claim verification with SUPPORT/REFUTE labels and rationale sentences over abstracts (EMNLP 2020); cited from the earlier project note, not reopened. — [arXiv 2004.14974](https://arxiv.org/abs/2004.14974)

### Inferences
- "Search for the violation" is a standard counter-evidence retrieval idea; REFINE should cite this line and claim only the application (exclusion constraints in paper finding) and the controlled measurement.
- An exclusion differs from claim refutation: the violating passage usually *affirms* use of the concept. A query naming the excluded concept is therefore a plain concept lookup, not adversarial retrieval. Calling REFINE "refutation-first" is accurate for the goal (try to falsify "this paper satisfies the exclusion") but may overstate the retrieval mechanism.
- The contradiction-MRR results above come from a tiny proxy set and should not be used to predict that excluded-concept queries will beat topic queries.
- Failure to find a violation is not proof of satisfaction; REFINE's separate "no violation found" state matches this and should be stated as a design choice.

### Gaps
- No opened work compares counter-evidence queries against topic queries at an equal passage/inspection budget with the verifier held fixed. This is absence in a limited search only.
- I found no work on disconfirming retrieval specifically for user constraints in scholarly search.

## 3. Which works use planted/synthetic violations to test LLM verifiers, and how do small models handle use-versus-mention?

### Takeaway
Planting errors or contradictions to measure LLM detection is common (ContraDetect, FLAWS, document-audit contamination, CoverageBench-Negate edits), so the method is not novel, though I found no planted "paper actually uses excluded concept X" set. Use-versus-mention is documented as hard even for GPT-4 in a social-media setting; I found no study of it for ~4B models or for scientific method mentions.

### Cited Findings
Planted/synthetic evaluations
- ContraDetect (in PaperQA2): LitQA2 pairs rewritten so half are false statements contradicted by their source papers and half true; at threshold 8, 73% accuracy, 88% precision, 7% false positive rate, AUC 0.842; 98% "lack of evidence" on 42 hand-written no-evidence statements. [opened] — [arXiv 2409.13740](https://arxiv.org/html/2409.13740v2)
- FLAWS: 713 paper-error pairs with LLM-inserted claim-invalidating errors; five frontier models; best (GPT-5) 39.1% identification accuracy at k=10. [opened, abstract] — [arXiv 2511.21843](https://arxiv.org/abs/2511.21843)
- Planted document contamination (Gemini 3.0 Pro): 450 injected contaminants in 150 papers, 180 scored over 60 documents; recovery about 50% single document, 60% small batch, 2.8% large batch with fabricated findings; semantic reversals recovered at 50%; authors recommend mechanical verification of every finding against source text; batch size and retrieval are confounded. [opened, abstract] — [arXiv 2609.09696](https://arxiv.org/abs/2609.09696)
- LLM judges on document currency: matched controls with removed record links; judges often deferred to an incomplete record (e.g., Gemma 4 26B caught 13/24 without the record and 0/24 with it). [opened, abstract page] — [arXiv 2611.01311](https://arxiv.org/abs/2611.01311)
- CoverageBench-Negate's LLM-edited pairs needed independent-judge and human validation, with notable disagreement (figures in section 1). [opened] — [arXiv 2610.37162](https://arxiv.org/pdf/2610.37162)
- SPOT (contrast case, real not planted errors): 83 papers, 91 errors; best recall 21.1%, precision 6.1%. [snippet] — [arXiv 2505.11855](https://arxiv.org/abs/2505.11855)

Use vs. mention and negation
- Gligorić et al. (NAACL 2024): language models fail to distinguish use from mention; GPT-4 was best yet misclassified mentions as use in 20.00% (hate speech) and 23.44% (misinformation) of counterspeech cases; average error ranged 12.22-16.38% (hate) and 13.64-37.22% (misinformation) across GPT-3.5 variants and GPT-4; prompting that teaches the distinction reduced errors. [opened, PDF text] — [ACL Anthology](https://aclanthology.org/2024.naacl-long.331/), [arXiv 2404.01651](https://arxiv.org/pdf/2404.01651)
- Truong et al. (2023): GPT-neo, GPT-3 and InstructGPT show insensitivity to the presence of negation, poor capture of its lexical semantics and failures to reason under negation. [opened, abstract] — [arXiv 2306.08189](https://arxiv.org/abs/2306.08189)

### Inferences
- "Mention" in REFINE (related work, "we do not use X", comparison baseline, future work) differs from Gligorić's counterspeech setting; transfer the concept, not the error rates. None of the models there is a ~4B open model.
- The planted set should include hard negatives: related-work mention, "unlike X, we...", X used only as a baseline (needs an explicit annotation rule on whether that violates), future work, explicit "we do not use X", and synonym/abbreviation violations with no literal term. Report false-violation rate on these separately from recall on true violations.
- Quote verification cannot catch use-mention errors: a mention quote is exact and still wrong. This is probably the most important validity threat to state.
- Plant at varied section positions and score the funnel separately: planted passage retrieved, model asserts violation, quote located inside the planted span. This separates the query effect (REFINE vs. topic control) from verifier skill.
- Because the excluded-concept query lexically matches planted sentences, synthetic plants containing the literal concept name may favour REFINE by construction. Include paraphrased plants and naturally occurring violators, and validate plants by hand (CoverageBench-Negate shows LLM-only edit validation is unreliable).

### Gaps
- No study found of use-versus-mention for ~4B models, for "paper uses method/dataset X" judgements, or for exclusion verification. Citation-function / method-usage classification literature (used vs. merely cited) was not searched adequately and is worth a follow-up.
- No public planted-violation dataset for exclusion constraints over scientific full text was found.
- No evidence on expected effect size of excluded-concept vs. topic passage queries.
- The repo's own verifier failed its reliability gate (project record, CLAUDE.md); nothing found here changes that.
