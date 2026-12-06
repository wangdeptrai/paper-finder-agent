"""T15/T16/T12 unit tests: disqualifiers, passage ranking, inspection safety."""

import pytest

from paperfinder.fulltext import TeiPassage
from paperfinder.passages import rank_passages
from paperfinder.query_plan import parse_query
from paperfinder.refine import build_disqualifiers
from paperfinder.schemas import Constraint, ConstraintKind, EvidenceState, QueryPlan


def _plan(query: str, predicate: str = "NOT uses(citation-network edges)") -> QueryPlan:
    return QueryPlan(
        original_query=query,
        topical_intent=query,
        constraints=[
            Constraint(
                id="exclude_1",
                kind=ConstraintKind.EXCLUSION,
                text="exclude papers that use citation-network edges",
                normalized_predicate=predicate,
            )
        ],
    )


def test_disqualifiers_are_derived_from_the_exclusion_only() -> None:
    disqualifiers = build_disqualifiers(_plan("GNN ranking excluding citation edges"))
    assert disqualifiers
    assert all(d.constraint_id == "exclude_1" for d in disqualifiers)
    assert len(disqualifiers) <= 2


def test_disqualifiers_never_introduce_negation_or_new_constraints() -> None:
    disqualifiers = build_disqualifiers(
        _plan("q", predicate="NOT uses(citation networks)")
    )
    banned = {"not", "no", "without", "excluding", "only"}
    for disqualifier in disqualifiers:
        tokens = set(disqualifier.query.lower().split())
        assert not tokens & banned
        assert "citation" in disqualifier.query


def test_disqualifier_expansion_stays_within_max_two() -> None:
    plan = _plan("q", predicate="NOT uses(deep learning surrogate models)")
    disqualifiers = build_disqualifiers(plan)
    assert len(disqualifiers) <= 2
    assert {d.index for d in disqualifiers} <= {1, 2}


def test_positive_constraints_produce_no_disqualifiers() -> None:
    plan = QueryPlan(
        original_query="q",
        topical_intent="q",
        constraints=[
            Constraint(
                id="topic_1",
                kind=ConstraintKind.POSITIVE,
                text="uses GNNs",
                normalized_predicate="uses(GNN)",
            )
        ],
    )
    assert build_disqualifiers(plan) == []


def test_rank_passages_prefers_priority_sections_and_respects_caps() -> None:
    passages = (
        TeiPassage(section="Introduction", tei_path="/p1", text="intro filler text"),
        TeiPassage(section="Methods", tei_path="/p2", text="citation graph method"),
        TeiPassage(section="Limitations", tei_path="/p3", text="limitations note"),
    )
    ranked = rank_passages(
        passages, ["citation graph"], max_passages=2, max_chars=10_000
    )
    assert [r.passage.tei_path for r in ranked] == ["/p2", "/p3"]
    assert all(r.rank <= 2 for r in ranked)


def test_rank_passages_character_cap_limits_selection() -> None:
    long_text = "word " * 300
    passages = (
        TeiPassage(section="Methods", tei_path="/a", text=long_text),
        TeiPassage(section="Methods", tei_path="/b", text="second"),
    )
    ranked = rank_passages(passages, ["second"], max_passages=5, max_chars=100)
    # Greedy packing by score: the matching passage fits first, the long
    # non-matching passage no longer fits within the character cap.
    assert [r.passage.tei_path for r in ranked] == ["/b"]


def test_empty_corpus_returns_no_passages() -> None:
    assert rank_passages([], ["anything"], max_passages=3, max_chars=1000) == []


def test_parser_exclusion_yields_refine_trigger_plan() -> None:
    plan = parse_query("Papers on agents excluding citation network methods")
    assert any(c.kind == ConstraintKind.EXCLUSION for c in plan.constraints)


@pytest.mark.parametrize(
    "state",
    [EvidenceState.NO_VIOLATION_FOUND, EvidenceState.UNREADABLE, EvidenceState.UNKNOWN],
)
def test_unresolved_states_carry_no_locator(state: EvidenceState) -> None:
    from paperfinder.refine import FullTextDecision, _exclusion_certificate

    decision = FullTextDecision(
        constraint_id="exclude_1",
        state=state,
        rationale="nothing found",
        evidence=None,
    )
    certificate = _exclusion_certificate(decision, [], None, "digest", None)
    assert certificate is not None
    assert certificate.state == state
    assert certificate.locator is None


def test_violated_with_invalid_quote_is_downgraded_to_unknown() -> None:
    from paperfinder.fulltext import TeiPassage
    from paperfinder.refine import FullTextDecision, _exclusion_certificate
    from paperfinder.schemas import EvidenceLocator

    decision = FullTextDecision(
        constraint_id="exclude_1",
        state=EvidenceState.VIOLATED,
        rationale="found it",
        evidence=EvidenceLocator(
            source_depth="full_text",
            tei_path="/p1",
            quote="this quote does not exist anywhere",
        ),
    )
    certificate = _exclusion_certificate(
        decision,
        [("/p1", TeiPassage(section="Methods", tei_path="/p1", text="we use citation edges"))],
        "a" * 64,
        "digest",
        "citation edges",
    )
    assert certificate is not None
    assert certificate.state == EvidenceState.UNKNOWN
    assert certificate.locator is None
    assert "downgraded" in certificate.rationale


def test_violated_with_valid_quote_is_kept_with_locator() -> None:
    from paperfinder.fulltext import TeiPassage
    from paperfinder.refine import FullTextDecision, _exclusion_certificate
    from paperfinder.schemas import EvidenceLocator

    passage_text = "Our model relies on a citation graph built from bibliographic edges."
    decision = FullTextDecision(
        constraint_id="exclude_1",
        state=EvidenceState.VIOLATED,
        rationale="uses citation graph",
        evidence=EvidenceLocator(
            source_depth="full_text",
            tei_path="/p1",
            quote="citation graph built from bibliographic edges",
        ),
    )
    certificate = _exclusion_certificate(
        decision,
        [("/p1", TeiPassage(section="Methods", tei_path="/p1", text=passage_text))],
        "a" * 64,
        "digest",
        "citation graph",
        source_url="tei://x",
    )
    assert certificate is not None
    assert certificate.state == EvidenceState.VIOLATED
    assert certificate.locator is not None
    assert certificate.prompt_sha256 == "a" * 64
    assert certificate.model_digest == "digest"
    assert certificate.inspection_query == "citation graph"
    assert certificate.locator.source_url == "tei://x"
