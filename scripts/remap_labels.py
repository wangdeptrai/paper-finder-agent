"""Remap v1 labels (title+query keyed) onto the new pool pair_ids, and list
items that still need annotation."""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def norm(title: str) -> str:
    text = unicodedata.normalize("NFKD", title or "").lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def main() -> int:
    v1 = [json.loads(l) for l in (ROOT / "data" / "annotations" / "test_pool_labels_v1.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    # Recovery map: v1 pair_id -> (query_id, title), reconstructed from the
    # recorded labeling dump of the v1 pool (pair ids were position-dependent).
    OLD = {
        "pair_7753d550cbdf19cd": ("test-comp-02", "Benchmarking Retrieval-Augmented Generation for Medicine"),
        "pair_35863fd39b47f3a5": ("test-comp-02", "Agentic Hybrid RAG for Evidence-Grounded Muon Collider Analysis"),
        "pair_1c98375de2cc65f7": ("test-comp-02", "Qlarify: Recursively Expandable Abstracts for Dynamic Information Retrieval over Scientific Papers"),
        "pair_e8e0a82cac832de8": ("test-comp-02", "SC-SAE-RAG: Bounded Section-Chain Evidence Recovery for Scientific Literature Question Answering"),
        "pair_b27f09c0b24d78c9": ("test-comp-02", "Re-ranking and Late Interaction Drive Retrieval Quality: A Controlled Comparison of RAG Strategies for Scientific Question Answering"),
        "pair_d355d4908d488307": ("test-comp-02", "Retrieval-Augmented Generation (RAG) Chatbots for Education: A Survey of Applications"),
        "pair_d0aa98b6e72f94eb": ("test-comp-02", "Retrieval-Augmented Generation: A Survey of Methodologies, Techniques, Applications, and Future Directions"),
        "pair_1e038bc003bcae67": ("test-comp-02", "Benchmarking Retrieval-Augmented Generation for Chemistry"),
        "pair_36b7c5c2401c51da": ("test-comp-02", "RGAR: Recurrence Generation-augmented Retrieval for Factual-aware Medical Question Answering"),
        "pair_7ed28c2fddfb21cd": ("test-comp-02", "Spatial-RAG: Spatial Retrieval Augmented Generation for Real-World Geospatial Reasoning Questions"),
        "pair_6371b4a4d7f1894d": ("test-comp-02", "An Optimization Framework for Retrieval Augmented Generation in Indonesian Educational Question Answering"),
        "pair_20e12a3157513be6": ("test-comp-02", "Improving the Evaluation of Biomedical Question Answering with Few Human Preference Signals"),
        "pair_2a9783451886666c": ("test-comp-02", "DeepEra: A Deep Evidence Reranking Agent for Scientific Retrieval-Augmented Generated Question Answering"),
        "pair_6e4b1055b65c5981": ("test-comp-02", "Enhancing legal document building with Retrieval-Augmented Generation"),
        "pair_e259765b533bb6f0": ("test-comp-02", "PaperQA: Retrieval-Augmented Generative Agent for Scientific Research"),
        "pair_59aac006946c0b73": ("test-comp-02", "Retrieval augmented generation for large language models in healthcare: A systematic review"),
        "pair_726e0f952b2f1a78": ("test-comp-02", "IRPAPERS: A Visual Document Benchmark for Scientific Retrieval and Question Answering"),
        "pair_4c56b6f3269b5994": ("test-comp-02", "Evaluating Retrieval-Augmented Generation Architectures for Single and Multi-Hop Question Answering"),
        "pair_0a6a9d806417392c": ("test-comp-02", "SciRet: A Compute-Aware Empirical Study of Retrieval and Reranking for Scientific RAG"),
        "pair_74035228c60795a9": ("test-neg-01", "An Artificial Intelligence Driven Semantic Similarity-Based Pipeline for Rapid Literature"),
        "pair_bd3c54eb0adbd80e": ("test-neg-01", "Synthesizing scientific literature with retrieval-augmented language models"),
        "pair_0bc0112cd6a5e10a": ("test-neg-01", "Measuring the Production of Scientific Human Capital: New Data, Methods, and Evidence on the U.S. Scientific Training Ecosystem"),
        "pair_52b9106b8148f67f": ("test-neg-01", "Unsupervised title and abstract screening for systematic review: a retrospective case-study using topic modelling methodology"),
        "pair_f6e0c5ff4265726a": ("test-neg-01", "Sentiment and Emotion Analysis in Textual Data: A Recent Systematic Literature Review Method, Model and Application"),
        "pair_29acb23313eb6a24": ("test-neg-01", "Why review papers get rejected: common pitfalls and how to avoid them"),
        "pair_d4c539604b8debc0": ("test-neg-01", "Large Language Models for Software Engineering: A Systematic Literature Review"),
        "pair_530bd030dc025aee": ("test-neg-01", "Are Non-English Papers Reviewed Fairly? Language-of-Study Bias in NLP Peer Reviews"),
        "pair_662794211fcce145": ("test-neg-01", "Explaining Relationships Among Research Papers"),
        "pair_c59204d5afc4abbb": ("test-neg-01", "RATIO: A Benchmark for Retrieval Across Typed Ideation Operations in Scientific Literature"),
        "pair_8daa5afb21219aa6": ("test-neg-01", "Aspect-Aware Content-Based Recommendations for Mathematical Research Papers"),
        "pair_497143d0ecaba8b2": ("test-neg-01", "Incremental refinement of relevance rankings: Balancing relevance depth and scope"),
        "pair_2feb9e4d4d7ff4f3": ("test-neg-01", "Data Darwinism Part I: Unlocking the Value of Scientific Data for Pre-training"),
        "pair_51bd1a1f7b588d33": ("test-neg-01", "Citance-Contextualized Summarization of Scientific Papers"),
        "pair_0ab2ee0c9d4fcec7": ("test-neg-01", "Multimodal Methods for Analyzing Learning and Training Environments: A Systematic Literature Review"),
        "pair_8860b67b0a163559": ("test-neg-01", "Unsupervised Text Summarization for Abstract-Based Retrieval"),
        "pair_57c98396b0b56351": ("test-neg-01", "Ontology-Aligned Structuring and Reuse of Multimodal Materials Data and Workflows Toward Automatic Reproduction"),
        "pair_9de7272d91ea13a0": ("test-neg-01", "PROMPTHEUS: A Human-Centered Pipeline to Streamline SLRs with LLMs"),
        "pair_ab469b0142bedd07": ("test-neg-01", "LitLLMs, LLMs for Literature Review: Are we there yet?"),
        "pair_934bdfebc7d0af86": ("test-neg-01", "Topology-Conditioned Weak Supervision for Scientific Retrieval"),
        "pair_d6a4e2c1d5e76434": ("test-neg-03", "Reasoning-as-Logic-Units: Scaling Test-Time Reasoning in Large Language Models Through Logic Unit Alignment"),
        "pair_f1703584ee18ee11": ("test-neg-03", "Conflict as Telemetry for Illegible AI: Governing LLM Agent Workflows (Extended Abstract)"),
        "pair_c5199ab80b3f09f3": ("test-neg-03", "Large Language Models are Better Reasoners with Self-Verification"),
        "pair_5f72437a24eaaa82": ("test-neg-03", "Chain of Thought Prompting Elicits Reasoning in Large Language Models"),
        "pair_1ed847f367e30ea8": ("test-neg-03", "Meta-Reasoning Improves Tool Use in Large Language Models"),
        "pair_458eaef21c4e329f": ("test-neg-03", "Self-Consistency Improves Chain of Thought Reasoning in Language Models"),
        "pair_bcc0b492dbdf6175": ("test-neg-03", "Reasoning with Language Model is Planning with World Model"),
        "pair_5d445eafa21e1527": ("test-neg-03", "Revisiting the Test-Time Scaling of o1-like Models: Do they Truly Possess Test-Time Scaling Capabilities?"),
        "pair_617ce746684ac294": ("test-neg-03", "A Theoretical Study on Bridging Internal Probability and Self-Consistency for LLM Reasoning"),
        "pair_c48ebd2779ef21f4": ("test-neg-03", "A Survey on Test-Time Scaling in Large Language Models: What, How, Where, and How Well?"),
        "pair_659c0861ac3a23cf": ("test-neg-03", "Toward large reasoning models: A survey of reinforced reasoning with large language models"),
        "pair_7d1a3f687307d4d0": ("test-neg-03", "Solving Quantitative Reasoning Problems with Language Models"),
        "pair_0293b57762eb34e6": ("test-neg-03", "Reasoning Language Models: A Blueprint"),
        "pair_f3961c767102a668": ("test-neg-03", "SoftCoT++: Test-Time Scaling with Soft Chain-of-Thought Reasoning"),
        "pair_dabede8e479996f1": ("test-neg-03", "Forest-of-Thought: Scaling Test-Time Compute for Enhancing LLM Reasoning"),
        "pair_bda9bb691d11efd6": ("test-neg-03", "Towards Better Exploration in Sequential Test-Time Scaling"),
        "pair_2ce9654f15d33c20": ("test-neg-03", "Guided by Gut: Efficient Test-Time Scaling with Reinforced Intrinsic Confidence"),
        "pair_8837fb59c4cc0956": ("test-neg-03", "Tree of Thoughts: Deliberate Problem Solving with Large Language Models"),
        "pair_3b267239c6a104e4": ("test-neg-03", "Limits and Gains of Test-Time Scaling in Vision-Language Reasoning"),
        "pair_adcb50ec565ef779": ("test-simple-01", "Unsupervised Real-Time Hallucination Detection based on the Internal States of Large Language Models"),
        "pair_c6758eeab80b2973": ("test-simple-01", "SelfCheckGPT: Zero-Resource Black-Box Hallucination Detection for Generative Large Language Models"),
        "pair_16050cf2a6ae9497": ("test-simple-01", "Detecting and Preventing Hallucinations in Large Vision Language Models"),
        "pair_ae57a3dd13d2cec7": ("test-simple-01", "Woodpecker: hallucination correction for multimodal large language models"),
        "pair_44cdacb9396718af": ("test-simple-01", "Chain-of-Verification Reduces Hallucination in Large Language Models"),
        "pair_95f102188382caf2": ("test-simple-01", "MixHD: A Method for Detecting Hallucinations Based on the Internal State and Output Probability of Large Language Models"),
        "pair_3c05e1044d0db0fb": ("test-simple-01", "Enhancing Uncertainty-Based Hallucination Detection with Stronger Focus"),
        "pair_67ed6c1aa08a7f97": ("test-simple-01", "Detecting and Evaluating Medical Hallucinations in Large Vision Language Models"),
        "pair_c3cd9b2b65a91661": ("test-simple-01", "Unified Hallucination Detection for Multimodal Large Language Models"),
        "pair_95b0bcb1da6d9280": ("test-simple-01", "ICR Probe: Tracking Hidden State Dynamics for Reliable Hallucination Detection in LLMs"),
        "pair_f3e165115f269c8c": ("test-simple-01", "A Survey on Hallucination in Large Vision-Language Models"),
        "pair_19002962903392ef": ("test-simple-01", "Detecting hallucinations in large language models using semantic entropy"),
        "pair_386f61a69f0cb012": ("test-simple-01", "A Survey on Hallucination in Large Language Models: Principles, Taxonomy, Challenges, and Open Questions"),
        "pair_e4e047cb67d59a15": ("test-simple-01", "LLM-Check: Investigating Detection of Hallucinations in Large Language Models"),
        "pair_c01f89ae181efffe": ("test-simple-01", "Hallucination Detection: Robustly Discerning Reliable Answers in Large Language Models"),
        "pair_af4f393443723d3c": ("test-simple-01", "Detecting Hallucinations in Large Language Model Generation: A Token Probability Approach"),
        "pair_c59893a33772a25f": ("test-simple-01", "InterrogateLLM: Zero-Resource Hallucination Detection in LLM-Generated Answers"),
    }
    v1 = [
        {**l, "query_id": OLD[l["pair_id"]][0], "title": OLD[l["pair_id"]][1]}
        for l in v1 if l["pair_id"] in OLD
    ]
    v1_by_key = {(l["query_id"], norm(l.get("title") or "")): l for l in v1}

    blinded = [json.loads(l) for l in (ROOT / "data" / "annotations" / "test_pool_blinded.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    title_by_pair = {b["pair_id"]: b.get("title") for b in blinded}
    key = json.loads((ROOT / "artifacts" / "evaluation" / "pool_key.json").read_text(encoding="utf-8"))

    labeled, missing = [], []
    for entry in key:
        pid = entry["pair_id"]
        title = title_by_pair.get(pid) or ""
        old = v1_by_key.get((entry["query_id"], norm(title)))
        if old:
            labeled.append({**old, "pair_id": pid, "title": title})
        else:
            missing.append({"pair_id": pid, "query_id": entry["query_id"], "title": title})

    with (ROOT / "data" / "annotations" / "test_pool_labels.jsonl").open("w", encoding="utf-8") as f:
        for row in labeled:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    with (ROOT / "data" / "annotations" / "test_pool_missing.jsonl").open("w", encoding="utf-8") as f:
        for row in missing:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({"remapped": len(labeled), "need_annotation": len(missing)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
