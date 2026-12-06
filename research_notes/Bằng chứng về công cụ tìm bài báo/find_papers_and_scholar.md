# Documented and independently measured strengths and weaknesses: Ai2 Asta "Find Papers" / Paper Finder and Google Scholar

Notes compiled 2026-12-03. Labels used below: **[vendor]** = claim by the tool's maker; **[independent]** = third party; **[informal]** = blog, library guide or personal testing, not a controlled study. Pages were read through a fetch tool that summarizes them, so short quoted phrases should be re-checked against the original before being quoted in a report. AstaBench numbers were read from text extracted from the downloaded PDF.

## How does Paper Finder / Find Papers work, what limits does Ai2 state, and what scores are reported?

### Takeaway
Paper Finder is a hand-built pipeline with LLM decisions at key points (query analysis, routing to sub-workflows, iterative retrieval, LLM relevance judgment against criteria, metadata-aware ranking). Its headline PaperFindingBench score (39.7 +/- 3.1) is vendor-measured, on a vendor-built benchmark that is a subset of Paper Finder's own internal evaluation, with LLM judging.

### Cited Findings
How it works
- [vendor, 2025-03-26] "Semi-rigid flow": a query analyzer extracts metadata and semantic criteria; a planner routes to specific-paper, semantic, metadata-only or author sub-flows; semantic search uses LLM query reformulation, dense indices, the Semantic Scholar API and forward/backward citation following; an LLM scores candidates against generated sub-criteria; ranking mixes relevance with recency and citation count. A default fast mode skips reformulation/iteration; a more exhaustive mode is optional. — [Ai2 blog](https://allenai.org/blog/paper-finder)
- [vendor] Semantic workflow: LLM generates rephrasings, searches snippets, aggregates by paper, also credits papers cited inside matching snippets, then LLM relevance filtering, with a multi-armed bandit over sources. Specific-paper requests use S2 title API, LLM guess grounded by S2, and citation-sentence mining. — [AstaBench paper, App. F.3](https://arxiv.org/pdf/2510.21652)
- [vendor] The open-source repo is a frozen, unmaintained, single-turn snapshot; the live product has multi-turn, clarifications, refusals, and indices not in the public API, and keeps changing. Modes "infer", "fast" (~30 s), "diligent" (~3 min). Needs OpenAI, S2, Cohere and Google keys. README reports no scores. — [allenai/asta-paper-finder](https://github.com/allenai/asta-paper-finder)

Limitations Ai2 states
- [vendor, March 2025, may be outdated] Metadata queries "still rough around the edges"; difficulty when the user lacks the right vocabulary, with overly long queries, criteria spread across parts of a paper, numeric ranges, and **negated criteria**; multi-turn is early ("an OK job"); the system is "quite rigid". — [Ai2 blog](https://allenai.org/blog/paper-finder)
- [vendor] "It is clear that the paper-finding task is far from 'solved,' requiring further work to achieve truly comprehensive results." — [AstaBench paper](https://arxiv.org/pdf/2510.21652)

Scores
- [vendor] LitSearch queries run over several million S2 papers (not the benchmark's 64,183-paper set, so not comparable to published LitSearch numbers): found "perfectly relevant" papers for 89% of queries in full mode (85% fast) and "highly relevant" for 98% (97% fast). This is a per-query found-something rate as summarized by the fetch tool, not recall. — [Ai2 blog](https://allenai.org/blog/paper-finder)
- [vendor, ICLR 2026 version] PaperFindingBench scores (mean +/- 95% CI) and cost per query (USD): Asta Paper Finder (gemini-2-flash, gpt-4o) **39.7 +/- 3.1**, $0.063; Asta v0 37.6 +/- 3.1; ReAct gpt-5 26.4 +/- 3.9, $0.428; ReAct o3 19.3 +/- 3.7, $0.518. LitQA2-FullText-Search (recall@30): Paper Finder 90.7 +/- 6.6, ReAct gpt-5 82.7 +/- 8.6 (intervals overlap). — [AstaBench paper, Table 5](https://arxiv.org/pdf/2510.21652)
- [vendor] Benchmark construction: 333 listed by category (48 navigational, 43 metadata, 242 semantic); Table 2 lists 267 test and 66 validation; computer science; corpus cutoff 2025-06-01. Queries come from PaperFinder and OpenSciLM user logs, LitSearch and PaSa. It is "a subset of our own internal evaluation for our literature-search agent (Asta Paper Finder)". Semantic-query hardness was selected partly using PaperFinder's own failures and ablations. — [AstaBench paper, App. E.2](https://arxiv.org/pdf/2510.21652)
- [vendor] Metric: navigational/metadata queries use F1 against a gold set; semantic queries use harmonic mean of nDCG and recall@estimated, where relevance is LLM-judged and the result-set size is **estimated** by running PaperFinder variants with lenient thresholds and multiplying by 2 to 10. Criteria are LLM-generated, manually checked for one fifth of queries. — [AstaBench paper, App. E.2](https://arxiv.org/pdf/2510.21652)
- Conflict to note: the original blog says Paper Finder scored "over double its closest rival (ReAct)" on PaperFindingBench; a 27 October update says the task instructions changed in astabench 0.3.1, general agents improved, and the blog numbers were not revised. The paper's current table gives 39.7 vs 26.4 (about 1.5x). Do not quote "double". — [AstaBench blog](https://allenai.org/blog/astabench); [AstaBench paper](https://arxiv.org/pdf/2510.21652)

### Inferences
- The benchmark favors comparability with the maker's design goals (own logs, own internal eval subset, pool-size estimate derived from the evaluated system). This is a methodological caveat, not proof of inflated scores. The authors also say the set deliberately includes things their system does poorly.
- PaperFindingBench does not include Google Scholar, so it says nothing about Paper Finder versus Scholar.
- Computer-science-only benchmark: results should not be generalized to other fields.

### Gaps
- Current (late 2026) AstaBench leaderboard values were not checked.
- Which LLMs the live "Find Papers" product uses in 2026, its current corpus size and any updated limitation list were not found.
- Whether negation handling has improved since March 2025 is unknown; I found no measurement.

## What independent evaluations or critiques of Paper Finder / Asta exist?

### Takeaway
I found no peer-reviewed independent study that measures Find Papers' precision or recall. Independent evidence is mostly informal (librarian commentary); the one academic Asta study covers a different feature (literature reports).

### Cited Findings
- [independent, preprint/study, Orduña-Malea and Lopezosa] Evaluated Asta's **Summarise Literature, not Find Papers**: ten queries, two rounds; cited references changed across identical queries, cited documents often did not match retrieved ones; authors conclude this limits reproducibility and transparency. — [arXiv 2606.08301](https://arxiv.org/abs/2606.08301). The UBC wiki dates the study 6 December 2025. — [UBC Wiki](https://wiki.ubc.ca/Asta_(agentic_AI_by_Ai2))
- [informal, librarian, Aaron Tay, 2026-11-18] Describes "AI2 Asta Find Paper" as decomposing the query into explicit relevance criteria and scoring each paper per criterion, presented favorably as more transparent than JSTOR's opaque match tiers. Only the start of the feed was read. — [Tay feed](https://aarontay.substack.com/feed)
- [informal, Aaron Tay, 2025-08-11] Names AI2 PaperFinder among tools with more transparent workflows, and notes these tools "were not designed to be used for systematic reviews". — [What Academic "Deep Research" Is Really For](https://aarontay.substack.com/p/what-academic-deep-research-is-really)
- [informal, librarian guide, last edited 2026-06-15] UBC wiki records a librarian (Dean Giustini) noting that many AI search tools share Semantic Scholar as corpus, and cautions that Asta's promotional claims need testing. It contains no independent evaluation of Find Papers. — [UBC Wiki](https://wiki.ubc.ca/Asta_(agentic_AI_by_Ai2))

### Inferences
- Dependence on Semantic Scholar means coverage gaps of that corpus likely carry over to Find Papers (inference; not measured in sources read).
- A critical comparison should state that Find Papers' quality evidence is mainly vendor-produced.

### Gaps
- Search-result snippets only, **not opened or not confirmed, do not cite without checking**: (a) Aaron Tay's May 2025 X post saying Paper Finder can rank a paper "perfectly relevant" merely because it mentions a relevant paper ([x.com link](https://x.com/aarontay/status/1923576556607492532), fetch returned HTTP 402); (b) Tay's remarks that Asta Paper Finder, Undermind and Consensus had strong top-rank precision but missed the long tail (source post not identified); (c) CiteGuard reportedly measuring Ai2 Paper Finder at 38.5% top-1 / 60.0% top-10 on CiteME ([arXiv 2510.17853](https://arxiv.org/html/2510.17853); the fetched summary did not contain these numbers). Item (c) would be the most useful independent number to verify.
- No librarian-journal review dedicated to Find Papers was found.

## What do methodological studies say about Google Scholar's strengths and limits?

### Takeaway
Google Scholar's measured strength is coverage (88% of citations in the largest comparison read); its documented weaknesses are for systematic searching: 1,000-result ceiling, weak Boolean/field support, no bulk export, opaque citation-influenced ranking, and it is judged inappropriate as a principal systematic-review system.

### Cited Findings
Official documentation
- [vendor] Results are "normally sorted by relevance, not by date"; at most 1,000 results per query; no bulk access; coverage of any single source is not guaranteed; site: searches only the primary version; author: and quoted-phrase operators exist. — [Google Scholar Help](https://scholar.google.com/intl/en/scholar/help.html)

Suitability for systematic searching
- [independent, peer-reviewed, Gusenbauer and Haddaway 2020, Research Synthesis Methods] Compared 28 search systems with query-based tests of precision, recall and reproducibility; only about half were suitable for systematic searches; Google Scholar judged inappropriate as a **principal** search system. Read via the OpenAlex record's abstract (publisher page returned 403). — [OpenAlex record](https://api.openalex.org/works/doi:10.1002/jrsm.1378); DOI https://doi.org/10.1002/jrsm.1378 (not opened successfully)
- [independent, peer-reviewed, Haddaway et al. 2015, PLOS ONE, seven environmental reviews] Overlap with Web of Science 10-67% (title searches), 0.2-19.8% (full-text); Google Scholar missed important literature in five of six case studies; in one review 31.5% of included studies were not in GS; most known studies could be found when searched individually; only 1,000 results viewable; limited Boolean logic; 256-character search string cap (attributed to earlier work); automated IP block after roughly 180 citations/searches; duplicates 1-5% vs 0-0.05% in WoS; grey literature about 40% of title-search results. Conclusion: "should not be used alone for systematic review searches". Data are about a decade old. — [PLOS ONE](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0138237)

Coverage
- [independent, Martín-Martín et al., arXiv version of a 2021 Scientometrics study] 3,073,351 citations to 2,515 highly cited English documents from 2006 in 252 subject categories: Google Scholar found 88% of all citations, Microsoft Academic about 60%, with Scopus, Dimensions (~54%), Web of Science and COCI (28%) lower; authors call GS still the most comprehensive. This measures **citation** coverage, not topical search recall. — [arXiv 2004.14329](https://arxiv.org/abs/2004.14329)

Ranking
- [independent, Beel and Gipp 2009] Reverse-engineering over 1,364,757 articles: citation count weighed heavily in ranking and highly cited articles appear higher more often, but in some queries citation count showed no effect. The authors infer GS suits finding standard literature more than unconventional or minority views. Old; may not reflect today's ranking. — [KOPS record](https://kops.uni-konstanz.de/entities/publication/84c2c75d-567c-4842-ad16-3a9a8f90b811/full)

### Inferences
- Strengths (coverage, known-item lookup) and weaknesses (exhaustive, reproducible, transparent searching) are consistent across the sources.
- "88% coverage" must not be presented as "finds 88% of relevant papers".
- Google Scholar's lack of bulk access and the instruction against automation mean any comparison should collect its results manually.

### Gaps
- No post-2021 peer-reviewed re-measurement of GS coverage or ranking was searched exhaustively or found.
- Gusenbauer and Haddaway's per-criterion results for GS (for example the Boolean and reproducibility test outcomes) were not read; only the abstract.
- No quantified study of day-to-day result reproducibility of classic Google Scholar was retrieved.

## What are Scholar Labs and other 2025-2026 AI features of Google Scholar?

### Takeaway
Scholar Labs (launched 18 November 2025, expanded 3 June 2026) is an AI search mode that decomposes a research question and explains how each paper addresses it; "Quick read" (August 2026) summarizes how a paper answers the query. Informal reviews praise index scale and precision but report session/result caps, query-type refusals and non-reproducibility.

### Cited Findings
- [vendor] Nov 2025: Scholar Labs analyzes detailed research questions into key topics and relationships, describes how each paper helps, supports follow-ups. June 2026: about 10x faster, up to 3x more papers scanned, about 10x more searches per day; English first. Aug 2026: "Quick read" gives Answers / Approach / Considerations summaries, for logged-in users, English articles they can access. — [Google Scholar Blog feed](http://feeds.feedburner.com/GoogleScholarBlog); post list at [scholar.googleblog.com](https://scholar.googleblog.com/)
- [informal, Aaron Tay, 2025-11-20, first ~24 h of testing, **before the June 2026 update**] High precision on skimming, surfaces obscure items, benefits from Scholar's index size. Weaknesses: refuses many query types (summarize a paper, author-on-topic), inconsistent year filtering, sensitive to phrasing (missed a known paper), hard stop at 50 relevant papers and apparently only top ~300 results evaluated (observed, not documented), waitlist; inherits no nested Boolean, limited field search, 1,000-result cap; not sufficient alone for systematic reviews. — [Scholar Labs early review](https://aarontay.substack.com/p/scholar-labs-early-review-google)
- [informal, Deakin University Library evaluation, first published April 2026; page shows a 1 Dec 2026 update date] Ranks by how well results answer the question rather than citation counts or reputation; five questions per session; no author search; queries cannot be saved; identical queries return different results across sessions; summaries may flatten nuance; little vendor information on data/model; suited to early exploration. Some limits may predate the June update. — [Deakin LibGuide](https://deakin.libguides.com/AI-Evaluations/google-scholar-labs-evaluation)
- [informal, 2026-02-12] Per-result summaries aid triage; limited functionality (for example, cannot find papers similar to a named study or compare two); daily usage limits; login required. — [The Effortless Academic](https://effortlessacademic.com/google-scholar-labs-ai-feature-review-for-academics/)

### Inferences
- A 2026 comparison against "Google Scholar" must say whether it means classic Scholar or Scholar Labs; they differ in ranking, caps and reproducibility. Citation-weighted ranking findings (2009) apply, if at all, to classic Scholar only.
- Scholar Labs and Asta Find Papers now share the pattern "decompose query, LLM-assess each paper, explain relevance".

### Gaps
- No controlled or peer-reviewed measurement of Scholar Labs precision/recall was found.
- Current (December 2026) access policy and numeric caps are not documented in what I read; sources disagree or are dated.
- Full text of the individual Google blog posts did not load; the blog content above comes from a summary of the feed.
- No head-to-head quantitative study of Asta Find Papers versus Google Scholar or Scholar Labs was found.
