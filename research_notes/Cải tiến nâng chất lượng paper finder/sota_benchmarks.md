# SOTA academic paper search agents and benchmarks (2024-2026): what a 20-query local-4B vs Asta vs Google Scholar trial should adopt, cite, and avoid

Sourcing note: "opened" = fetched and read this session. Items marked (search-snippet only) came from a web-search summary and were not opened. Items marked (unverified) are not backed by any opened source.

## 1. What protocols/metrics do PaSa, LitSearch, PaperFindingBench (and SPAR) use; how large; how are labels obtained?

### Takeaway
LitSearch is the only one with fixed-corpus, human-checked ground truth and plain Recall@k. PaSa-RealScholarQuery (50 q) and SPARBench (50 q) use pooled candidates judged by humans (SPARBench with LLM pre-filtering). PaperFindingBench (333 q) uses LLM-judged rubric criteria and an *estimated* recall, so it is not a recall benchmark in the classic sense. All are small or semi-synthetic, which is the credible context for a 20-query trial.

### Cited Findings
**LitSearch (EMNLP 2024)**
- 597 questions (351 inline-citation questions rewritten by GPT-4 from S2ORC paragraphs, 246 author-written about their own papers); corpus 64,183 ACL/ICLR papers; every question manually checked, tagged broad (~20 or fewer matching papers) or specific (~5 or fewer), quality score kept only if 1 or 2 — [arXiv HTML v2](https://arxiv.org/html/2407.18940v2)
- Metrics: Recall@5 (specific), Recall@20 (broad) — [arXiv HTML v2](https://arxiv.org/html/2407.18940v2)
- Baselines: BM25 about 40% R@5 avg; GritLM-7B 74.8% (+24.8 pts over BM25); GPT-4o reranking on top 79.2% (+4.4); Google Search, Google Scholar and Elicit at most 42.8% on a sampled set of specific questions — [arXiv HTML v2](https://arxiv.org/html/2407.18940v2)
- Stated limitations: some questions too easy/OOD, author-written easier than expected, English only, not exhaustive eval — [arXiv HTML v2](https://arxiv.org/html/2407.18940v2)
- Data and eval scripts: HF `princeton-nlp/LitSearch` (configs `query`, `corpus_clean`, `corpus_s2orc`); `eval/retrieval/build_index.py` and `evaluate_index.py`; retrievers BM25, GTR, Instructor, E5, GRIT — [GitHub](https://github.com/princeton-nlp/LitSearch)

**PaSa (ACL 2025)**
- Crawler + Selector agents, both Qwen2.5-7B; trained on AutoScholarQuery (synthetic, GPT-4o queries from related-work sections of ICLR23/ICML23/NeurIPS23/ACL24/CVPR24; test set 1,000) with SFT then PPO on 8-16 H100s — [arXiv HTML v2](https://arxiv.org/html/2501.10120v2)
- RealScholarQuery: 50 queries filtered from real queries submitted by AI researchers to the PaSa demo; query date 2024-10-01; candidate pool = authors' manual search + PaSa + Google + Google Scholar + ChatGPT + Google-with-GPT-4o; CS professors judged ~76 candidates per query; avg 15.82 answers/query (median 9) — [arXiv HTML v2](https://arxiv.org/html/2501.10120v2)
- Metrics: Recall@20/50/100 and precision (for agents) — [arXiv HTML v2](https://arxiv.org/html/2501.10120v2)
- Absolute RealScholarQuery recall@20/50/100: Google 0.1834/0.2342/0.2535; Google Scholar 0.1514/0.2155/0.2809; Google+GPT-4o 0.2020/0.2573/0.2946; PaSa-7b 0.5798/0.6563/0.6929 — [arXiv HTML v2](https://arxiv.org/html/2501.10120v2)
- Google baselines used the serper.dev API with `site:arxiv.org` and a `before:` date cut (not the literal Google Scholar UI); the opened page did not state how Google Scholar itself was run — [arXiv HTML v2](https://arxiv.org/html/2501.10120v2)
- Selector test (200 pairs): PaSa-Selector F1 0.85 vs GPT-4o 0.80 vs Qwen2.5-7B 0.55 (the untuned 7B has recall 0.38) — [arXiv HTML v2](https://arxiv.org/html/2501.10120v2)
- Release: HF `pasa-dataset` incl. RealScholarQuery test.jsonl (50), `metrics.py`, checkpoints pasa-7b-crawler/selector; needs a serper.dev key; entry `run_paper_agent.py` — [GitHub](https://github.com/bytedance/pasa)
- The abstract's headline "+37.78% recall@20 over Google+GPT-4o" is a relative figure; the absolute baseline is 0.20 — [arXiv abs](https://arxiv.org/abs/2501.10120)

**PaperFindingBench (AstaBench, ICLR 2026)**
- 48 navigational + 43 metadata + 242 semantic queries (333 total); subset of Ai2's internal Paper Finder eval, deliberately hard for Paper Finder; sourced from Paper Finder and OpenSciLM logs plus LitSearch and PaSa queries — [AstaBench paper, appendix E.2](https://arxiv.org/pdf/2510.21652) (read via extracted PDF text)
- Labels: navigational/metadata gold set = executable code over Semantic Scholar APIs; semantic queries have no full gold set: small known-good set plus LLM-generated weighted relevance criteria (about a fifth manually verified), judged by an LLM against evidence snippets the agent must return — same source
- Metrics: F1 for navigational/metadata; for semantic, harmonic mean of nDCG and recall@estimated-set-size, where set size = union of lenient Paper Finder variants times 2-10; scores averaged over all queries — same source
- Scores (Table 12): Asta Paper Finder 39.7 +/- 3.1 on PaperFindingBench ($0.063/query), 90.7 on LitQA2-FullText-Search; best ReAct baselines gpt-5 26.4, claude-sonnet-4 20.3 — same source
- Caveats: AstaBench's Paper Finder is a "frozen-in-time subset" with different indices/APIs from the product; the product is "expanded and continuously developed" — same source. A later astabench 0.3.1 instruction change raised general-agent scores and roughly doubled cost on search tasks — [Ai2 AstaBench blog](https://allenai.org/blog/astabench)

**SPAR / SPARBench (arXiv 2507.15245)**
- 50 queries (35 CS, 15 biomed); candidates from arXiv, PubMed, OpenAlex, Semantic Scholar = 198K docs, pruned by Qwen2.5-7B to 3K, Qwen2.5-72B to 2K, then graduate-student annotators to ~560 relevant (avg 12/query); baselines include Google, Google+GPT-4o, Google Scholar, ChatGPT search, PaSa, Paper Finder — [arXiv PDF](https://arxiv.org/pdf/2507.15245) (read via extracted text)
- (search-snippet only) RefChain raised recall (0.13 to 0.15) but lowered precision (0.22 to 0.16) on SPARBench; claimed +56% F1 on AutoScholar and +23% on SPARBench. Self-reported; main table not verified.

**Ai2 Paper Finder (blog, Mar 2025)**
- Pipeline: query analyzer, planner routing to specific/semantic/metadata/author flows, LLM query reformulation, 3 dense indices + S2 keyword API, citation following, LLM relevance judgments split into sub-criteria, bandit over sources; frozen open-source snapshot released Aug 2025; the live product is not fully open — [Ai2 blog](https://allenai.org/blog/paper-finder)
- Self-reported LitSearch result searching several million S2 papers (not the benchmark corpus): 89% of queries with a "perfectly relevant" paper (fast mode 85%). This is not Recall@k — [Ai2 blog](https://allenai.org/blog/paper-finder)
- Own stated weaknesses: metadata queries rough, negated criteria, numeric ranges, unknown vocabulary, very long queries — [Ai2 blog](https://allenai.org/blog/paper-finder)

### Inferences
- Ai2 lists "negated criteria" as a weakness, and PaperFindingBench metadata queries include negation; an exclusion-focused test set is a defensible differentiator for this project.
- None of these gives human-judged precision at a fixed cutoff over a union pool across systems for ~20 queries; the PaSa protocol (union pool, expert judgment, Recall@k on the pooled relevant set) is the closest template and cheap to replicate at n=20.

### Gaps
- PaperFindingBench dev/test split sizes and whether all 333 queries are public: not found in the opened text.
- SPARBench public release not confirmed.

## 2. Which could be run cheaply here with a local 4B model, as an external anchor?

### Takeaway
LitSearch is the cheapest, cleanest anchor (public corpus, scripts, Recall@5/20), but it tests a retriever over its 64K-paper corpus, not live web search; a 4B model can only plug in as query rewriter/reranker. PaSa's RealScholarQuery (50 q, public file) is the best fit for the Google/Google Scholar framing, but its labels come from a pool built from the compared systems and are AI/arXiv-biased.

### Cited Findings
- LitSearch ships dataset, 64K corpus and eval scripts with 5 baseline retrievers; BM25 reference about 40% R@5 and GritLM 74.8% — [GitHub](https://github.com/princeton-nlp/LitSearch), [arXiv HTML v2](https://arxiv.org/html/2407.18940v2)
- RealScholarQuery test.jsonl (50 queries) and `metrics.py` are in the PaSa repo; its Google baseline needs a serper.dev key — [GitHub](https://github.com/bytedance/pasa)
- PaSa training needs 8-16 H100; released 7B checkpoints are for inference — [arXiv HTML v2](https://arxiv.org/html/2501.10120v2), [GitHub](https://github.com/bytedance/pasa)
- PaSa and LitSearch queries are reused inside PaperFindingBench, so there is overlap — [AstaBench paper](https://arxiv.org/pdf/2510.21652)

### Inferences
- Suggested anchors: (a) a random 50-100 query sample of LitSearch through the project's retrieval + 4B rerank, reporting R@5/R@20 beside the BM25 reference; (b) the 50 RealScholarQuery queries (or a stratified 20) through the agent, Recall@20/50 against published labels, with the pool-bias caveat. Published labels let you compare to published Google Scholar numbers without re-scraping.
- Whether OpenAlex/S2 covers LitSearch's gold papers (ACL/ICLR) should be checked first (unverified).

### Gaps
- No opened source reports a 4B model on either benchmark; expected score unknown.

## 3. Weaknesses of Google Scholar / Asta comparisons

### Takeaway
Google Scholar has no API and discourages automation; published comparisons mostly used Google-proxy APIs. Asta/Paper Finder is a moving product, and the product, the open snapshot and the AstaBench version differ. Label pooling and LLM judging add bias.

### Cited Findings
- PaSa's "Google" baselines run through serper.dev with arXiv/date restrictions — [arXiv HTML v2](https://arxiv.org/html/2501.10120v2)
- PaSa's relevance pool includes the compared systems' outputs, a pool-bias risk — [arXiv HTML v2](https://arxiv.org/html/2501.10120v2)
- Google Scholar rate limiting: CAPTCHA cannot be avoided at very high request rates; HTTP 429 means wait about 24 hours — [Harzing/Publish or Perish](https://harzing.com/resources/publish-or-perish/tutorial/google-scholar/captchas)
- (search-snippet only, secondary, not opened) Google ToS prohibit automated access without permission; Scholar's robots.txt disallows /scholar; enforcement via CAPTCHA/IP blocks — [CASRAI entry](https://www.casrai.org/dictionary/term/google-scholar-api)
- AstaBench's Paper Finder differs from the product and open snapshot; instruction changes shifted baseline scores — [AstaBench paper](https://arxiv.org/pdf/2510.21652), [Ai2 AstaBench blog](https://allenai.org/blog/astabench), [Ai2 Paper Finder blog](https://allenai.org/blog/paper-finder)
- LitSearch's Google/Scholar/Elicit figures are on a sampled set only (max 42.8% R@5) — [arXiv HTML v2](https://arxiv.org/html/2407.18940v2)

### Inferences
- Legitimate: your own manual, rate-respecting, date-stamped Google Scholar and Asta runs on the same 20 queries with one judging rubric; published numbers cited as context, labelled by benchmark, metric and k.
- Misleading: putting your 20-query numbers next to PaSa 0.58 recall@20, LitSearch 74.8% R@5 or Paper Finder 39.7/90.7 as if comparable (different corpora, pools, metrics, difficulty; PaperFindingBench is selected to be hard for Paper Finder); calling serper "Google" numbers "Google Scholar"; presenting pooled-set recall as true recall; quoting relative gains (+37.78%) as absolute; automating Scholar or bypassing CAPTCHA (also forbidden by this repo's rules).
- With 20 queries, report paired per-query results, bootstrap CIs, and win/tie/loss, not just means.

### Gaps
- Google's own ToS/robots text not opened; no source quantifies Asta or Scholar result drift, so record access dates.

## 4. Published small-model retrieval techniques feasible locally in days

### Takeaway
Opened sources support dense over BM25 retrieval, LLM reranking of top candidates (+4.4 pts), a fine-tuned 7B selector beating prompted GPT-4o, and Paper Finder's multi-source + sub-criteria judging. PaSa's table shows an untuned 7B is a poor recall-oriented judge.

### Cited Findings
- GritLM-7B beats BM25 by 24.8 R@5 points; GPT-4o reranking adds 4.4 — [arXiv HTML v2](https://arxiv.org/html/2407.18940v2)
- Untuned Qwen2.5-7B as selector: precision 1.0, recall 0.38, F1 0.55 vs 0.85 fine-tuned — [arXiv HTML v2](https://arxiv.org/html/2501.10120v2)
- Paper Finder recipe: query reformulation, multiple indices, citation following, sub-criteria LLM judging — [Ai2 blog](https://allenai.org/blog/paper-finder)
- (search-snippet only) SPAR RefChain decomposition trades precision for recall; SciRAG uses adaptive retrieval and citation-graph filtering for QA synthesis — [SciRAG arXiv](https://arxiv.org/abs/2511.14362)
- OpenScholar: 8B model, 45M-paper datastore, self-feedback loop; ScholarQABench has 2,967 queries and 208 long-form answers; a QA/citation benchmark rather than paper-set retrieval — [arXiv abs](https://arxiv.org/abs/2411.14199)

### Inferences
- Feasible in days: open embedding model first stage, RRF with keyword search (repo already has RRF), pointwise rerank of top 20-50 abstracts with the 4B or a small cross-encoder, OpenAlex citation expansion; ablate each on LitSearch. Do not trust a 4B model for recall-critical decisions.
- Cross-encoder-specific results (bge-reranker, MonoT5 on scientific search) were not found in opened sources (unverified).

### Gaps
- No opened source measures <=4B models in paper-search agents; SciRAG/OpenScholar numbers not verified beyond abstracts.
