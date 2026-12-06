# V5 Multi-Perspective Reviewer Audit

> Date: 2026-11-24
> Decision: **CONDITIONAL GO**
> Reviewed artifact: `PAPER_FINDER_AGENT_IMPLEMENTATION_PLAN_V5_RESEARCH_GROUNDED.md`

## Panel summary

V5 is substantially stronger than V3/V4 because it responds to direct live-Asta evidence, narrows the novelty claim, moves the causal outcome to false acceptance under negative constraints, and uses matched full-text controls. It is not yet entitled to a “clearly novel” claim; that status depends on further Asta pilots, the final closest-prior-art search, verifier reliability, OA full-text coverage, and measured effect.

## Seat 1 — Task-fit reviewer

**Verdict:** strong alignment, conditional on execution.

- O1 is represented by a fair two-arm Scholar comparison, direct Asta observation, and SOTA placement.
- O2 has a credible end-to-end service design using an LLM, a thin agentic framework, and public scholarly APIs.
- O3 has an implemented-capability specification and causal controls, rather than only a product idea.
- The six-page and five-minute constraints are explicitly budgeted.

**Required correction before submission:** include measured results for all three parts. A polished plan alone earns no O2/O3 implementation or evidence credit.

## Seat 2 — Information-retrieval reviewer

**Verdict:** methodologically promising.

Strengths:

- preserves the original query for initial retrieval;
- separates topical relevance from hard-constraint satisfaction;
- treats missing negative evidence as unknown;
- compares identical natural-language and frozen keyword Scholar arms separately;
- uses RRF and multiple public sources without overbuilding a local corpus.

Risks:

- a full-text verifier can only assess accessible evidence, not prove global absence;
- OA availability may correlate with venue/year/domain and bias the O3 sample;
- disqualifier synonyms can drift and generate false violations;
- relevance and verification should not be collapsed into one opaque score.

**Required controls:** matched-availability subset, synonym audit, locator validation, and separate reporting of topical nDCG versus exclusion errors.

## Seat 3 — Experimental-methods reviewer

**Verdict:** acceptable exploratory design, not confirmatory at N=8.

Strengths:

- resource-matched B5-GENERIC versus R0-REFINE;
- frozen initial candidates and budgets;
- blinded canonical records;
- duplicate annotation and adjudication;
- paired analyses, exact sign/permutation tests, and missingness bounds.

Risks:

- eight O3 queries provide low power and unstable subgroup estimates;
- query construction after seeing system behavior would leak treatment knowledge;
- pooled judging favors systems contributing to the pool;
- multiple metrics can encourage selective reporting.

**Required controls:** pre-register two primary O3 metrics (`FalseAccept@5`, `ViolationRecall@5`), freeze queries before final runs, add an independent diversity pool if time permits, and report every frozen metric with Holm correction.

## Seat 4 — Systems/feasibility reviewer

**Verdict:** feasible in 15 days only with disciplined P0 scope.

Observed environment supports a 4B quantized local model but has no Ollama command in PATH and only Python 3.10 system-wide. The plan correctly treats Python 3.11 project setup, model runner installation, API access, and full-text coverage as Day-1/2 gates.

Risks:

- 105–125 hours is aggressive;
- annotation can become the critical path;
- OpenAlex full-text calls and parsing failures may dominate debugging;
- LangGraph/framework work can distract from the service and evaluation.

**Required controls:** plain functions first, one local model loaded at a time, no UI/vector DB, 15/6 fallback on Day 2, and drop optional E-SENS/rerankers before compromising annotation.

## Seat 5 — Devil’s advocate / novelty reviewer

**Verdict:** REFINE is the best candidate found, but “new and original” remains the principal risk.

Potential overlap:

- ExcluIR, NS-IR, and E-SENS already target negative-constraint retrieval;
- FIRE already combines iterative retrieval and verification;
- HALT already uses evidence coverage and abstention;
- Table-as-Search already structures candidates × constraints;
- PaperRegister already enables fine-grained/full-text paper search;
- live Asta already shows criteria and evidence.

The defendable residual is not any one component. It is the exact paper-search feature and evaluation contract: asymmetric, top-candidate full-text falsification; typed distinction among violation, explicit exclusion, no violation found, and unreadable; exact locators; and false-acceptance evaluation under matched full-text work.

**Kill rule:** if a directly matching paper or equivalent Asta behavior is found, narrow to an engineering improvement or select a new O3 feature before implementation freeze. Never preserve the claim by semantic relabeling.

## Score against task criteria (pre-implementation)

| Criterion | Plan quality now | Submission ceiling if executed | Main blocker |
|---|---:|---:|---|
| C1.1 Method | 9/10 | 9/10 | collection consistency |
| C1.2 Understanding | 8/10 | 9/10 | more live pilots |
| C1.3 Findings | 8/10 | 9/10 | one-query evidence so far |
| C1.4 SOTA | 9/10 | 9/10 | ongoing 2026 novelty audit |
| C2.1 Design | 9/10 | 9/10 | day-one API/model gates |
| C2.2 Working system | 0/10 | 9/10 | not implemented yet |
| C2.3 Evaluation | 8/10 plan | 9/10 | human labels/results pending |
| C3.1 Idea | 7/10 | 9/10 | direct-prior/Asta equivalence risk |
| C3.2 Implementation | 0/10 | 9/10 | not implemented yet |
| C3.3 Evidence | 0/10 | 9/10 | experiment not run |

## Final panel recommendation

Proceed to implementation with V5 only after the user accepts the Stage-1 checkpoint. Treat REFINE as a falsifiable candidate contribution until the final novelty audit and measured O3 result. The strongest submission is an honest, reproducible negative result if the effect fails—not an overstated positive claim.

