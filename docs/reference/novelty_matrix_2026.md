# Novelty Matrix 2026 — Paper Finder Agent

> Status: pre-implementation audit; re-run after final Asta pilots and before report freeze

| Capability | Asta live pilot | Closest research | Safe status in this project |
|---|---|---|---|
| Parse natural-language criteria | observed | MultiConIR; Stage-Aware Query Decomposition | baseline, not novel |
| Multi-round search/refinement | observed | PaSa; PaperScout; Adaptive-RAG; AutoSearch | baseline, not novel |
| Citation expansion | observed | PaSa and academic-search agents | optional baseline |
| Per-paper relevance explanation | observed | LLM reranking/verifiable retrieval | baseline |
| Per-paper criteria and evidence snippets | observed | Table-as-Search; evidence-grounded retrieval | baseline, not novel |
| “No result” conclusion with caveat | observed | HALT/evidence-coverage abstention | baseline, not novel |
| Constraint × candidate matrix | partly visible | Table-as-Search | representation only |
| Negative-sensitive ranking | not directly established | ExcluIR; NS-IR; E-SENS | nearest-prior baseline |
| Fine-grained/full-text paper search | evidence passages observed; exact internals unknown | PaperRegister | infrastructure, not novel |
| Iterative retrieval + verification | observed at product level | FIRE; HALT | baseline/control |
| Paraphrase-stability routing | not observed | Paraphrase-Induced Retrieval Instability | diagnostic only |
| Typed `VIOLATED / EXPLICITLY_EXCLUDED / NO_VIOLATION_FOUND / UNREADABLE` states | not observed in pilot | partial overlap with logical IR and verification work | candidate differentiator |
| Active paper-level full-text search for disqualifying evidence | not observed in pilot | partial overlap: E-SENS/NS-IR retrieval; FIRE verification | REFINE core candidate |
| Exact source-depth + section/page/TEI locator contract | snippets observed, exact audit contract not established | verifiable retrieval and fine-grained indexing | supporting differentiator |
| False-acceptance evaluation under resource-matched full-text controls | not observed | no direct match found in audited paper-search work | strongest empirical contribution |

## Claim boundary

Candidate final claim:

> REFINE operationalizes exclusion constraints as an asymmetric falsification task at the paper level: it actively searches accessible full text for disqualifying evidence, distinguishes a located violation from explicit author-stated exclusion and unresolved absence, and evaluates false acceptance against abstract-only and generic full-text controls under matched work.

This is a candidate task-specific contribution, not a priority claim. Do not say REFINE is the first method for negation, exclusion-sensitive retrieval, refutation, iterative verification, full-text search, evidence cards, or adaptive search.

## Kill tests

Abandon or narrow the headline if any of the following occurs:

1. additional Asta pilots expose the same typed states, active disqualifier inspection, and exact locator contract;
2. a directly matching prior paper is found;
3. OpenAlex/OA coverage is too low to create a representative O3 set;
4. the local verifier cannot achieve adequate violation precision and locator validity;
5. REFINE does not reduce human-audited false acceptance relative to matched controls.

If kill test 5 occurs, report a negative O3 result and retain the implementation as an evaluated capability; do not invent a different post-hoc hypothesis.

