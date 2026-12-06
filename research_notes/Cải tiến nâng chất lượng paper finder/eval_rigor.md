# Evaluation rigor for a small (20-query) IR / LLM-agent study with AI-drafted labels

Scope note: sources below were opened with WebFetch. Several arXiv fetches returned only the abstract (flagged "abstract only"). Items marked [UNVERIFIED] come from search snippets or general statistical knowledge, not from an opened source.

## 1. How to validate LLM relevance judgments against humans (sample size, kappa/alpha, CIs, bias, circularity)

### Takeaway
Validate at the label level (per query-document pair), not only at the system-ranking level. Report kappa with a CI, check the confusion matrix, and treat any single prompt as one sample from a spread of possible results. Do not let the judging LLM share lineage or components with the system under test.

### Cited Findings
- Thomas et al. tuned a GPT-4 prompt against TREC-Robust qrels (3,000 stratified pairs). The best prompt reached kappa = 0.64. Across 32 prompt variants kappa ranged 0.20 to 0.64. Across 42 paraphrases of the best prompt, mean kappa spanned 0.50 to 0.72 (empirical 95% CI 0.50-0.71). So one prompt's kappa is a noisy single draw. — [Thomas et al. (HTML)](https://arxiv.org/html/2309.10621v3)
- In the same paper the LLM said "not relevant" more often than TREC assessors (44% vs 33%). It agreed with TREC on 68% of its "not relevant" calls and 94% of its "relevant" calls. About 1.6% of labels were lost to unparsable output. Report the confusion matrix and the parse-failure rate, not only kappa. — [Thomas et al.](https://arxiv.org/html/2309.10621v3)
- Reference human-human kappa values quoted there: crowd 0.24-0.52, lab workers 0.58, trained assessors 0.52. Use these as a ceiling for what "good" agreement means. — [Thomas et al.](https://arxiv.org/html/2309.10621v3)
- Thomas et al. list their own limits: one model, zero-shot prompts only, labels may under-rate long documents, and optimising toward LLM labels risks overfitting to model quirks. — [Thomas et al.](https://arxiv.org/html/2309.10621v3)
- Faggioli et al. pilot (GPT-3.5, YouChat) found weak-to-moderate agreement: kappa 0.38 (TREC-8 binary), 0.07 (YouChat, TREC-8), 0.40 and 0.49 (TREC-DL 2021 graded), 0.26 on re-judging. On TREC-8 the model matched human non-relevant labels 90% of the time but relevant labels only 47%. LLM judgments were less sensitive: 65% of run pairs distinguished under MAP versus 72% with human labels. — [Faggioli et al. (HTML)](https://arxiv.org/html/2304.09161v2)
- Faggioli et al. recommend comparing LLM and human labels on a shared pool and analysing label and system-ranking correlation before sharing LLM-based judgments. They also recommend disclosing the paradigm, prompts and hyperparameters. They describe a four-point spectrum: human, AI-assisted, human-verified, fully automated. They call AI assistance "the most credible path". — [Faggioli et al.](https://arxiv.org/html/2304.09161v2)
- Faggioli et al. list concerns: circularity (a model that judges and ranks may inflate itself and penalise systems built on different principles such as BM25), style bias (e.g. scientific language), correlated judgments across LLMs, opacity and non-reproducibility when providers change models. — [Faggioli et al.](https://arxiv.org/html/2304.09161v2)
- Soboroff: retrieval and judging are both relevance prediction, so an LLM judge is the same kind of model as the system. Judging by LLM can penalise systems that improve on the judge, because they retrieve unjudged documents treated as non-relevant. The paper's bottom line is "don't use LLMs to create relevance judgments for TREC-style evaluations." It allows LLMs as a checker of assessors' work, with caution, or as noisy training data, not as the basis of rigorous evaluation. — [Soboroff (HTML)](https://arxiv.org/html/2409.15133); abstract at [arXiv](https://arxiv.org/abs/2409.15133)
- Soboroff cites Alaofi et al.: LLM false positives were tied to query-term overlap, so lexical cues can outweigh meaning. (Second-hand; Alaofi was not opened.) — [Soboroff](https://arxiv.org/html/2409.15133)
- Clarke and Dietz (circularity demonstration on TREC RAG 2024): re-ranking systems with the Umbrela LLM judge and then evaluating with Umbrela raised discordant system pairs from about 8% to 18%. Kendall tau dropped from 0.84 to 0.63 (top 60) and 0.44 (top 20). Twelve systems scored above 0.95 under Umbrela nDCG but only 0.68-0.72 under manual nDCG. — [Clarke and Dietz (HTML)](https://arxiv.org/html/2504.19076)
- Clarke and Dietz guardrails: do not use an LLM evaluation procedure that is embedded in the system under test. Reserve an LLM family for evaluation only, or use several judges excluding any related to the system. Check agreement per query-document pair. Keep a hidden held-out topic set. Insert flipped or adversarial labels to detect rubber-stamping by human verifiers. Re-validate when the LLM version changes. Treat automatic judging as support for human-verified benchmarks. They cite Panickssery and Liu et al. for LLM self-preference (second-hand). — [Clarke and Dietz](https://arxiv.org/html/2504.19076)

### Inferences
- For this project, the judge should not be qwen3.5:4b nor any model in the REFINE verifier path. The repo's own reliability gate already failed for the local verifier, so label generation with a different, stronger judge family plus a human-verified subset is the defensible design.
- Sample size for the human-verified subset: [UNVERIFIED, standard statistics] with about 100 pairs and observed agreement near 0.85, a Wilson/bootstrap CI on raw agreement is roughly +/-7 points, and kappa CIs are wider. Stratify the sample by predicted label and by system (include rare/risky strata such as "judge says non-violation" for exclusion queries) and report per-stratum agreement. Use cluster (by-query) bootstrap for CIs because pairs within a query are not independent.
- Report both Cohen's kappa and raw agreement plus per-class (positive/negative) agreement, because kappa is unstable under skewed prevalence. Krippendorff's alpha is useful if more than two raters or missing labels; no source was opened for its thresholds.
- Report the prompt-sensitivity spread (several paraphrases of the judge prompt), following Thomas et al., rather than one kappa.
- Never describe AI labels as human labels (matches CLAUDE.md rule). Label the headline result as "LLM-judged, human-verified on n=...".

### Gaps
- No source opened gives a formula or rule for the minimum number of human-verified items for a kappa CI; the figures above are general statistics. [UNVERIFIED]
- Alaofi et al. ("LLMs can be fooled into labelling a document as relevant") was not opened.
- Krippendorff's alpha methodology was not sourced.
- Thomas et al., Soboroff and Faggioli fetches of the abstract pages returned abstracts only; HTML versions were used for details (Soboroff's HTML was read in the first 100k characters for Faggioli; the last ~4k chars of Faggioli were not read).

## 2. Pooling bias and unjudged documents (condensed lists, nDCG', bpref); reporting missing cells

### Takeaway
Pooled judgments favour systems that contributed to the pool. Condensed-list metrics (nDCG', AP', Q') are the standard simple fix, but they can overestimate effectiveness. Always report the judged fraction at each cutoff and show results under at least two unjudged-handling policies.

### Cited Findings
- Sakai's 2007 "Alternatives to Bpref" proposes removing unjudged documents from the ranked list and applying Q-measure, AP and nDCG to the condensed list (Q', AP', nDCG'), reported as simpler and better than bpref. Source here is a search summary, the paper was not opened. — [Search result: Springer record](https://link.springer.com/doi/10.1007/s10791-008-9059-7)
- A later search snippet says Sakai and Kando found AP' and Q' generally superior to bpref and to RBP including its condensed version, even under judgment bias. Secondhand. — same search results above
- Froebe et al. (2023) reportedly propose bootstrapped nDCG estimation that predicts better than condensed lists, and note that condensed lists often overestimate effectiveness. I could not read the PDF (the fetch returned raw binary), so this rests on a search snippet. [UNVERIFIED] — [Froebe 2023a](https://downloads.webis.de/publications/papers/froebe_2023a.pdf)
- Soboroff notes the mechanism behind the problem: unjudged documents are treated as non-relevant, penalising systems that retrieve outside the judged pool. — [Soboroff](https://arxiv.org/html/2409.15133)
- Soboroff also recounts Aslam and Savell's "popularity contest" explanation of the 2001 random-pool experiment: pool documents are implicitly those retrieved by many systems. (Second-hand.) — [Soboroff](https://arxiv.org/html/2409.15133)

### Inferences
- The repo's pilot already had a pooling bug; the fix is a pool built from the union of all compared systems (Asta, Google Scholar, generic_fulltext, refine, ...) with identical depth, so no system is favoured by pool contribution. If a system added late is not in the pool, label its extra top-k items or report it with a "judged@k" column.
- Recommended report table per system and cutoff: judged@k (fraction of top-k with labels), nDCG@k with unjudged = 0 (lower bound), nDCG'@k on the condensed list (upper-ish bound), and precision on judged only. If conclusions flip between the two bounds, say so rather than choose one.
- Missing cells (Google Scholar queries not collected, unreadable papers) should be shown as explicit blanks in a query x system matrix with counts, and results computed on the common-query subset as well as all available queries. This matches the repo rule "report missing cells as missing".
- Sensitivity analysis: randomly assign unjudged items the pool's relevant rate (or 0 and 1) and show the metric range. [UNVERIFIED as a named method; it is a standard bounds argument.]
- Do not use bpref as the headline metric for this setup (my judgment; the sources opened only describe bpref as the thing condensed lists replace).

### Gaps
- Sakai's paper and the Froebe paper were not opened; numbers about their relative accuracy are unavailable.
- No source opened specifies a threshold for acceptable judged@k.

## 3. Statistical testing with few queries (paired bootstrap, permutation, Holm, effect sizes, power for rare events)

### Takeaway
With 20 queries, use paired tests on per-query differences (randomisation/permutation or paired t, or bootstrap), report effect sizes with CIs rather than only p-values, and correct for multiple comparisons. Avoid Wilcoxon and sign tests as the primary test. Rare events like exclusion violations need a different, event-level analysis with exact CIs.

### Cited Findings
- Smucker, Allan and Carterette (CIKM 2007) compared tests on runs from five TREC ad-hoc tracks. Student's t, bootstrap and randomisation tests largely agree; Wilcoxon and sign tests have poor ability to detect significance and may give false detections. A 2009 follow-up reports little practical difference between randomisation, paired t and bootstrap at 50 topics. These findings come from search summaries; the papers were not opened. Note the 2009 result is at 50 topics, not 20. — [Search result summary](https://uwaterloo.ca/data-systems-group/node/4915); [2009 follow-up](https://uwaterloo.ca/data-systems-group/node/4913)
- Urbano, Lima and Hanjalic (SIGIR 2019) simulate TREC data with known null hypotheses to measure Type I, II and III (wrong sign) errors. In the Type III results the t-test and permutation test produced far fewer errors than Wilcoxon and sign, with the bootstrap in between. Source is a search summary of the abstract-level information. — [Urbano et al. (arXiv)](https://arxiv.org/pdf/1905.11096); [search summary: TU Delft record](https://repository.tudelft.nl/record/uuid:aff400ca-ecfe-40b0-aed6-79ef2ee56afe)
- Parapar et al. are reported (in a search snippet) to criticise using the permutation test as the gold benchmark when comparing tests. Secondhand. — [search results above](https://uwaterloo.ca/data-systems-group/node/4913)

### Inferences
- Plan: primary test = paired randomisation (sign-flip permutation) on per-query metric differences; secondary = paired bootstrap CI of the mean difference (resample queries, 10,000 times); report Cohen's dz or the raw mean difference with CI. With 20 queries the smallest detectable effect is large, so frame results as estimates with intervals, not as "significant/not significant".
- Multiple comparisons: Holm-Bonferroni across the pre-specified family of system pairs (e.g. refine vs generic_fulltext, refine vs abstract-only, refine vs Asta, vs Google Scholar). [UNVERIFIED, no source opened for Holm]. Keep the family small and declared in advance.
- Per-query variance: also show per-query paired differences (dot plot/win-loss-tie counts); with 20 queries, a few queries can dominate.
- Rare events (exclusion violations): count violators at the event level (number of returned papers that are confirmed violators, per system) and report exact (Clopper-Pearson) or Wilson CIs on the violation rate, plus a paired comparison via McNemar/exact binomial on discordant items, clustered by query (use a by-query bootstrap since items within a query are correlated). [UNVERIFIED, general statistics.] If only a handful of violators exist in 20 queries, power is near zero; state it and use the controlled test in section 4 to get more events.
- Report four named subsets separately: dev queries, test queries, and the four test queries already used for tuning (test-simple-01, test-neg-01, test-neg-03, test-comp-02), per the repo rules.

### Gaps
- None of the statistics papers' full texts were opened, so effect sizes at 20 queries (power curves) are not sourced. A power simulation on the repo's own per-query differences would be needed.
- No opened source covers Holm vs. alternatives or cluster-robust methods in IR.

## 4. A stronger test of exclusion/negation handling (NevIR, ExcluIR, synthetic controlled queries)

### Takeaway
A controlled test with known violators is legitimate and valuable, and it complements (does not replace) the 20-query real-query evaluation. NevIR and ExcluIR show the construction patterns: minimally contrasting document pairs, and a pairwise metric that gives no credit for ignoring the exclusion. They test ranking-time understanding of negation, so they test REFINE only if adapted to its setting (scholarly papers, full-text evidence).

### Cited Findings
- NevIR: pairs of documents that differ only in negation, built from CondaQA paragraphs with human-edited versions; paraphrase edits were removed. Crowdworkers wrote one query per paragraph that only one document answers. 2,556 pairs (948 train, 225 dev, 1,383 test). The pairwise metric counts a pair correct only if the order flips correctly for both queries; random is 25%. Three annotators ranked 10 sampled instances all correctly. Most models scored near or below random (sparse/bi-encoders about 2-12%; MonoT5 3B 50.6%). — [NevIR (HTML)](https://arxiv.org/html/2305.07614); abstract at [arXiv](https://arxiv.org/abs/2305.07614)
- ExcluIR: 3,452 manually annotated exclusionary benchmark queries and a 70,293-query training set (abstract); the HTML text reports 74,293 pairs from 90,406 unique documents (the two counts differ in the fetched sources; the abstract says 70,293). Built from HotpotQA document pairs; ChatGPT (GPT-3.5) generated a query relevant to both documents and then a revision that excludes information from the negative document, followed by rephrasing. 17 workers corrected 4,000 sampled instances. The paper reports no inter-annotator agreement and does not explain how 4,000 became 3,452. Metric RR = share of queries where the positive document outranks the negative one (random 50%). BM25 scored 53.48% RR. A "human RR of 100%" is cited, with no description of how it was measured. — [ExcluIR (HTML)](https://arxiv.org/html/2404.17288); abstract at [arXiv](https://arxiv.org/abs/2404.17288)
- ExcluIR findings: existing retrieval models of different architectures struggle with exclusionary queries; training on ExcluIR data helps but a gap to humans remains; generative retrieval has a natural advantage. ColBERT was weakest after fine-tuning (token matching misses exclusion phrases). — [ExcluIR](https://arxiv.org/html/2404.17288)
- ExcluIR also supplies exclusion-specific metrics (delta R@N, delta MRR@N) in addition to RR. — [ExcluIR](https://arxiv.org/html/2404.17288)

### Inferences
- Legitimacy: yes, as a controlled "unit test" of the exclusion mechanism, on condition that it is reported as synthetic/controlled evidence, separate from the real-query results, and that the controlled data is not used for tuning prompts. Both benchmarks treat contrastive pairs as the diagnostic.
- Concrete design for REFINE: (a) take real dev/test topics and, for each, build a candidate set containing known violators and matched non-violators. A violator is a paper whose full text contains the excluded concept in a way the abstract does not mention (buried in methods/experiments), a non-violator is a close paper that does not. Insert the violators via counterfactual editing of passages ("minimal pair": add or remove one sentence about the excluded concept), mirroring NevIR's minimal contrast. (b) Measure: violator detection recall at fixed inspection budget (the repo's equal-budget rule between generic_fulltext and refine), false-flag rate on non-violators, and a NevIR-style pairwise score (flag in the violating version AND not in the neutral version). (c) Vary where the evidence sits (abstract vs deep full text) and how explicit the mention is.
- Because the violators are known by construction, the human-label dependency and pooling bias vanish for this test, and the event count can be raised well beyond what 20 real queries yield. This directly addresses the low-power problem in section 3.
- Caveat to state: a synthetic edit may leak artifacts (the edited sentence style differs from the surrounding text), and ExcluIR's generation by ChatGPT plus lack of reported agreement shows such benchmarks are themselves noisy; therefore human-spot-check a sample of the constructed pairs and report that check.
- Both benchmarks target neural retrievers ranking text, not an agent that inspects full text with an evidence-quote requirement, so their numbers are not comparable to REFINE's; use the construction ideas, not the scores. Optionally run the existing ExcluIR/NevIR test pairs through the abstract-level verifier as a sanity check only.

### Gaps
- Did not verify how NevIR/ExcluIR handle query-document overlap statistics or annotation agreement beyond what is listed.
- No source opened evaluates agent-style (LLM inspection) systems on these benchmarks; I did not search for such work.
- The discrepancy between 70,293 (abstract) and 74,293 (HTML) for ExcluIR was not resolved.

## 5. Pre-registration, reproducibility packaging, honest reporting of tuned queries

### Takeaway
I did not find and open a source on IR-specific pre-registration; the practices below follow from the guardrails in opened sources and from standard practice, and are marked accordingly. The repo's existing SHA-256 locks and deviation log already implement most of this.

### Cited Findings
- Clarke and Dietz recommend a hidden held-out topic set, regular fresh human labels, re-validation when LLM versions change, and documentation of how training data was generated. — [Clarke and Dietz](https://arxiv.org/html/2504.19076)
- Faggioli et al. recommend disclosing the judgment paradigm, prompts and hyperparameters, and stating the paradigm used when releasing data; they note providers can change models without notice. — [Faggioli et al.](https://arxiv.org/html/2304.09161v2)
- Thomas et al. show results vary with small paraphrases, so any single prompt is one sample from a wider range. — [Thomas et al.](https://arxiv.org/html/2309.10621v3)
- Urbano et al. released data and code under an MIT licence as an example of a reproducibility package. — [GitHub reference in search results](https://www.github.com/julian-urbano/sigir2019-statistical)

### Inferences
- Before running the final analysis, freeze and timestamp in the repo (commit hash + SHA-256 manifest, already practised): the query set, judge prompt and model identity, metric code, the list of primary hypotheses (e.g. H1 refine reduces violators vs generic_fulltext at equal budget), the test family for Holm correction, the unjudged-document policy, and the stopping/analysis rules. An OSF or git-tag timestamp serves as the pre-registration. [UNVERIFIED as IR-community norm.]
- Separate primary (pre-specified) from exploratory results in the report. Tag every deviation in DEVIATION_LOG.md with date and reason, as the repo already does.
- Tuned queries: report the four already-used test queries as a separate "contaminated" stratum, and report results with and without them. Do not pool them into the headline number.
- Package: pinned dependency lock, model digest (Ollama digest already stored in run artifacts), prompts and their hashes, raw judge outputs with parse failures, the per-pair label file with source (human/AI), and scripts to regenerate every table. Record the Google Scholar collection protocol and date, since the live system is not reproducible.
- Re-run the judge on a fraction of items to estimate judge self-consistency (temperature 0 repeat or paraphrase), following Thomas et al.'s paraphrase finding.

### Gaps
- I did not find or open sources on pre-registration practice in IR specifically (e.g. OSF templates, SIGIR/ECIR registered-report tracks), so those suggestions are unsourced practice.
- No source opened covers a minimum artifact checklist; ACM artifact-badging guidance was not checked.
