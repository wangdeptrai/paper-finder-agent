"""Annotation pass-1 for the v2 pool's new items (26 items), merged with the
remapped v1 labels. Same conservative policy as annotate_test_pool.py."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANNOTATOR = "ai_researcher_pass1"

JUDGMENTS = {
    # ---------------- test-comp-02 (year, RAG-sciQA topic, exclude surveys)
    "pair_2fc7649d20fd4d27": (2, {
        "year_2023_on": ("SUPPORTED", "2023", "metadata"),
        "topic_rag_sciqa": ("CONTRADICTED", "Open Domain Question Answering", "open-domain QA, not scientific QA"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "Improving the Domain Adaptation of Retrieval Augmented Generation (RAG) Models", "primary method paper"),
    }),
    "pair_0836aec4e4db24e3": (3, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "High-Performance Retrieval Augmented Generation for Scientific Insights", "title"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "HiPerRAG", "primary method paper"),
    }),
    "pair_63364874c86e9402": (3, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "Hypercube-Based Retrieval-Augmented Generation for Scientific Question-Answering", "title"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "Hypercube-Based Retrieval-Augmented Generation", "primary method paper"),
    }),
    "pair_49af44809a75d683": (3, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "Scientific Question-Answering with Multi-Agent Retrieval-Augmented Generation", "title"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "SQuAI", "primary method paper"),
    }),
    "pair_285df4a4b01403c9": (3, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "Multi-Intent Retrieval-Augmented Generation for Scientific Question Answering", "title"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "MuISQA", "primary method paper"),
    }),
    "pair_eb7a61ae62123218": (3, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "A Scientific-Literature Question-Answering Pipeline Using Retrieval-Augmented Generation (RAG)", "title"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "A Scientific-Literature Question-Answering Pipeline", "primary method paper"),
    }),
    "pair_8aa28b200869935d": (3, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "Research Question Answering by Citation Graph Retrieval-Augmented LLMs", "title"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "CG-RAG", "primary method paper"),
    }),
    "pair_bb2b857a256d5248": (3, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "Retrieval-Augmented Generation Pipeline for Question Answering in Astronomy", "title"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "AstroRAG", "primary method paper"),
    }),
    # ---------------- test-neg-01 (year, retrieval-for-lit-review, exclude labels)
    "pair_9cf2ab570e7716e3": (2, {
        "year_2023_on": ("SUPPORTED", "2024", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "large language models as tools in literature reviews", "title; about the review process rather than a retrieval method"),
        "exclude_labels": ("UNKNOWN", "", "abstract unavailable"),
    }),
    "pair_7db8de6019334fd6": (0, {
        "year_2023_on": ("SUPPORTED", "2023", "metadata"),
        "topic_sci_retrieval": ("CONTRADICTED", "History of dental biomaterials", "domain review, unrelated to paper retrieval"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_fd537fcdbb561240": (0, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_sci_retrieval": ("CONTRADICTED", "A systematic literature review", "the paper IS a review of mycotoxins, not a retrieval method"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_f8528c7ba9f2cc4c": (3, {
        "year_2023_on": ("SUPPORTED", "2024", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "A Toolkit for Scientific Literature Review", "title"),
        "exclude_labels": ("UNKNOWN", "", "tool internals not visible from title"),
    }),
    "pair_4d26913a1170b07c": (2, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "Iterative Research Idea Generation over Scientific Literature", "title; literature-grounded but idea generation, not retrieval"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_1821115a2e59f9ca": (2, {
        "year_2023_on": ("SUPPORTED", "2024", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "LLMs for Literature Reviews - An Exemplary Comparison of LLM-based Approaches with Manual Methods", "title; evaluation of lit-review methods"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_7f2e1939bfac4648": (3, {
        "year_2023_on": ("SUPPORTED", "2023", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "Artificial intelligence to automate the systematic review of scientific literature", "title"),
        "exclude_labels": ("UNKNOWN", "", "automation approach details not visible from title"),
    }),
    # ---------------- test-neg-03 (TTS topic, exclude tools; no year constraint)
    "pair_28e17377d38e72bc": (2, {
        "topic_tts": ("SUPPORTED", "Test-Time-Scaling for Zero-Shot Diagnosis with Visual-Language Reasoning", "title; TTS in the vision-language domain"),
        "exclude_tools": ("UNKNOWN", "", ""),
    }),
    "pair_9fde21306e0e6fca": (3, {
        "topic_tts": ("SUPPORTED", "Longer Reasoning Paths Through Simple Test Time Scaling", "title"),
        "exclude_tools": ("NO_VIOLATION_FOUND", "Structured Prompting: Enhancing Large Vision Language Models with Longer Reasoning Paths", "prompting-based scaling is model-internal; no external tool mentioned"),
    }),
    "pair_01a65b77153d1136": (3, {
        "topic_tts": ("SUPPORTED", "Test-Time Scaling for Medical Reasoning with Large Language Models", "title"),
        "exclude_tools": ("UNKNOWN", "", ""),
    }),
    "pair_83fa6996f798a79b": (2, {
        "topic_tts": ("SUPPORTED", "Adaptive Test-Time Scaling for Vision-Language Models", "title; TTS in the vision-language domain"),
        "exclude_tools": ("UNKNOWN", "", ""),
    }),
    "pair_e9178f26be76a3e7": (3, {
        "topic_tts": ("SUPPORTED", "Effective and Efficient Test-Time Scaling on Reasoning Large Language Models", "title"),
        "exclude_tools": ("UNKNOWN", "", ""),
    }),
    "pair_4fa8ac44677b972b": (2, {
        "topic_tts": ("SUPPORTED", "Model, Data, and Test-Time Scaling", "title; TTS is only one of three scaling axes"),
        "exclude_tools": ("UNKNOWN", "", ""),
    }),
    "pair_658006ec5e4ef7d0": (3, {
        "topic_tts": ("SUPPORTED", "Self-Verification and Self-Correction for Improved Test-Time Scaling", "title"),
        "exclude_tools": ("NO_VIOLATION_FOUND", "Leveraging Self-Verification and Self-Correction", "self-verification/correction is model-internal"),
    }),
    "pair_91971cd418436470": (1, {
        "topic_tts": ("UNKNOWN", "", "post-training deep dive; TTS coverage unclear"),
        "exclude_tools": ("UNKNOWN", "", ""),
    }),
    "pair_aa5f8d54557fb443": (3, {
        "topic_tts": ("SUPPORTED", "s1: Simple test-time scaling", "title; canonical TTS method"),
        "exclude_tools": ("NO_VIOLATION_FOUND", "Simple test-time scaling", "budget forcing over the model's own decoding; no external tool mentioned"),
    }),
    # ---------------- test-simple-01 (topic only)
    "pair_ea8a3c12bf08c037": (1, {
        "topic_hallu_detect": ("CONTRADICTED", "Hallucination is Inevitable: An Innate Limitation of Large Language Models", "theoretical limitation analysis, not a detector"),
    }),
    "pair_05ad3b66e5814811": (3, {
        "topic_hallu_detect": ("SUPPORTED", "A Comprehensive Benchmark for Detecting Medical Hallucinations in Large Language Models", "title; detection benchmark for LLM outputs"),
    }),
    # ---------------- v3 additions (generic_fulltext/baseline arms widened the pool)
    "pair_4d86d35714bd3517": (2, {
        "year_2023_on": ("SUPPORTED", "2024", "metadata"),
        "topic_sci_retrieval": ("UNKNOWN", "", "about writing literature reviews with LLMs, not retrieving papers"),
        "exclude_labels": ("NO_VIOLATION_FOUND", "explores the zero-shot abilities of recent Large Language Models (LLMs)", "zero-shot framing implies no labeled training data at use time"),
    }),
    "pair_c1fa8c64e5e97bd3": (3, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "Evaluation of AI Tools Versus the PRISMA Method for Literature Search", "title; AI-assisted literature search evaluation"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_f838584612ca798e": (3, {
        "year_2023_on": ("SUPPORTED", "2024", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "A Toolkit for Scientific Literature Review", "title"),
        "exclude_labels": ("UNKNOWN", "", "tool internals not visible from title"),
    }),
    "pair_a4ef1e847eb5124f": (3, {
        "year_2023_on": ("SUPPORTED", "2023", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "Artificial intelligence to automate the systematic review of scientific literature", "title"),
        "exclude_labels": ("UNKNOWN", "", "automation approach details not visible from title"),
    }),
    "pair_d10043141db59780": (3, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "LLM-Guided Neural Ranking for Abstract Screening in Systematic [Literature Reviews]", "title"),
        "exclude_labels": ("NO_VIOLATION_FOUND", "LGAR: Zero-Shot LLM-Guided Neural Ranking", "zero-shot framing implies no labeled training data"),
    }),
    "pair_64472b577e189eb8": (2, {
        "topic_tts": ("SUPPORTED", "Small Language Models via Test-Tim[e Scaling]", "title; TTS applied in the Vietnamese/cross-lingual domain"),
        "exclude_tools": ("UNKNOWN", "", ""),
    }),
    "pair_aa032f9f93363fb3": (3, {
        "topic_tts": ("SUPPORTED", "Test-Time Scalable Latent Reasoning", "title"),
        "exclude_tools": ("NO_VIOLATION_FOUND", "Latent Reasoning in Looped [Language Models]", "latent/looped reasoning is model-internal"),
    }),
    "pair_9d59ad61052ec260": (3, {
        "topic_tts": ("SUPPORTED", "Crosslingual Reasoning through Test-Time Scaling", "title"),
        "exclude_tools": ("UNKNOWN", "", ""),
    }),
    "pair_2d47c58d41d7cfd0": (2, {
        "topic_tts": ("SUPPORTED", "Evaluating Test-Time Scaling LLMs for Legal Reasoning", "title; evaluation study of TTS models"),
        "exclude_tools": ("UNKNOWN", "", ""),
    }),
    "pair_20ed315b94cd6a63": (2, {
        "topic_tts": ("SUPPORTED", "Linguistic Generalizability of Test-Time Scaling in Mathematical Reasoning", "title; analysis of TTS"),
        "exclude_tools": ("UNKNOWN", "", ""),
    }),
    "pair_cf83c34988927bc7": (1, {
        "topic_tts": ("UNKNOWN", "", "GUI grounding is perception/action, not the query's reasoning task"),
        "exclude_tools": ("UNKNOWN", "", "GUI agents typically use visual tools; cannot assert from title"),
    }),
    "pair_8a205907b71335cf": (3, {
        "topic_hallu_detect": ("SUPPORTED", "Hallucination Detection and Mitigation in Large Language Models", "title"),
    }),
    "pair_79f0ca7f48239a4d": (3, {
        "topic_hallu_detect": ("SUPPORTED", "Detecting Citation Hallucinations in Large Language Model Outputs", "title"),
    }),
    # ---------------- v4 additions (survey penalty re-rank widened the pool)
    "pair_83133203e40465f7": (2, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_rag_sciqa": ("UNKNOWN", "", "general RAG method; scientific-QA fit not stated in title"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "Corrective Retrieval Augmented Generation", "primary method paper"),
    }),
    "pair_4cf9fb78a40256b2": (1, {
        "year_2023_on": ("CONTRADICTED", "2016", "metadata year 2016 < 2023"),
        "topic_sci_retrieval": ("UNKNOWN", "", "about writing literature reviews, not retrieving papers"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_b6fc5167410ed8fb": (1, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_sci_retrieval": ("CONTRADICTED", "A review on the novelty measurements of academic papers", "review of novelty metrics, not a retrieval method"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_7bf11c346cdc1ccc": (2, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_sci_retrieval": ("UNKNOWN", "", "retrieves life-cycle inventory data, not scientific papers for reviews"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_00fae11102c16e91": (2, {
        "year_2023_on": ("SUPPORTED", "2024", "metadata"),
        "topic_sci_retrieval": ("CONTRADICTED", "Multi-Agent Review Generation for Scientific Papers", "generates reviews, does not retrieve papers"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_0073fb76b3aacc45": (3, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "Measuring LLM Performance for Scientific Literature Discovery", "title"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_dc6bd5f4dd56e4cd": (1, {
        "year_2023_on": ("CONTRADICTED", "2020", "metadata year 2020 < 2023"),
        "topic_sci_retrieval": ("UNKNOWN", "", "scientometric study of grey-literature mentions"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_e10618ae77388d1b": (1, {
        "year_2023_on": ("CONTRADICTED", "2018", "metadata year 2018 < 2023"),
        "topic_sci_retrieval": ("CONTRADICTED", "Writing the literature review for empirical papers", "writing guidance, not retrieval"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_999850511b15564f": (2, {
        "year_2023_on": ("SUPPORTED", "2024", "metadata"),
        "topic_sci_retrieval": ("UNKNOWN", "", "QA dataset over scientific papers; retrieval component present but dataset-focused"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_903bd92bf0c04b0b": (3, {
        "topic_tts": ("SUPPORTED", "Revisiting Multi-Agent Debate as Test-Time Scaling", "title"),
        "exclude_tools": ("NO_VIOLATION_FOUND", "Multi-Agent Debate as Test-Time Scaling", "debate across model instances is internal; no external tool mentioned"),
    }),
    "pair_b3fec08e5d9b3644": (2, {
        "topic_tts": ("SUPPORTED", "Advancing Text-to-SQL through Orchestrated Test-Time Scaling", "title; TTS for SQL generation, reasoning-adjacent"),
        "exclude_tools": ("UNKNOWN", "", "SQL pipelines may invoke executors; cannot assert from title"),
    }),
    "pair_dcc40941e77922d9": (1, {
        "topic_hallu_detect": ("CONTRADICTED", "Evaluating large language models for accuracy incentivizes hallucinations", "evaluation-incentive analysis, not a detector"),
    }),
}


def main() -> int:
    labels_path = ROOT / "data" / "annotations" / "test_pool_labels.jsonl"
    labels = [json.loads(l) for l in labels_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    labeled_ids = {l["pair_id"] for l in labels}
    missing = {json.loads(l)["pair_id"]: json.loads(l) for l in (ROOT / "data" / "annotations" / "test_pool_missing.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}

    unlabeled = [pid for pid in missing if pid not in labeled_ids]
    not_judged = [pid for pid in unlabeled if pid not in JUDGMENTS]
    if not_judged:
        print(f"REFUSING: {len(not_judged)} items lack judgments: {not_judged[:5]}")
        return 1

    for pid in unlabeled:
        grade, states = JUDGMENTS[pid]
        labels.append({
            "pair_id": pid,
            "query_id": missing[pid]["query_id"],
            "annotator": ANNOTATOR,
            "pass_no": 1,
            "topical_grade": grade,
            "states": [
                {"constraint_id": cid, "state": state, "quote": quote,
                 "source": "title", "rationale": rationale}
                for cid, (state, quote, rationale) in states.items()
            ],
        })
    with labels_path.open("w", encoding="utf-8") as f:
        for row in labels:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({"total_labels": len(labels), "added": len(unlabeled)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
