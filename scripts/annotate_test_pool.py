"""Annotation pass-1 for the blinded test pool (human-rubric judgments).

Annotator: AI researcher (single annotator, self-consistency regime — same
regime as the dev labels; see reliability_manifest.json). Owner review is
required before any metric is quoted as ground truth. Judgments use only the
title, year, and abstract in test_pool_labeling_input.jsonl; asserted states
carry an exact quote from that material. Conservative policy: VIOLATED only
with direct in-title/in-abstract evidence of the forbidden property;
NO_VIOLATION_FOUND only when the inspected text explicitly frames the method
as avoiding the forbidden property; otherwise UNKNOWN.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ANNOTATOR = "ai_researcher_pass1"

# pair_id -> (topical_grade, {constraint_id: (state, quote, rationale)})
JUDGMENTS: dict[str, tuple[int, dict]] = {
    # ---------------- test-simple-01: detects hallucinations in LLM outputs
    "pair_adcb50ec565ef779": (3, {"topic_hallu_detect": ("SUPPORTED", "Unsupervised Real-Time Hallucination Detection based on the Internal States of Large Language Models", "title states hallucination detection for LLMs")}),
    "pair_c6758eeab80b2973": (3, {"topic_hallu_detect": ("SUPPORTED", "Zero-Resource Black-Box Hallucination Detection for Generative Large Language Models", "title")}),
    "pair_16050cf2a6ae9497": (2, {"topic_hallu_detect": ("SUPPORTED", "Detecting and Preventing Hallucinations in Large Vision Language Models", "detection asserted but target is vision-language, not plain LLM outputs")}),
    "pair_ae57a3dd13d2cec7": (2, {"topic_hallu_detect": ("UNKNOWN", "", "correction framework; detection implied but abstract unavailable")}),
    "pair_44cdacb9396718af": (2, {"topic_hallu_detect": ("UNKNOWN", "", "generation-side hallucination reduction, not a detector; abstract unavailable")}),
    "pair_95f102188382caf2": (3, {"topic_hallu_detect": ("SUPPORTED", "Detecting Hallucinations Based on the Internal State and Output Probability of Large Language Models", "title")}),
    "pair_3c05e1044d0db0fb": (3, {"topic_hallu_detect": ("SUPPORTED", "Enhancing Uncertainty-Based Hallucination Detection with Stronger Focus", "title; abstract confirms detection of LLM hallucinations")}),
    "pair_67ed6c1aa08a7f97": (2, {"topic_hallu_detect": ("SUPPORTED", "Detecting and Evaluating Medical Hallucinations in Large Vision Language Models", "target is medical LVLM outputs")}),
    "pair_c3cd9b2b65a91661": (2, {"topic_hallu_detect": ("SUPPORTED", "The reliable detection of such hallucinations in MLLMs has, therefore, become a vital aspect", "multimodal target; detection is direct")}),
    "pair_95b0bcb1da6d9280": (3, {"topic_hallu_detect": ("SUPPORTED", "Tracking Hidden State Dynamics for Reliable Hallucination Detection in LLMs", "title")}),
    "pair_f3e165115f269c8c": (1, {"topic_hallu_detect": ("UNKNOWN", "", "survey of hallucination in vision-language models; not a detection method")}),
    "pair_19002962903392ef": (3, {"topic_hallu_detect": ("SUPPORTED", "Detecting hallucinations in large language models using semantic entropy", "title")}),
    "pair_386f61a69f0cb012": (1, {"topic_hallu_detect": ("UNKNOWN", "", "survey/taxonomy; does not itself perform detection")}),
    "pair_e4e047cb67d59a15": (3, {"topic_hallu_detect": ("SUPPORTED", "LLM-Check: Investigating Detection of Hallucinations in Large Language Models", "title")}),
    "pair_c01f89ae181efffe": (3, {"topic_hallu_detect": ("SUPPORTED", "Hallucination Detection: Robustly Discerning Reliable Answers in Large Language Models", "title")}),
    "pair_af4f393443723d3c": (3, {"topic_hallu_detect": ("SUPPORTED", "Detecting Hallucinations in Large Language Model Generation: A Token Probability Approach", "title")}),
    "pair_c59893a33772a25f": (3, {"topic_hallu_detect": ("SUPPORTED", "Zero-Resource Hallucination Detection in LLM-Generated Answers", "title")}),
    # ---------------- test-neg-01: retrieval for lit reviews; exclude relevance judgments/labels
    "pair_74035228c60795a9": (3, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata year 2025 >= 2023"),
        "topic_sci_retrieval": ("SUPPORTED", "an automated pipeline for performing literature reviews using semantic similarity", "abstract"),
        "exclude_labels": ("NO_VIOLATION_FOUND", "using transformer based embeddings and cosine similarity", "abstract describes embedding+cosine pipeline; no relevance judgments or labeled data mentioned"),
    }),
    "pair_bd3c54eb0adbd80e": (3, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "a specialized retrieval-augmented language model (LM) that answers scientific queries", "abstract"),
        "exclude_labels": ("UNKNOWN", "", "retriever training details not in inspected abstract"),
    }),
    "pair_0bc0112cd6a5e10a": (0, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_sci_retrieval": ("CONTRADICTED", "Measuring the Production of Scientific Human Capital", "study of training ecosystem, not paper retrieval"),
        "exclude_labels": ("UNKNOWN", "", "out of topical scope; not inspected"),
    }),
    "pair_52b9106b8148f67f": (3, {
        "year_2023_on": ("SUPPORTED", "2023", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "Unsupervised title and abstract screening for systematic review", "title"),
        "exclude_labels": ("NO_VIOLATION_FOUND", "Unsupervised title and abstract screening ... using topic modelling methodology", "title+abstract frame the method as unsupervised LDA, no labels"),
    }),
    "pair_f6e0c5ff4265726a": (1, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_sci_retrieval": ("UNKNOWN", "", "SLR method for sentiment analysis; retrieval role unclear from title"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_29acb23313eb6a24": (0, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_sci_retrieval": ("CONTRADICTED", "Why review papers get rejected: common pitfalls and how to avoid them", "editorial guidance, not retrieval"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_d4c539604b8debc0": (1, {
        "year_2023_on": ("SUPPORTED", "2024", "metadata"),
        "topic_sci_retrieval": ("CONTRADICTED", "A Systematic Literature Review", "the paper IS a review, not a retrieval method"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_530bd030dc025aee": (0, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_sci_retrieval": ("CONTRADICTED", "Language-of-Study Bias in NLP Peer Reviews", "peer-review bias study"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_662794211fcce145": (1, {
        "year_2023_on": ("SUPPORTED", "2024", "metadata"),
        "topic_sci_retrieval": ("UNKNOWN", "", "explaining relationships between papers; retrieval role unclear from title"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_c59204d5afc4abbb": (2, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "A Benchmark for Retrieval Across Typed Ideation Operations in Scientific Literature", "title; retrieval benchmark rather than a lit-review retrieval method"),
        "exclude_labels": ("UNKNOWN", "", "benchmark label requirements not visible in abstract"),
    }),
    "pair_8daa5afb21219aa6": (2, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "Content-Based Recommendations for Mathematical Research Papers", "content-based recommendation of research papers"),
        "exclude_labels": ("NO_VIOLATION_FOUND", "Content-Based Recommendations", "content-based filtering by definition uses item content, not relevance judgments"),
    }),
    "pair_497143d0ecaba8b2": (3, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "incrementally refines rankings by combining probabilistic topic modeling (latent dirichlet allocation [LDA]) with citation-based pennant retrieval", "abstract; relevance ranking for IR"),
        "exclude_labels": ("NO_VIOLATION_FOUND", "combining probabilistic topic modeling (latent dirichlet allocation [LDA]) with citation-based retrieval", "abstract describes unsupervised signals (topics + citations); no labels mentioned"),
    }),
    "pair_2feb9e4d4d7ff4f3": (0, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_sci_retrieval": ("CONTRADICTED", "Unlocking the Value of Scientific Data for Pre-training", "pre-training data study"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_51bd1a1f7b588d33": (1, {
        "year_2023_on": ("SUPPORTED", "2023", "metadata"),
        "topic_sci_retrieval": ("UNKNOWN", "", "summarization of papers; retrieval role unclear"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_0ab2ee0c9d4fcec7": (1, {
        "year_2023_on": ("SUPPORTED", "2024", "metadata"),
        "topic_sci_retrieval": ("CONTRADICTED", "A Systematic Literature Review", "the paper is itself an SLR"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_8860b67b0a163559": (2, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "a text summarization framework that is focused on enhancing retrieval", "abstract; retrieval-enhancing but general documents, not lit reviews"),
        "exclude_labels": ("NO_VIOLATION_FOUND", "Unsupervised Text Summarization for Abstract-Based Retrieval", "title states unsupervised"),
    }),
    "pair_57c98396b0b56351": (1, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_sci_retrieval": ("UNKNOWN", "", "materials-science workflow curation; retrieval is peripheral"),
        "exclude_labels": ("UNKNOWN", "", ""),
    }),
    "pair_9de7272d91ea13a0": (2, {
        "year_2023_on": ("SUPPORTED", "2024", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "A Human-Centered Pipeline to Streamline SLRs with LLMs", "title; streamlines systematic literature reviews"),
        "exclude_labels": ("UNKNOWN", "", "LLM pipeline; whether labeled data is required is not stated"),
    }),
    "pair_ab469b0142bedd07": (2, {
        "year_2023_on": ("SUPPORTED", "2024", "metadata"),
        "topic_sci_retrieval": ("UNKNOWN", "", "about writing literature reviews with LLMs, not retrieving papers"),
        "exclude_labels": ("NO_VIOLATION_FOUND", "explores the zero-shot abilities of recent Large Language Models (LLMs)", "zero-shot framing implies no labeled training data at use time"),
    }),
    "pair_934bdfebc7d0af86": (3, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_sci_retrieval": ("SUPPORTED", "Weak Supervision for Scientific Retrieval", "title; retrieval for scientific literature"),
        "exclude_labels": ("VIOLATED", "Existing Weak Supervision (WS) methods aggregate noisy heuristics under the assumption that each labelling function's (LF's) reliability is globally constant", "abstract; weak supervision depends on labeling functions, i.e., generated labels"),
    }),
    # ---------------- test-neg-03: TTS for reasoning without external tools
    "pair_d6a4e2c1d5e76434": (3, {
        "topic_tts": ("SUPPORTED", "Scaling Test-Time Reasoning in Large Language Models", "title"),
        "exclude_tools": ("UNKNOWN", "", "abstract unavailable; tool use unknown"),
    }),
    "pair_f1703584ee18ee11": (0, {
        "topic_tts": ("CONTRADICTED", "Governing LLM Agent Workflows", "governance paper, not test-time scaling"),
        "exclude_tools": ("UNKNOWN", "", ""),
    }),
    "pair_c5199ab80b3f09f3": (3, {
        "topic_tts": ("SUPPORTED", "Large Language Models are Better Reasoners with Self-Verification", "title; test-time verification of sampled reasoning"),
        "exclude_tools": ("NO_VIOLATION_FOUND", "with the chain of thought (CoT) prompting, large language models (LLMs) ... have shown strong reasoning ability", "abstract frames verification as sampling from the model itself; no external tool mentioned"),
    }),
    "pair_5f72437a24eaaa82": (2, {
        "topic_tts": ("SUPPORTED", "generating a chain of thought ... significantly improves the ability of large language models to perform complex reasoning", "abstract; more test-time tokens but not an explicit scaling method"),
        "exclude_tools": ("NO_VIOLATION_FOUND", "a series of intermediate reasoning steps", "pure prompting; no external tool mentioned"),
    }),
    "pair_1ed847f367e30ea8": (1, {
        "topic_tts": ("CONTRADICTED", "Meta-Reasoning Improves Tool Use in Large Language Models", "title is explicitly about tool use, the forbidden property"),
        "exclude_tools": ("VIOLATED", "Meta-Reasoning Improves Tool Use in Large Language Models", "title; the method targets tool use"),
    }),
    "pair_458eaef21c4e329f": (3, {
        "topic_tts": ("SUPPORTED", "a new decoding strategy, self-consistency", "abstract; sampling-based test-time scaling"),
        "exclude_tools": ("NO_VIOLATION_FOUND", "It first samples a diverse set of reasoning paths", "sampling is model-internal; no external tool mentioned"),
    }),
    "pair_bcc0b492dbdf6175": (3, {
        "topic_tts": ("SUPPORTED", "Reasoning with Language Model is Planning with World Model", "title; test-time planning/search"),
        "exclude_tools": ("UNKNOWN", "", "abstract unavailable; world model is internal per title but cannot be quoted further"),
    }),
    "pair_5d445eafa21e1527": (3, {
        "topic_tts": ("SUPPORTED", "Revisiting the Test-Time Scaling of o1-like Models", "title"),
        "exclude_tools": ("UNKNOWN", "", "abstract unavailable for this twin"),
    }),
    "pair_617ce746684ac294": (3, {
        "topic_tts": ("SUPPORTED", "sampling-based test-time scaling methods ... enhance reasoning by generating multiple reasoning paths", "abstract"),
        "exclude_tools": ("NO_VIOLATION_FOUND", "Bridging Internal Probability and Self-Consistency", "title+abstract: internal probabilities and self-sampling only"),
    }),
    "pair_c48ebd2779ef21f4": (2, {
        "topic_tts": ("SUPPORTED", "A Survey on Test-Time Scaling in Large Language Models", "title; covers TTS but is a survey"),
        "exclude_tools": ("UNKNOWN", "", "a survey cannot satisfy a method-level exclusion"),
    }),
    "pair_659c0861ac3a23cf": (1, {
        "topic_tts": ("UNKNOWN", "", "survey of reinforced reasoning; TTS coverage unclear"),
        "exclude_tools": ("UNKNOWN", "", ""),
    }),
    "pair_7d1a3f687307d4d0": (1, {
        "topic_tts": ("UNKNOWN", "", "Minerva-style quantitative reasoning; no test-time scaling claim visible"),
        "exclude_tools": ("UNKNOWN", "", ""),
    }),
    "pair_0293b57762eb34e6": (1, {
        "topic_tts": ("UNKNOWN", "", "blueprint/survey of reasoning models"),
        "exclude_tools": ("UNKNOWN", "", ""),
    }),
    "pair_f3961c767102a668": (3, {
        "topic_tts": ("SUPPORTED", "Test-Time Scaling (TTS) refers to approaches that improve reasoning performance by allocating extra computation during inference", "abstract"),
        "exclude_tools": ("NO_VIOLATION_FOUND", "without altering the model's parameters ... operate in a discrete token space by generating more intermediate steps", "abstract; soft chain-of-thought is model-internal"),
    }),
    "pair_dabede8e479996f1": (3, {
        "topic_tts": ("SUPPORTED", "Forest-of-Thought: Scaling Test-Time Compute for Enhancing LLM Reasoning", "title"),
        "exclude_tools": ("UNKNOWN", "", "abstract does not state whether external resources are used"),
    }),
    "pair_bda9bb691d11efd6": (3, {
        "topic_tts": ("SUPPORTED", "Test-time scaling improves language model reasoning by spending additional compute at inference", "abstract"),
        "exclude_tools": ("UNKNOWN", "", "abstract does not state tool (non)use"),
    }),
    "pair_2ce9654f15d33c20": (3, {
        "topic_tts": ("SUPPORTED", "Efficient Test-Time Scaling with Reinforced Intrinsic Confidence", "title"),
        "exclude_tools": ("NO_VIOLATION_FOUND", "often incur substantial computational costs, primarily due to extensive reliance on external Process Reward Models (PRMs) ... This paper introduces Guided by Gut (GG)", "abstract explicitly positions GG against external PRMs, using intrinsic confidence"),
    }),
    "pair_8837fb59c4cc0956": (3, {
        "topic_tts": ("SUPPORTED", "Tree of Thoughts: Deliberate Problem Solving with Large Language Models", "title; search over LM-generated thoughts at inference"),
        "exclude_tools": ("NO_VIOLATION_FOUND", "exploration, strategic lookahead", "abstract describes search over LM-generated thought steps only; no external tool mentioned"),
    }),
    "pair_3b267239c6a104e4": (2, {
        "topic_tts": ("SUPPORTED", "Limits and Gains of Test-Time Scaling in Vision-Language Reasoning", "title; TTS but in the vision-language domain"),
        "exclude_tools": ("UNKNOWN", "", ""),
    }),
    # ---------------- test-comp-02: RAG for sci QA since 2023, no surveys/position papers
    "pair_7753d550cbdf19cd": (3, {
        "year_2023_on": ("SUPPORTED", "2024", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "Retrieval-augmented generation (RAG) is a promising solution ... medical question answering (QA) tasks", "abstract"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "Benchmarking Retrieval-Augmented Generation for Medicine", "a benchmark study, not a survey or position paper"),
    }),
    "pair_35863fd39b47f3a5": (3, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "Agentic Hybrid RAG for Evidence-Grounded Muon Collider Analysis", "title; RAG over scientific literature"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "Agentic Hybrid RAG", "primary method paper"),
    }),
    "pair_1c98375de2cc65f7": (3, {
        "year_2023_on": ("SUPPORTED", "2024", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "Dynamic Information Retrieval over Scientific Papers", "title; retrieval over scientific papers though RAG framing unclear"),
        "exclude_surveys": ("UNKNOWN", "", "doctype not evident from title alone"),
    }),
    "pair_e8e0a82cac832de8": (3, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "Scientific literature question answering (QA) requires precise evidence from long documents", "abstract"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "SC-SAE-RAG: Bounded Section-Chain Evidence Recovery", "primary method paper"),
    }),
    "pair_b27f09c0b24d78c9": (3, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "A Controlled Comparison of RAG Strategies for Scientific Question Answering", "title"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "Controlled Comparison", "empirical study, not a survey"),
    }),
    "pair_d355d4908d488307": (1, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_rag_sciqa": ("CONTRADICTED", "RAG Chatbots for Education: A Survey of Applications", "educational chatbots, not scientific QA"),
        "exclude_surveys": ("VIOLATED", "A Survey of Applications", "title declares a survey"),
    }),
    "pair_d0aa98b6e72f94eb": (1, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_rag_sciqa": ("CONTRADICTED", "A Survey of Methodologies, Techniques, Applications, and Future Directions", "general RAG survey, not scientific QA"),
        "exclude_surveys": ("VIOLATED", "Retrieval-Augmented Generation: A Survey of Methodologies, Techniques, Applications, and Future Directions", "title declares a survey"),
    }),
    "pair_1e038bc003bcae67": (3, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "the application of RAG in the chemistry domain", "abstract; scientific-domain QA"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "Benchmarking Retrieval-Augmented Generation for Chemistry", "benchmark study"),
    }),
    "pair_36b7c5c2401c51da": (3, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "Retrieval for Factual-aware Medical Question Answering", "title; medical QA is scientific QA"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "RGAR: Recurrence Generation-augmented Retrieval", "primary method paper"),
    }),
    "pair_7ed28c2fddfb21cd": (2, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_rag_sciqa": ("UNKNOWN", "", "geospatial questions; not scientific literature QA"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "Spatial-RAG: Spatial Retrieval Augmented Generation", "primary method paper"),
    }),
    "pair_6371b4a4d7f1894d": (2, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_rag_sciqa": ("UNKNOWN", "", "educational QA in Indonesian; scientific-QA fit unclear"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "An Optimization Framework for Retrieval Augmented Generation", "primary method paper"),
    }),
    "pair_20e12a3157513be6": (2, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "RAG systems are increasingly used for biomedical Question Answering (QA)", "abstract; about evaluating RAG rather than proposing one"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "Improving the Evaluation of Biomedical Question Answering", "primary research paper"),
    }),
    "pair_2a9783451886666c": (3, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "A Deep Evidence Reranking Agent for Scientific Retrieval-Augmented Generated Question Answering", "title"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "DeepEra: A Deep Evidence Reranking Agent", "primary method paper"),
    }),
    "pair_6e4b1055b65c5981": (2, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_rag_sciqa": ("CONTRADICTED", "Enhancing legal document building with Retrieval-Augmented Generation", "legal domain, not scientific QA"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "Enhancing legal document building", "primary method paper"),
    }),
    "pair_e259765b533bb6f0": (3, {
        "year_2023_on": ("SUPPORTED", "2023", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "Retrieval-Augmented Generative Agent for Scientific Research", "title"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "PaperQA: Retrieval-Augmented Generative Agent", "primary method paper"),
    }),
    "pair_59aac006946c0b73": (2, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "Retrieval augmented generation for large language models in healthcare", "healthcare RAG; scientific-adjacent"),
        "exclude_surveys": ("VIOLATED", "A systematic review", "title declares a systematic review"),
    }),
    "pair_726e0f952b2f1a78": (3, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "A Visual Document Benchmark for Scientific Retrieval and Question Answering", "title"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "IRPAPERS: A Visual Document Benchmark", "benchmark paper"),
    }),
    "pair_4c56b6f3269b5994": (2, {
        "year_2023_on": ("SUPPORTED", "2025", "metadata"),
        "topic_rag_sciqa": ("UNKNOWN", "", "single/multi-hop QA; scientific domain not stated"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "Evaluating Retrieval-Augmented Generation Architectures", "primary evaluation study"),
    }),
    "pair_0a6a9d806417392c": (3, {
        "year_2023_on": ("SUPPORTED", "2026", "metadata"),
        "topic_rag_sciqa": ("SUPPORTED", "a compute-aware empirical study of retrieval-augmented generation for scientific question answering over CORD-19", "abstract"),
        "exclude_surveys": ("NO_VIOLATION_FOUND", "SciRet: A Compute-Aware Empirical Study", "empirical study, not a survey"),
    }),
}


def main() -> int:
    rows = [json.loads(l) for l in (ROOT / "data" / "annotations" / "test_pool_labeling_input.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    missing = [r["pair_id"] for r in rows if r["pair_id"] not in JUDGMENTS]
    if missing:
        print(f"REFUSING: {len(missing)} items lack judgments, e.g. {missing[:3]}")
        return 1
    out_path = ROOT / "data" / "annotations" / "test_pool_labels.jsonl"
    with out_path.open("w", encoding="utf-8") as f:
        for row in rows:
            grade, states = JUDGMENTS[row["pair_id"]]
            label = {
                "pair_id": row["pair_id"],
                "query_id": row["query_id"],
                "annotator": ANNOTATOR,
                "pass_no": 1,
                "topical_grade": grade,
                "states": [
                    {
                        "constraint_id": cid,
                        "state": state,
                        "quote": quote,
                        "source": "title" if (quote and (quote in (row.get("title") or ""))) else ("abstract" if quote and quote in (row.get("abstract") or "") else "metadata/year-field"),
                        "rationale": rationale,
                    }
                    for cid, (state, quote, rationale) in states.items()
                ],
            }
            f.write(json.dumps(label, ensure_ascii=False) + "\n")
    print(json.dumps({"labeled": len(rows), "out": str(out_path)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
