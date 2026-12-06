# Taxonomy of LLM-based and agentic academic paper search (2024-2026), placing Ai2 Paper Finder and Google Scholar

Notes compiled 2026-12-03. "Verified" means the cited page or PDF was opened in this research pass. Many page reads went through a summarising fetch tool, so re-check exact wording before quoting. Numbers from different papers are not comparable (different corpora, search backends, dates and metrics). Peer-reviewed venue status was not checked except where stated.

## Which design dimensions organise the field, and where do Ai2 Paper Finder and Google Scholar sit?

### Takeaway
Nine dimensions separate the systems: query understanding, search control, citation-graph following, relevance judging, evidence granularity, source depth, learning, stopping and ranking signals. Paper Finder is a hand-coded, LLM-in-the-loop pipeline with per-sub-criterion judging; classic Google Scholar is a single-query ranked list; Google Scholar Labs (Nov 2025) is a separate system that adds decomposition and LLM-style explanations and should be placed separately.

### Cited Findings

Ai2 Paper Finder (product description)
- An LLM analyses the query (set search versus specific paper, metadata constraints, semantic criteria, modifiers such as "recent"), and a router picks a predefined sub-flow (specific paper, semantic, metadata, author). — [Ai2 blog](https://allenai.org/blog/paper-finder)
- Semantic search reformulates criteria and queries three dense indices plus Semantic Scholar keyword search; exhaustive mode adds follow-up reformulation and forward and backward citation tracking; fast mode (default) skips reformulation and iteration. — [Ai2 blog](https://allenai.org/blog/paper-finder)
- The judging LLM scores each sub-criterion, then combines them; results carry supporting snippets and citing snippets. Judging uses titles, abstracts and retrieved snippets, not whole papers. — [Ai2 blog](https://allenai.org/blog/paper-finder)
- Stops when enough highly relevant papers are found or too many candidates have been scanned; final ranking mixes relevance with recency and citation counts. — [Ai2 blog](https://allenai.org/blog/paper-finder)
- Stated limitations include weak metadata handling, unfamiliar vocabulary, long queries, multi-criteria queries, numeric ranges, negation, and a fairly rigid flow. — [Ai2 blog](https://allenai.org/blog/paper-finder)

Ai2 Paper Finder (AstaBench frozen version)
- It is "manual coded steps which involve LLM decisions"; the authors found this more efficient and reliable than giving the LLM more autonomy, and plan more dynamic components later. — [AstaBench, App. F.3](https://arxiv.org/pdf/2510.21652v1)
- The query analyser splits the semantic query into weighted sub-criteria; navigational queries combine the S2 title API, LLM guess plus grounding, and citation-sentence mining; semantic queries use snippet search, cited-paper expansion, a multi-armed bandit over sources, snowballing, follow-up queries, and short-circuit stopping. — [AstaBench](https://arxiv.org/pdf/2510.21652v1)
- The benchmark agent is a frozen subset that differs from the product in indices, APIs, available papers and configuration, and has no multi-turn support. — [AstaBench](https://arxiv.org/pdf/2510.21652v1)

Google Scholar (classic)
- Google states it ranks documents as researchers would, weighing full text, publication venue, author, and how often and how recently they were cited. — [Google Scholar About](https://scholar.google.com/intl/en/scholar/about.html)

Google Scholar Labs
- Announced 18 November 2025 for a limited number of logged-in users: it splits a question into topics, aspects and relationships, searches each on Scholar, assesses which papers address the whole question, and explains how each does. — [Google blog](https://blog.google/products-and-platforms/products/education/google-scholar-labs/)
- Third-party hands-on observation (one reviewer, early version): evaluates up to about 300 top results, caps at 50 relevant papers, pauses at milestones of 10 found; appears to use full text; no reliable citation chasing; reviewer calls it not agentic and sensitive to wording. — [Aaron Tay](https://aarontay.substack.com/p/scholar-labs-early-review-google)

Representative research systems
- PaSa (arXiv Jan 2025): a Crawler that issues searches (Google restricted to arXiv), expands references from chosen paper sections, or stops; a Selector that gives True/False plus rationale from title and abstract; RL-trained on synthetic AutoScholarQuery; evaluation limits exploration depth to 3. — [PaSa](https://arxiv.org/html/2501.10120v2)
- SPAR (arXiv Jul 2025): training-free multi-agent framework with query understanding, multi-source retrieval, citation-chain ("RefChain") expansion, query evolution, a judgment agent and a reranker using authority and recency. — [SPAR](https://arxiv.org/pdf/2507.15245)
- PaperScout (arXiv Jan 2026, v3 Sep 2026): an agent that decides whether, when and how to call search and expand tools, trained with sequence-level RL (PSPO). — [PaperScout](https://arxiv.org/abs/2601.10029)
- PaperPilot (arXiv Jul 2026): multi-turn search from an anchor paper plus query; builds an executable graph of search operations (including evidence extraction) and revises it on user feedback. — [PaperPilot](https://arxiv.org/abs/2607.00597)
- PaSaMaster (arXiv May 2026, v3 Jun 2026): iterative intent refinement, ranking only verified papers, evidence-grounded checklist-style relevance scores, frontier model for planning and light models for retrieval and scoring. — [PaSaMaster](https://arxiv.org/abs/2605.14306)
- PaperQA2 (2024): agent with paper search, gather evidence (dense chunk retrieval plus LLM rerank and contextual summaries), citation traversal and answer generation over parsed full text; prompted to answer after five or more pieces of evidence "or you have tried a few times". — [PaperQA2](https://arxiv.org/html/2409.13740v2)
- OpenScholar (2024): retrieval-augmented synthesis over 45 million open-access papers with a self-feedback loop; it is a QA and synthesis system rather than a paper-list finder. — [OpenScholar](https://arxiv.org/abs/2411.14199)

### Inferences
Proposed taxonomy. Cells are the note-writer's classification from the descriptions above. "n.d." means not documented in sources opened; it does not mean absent.

| Dimension | Google Scholar classic | Scholar Labs | Paper Finder | PaSa | SPAR | PaperScout | PaperQA2 |
|---|---|---|---|---|---|---|---|
| 1 Query understanding / decomposition | n.d. (user query) | LLM-style topic and aspect split | structured analysis plus weighted sub-criteria | generated queries | interpretation and rewriting | agent-written queries | keyword search from request |
| 2 Search control | single shot, user iterates | multiple searches, result screening | fixed workflow with iterative rounds | learned policy | multi-agent pipeline with query evolution | learned adaptive policy | LLM tool-using agent |
| 3 Citation-graph following | manual "cited by" (general knowledge, not verified) | not observed reliably | forward, backward, citing snippets | reference expansion | RefChain | expand tool | citation traversal |
| 4 LLM relevance judging | n.d. | likely (undisclosed model) | yes, tiered | yes (Selector) | yes | n.d. (abstract only read) | yes (chunk scoring) |
| 5 Evidence granularity | text snippet (not verified) | per-paper explanation | per-sub-criterion scores plus snippets | paper-level rationale | n.d. | n.d. | passage summaries and citations |
| 6 Source depth | indexed full text for ranking | appears to use full text | title, abstract, snippets | title, abstract, outline; full text parsed for references | n.d. | n.d. | full-text chunks |
| 7 Learning | proprietary | proprietary | no end-to-end policy training described | RL | training-free | RL (PSPO) | none described |
| 8 Stopping | result pages | about 300 screened or 50 found (observed) | heuristic thresholds | learned [Stop] plus depth limit | n.d. | learned | evidence-count prompt |
| 9 Ranking signals | text, venue, author, citations | undisclosed | relevance plus recency and citations | Selector decision | relevance, authority, recency | n.d. | evidence relevance |

- Families: (a) ranked-list engines (Scholar); (b) LLM-assisted screening over an engine (Scholar Labs); (c) engineered agentic pipelines (Paper Finder, SPAR); (d) learned search policies (PaSa, PaperScout, PaperPilot); (e) full-text synthesis agents (PaperQA2, OpenScholar), whose output is an answer, not a paper set.
- "Per-criterion evidence" needs care: scoring sub-criteria and showing snippets is not the same as verifying that each constraint is supported by a quoted span. No source opened shows Paper Finder verifying exclusions against exact quotes.

### Gaps
- Google publishes no pipeline-level description of Scholar or Scholar Labs; their internals cannot be classified with confidence. The official Scholar blog post body did not load; the Google product blog was used.
- Current (late 2026) Asta "Find papers" behaviour is not confirmed: the Paper Finder blog describes the 2025 product, and no 2026 architecture update was found.
- Table cells marked "not verified" or n.d. should not be stated as facts in the report.

## Which systems and papers define the state of the art, and what are the main benchmarks?

### Takeaway
There is no single leader: each system paper reports winning on its own setup. The most independent-looking recent comparison (ScholarQuest, though it shares authors with PaperScout) finds even the best system recovers only about 31% of gold papers at 100.

### Cited Findings

Benchmarks
- LitSearch (EMNLP 2024): 597 ML/NLP queries; best dense retriever beats BM25 by 24.8 points of recall@5; LLM reranking adds 4.4; Google Search and commercial tools trail the best dense retriever by 32 points. — [ACL Anthology](https://aclanthology.org/2024.emnlp-main.840/)
- AutoScholarQuery: synthetic, about 35k queries (33,511 or 33,551 train, the paper is inconsistent; 1,000 dev; 1,000 test). RealScholarQuery: 50 real queries, average 15.82 answers. — [PaSa](https://arxiv.org/html/2501.10120v2)
- SPARBench: 50 queries (35 CS, 15 biomedicine), 560 expert-verified documents; GPT-4o-expanded queries, LLM filtering then expert checks. — [SPAR](https://arxiv.org/pdf/2507.15245) (ScholarQuest's table lists 523 papers for it — [ScholarQuest](https://arxiv.org/pdf/2606.20235); discrepancy unresolved)
- AstaBench: over 2,400 problems, 57 agents. — [AstaBench](https://arxiv.org/abs/2510.21652v1)
- PaperFindingBench: navigational, metadata and semantic queries (App. E.2 states 48, 43 and 242; the split table lists 267 test and 66 validation for CS), sourced from PaperFinder and OpenScholar logs, LitSearch and PaSa data. Navigational and metadata scored by F1; semantic by harmonic mean of nDCG and recall against an estimated set size, with LLM judgments. It is a subset of Ai2's internal Paper Finder evaluation (conflict of interest worth noting). — [AstaBench](https://arxiv.org/pdf/2510.21652v1)
- LitQA2: 248 multiple-choice questions. — [PaperQA2](https://arxiv.org/html/2409.13740v2)
- ScholarQABench: 2,967 expert-written queries and 208 long-form answers across four fields. — [OpenScholar](https://arxiv.org/abs/2411.14199)
- ScholarQuest (arXiv 2606.20235, v2 Oct 2026): 1,111 CS queries, four intents (method, setting, comparison, scope-controlled), 49,162 gold papers, automated construction with LLM adjudication. — [ScholarQuest](https://arxiv.org/pdf/2606.20235)
- PaSaMaster-Bench: 38 disciplines, introduced with PaSaMaster. — [PaSaMaster](https://arxiv.org/abs/2605.14306)

Reported results
- AstaBench v1 PaperFindingBench: Asta Paper Finder 39.7 ± 3.1 (gemini-2-flash, gpt-4o); ReAct gpt-5 26.4 ± 3.9; ReAct o3 19.3 ± 3.7; Smolagents claude-sonnet-4 22.1 ± 3.5; You.com search API 7.2 ± 2.0. LitQA2-FullText-Search: Paper Finder 90.7, ReAct gpt-5 82.7. — [AstaBench v1](https://arxiv.org/pdf/2510.21652v1)
- Ai2's AstaBench blog says Paper Finder scored over double its closest rival on PaperFindingBench (seen only in a search summary, not opened); this conflicts with the v1 table above, probably an earlier result set. Do not quote "double". — [Ai2 blog](https://allenai.org/blog/astabench)
- Paper Finder on LitSearch queries (searching several million S2 papers, not LitSearch's 64,183-paper corpus): exhaustive mode found perfectly relevant papers for 89% of queries and highly relevant for 98%; fast mode 85% and 97%. These are success rates, not LitSearch recall@k. — [Ai2 blog](https://allenai.org/blog/paper-finder)
- PaSa: PaSa-7B beats the best Google-based baseline (Google with GPT-4o) by 37.78% recall@20 and 39.90% recall@50. — [PaSa](https://arxiv.org/abs/2501.10120)
- PaSa paper, Google Scholar recall@20/50/100: AutoScholarQuery test 0.0609 / 0.0970 / 0.1130; RealScholarQuery 0.1514 / 0.2155 / 0.2809. — [PaSa](https://arxiv.org/html/2501.10120v2)
- SPAR paper, F1 / recall / precision. AutoScholar: SPAR 0.3843 / 0.4105 / 0.3612; PaSa 0.2449 / 0.7931 / 0.1448; PaperFinder (web app, 9 July 2025) 0.0506 / 0.8333 / 0.0261; Google Scholar recall 0.1130. SPARBench: SPAR 0.3015 / 0.3103 / 0.2932; PaSa 0.1041 / 0.1009 / 0.1076; PaperFinder 0.0418 / 0.1474 / 0.0244; Google Scholar 0.0043 / 0.0038 / 0.0050. Self-reported; each system used its own search source. — [SPAR](https://arxiv.org/pdf/2507.15245)
- ScholarQuest overall R@25 / R@100 / R@All: PaperScout 0.214 / 0.312 / 0.352; PaSa 0.202 / 0.280 / 0.309; SPAR 0.197 / 0.269 / 0.290; Hybrid retrieval 0.106 / 0.212 / 0.242; Google Search 0.065 / 0.089 / 0.105; Google Scholar 0.062 / 0.082 / 0.096; Semantic Scholar 0.061 / 0.073 / 0.080. Google Scholar R@100 on scope-controlled queries is 0.010. Paper Finder and Scholar Labs do not appear in this table. — [ScholarQuest](https://arxiv.org/pdf/2606.20235)
- PaperPilot-9B versus its base toolset agent (multi-turn): Hit@5 58.0 to 77.0, MRR 47.5 to 59.4, nDCG@10 26.8 to 32.5. — [PaperPilot](https://arxiv.org/abs/2607.00597)
- PaSaMaster reports 16.5 times Google Scholar's F1 and 37.8% higher F1 than GPT-5.2 on its own benchmark (abstract only; self-reported preprint). — [PaSaMaster](https://arxiv.org/abs/2605.14306)
- PaperQA2 reports matching or exceeding subject experts on three literature tasks. — [PaperQA2](https://arxiv.org/abs/2409.13740)
- OpenScholar-8B reports +5% correctness over GPT-4o and +7% over PaperQA2. — [OpenScholar](https://arxiv.org/abs/2411.14199)

### Inferences
- State of the art for set-finding: PaperScout and PaSa (learned policies), SPAR (training-free), PaSaMaster (verification-centred), Paper Finder (deployed engineered system, top PaperFindingBench entry in AstaBench v1).
- SPAR's very low Paper Finder precision likely reflects counting the app's whole returned list against small gold sets on an interface not built for that metric; it should not be read as a clean verdict on Paper Finder.
- Low Scholar recall on long natural-language queries partly reflects a mismatch with its intended keyword use; evaluations of Scholar should state how queries were formulated.

### Gaps
- The current AstaBench leaderboard and latest arXiv revision were not read (the unversioned HTML page returned 404); scores may have changed by December 2026.
- PaperScout's own AutoScholar/RealScholar numbers were not read (abstract only).
- No source opened compares Paper Finder, Scholar Labs and the learned agents under identical conditions.
- Seen only in search results or lists, not opened (unverified): AutoResearchBench; ScholarSearch (arXiv 2506.13784); PaperArena (arXiv 2510.10909); PaperAsk (arXiv 2510.22242); ScholarCatalyst (arXiv 2610.02202); AISE-Bench (arXiv 2607.20498); WisPaper (arXiv 2512.06879); "Structurally-bounded Agentic Graph Exploration for Evidence-Grounded Scholarly DeepSearch" (arXiv 2608.24809). Listed partly in [Awesome-Search-Agent-Papers](https://github.com/YunjiaXi/Awesome-Search-Agent-Papers) (final part of that page not read).

## Which surveys cover agentic literature search?

### Takeaway
No survey dedicated to agentic academic paper search was found; coverage is through broader surveys of search agents or scientific agents.

### Cited Findings
- "A Survey of LLM-based Deep Search Agents: Paradigm, Optimization, Evaluation, and Challenges" (Xi et al., arXiv 2508.05668, Aug 2025) organises work by architecture, optimization, application and evaluation. It is a general search-agent survey. — [arXiv](https://arxiv.org/abs/2508.05668)
- A curated list reports it was accepted to ACL 2026 (not confirmed on ACL Anthology). — [Awesome list](https://github.com/YunjiaXi/Awesome-Search-Agent-Papers)
- Related broader surveys, seen in search results only and not opened: LLM-based scientific agents ([2503.24047](https://arxiv.org/abs/2503.24047)), agentic AI for scientific discovery ([2503.08979](https://arxiv.org/abs/2503.08979)), deep research agents ([2508.12752](https://arxiv.org/abs/2508.12752)), agents for recommendation and search, which mentions PaSa ([2503.05659](https://arxiv.org/abs/2503.05659)).

### Inferences
- The report should present the taxonomy as its own synthesis, borrowing the deep-search survey's architecture / optimization / evaluation split, and not attribute it to any survey.

### Gaps
- Absence of a dedicated survey is based on a few searches, not a systematic review.

## What gaps remain?

### Takeaway
The main open problems are low recall on complete sets, constraint handling (negation, scope, comparison), evidence beyond abstracts, comparable evaluation that includes deployed products, and trustworthy relevance labels.

### Cited Findings
- Best system on ScholarQuest reaches 0.312 R@100 and 0.352 R@All; scope-controlled queries are hard for all systems, and agents struggle with negative constraints. — [ScholarQuest](https://arxiv.org/pdf/2606.20235)
- ScholarQuest judges relevance from titles, abstracts and metadata, not full text; it covers only CS/arXiv; automatic gold sets may miss papers; more planner tokens did not consistently raise recall. — [ScholarQuest](https://arxiv.org/pdf/2606.20235)
- PaperFindingBench semantic queries lack complete gold sets: recall is estimated and judgments are LLM-based; metadata and semantic constraints are kept strictly separate. — [AstaBench](https://arxiv.org/pdf/2510.21652v1)
- AstaBench authors say paper finding is far from solved. — [AstaBench](https://arxiv.org/pdf/2510.21652v1)
- Paper Finder lists negation, multi-criteria queries, numeric ranges and metadata as weaknesses. — [Ai2 blog](https://allenai.org/blog/paper-finder)
- Scholar Labs observations: wording sensitivity, caps that hinder high recall, and possible silent exclusion by AI screening. — [Aaron Tay](https://aarontay.substack.com/p/scholar-labs-early-review-google)
- SPAR's citation expansion raised recall but lowered precision (AutoScholar precision 0.29 to 0.19 in that ablation). — [SPAR](https://arxiv.org/pdf/2507.15245)

### Inferences
- Relevant to this project's REFINE work: exclusion constraints checked against full text with exact-quote evidence sit where ScholarQuest (abstract-only judging, weak on negation) and Paper Finder (negation listed as a limitation) leave room. This is not proof that no one has done it; no systematic novelty search was run.
- Other under-evaluated axes: stopping and cost control as first-class metrics, reproducibility against live and changing indices, non-CS domains, and independent (non-author) evaluation.

### Gaps
- No independent human-labelled evaluation of per-criterion evidence faithfulness across these systems was found.
- No peer-reviewed independent evaluation of Scholar Labs was found.
