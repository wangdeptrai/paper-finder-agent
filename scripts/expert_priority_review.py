"""Apply a narrow, evidence-backed expert review over high-impact AI labels.

The input label file is never overwritten. Every change is written with the
exact supporting substring and a reviewer rationale.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ASSERTED = {"SUPPORTED", "CONTRADICTED", "VIOLATED", "EXPLICITLY_EXCLUDED"}

# Decisions cover direct-error patterns that were checked against the supplied
# title and abstract. They deliberately do not turn an absence of evidence into
# an exclusion clearance.
DECISIONS: dict[str, dict] = {
    # Explicit survey/review exclusions for test-comp-02.
    "pair_271389e6d80e0281": {"topical_grade": 2, "states": {"exclude_surveys": {
        "state": "VIOLATED", "quote": "This Advanced Review presents a PRISMA‐guided synthesis",
        "rationale": "The abstract explicitly calls the paper a review.",
    }}},
    "pair_aae7cc229c09f865": {"topical_grade": 2, "states": {"exclude_surveys": {
        "state": "VIOLATED", "quote": "Methodological Survey",
        "rationale": "The title explicitly identifies a survey.",
    }}},
    "pair_98097612c2ad194e": {"topical_grade": 2, "states": {"exclude_surveys": {
        "state": "VIOLATED", "quote": "We review in detail",
        "rationale": "The abstract describes a review rather than a primary method study.",
    }}},
    "pair_ca28353d52a55ab4": {"topical_grade": 2, "states": {"exclude_surveys": {
        "state": "VIOLATED", "quote": "A survey",
        "rationale": "The title explicitly identifies a survey.",
    }}},
    "pair_7ed0ad2a643792c0": {"topical_grade": 2, "states": {"exclude_surveys": {
        "state": "VIOLATED", "quote": "A survey",
        "rationale": "The title explicitly identifies a survey.",
    }}},
    "pair_cab94d6f3495c48f": {"topical_grade": 2, "states": {"exclude_surveys": {
        "state": "VIOLATED", "quote": "A systematic literature review",
        "rationale": "The title explicitly identifies a literature review.",
    }}},
    "pair_87f14ca68fa0e7b0": {"topical_grade": 2, "states": {"exclude_surveys": {
        "state": "VIOLATED", "quote": "a systematic survey and architectural synthesis",
        "rationale": "The abstract identifies a systematic survey.",
    }}},
    # Direct exclusion evidence outside the initial high-priority queue.
    "pair_3fd188ca85a45e75": {"topical_grade": 2, "states": {"exclude_finetune": {
        "state": "VIOLATED", "quote": "fine-tuning the LLM with these structure-aware instructions",
        "rationale": "The abstract explicitly fine-tunes the language model.",
    }}},
    "pair_17b1fbf7b9cf87d5": {"states": {"exclude_finetune": {
        "state": "VIOLATED", "quote": "une méthode de fine-tuning",
        "rationale": "The abstract explicitly describes fine-tuning for the QA approach.",
    }}},
    "pair_619f76c65dff8dc4": {"states": {"exclude_labels": {
        "state": "VIOLATED", "quote": "training split CPR-train has 10,573 pairs",
        "rationale": "The method uses a named training split of query-paper pairs for contrastive fine-tuning.",
    }}},
    "pair_6e559161b1f53987": {"states": {"exclude_finetune": {
        "state": "EXPLICITLY_EXCLUDED", "quote": "without fine-tuning LLMs",
        "rationale": "The abstract explicitly states that the method does not fine-tune LLMs.",
    }}},
    "pair_5a3897a98fa88a0f": {"states": {"exclude_finetune": {
        "state": "EXPLICITLY_EXCLUDED", "quote": "without resorting to expensive model fine-tuning",
        "rationale": "The abstract explicitly states that the method avoids model fine-tuning.",
    }}},
    "pair_f15ffdad2eb42d49": {"states": {"exclude_human_writers": {
        "state": "EXPLICITLY_EXCLUDED", "quote": "without relying on human annotations",
        "rationale": "The self-play data-generation framework explicitly does not rely on human annotations.",
    }}},
    # Direct topical corrections where the abstract supplies exact evidence.
    "pair_856f5d01d6e9aa91": {"topical_grade": 3, "states": {"topic_synth_code": {
        "state": "SUPPORTED", "quote": "Large language models for code generation increasingly rely on synthetic data",
        "rationale": "The abstract directly states synthetic data for code-generation models.",
    }}},
    "pair_d1af0a73e69f8935": {"states": {"topic_kg_hallu_qa": {
        "state": "SUPPORTED", "quote": "struggle with hallucination and outdated knowledge when tasked with complex knowledge reasoning",
        "rationale": "The abstract links KG retrieval to question answering and hallucination mitigation.",
    }}},
    "pair_8aa28b200869935d": {"states": {"topic_rag_sciqa": {
        "state": "SUPPORTED", "quote": "Research question answering requires accurate retrieval and contextual understanding of scientific literature",
        "rationale": "The abstract directly concerns RAG for scientific-literature research QA.",
    }}},
    "pair_a1bc8d4f25e46096": {"states": {"topic_rag_sciqa": {
        "state": "SUPPORTED", "quote": "over extensive scientific literature",
        "rationale": "The abstract directly concerns RAG over scientific literature.",
    }}},
    "pair_3884ed948249c417": {"states": {"topic_rag_sciqa": {
        "state": "SUPPORTED", "quote": "Multi-Intent Scientific Question Answering",
        "rationale": "The abstract names scientific question answering and its RAG framework.",
    }}},
    "pair_fcddea87d0819f8d": {"topical_grade": 2},
    "pair_d93eb9142d936849": {"topical_grade": 2},
    "pair_9cbfa20e893a9a22": {"states": {"exclude_gpt4": {
        "state": "UNKNOWN", "quote": "",
        "rationale": "GPT-4 is an evaluation baseline; the abstract does not say the method relies on GPT-4 outputs.",
    }}},
    "pair_8331fb476770be26": {"states": {"exclude_gpt4": {
        "state": "UNKNOWN", "quote": "",
        "rationale": "GPT-4 is a comparator, not a stated source of the method's outputs.",
    }}},
    # Long-document QA: distinguish direct task evidence from generic frozen-model claims.
    "pair_d677a4d39e5cee59": {"states": {"topic_longdoc_qa": {
        "state": "SUPPORTED", "quote": "long document question answering",
        "rationale": "The abstract explicitly defines the long-document QA task.",
    }}},
    "pair_77add03a2297db1a": {"topical_grade": 3, "states": {
        "topic_longdoc_qa": {"state": "SUPPORTED", "quote": "answering many heterogeneous questions over long document(s)", "rationale": "The abstract directly addresses QA over long documents."},
        "exclude_reader_ft": {"state": "EXPLICITLY_EXCLUDED", "quote": "without the need for model fine-tuning", "rationale": "The authors explicitly state that their framework needs no model fine-tuning."},
    }},
    "pair_79bf0d50a6e963e0": {"topical_grade": 1},
    "pair_a9e79cc5f093aafd": {"states": {"exclude_reader_ft": {
        "state": "EXPLICITLY_EXCLUDED", "quote": "a viable alternative to the often expensive fine-tuning",
        "rationale": "The structured-prompting method is stated as an alternative to fine-tuning.",
    }}},
    "pair_bc6ec45a5a5e0651": {"topical_grade": 3, "states": {
        "topic_longdoc_qa": {"state": "SUPPORTED", "quote": "Long document question answering (DocQA)", "rationale": "The abstract explicitly defines long-document QA."},
        "exclude_reader_ft": {"state": "EXPLICITLY_EXCLUDED", "quote": "requires neither training nor fine-tuning", "rationale": "The method explicitly excludes fine-tuning."},
    }},
    "pair_c0a9101bc0fc83bb": {"states": {"exclude_reader_ft": {
        "state": "EXPLICITLY_EXCLUDED", "quote": "without the need for fine-tuning", "rationale": "The abstract explicitly states no fine-tuning is needed."},
    }},
    # Mental-health dialogue papers, including one explicit non-RL result.
    "pair_ae6a51ba31d04e5c": {"topical_grade": 3},
    "pair_c0b94bbde2d38ed8": {"states": {"exclude_rlhf": {
        "state": "EXPLICITLY_EXCLUDED", "quote": "operates without reinforcement learning", "rationale": "The method explicitly operates without reinforcement learning; this covers the narrower RLHF exclusion."},
    }},
    "pair_d90369a148f03fa4": {"topical_grade": 3, "states": {"topic_mh_dialog": {
        "state": "SUPPORTED", "quote": "synthetic multi-turn counseling dataset", "rationale": "The abstract directly describes multi-turn counseling support.",
    }}},
    "pair_78ce5f4902c80a9e": {"states": {"topic_mh_dialog": {
        "state": "SUPPORTED", "quote": "chatbot designed to provide psychological counseling", "rationale": "The abstract directly describes a counseling dialogue system.",
    }}},
    "pair_7bdec73328e31e0d": {"topical_grade": 3, "states": {"topic_mh_dialog": {
        "state": "SUPPORTED", "quote": "multi-turn dialogue reconstruction and evaluation framework for Chinese psychological counseling", "rationale": "The abstract directly targets multi-turn psychological counseling dialogues.",
    }}},
    "pair_0cf5a62d94437f7f": {"states": {"topic_mh_dialog": {
        "state": "SUPPORTED", "quote": "in the realm of mental health support", "rationale": "The abstract explicitly identifies mental-health dialogue support.",
    }}},
    "pair_15ef4013b8acaec3": {"states": {"topic_mh_dialog": {
        "state": "SUPPORTED", "quote": "online longitudinal counseling", "rationale": "The abstract directly describes a counseling dialogue agent.",
    }}},
    # Metadata/topic interpretation corrections.
    "pair_e4d173afd140f2c4": {"topical_grade": 3, "states": {"topic_cot": {
        "state": "SUPPORTED", "quote": "Chain-of-thought (CoT) advances the reasoning abilities", "rationale": "The abstract centrally studies automatic CoT prompt augmentation and selection.",
    }}},
    "pair_59fa0d2e865c6410": {"states": {"topic_kedit": {
        "state": "SUPPORTED", "quote": "knowledge editing and retrieval augmentation", "rationale": "The survey explicitly includes knowledge editing for LMs.",
    }}},
    "pair_82711e16709aca76": {"topical_grade": 2, "states": {"topic_kedit": {
        "state": "UNKNOWN", "quote": "", "rationale": "The surveyed target is neural networks generally, not language models specifically.",
    }}},
    "pair_630cf0da96d26aa2": {"states": {"topic_llm_compress": {
        "state": "SUPPORTED", "quote": "significantly reducing model size", "rationale": "The abstract directly describes LLM quantization and model-size reduction for edge deployment.",
    }}},
    "pair_7aa7b29ffb532254": {"topical_grade": 2, "states": {"topic_llm_compress": {
        "state": "UNKNOWN", "quote": "", "rationale": "Cloud-edge collaboration is not itself a model-compression technique.",
    }}},
    "pair_13ea8e795eb15241": {"topical_grade": 1, "states": {"topic_llm_compress": {
        "state": "UNREADABLE", "quote": "", "rationale": "Only a placeholder abstract is available, and the title does not establish compression.",
    }}},
    "pair_202c0957942e6ba0": {"states": {"topic_llm_compress": {
        "state": "SUPPORTED", "quote": "model compression, distributed learning, and edge-friendly architectures", "rationale": "The survey directly covers compression for LLM edge deployment.",
    }}},
    "pair_f4245d11b5f1c59f": {"topical_grade": 3, "states": {"topic_auto_prompt": {
        "state": "SUPPORTED", "quote": "automatic prompt engineering", "rationale": "The abstract explicitly describes automatic prompt engineering.",
    }}},
}


def apply_decision(item: dict, label: dict, decision: dict) -> tuple[dict, list[dict]]:
    output = json.loads(json.dumps(label))
    changes: list[dict] = []
    if "topical_grade" in decision and output["topical_grade"] != decision["topical_grade"]:
        changes.append({"field": "topical_grade", "old": output["topical_grade"], "new": decision["topical_grade"]})
        output["topical_grade"] = decision["topical_grade"]
    states = {state["constraint_id"]: state for state in output["states"]}
    source = (item.get("title") or "", item.get("abstract") or "")
    for constraint_id, replacement in decision.get("states", {}).items():
        state = states[constraint_id]
        wanted = replacement["state"]
        quote = replacement.get("quote", "")
        if wanted in ASSERTED and not any(quote in text for text in source):
            raise ValueError(f"decision quote is not an exact title/abstract substring: {output['pair_id']} / {constraint_id}")
        old = state["state"]
        old_quote = state.get("quote", "")
        state.update(state=wanted, quote=quote, rationale=replacement["rationale"])
        if wanted in ASSERTED:
            state["source_locator"] = "abstract" if quote in source[1] else "title"
        else:
            state.pop("source_locator", None)
        if old != wanted or old_quote != quote:
            changes.append({"field": constraint_id, "old": old, "new": wanted,
                            "quote": quote, "rationale": replacement["rationale"]})
    if changes:
        output["review_status"] = "expert_reviewed_assistant"
        output.setdefault("audit_flags", []).append("expert_priority_review")
    return output, changes


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--log", type=Path, required=True)
    args = parser.parse_args()
    pool = {item["pair_id"]: item for item in load_jsonl(args.pool)}
    labels = load_jsonl(args.labels)
    output, log = [], []
    for label in labels:
        decision = DECISIONS.get(label["pair_id"])
        item, changes = apply_decision(pool[label["pair_id"]], label, decision) if decision else (label, [])
        output.append(item)
        if changes:
            log.append({"pair_id": label["pair_id"], "query_id": label["query_id"],
                        "title": label["title"], "changes": changes})
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in output), encoding="utf-8")
    args.log.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"rows": len(output), "reviewed_candidates": len(DECISIONS),
                      "changed_pairs": len(log), "changed_fields": sum(len(row["changes"]) for row in log)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
