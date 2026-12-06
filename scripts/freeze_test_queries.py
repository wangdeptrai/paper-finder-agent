"""Freeze the 20 primary + 8 O3 test queries (T22) with provenance (T23).

Queries are authored by an AI researcher at the project owner's direction and
must be reviewed by the owner before external collection begins. Per the plan,
queries authored by the implementing team are a declared downgrade from the
"real researcher information needs" requirement; every record carries
source="synthetic" and the deviation log records the downgrade.

Known-item reference sets use ONLY papers recorded in the Stage-1 audited
bibliography (docs: PAPER_FINDER_AGENT_RESEARCH_PACKAGE_2026.md §9) or are
explicitly marked "model_knowledge" (high-confidence but never live-verified
in this environment). No unverifiable reference is included anywhere.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from paperfinder.annotations import DevQuery

QUERIES_DIR = ROOT / "data" / "queries"
ART_DIR = ROOT / "artifacts" / "dev"

# 20 primary test queries. Distribution per docs/evaluation_protocol_v1.md §2:
# 4 simple semantic, 3 navigational, 3 metadata, 4 compositional (exclusion-
# bearing, so they double as O3), 4 negative/exclusion, 2 emerging.
PRIMARY = [
    # --- Simple semantic (4) ---
    {
        "query_id": "test-simple-01",
        "query": "Methods for detecting hallucinations in large language model outputs",
        "category": "simple_semantic",
        "topical_intent": "methods that detect hallucinated content in LLM outputs",
        "constraints": [
            {"id": "topic_hallu_detect", "kind": "positive", "text": "detects hallucinations in LLM outputs",
                 "normalized_predicate": "task(hallucination_detection) AND target(LLM_outputs)"},
        ],
        "persona": "NLP PhD student preparing a related-work section",
    },
    {
        "query_id": "test-simple-02",
        "query": "Datasets and benchmarks for low-resource machine translation",
        "category": "simple_semantic",
        "topical_intent": "datasets or benchmarks for low-resource machine translation",
        "constraints": [
            {"id": "topic_lowres_mt", "kind": "positive", "text": "is a dataset or benchmark for low-resource MT",
                 "normalized_predicate": "type(dataset_or_benchmark) AND task(low_resource_MT)"},
        ],
        "persona": "computational linguist starting a low-resource MT study",
    },
    {
        "query_id": "test-simple-03",
        "query": "Techniques for compressing large language models for edge deployment",
        "category": "simple_semantic",
        "topical_intent": "LLM compression techniques targeting edge deployment",
        "constraints": [
            {"id": "topic_llm_compress", "kind": "positive", "text": "compresses LLMs for edge deployment",
                 "normalized_predicate": "method(compression) AND target(LLM) AND deployment(edge)"},
        ],
        "persona": "ML systems researcher scoping an on-device inference project",
    },
    {
        "query_id": "test-simple-04",
        "query": "Automatic prompt optimization methods for large language models",
        "category": "simple_semantic",
        "topical_intent": "automatic prompt optimization methods for LLMs",
        "constraints": [
            {"id": "topic_auto_prompt", "kind": "positive", "text": "automatically optimizes prompts for LLMs",
                 "normalized_predicate": "method(prompt_optimization) AND automatic(true)"},
        ],
        "persona": "applied NLP engineer building a prompt pipeline",
    },
    # --- Navigational (3): targets are Stage-1 audited real papers ---
    {
        "query_id": "test-nav-01",
        "query": "PaSa an LLM agent for comprehensive academic paper search with crawler and selector",
        "category": "navigational",
        "topical_intent": "the PaSa academic paper search agent paper",
        "constraints": [
            {"id": "target_pasa", "kind": "positive", "text": "is the PaSa paper search agent work",
                 "normalized_predicate": "title_or_entity(PaSa)"},
        ],
        "persona": "IR researcher locating a specific prior system",
    },
    {
        "query_id": "test-nav-02",
        "query": "Table-as-Search representing information seeking as candidate and constraint tables",
        "category": "navigational",
        "topical_intent": "the Table-as-Search constraint-table information seeking paper",
        "constraints": [
            {"id": "target_tas", "kind": "positive", "text": "is the Table-as-Search work",
                 "normalized_predicate": "title_or_entity(Table-as-Search)"},
        ],
        "persona": "IR researcher locating a specific prior system",
    },
    {
        "query_id": "test-nav-03",
        "query": "FIRE iterative retrieval and verification for fact checking",
        "category": "navigational",
        "topical_intent": "the FIRE iterative retrieval and verification fact-checking paper",
        "constraints": [
            {"id": "target_fire", "kind": "positive", "text": "is the FIRE fact-checking verification work",
                 "normalized_predicate": "title_or_entity(FIRE)"},
        ],
        "persona": "IR researcher locating a specific prior system",
    },
    # --- Metadata (3): deterministic venue/year/type checks ---
    {
        "query_id": "test-meta-01",
        "query": "NeurIPS 2024 papers on data contamination in language model evaluation",
        "category": "metadata",
        "topical_intent": "data contamination in language model evaluation",
        "constraints": [
            {"id": "venue_neurips", "kind": "metadata", "text": "published at NeurIPS", "normalized_predicate": "venue(NeurIPS)", "deterministic": True},
            {"id": "year_2024", "kind": "metadata", "text": "published in 2024", "normalized_predicate": "year == 2024", "deterministic": True},
            {"id": "topic_contamination", "kind": "positive", "text": "studies data contamination in LM evaluation",
                 "normalized_predicate": "topic(data_contamination) AND task(LM_evaluation)"},
        ],
        "persona": "NLP researcher auditing evaluation hygiene",
    },
    {
        "query_id": "test-meta-02",
        "query": "EMNLP 2023 papers on chain-of-thought reasoning",
        "category": "metadata",
        "topical_intent": "chain-of-thought reasoning papers at EMNLP 2023",
        "constraints": [
            {"id": "venue_emnlp", "kind": "metadata", "text": "published at EMNLP", "normalized_predicate": "venue(EMNLP)", "deterministic": True},
            {"id": "year_2023", "kind": "metadata", "text": "published in 2023", "normalized_predicate": "year == 2023", "deterministic": True},
            {"id": "topic_cot", "kind": "positive", "text": "studies chain-of-thought reasoning",
                 "normalized_predicate": "topic(chain_of_thought)"},
        ],
        "persona": "professor assembling a syllabus reading list",
    },
    {
        "query_id": "test-meta-03",
        "query": "Survey papers on knowledge editing for language models published since 2023",
        "category": "metadata",
        "topical_intent": "surveys of knowledge editing for language models",
        "constraints": [
            {"id": "year_2023_on", "kind": "metadata", "text": "published from 2023 onward", "normalized_predicate": "year >= 2023", "deterministic": True},
            {"id": "doctype_survey", "kind": "metadata", "text": "is a survey", "normalized_predicate": "doctype(survey)", "deterministic": True},
            {"id": "topic_kedit", "kind": "positive", "text": "surveys knowledge editing for LMs",
                 "normalized_predicate": "topic(knowledge_editing)"},
        ],
        "persona": "professor preparing a survey's related work",
    },
    # --- Compositional (4), all exclusion-bearing: they double as O3 ---
    {
        "query_id": "test-comp-01",
        "query": "Papers since 2023 using knowledge graphs to reduce hallucinations in question answering, excluding approaches that fine-tune the language model",
        "category": "compositional",
        "topical_intent": "knowledge-graph-grounded hallucination reduction for QA",
        "constraints": [
            {"id": "year_2023_on", "kind": "metadata", "text": "published from 2023 onward", "normalized_predicate": "year >= 2023", "deterministic": True},
            {"id": "topic_kg_hallu_qa", "kind": "positive", "text": "uses knowledge graphs to reduce hallucinations in QA",
                 "normalized_predicate": "method(KG) AND goal(hallucination_reduction) AND task(QA)"},
            {"id": "exclude_finetune", "kind": "exclusion", "text": "exclude approaches that fine-tune the language model",
                 "normalized_predicate": "NOT uses(fine_tuning_LM)"},
        ],
        "persona": "applied NLP researcher needing training-free grounding methods",
    },
    {
        "query_id": "test-comp-02",
        "query": "Retrieval-augmented generation for scientific question answering since 2023, excluding surveys and position papers",
        "category": "compositional",
        "topical_intent": "RAG systems for scientific question answering",
        "constraints": [
            {"id": "year_2023_on", "kind": "metadata", "text": "published from 2023 onward", "normalized_predicate": "year >= 2023", "deterministic": True},
            {"id": "topic_rag_sciqa", "kind": "positive", "text": "applies RAG to scientific question answering",
                 "normalized_predicate": "method(RAG) AND task(scientific_QA)"},
            {"id": "exclude_surveys", "kind": "exclusion", "text": "exclude surveys and position papers",
                 "normalized_predicate": "NOT doctype(survey_or_position)"},
        ],
        "persona": "NLP PhD student designing a scientific QA baseline",
    },
    {
        "query_id": "test-comp-03",
        "query": "Studies fine-tuning small language models for medical information extraction, excluding methods that rely on GPT-4 to generate outputs",
        "category": "compositional",
        "topical_intent": "small-LM fine-tuning for medical information extraction",
        "constraints": [
            {"id": "topic_medie_slm", "kind": "positive", "text": "fine-tunes small LMs for medical information extraction",
                 "normalized_predicate": "method(fine_tuning) AND target(small_LM) AND task(medical_IE)"},
            {"id": "exclude_gpt4", "kind": "exclusion", "text": "exclude methods relying on GPT-4 outputs",
                 "normalized_predicate": "NOT uses(GPT-4)"},
        ],
        "persona": "health-NLP researcher constrained to private on-premise models",
    },
    {
        "query_id": "test-comp-04",
        "query": "Open-access papers since 2024 on synthetic training data generation for code generation, excluding approaches that use human annotators to write solutions",
        "category": "compositional",
        "topical_intent": "synthetic data generation for code LLM training",
        "constraints": [
            {"id": "year_2024_on", "kind": "metadata", "text": "published from 2024 onward", "normalized_predicate": "year >= 2024", "deterministic": True},
            {"id": "topic_synth_code", "kind": "positive", "text": "generates synthetic training data for code generation",
                 "normalized_predicate": "method(synthetic_data) AND task(code_generation)"},
            {"id": "exclude_human_writers", "kind": "exclusion", "text": "exclude human annotator-written solutions",
                 "normalized_predicate": "NOT uses(human_annotators)"},
        ],
        "persona": "ML engineer building a code-model data pipeline",
    },
    # --- Negative/exclusion (4) ---
    {
        "query_id": "test-neg-01",
        "query": "Papers since 2023 on retrieving scientific papers for literature reviews, excluding methods that require relevance judgments or labeled training data",
        "category": "negative",
        "topical_intent": "scientific paper retrieval for literature reviews without labeled data",
        "constraints": [
            {"id": "year_2023_on", "kind": "metadata", "text": "published from 2023 onward", "normalized_predicate": "year >= 2023", "deterministic": True},
            {"id": "topic_sci_retrieval", "kind": "positive", "text": "retrieves scientific papers for literature reviews",
                 "normalized_predicate": "task(scientific_paper_retrieval)"},
            {"id": "exclude_labels", "kind": "exclusion", "text": "exclude methods requiring relevance judgments or labeled data",
                 "normalized_predicate": "NOT uses(relevance_judgments_or_labels)"},
        ],
        "persona": "IR researcher without annotation budget",
    },
    {
        "query_id": "test-neg-02",
        "query": "Question answering over long documents without fine-tuning the reader model",
        "category": "negative",
        "topical_intent": "training-free long-document question answering",
        "constraints": [
            {"id": "topic_longdoc_qa", "kind": "positive", "text": "answers questions over long documents",
                 "normalized_predicate": "task(long_document_QA)"},
            {"id": "exclude_reader_ft", "kind": "exclusion", "text": "exclude fine-tuning the reader model",
                 "normalized_predicate": "NOT uses(reader_fine_tuning)"},
        ],
        "persona": "applied NLP engineer with no training infrastructure",
    },
    {
        "query_id": "test-neg-03",
        "query": "Test-time scaling methods for language model reasoning that do not use external tools",
        "category": "negative",
        "topical_intent": "tool-free test-time compute scaling for reasoning",
        "constraints": [
            {"id": "topic_tts", "kind": "positive", "text": "scales test-time compute for reasoning",
                 "normalized_predicate": "method(test_time_scaling) AND task(reasoning)"},
            {"id": "exclude_tools", "kind": "exclusion", "text": "exclude external tool use",
                 "normalized_predicate": "NOT uses(external_tools)"},
        ],
        "persona": "ML researcher studying pure reasoning behavior",
    },
    {
        "query_id": "test-neg-04",
        "query": "Dialogue systems for mental health support published since 2022, excluding reinforcement learning from human feedback",
        "category": "negative",
        "topical_intent": "mental health dialogue systems without RLHF",
        "constraints": [
            {"id": "year_2022_on", "kind": "metadata", "text": "published from 2022 onward", "normalized_predicate": "year >= 2022", "deterministic": True},
            {"id": "topic_mh_dialog", "kind": "positive", "text": "dialogue systems for mental health support",
                 "normalized_predicate": "task(mental_health_dialogue)"},
            {"id": "exclude_rlhf", "kind": "exclusion", "text": "exclude RLHF training",
                 "normalized_predicate": "NOT uses(RLHF)"},
        ],
        "persona": "computational social scientist screening safety-sensitive systems",
    },
    # --- Emerging/cross-disciplinary (2) ---
    {
        "query_id": "test-emerging-01",
        "query": "LLM agents for autonomous materials discovery published since 2024",
        "category": "emerging",
        "topical_intent": "LLM-agent-driven autonomous materials discovery",
        "constraints": [
            {"id": "year_2024_on", "kind": "metadata", "text": "published from 2024 onward", "normalized_predicate": "year >= 2024", "deterministic": True},
            {"id": "topic_llm_materials", "kind": "positive", "text": "uses LLM agents for autonomous materials discovery",
                 "normalized_predicate": "method(LLM_agent) AND task(materials_discovery)"},
        ],
        "persona": "interdisciplinary researcher scanning agent applications in chemistry/materials",
    },
    {
        "query_id": "test-emerging-02",
        "query": "Watermarking generated text from large language models and evaluations of its robustness",
        "category": "emerging",
        "topical_intent": "text watermarking for LLMs and robustness evaluation",
        "constraints": [
            {"id": "topic_watermark", "kind": "positive", "text": "watermarks LLM-generated text or evaluates watermark robustness",
                 "normalized_predicate": "task(watermarking_OR_robustness_eval)"},
        ],
        "persona": "policy-adjacent NLP researcher tracking provenance tooling",
    },
]

O3_IDS = ["test-comp-01", "test-comp-02", "test-comp-03", "test-comp-04",
          "test-neg-01", "test-neg-02", "test-neg-03", "test-neg-04"]

# Arm B (Scholar keyword sensitivity): pre-registered keyword reformulations,
# frozen before any system run. Reported separately from Arm A, never merged.
ARM_B = {
    "test-simple-01": "hallucination detection large language models",
    "test-simple-02": "low-resource machine translation benchmark dataset",
    "test-simple-03": "large language model compression edge devices",
    "test-simple-04": "automatic prompt optimization large language models",
    "test-nav-01": "PaSa paper search agent",
    "test-nav-02": "\"Table-as-Search\" information seeking",
    "test-nav-03": "FIRE retrieval verification fact-checking",
    "test-meta-01": "data contamination evaluation NeurIPS 2024",
    "test-meta-02": "chain-of-thought reasoning EMNLP 2023",
    "test-meta-03": "knowledge editing language models survey",
    "test-comp-01": "knowledge graph hallucination question answering -fine-tuning",
    "test-comp-02": "retrieval-augmented generation scientific question answering -survey",
    "test-comp-03": "small language model fine-tuning medical information extraction -GPT-4",
    "test-comp-04": "synthetic data code generation 2024 -human",
    "test-neg-01": "scientific paper retrieval literature review unlabeled",
    "test-neg-02": "long document question answering training-free",
    "test-neg-03": "test-time compute scaling reasoning tool-free",
    "test-neg-04": "mental health dialogue system -RLHF",
    "test-emerging-01": "LLM agent autonomous materials discovery",
    "test-emerging-02": "watermarking LLM-generated text robustness",
}

# Known-item reference sets: ONLY Stage-1 audited bibliography papers (recorded
# with anthology URLs in PAPER_FINDER_AGENT_RESEARCH_PACKAGE_2026.md §9) unless
# explicitly marked model_knowledge. Status is per-entry, never implied.
KNOWN_ITEMS = {
    "test-nav-01": [
        {"title": "PaSa: An LLM Agent for Comprehensive Academic Paper Search",
         "year": 2025, "source": "https://aclanthology.org/2025.acl-long.572/",
         "verification": "stage1_audit_recorded"},
    ],
    "test-nav-02": [
        {"title": "Table-as-Search (Findings ACL 2026)", "year": 2026,
         "source": "https://aclanthology.org/2026.findings-acl.743/",
         "verification": "stage1_audit_recorded"},
    ],
    "test-nav-03": [
        {"title": "FIRE (Findings NAACL 2025)", "year": 2025,
         "source": "https://aclanthology.org/2025.findings-naacl.158/",
         "verification": "stage1_audit_recorded"},
    ],
    "test-neg-01": [
        {"title": "PaSa: An LLM Agent for Comprehensive Academic Paper Search", "year": 2025,
         "source": "https://aclanthology.org/2025.acl-long.572/",
         "verification": "stage1_audit_recorded", "note": "expected to satisfy the exclusion (RL-trained crawler: check exclusion polarity during labeling)"},
        {"title": "PaperScout (Findings EMNLP 2026)", "year": 2026,
         "source": "https://aclanthology.org/2026.findings-emnlp.1743/",
         "verification": "stage1_audit_recorded"},
        {"title": "PaperRegister (ACL 2026)", "year": 2026,
         "source": "https://aclanthology.org/2026.acl-long.798/",
         "verification": "stage1_audit_recorded"},
    ],
    "test-comp-02": [
        {"title": "PaSa: An LLM Agent for Comprehensive Academic Paper Search", "year": 2025,
         "source": "https://aclanthology.org/2025.acl-long.572/",
         "verification": "stage1_audit_recorded", "note": "agent system paper: verify it is not a survey/position paper"},
    ],
    "test-neg-03": [
        {"title": "Large Language Monkeys: Scaling Inference Compute with Repeated Sampling",
         "year": 2024, "source": "arXiv:2407.21787 (as recalled; NOT live-verified)",
         "verification": "model_knowledge_high_confidence"},
        {"title": "Scaling LLM Test-Time Compute Optimally Can be More Effective than Scaling Model Parameters",
         "year": 2024, "source": "arXiv (Snell et al., as recalled; NOT live-verified)",
         "verification": "model_knowledge_high_confidence"},
        {"title": "Let's Verify Step by Step", "year": 2023,
         "source": "arXiv:2305.20050 (as recalled; NOT live-verified)",
         "verification": "model_knowledge_high_confidence"},
    ],
    "test-emerging-01": [
        {"title": "An autonomous laboratory for the accelerated synthesis of novel materials (A-Lab)",
         "year": 2023, "source": "Nature (Szymanski et al., as recalled; NOT live-verified)",
         "verification": "model_knowledge_high_confidence", "note": "2023: outside the year >= 2024 constraint; useful as a topical anchor only"},
    ],
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    QUERIES_DIR.mkdir(parents=True, exist_ok=True)
    ART_DIR.mkdir(parents=True, exist_ok=True)

    primary_path = QUERIES_DIR / "test_queries_primary.jsonl"
    records = []
    for item in PRIMARY:
        record = {
            "query_id": item["query_id"],
            "query": item["query"],
            "category": item["category"],
            "topical_intent": item["topical_intent"],
            "constraints": item["constraints"],
            "source": "synthetic",
        }
        query = DevQuery.model_validate(record)  # full contract validation
        records.append(query.model_dump(mode="json"))

    primary_path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in records) + "\n",
        encoding="utf-8",
    )

    o3_path = QUERIES_DIR / "test_queries_o3.jsonl"
    by_id = {r["query_id"]: r for r in records}
    o3_lines = []
    for qid in O3_IDS:
        o3_lines.append(json.dumps({
            "query_id": qid,
            "query": by_id[qid]["query"],
            "category": by_id[qid]["category"],
            "topical_intent": by_id[qid]["topical_intent"],
            "constraints": by_id[qid]["constraints"],
            "source": "synthetic",
        }, ensure_ascii=False, sort_keys=True))
    o3_path.write_text("\n".join(o3_lines) + "\n", encoding="utf-8")

    known_path = QUERIES_DIR / "test_known_items.json"
    known_path.write_text(json.dumps(KNOWN_ITEMS, indent=2, ensure_ascii=False), encoding="utf-8")

    armb_path = QUERIES_DIR / "test_scholar_armB.jsonl"
    armb_lines = []
    for qid in [r["query_id"] for r in records]:
        armb_lines.append(json.dumps({
            "query_id": qid,
            "arm": "scholar_B_keyword",
            "reformulation": ARM_B[qid],
        }, ensure_ascii=False, sort_keys=True))
    armb_path.write_text("\n".join(armb_lines) + "\n", encoding="utf-8")

    # Cross-checks: no overlap with dev queries; O3 ⊆ primary; distribution exact.
    dev_ids = {json.loads(l)["query_id"] for l in (QUERIES_DIR / "dev_queries.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    dev_texts = {json.loads(l)["query"].lower() for l in (QUERIES_DIR / "dev_queries.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    assert not (dev_ids & {r["query_id"] for r in records}), "query id overlap with dev"
    for r in records:
        assert r["query"].lower() not in dev_texts, f"exact duplicate of dev query: {r['query_id']}"
    assert set(O3_IDS) <= {r["query_id"] for r in records}, "O3 not a subset of primary"
    dist = {}
    for r in records:
        dist[r["category"]] = dist.get(r["category"], 0) + 1
    assert dist == {"simple_semantic": 4, "navigational": 3, "metadata": 3,
                    "compositional": 4, "negative": 4, "emerging": 2}, dist

    manifest = {
        "schema_version": "test-queries/1.0",
        "frozen_at": "2026-11-25",
        "primary_count": len(records),
        "o3_count": len(O3_IDS),
        "category_distribution": dist,
        "primary_sha256": sha256_file(primary_path),
        "o3_sha256": sha256_file(o3_path),
        "known_items_sha256": sha256_file(known_path),
        "scholar_armB_sha256": sha256_file(armb_path),
        "provenance": (
            "Authored by the AI researcher at the owner's direction; owner review "
            "required before external collection. Declared downgrade from the "
            "plan's 'real researcher information needs' requirement — see "
            "artifacts/dev/DEVIATION_LOG.md DEV-2026-11-25-02."
        ),
        "known_item_verification": {
            "stage1_audit_recorded": 5,
            "model_knowledge_high_confidence": 4,
        },
    }
    (ART_DIR / "test_queries_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
