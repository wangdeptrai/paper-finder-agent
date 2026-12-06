"""Evaluation analysis (T26): the pre-registered metric set over a labeled pool.

IRON RULE: no optimistic zeros. A ranking with unjudged items gets no point
value, only lower and upper bounds; metrics that cannot be computed are null and
missing cells are listed.

Inputs:
  --pool-key  pool_key.json from canonicalize_pool.py
  --labels    one or more JSONL label files (later files override earlier ones)
Outputs in --out:
  external_metrics.json, o3_metrics.json, paired_comparisons.json,
  missingness_report.json
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_ARMS = (
    "agent_baseline_abs",
    "agent_generic_fulltext",
    "agent_refine",
    "asta",
    "scholar_A_natural",
    "scholar_B_keyword",
)
O3_IDS = {f"test-comp-0{i}" for i in (1, 2, 3, 4)} | {f"test-neg-0{i}" for i in (1, 2, 3, 4)}
BOOTSTRAP_SAMPLES = 5000
BOOTSTRAP_SEED = 20261129


def load_jsonl(path: Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def ndcg_at_k(ranked_grades: list[int], ideal_grades: list[int], k: int = 10) -> float:
    def dcg(grades: list[int]) -> float:
        return sum((2**g - 1) / math.log2(i + 2) for i, g in enumerate(grades[:k]))

    ideal = sorted(ideal_grades, reverse=True)
    if not dcg(ideal):
        return 0.0
    return dcg(ranked_grades) / dcg(ideal)


def arm_rankings(pool_key: list[dict]) -> dict[str, dict[str, list[tuple[int, dict | None]]]]:
    """query -> arm -> [(rank, entry)]; ``None`` marks a duplicate slot."""

    rankings: dict[str, dict[str, list]] = {}
    for entry in pool_key:
        qid = entry["query_id"]
        for arm, rank in (entry.get("best_rank_per_arm") or {}).items():
            if rank is not None:
                rankings.setdefault(qid, {}).setdefault(arm, []).append((rank, entry))
        for arm, ranks in (entry.get("duplicate_ranks_per_arm") or {}).items():
            for rank in ranks:
                rankings.setdefault(qid, {}).setdefault(arm, []).append((rank, None))
    for arms in rankings.values():
        for items in arms.values():
            items.sort(key=lambda x: x[0])
    return rankings


def _violated(label: dict | None) -> bool:
    return bool(label) and any(
        (s.get("constraint_id") or "").startswith("exclude")
        and str(s.get("state") or "").upper() == "VIOLATED"
        for s in label.get("states", [])
    )


def _exclusion_unknown(label: dict) -> bool:
    return any(
        (s.get("constraint_id") or "").startswith("exclude")
        and str(s.get("state") or "").upper() in {"UNKNOWN", "UNREADABLE", "NO_VIOLATION_FOUND"}
        for s in label.get("states", [])
    )


def _useful(label: dict) -> bool:
    """Relevant, no confirmed violation, every semantic positive supported."""

    positives = [
        s for s in label.get("states", []) if (s.get("constraint_id") or "").startswith("topic")
    ]
    return (
        label["topical_grade"] >= 2
        and not _violated(label)
        and all(str(s.get("state") or "").upper() == "SUPPORTED" for s in positives)
    )


def external_metrics(rankings: dict, pool_key: list[dict], labels: dict) -> dict:
    pool_grades: dict[str, list[int]] = {}
    for entry in pool_key:
        label = labels.get(entry["pair_id"])
        if label:
            pool_grades.setdefault(entry["query_id"], []).append(label["topical_grade"])

    out: dict = {"per_query": {}, "per_arm_mean": {}, "note": (
        "relevant = grade >= 2; nDCG gain 2^grade-1, ideal = judged pool of the query; "
        "point values only for rankings with no unjudged item in the top 10"
    )}
    for qid, arms in sorted(rankings.items()):
        for arm, items in sorted(arms.items()):
            low: list[int] = []
            high: list[int] = []
            unjudged = 0
            for _rank, entry in items[:10]:
                if entry is None:
                    low.append(0)
                    high.append(0)
                    continue
                label = labels.get(entry["pair_id"])
                if label is None:
                    unjudged += 1
                    low.append(0)
                    high.append(3)
                else:
                    low.append(label["topical_grade"])
                    high.append(label["topical_grade"])
            judged_pool = pool_grades.get(qid, [])
            cell: dict = {"returned": len(low), "unjudged_top10": unjudged}
            if unjudged == 0:
                cell.update(
                    {
                        "nDCG@10": round(ndcg_at_k(low, judged_pool), 4),
                        "P@5": round(sum(g >= 2 for g in low[:5]) / 5, 4),
                        "QuerySuccess@5": float(any(g >= 2 for g in low[:5])),
                    }
                )
                if qid.startswith("test-nav"):
                    first = next((i for i, g in enumerate(low, 1) if g >= 3), None)
                    cell["MRR@10"] = round(1 / first, 4) if first else 0.0
            else:
                ideal = judged_pool + [3] * unjudged
                cell["P@5_bounds"] = [
                    sum(g >= 2 for g in low[:5]) / 5,
                    sum(g >= 2 for g in high[:5]) / 5,
                ]
                cell["nDCG@10_bounds"] = [
                    round(ndcg_at_k(low, ideal), 4),
                    round(min(1.0, ndcg_at_k(high, ideal)), 4),
                ]
            out["per_query"].setdefault(qid, {})[arm] = cell

    arms = sorted({arm for cells in out["per_query"].values() for arm in cells})
    for arm in arms:
        cells = [c[arm] for c in out["per_query"].values() if arm in c and "nDCG@10" in c[arm]]
        if not cells:
            continue
        out["per_arm_mean"][arm] = {"n": len(cells)} | {
            metric: round(sum(c[metric] for c in cells) / len(cells), 4)
            for metric in ("nDCG@10", "P@5", "QuerySuccess@5")
        }
    # Arms are only comparable on the queries they all completed.
    out["common_query_means"] = {}
    for group in itertools.combinations(arms, 2):
        common = [
            c for c in out["per_query"].values() if all("nDCG@10" in c.get(a, {}) for a in group)
        ]
        if common:
            out["common_query_means"]["|".join(group)] = {
                "n": len(common),
                "nDCG@10": [round(sum(c[a]["nDCG@10"] for c in common) / len(common), 4) for a in group],
                "P@5": [round(sum(c[a]["P@5"] for c in common) / len(common), 4) for a in group],
            }
    return out


def o3_metrics(rankings: dict, pool_key: list[dict], labels: dict) -> dict:
    """FalseAccept@5, ViolationRecall, UsefulVerified@5 on the O3 queries."""

    out: dict = {"per_query": {}, "pool_violated_count": 0}
    for qid in sorted(set(rankings) & O3_IDS):
        entries = [e for e in pool_key if e["query_id"] == qid]
        unjudged = sum(1 for e in entries if e["pair_id"] not in labels)
        violated = [e for e in entries if _violated(labels.get(e["pair_id"]))]
        out["pool_violated_count"] += len(violated)
        per_arm: dict = {}
        for arm, items in sorted(rankings[qid].items()):
            top5 = [entry for _rank, entry in items[:5] if entry is not None]
            if any(entry["pair_id"] not in labels for entry in top5):
                per_arm[arm] = {"status": "unjudged items in top 5"}
                continue
            is_agent = arm.startswith("agent_")
            accepted = [
                e for e in top5 if not (e.get("flagged_violated_by_arm") or {}).get(arm, False)
            ]
            false_accepts = [e for e in accepted if _violated(labels[e["pair_id"]])]
            recall = None
            if is_agent and violated and unjudged == 0:
                caught = sum(
                    1 for e in violated if (e.get("flagged_violated_by_arm") or {}).get(arm)
                )
                recall = round(caught / len(violated), 4)
            per_arm[arm] = {
                "FalseAccept@5": round(len(false_accepts) / len(accepted), 4) if accepted else None,
                "ViolationRecall": recall,
                "UsefulVerified@5": round(sum(_useful(labels[e["pair_id"]]) for e in top5) / 5, 4),
                "ExclusionUnknown@5": round(
                    sum(_exclusion_unknown(labels[e["pair_id"]]) for e in top5) / 5, 4
                ),
            }
        out["per_query"][qid] = {
            "violated_in_pool": len(violated),
            "unjudged_in_pool": unjudged,
            "informative_for_exclusion": bool(violated),
            "arms": per_arm,
        }
    out["definitions"] = {
        "FalseAccept@5": "human-confirmed violations among top-5 papers the system did not flag",
        "ViolationRecall": "human-confirmed violations in the judged pool that the system flagged",
        "UsefulVerified@5": "top-5 with grade>=2, topic constraints supported, no violation",
        "ExclusionUnknown@5": "top-5 with an unresolved exclusion state; denominator is five",
    }
    return out


def sign_flip_p(differences: list[float]) -> float:
    """Exact two-sided paired permutation test on the mean difference."""

    observed = abs(sum(differences))
    extreme = total = 0
    for signs in itertools.product((1, -1), repeat=len(differences)):
        total += 1
        if abs(sum(s * d for s, d in zip(signs, differences, strict=True))) >= observed - 1e-12:
            extreme += 1
    return extreme / total


def bootstrap_interval(differences: list[float]) -> list[float]:
    rng = random.Random(BOOTSTRAP_SEED)
    n = len(differences)
    means = sorted(
        sum(rng.choice(differences) for _ in range(n)) / n for _ in range(BOOTSTRAP_SAMPLES)
    )
    return [
        round(means[int(0.025 * BOOTSTRAP_SAMPLES)], 4),
        round(means[int(0.975 * BOOTSTRAP_SAMPLES) - 1], 4),
    ]


def paired_comparisons(external: dict, o3: dict) -> dict:
    """R0 against B4 and B5 on the O3 queries, Holm-corrected over the family."""

    rows: list[dict] = []
    for metric in ("FalseAccept@5", "ViolationRecall", "UsefulVerified@5", "nDCG@10"):
        for control in ("agent_baseline_abs", "agent_generic_fulltext"):
            differences = []
            for qid, block in o3["per_query"].items():
                source = (
                    external["per_query"].get(qid, {}) if metric == "nDCG@10" else block["arms"]
                )
                treat = source.get("agent_refine", {}).get(metric)
                base = source.get(control, {}).get(metric)
                if treat is not None and base is not None:
                    differences.append(treat - base)
            row: dict = {"metric": metric, "control": control, "n": len(differences)}
            if differences:
                row.update(
                    {
                        "mean_difference": round(sum(differences) / len(differences), 4),
                        "win_tie_loss": [
                            sum(d > 0 for d in differences),
                            sum(d == 0 for d in differences),
                            sum(d < 0 for d in differences),
                        ],
                        "bootstrap_95": bootstrap_interval(differences),
                        "exact_p": round(sign_flip_p(differences), 4),
                    }
                )
            rows.append(row)
    tested = sorted((r for r in rows if "exact_p" in r), key=lambda r: r["exact_p"])
    running = 0.0
    for index, row in enumerate(tested):
        running = max(running, min(1.0, (len(tested) - index) * row["exact_p"]))
        row["holm_p"] = round(running, 4)
    return {
        "treatment": "agent_refine",
        "note": "exploratory (at most 8 queries); positive difference = refine is higher",
        "comparisons": rows,
    }


def main() -> int:
    evaluation = ROOT / "artifacts" / "v5" / "evaluation"
    parser = argparse.ArgumentParser(description="Evaluation analysis (T26)")
    parser.add_argument("--pool-key", type=Path, default=evaluation / "pool_key.json")
    parser.add_argument("--labels", type=Path, nargs="+", required=True)
    parser.add_argument("--out", type=Path, default=evaluation)
    args = parser.parse_args()

    if not args.pool_key.is_file() or not all(p.is_file() for p in args.labels):
        print("REFUSING: pool key or label file missing")
        return 1
    pool_key = json.loads(args.pool_key.read_text(encoding="utf-8"))
    labels: dict[str, dict] = {}
    for path in args.labels:
        for row in load_jsonl(path):
            labels[row["pair_id"]] = row
    used = [labels[e["pair_id"]] for e in pool_key if e["pair_id"] in labels]
    if not used:
        print("REFUSING: no label matches the pool")
        return 1

    rankings = arm_rankings(pool_key)
    external = external_metrics(rankings, pool_key, labels)
    o3 = o3_metrics(rankings, pool_key, labels)
    provenance = {
        "label_files": [str(p) for p in args.labels],
        "annotators": dict(Counter(row.get("annotator", "unknown") for row in used)),
        "pool_pairs": len(pool_key),
        "labeled_pairs": len(used),
    }
    external["label_provenance"] = o3["label_provenance"] = provenance
    missing = [
        f"{qid} / {arm}"
        for qid in sorted(rankings)
        for arm in EXPECTED_ARMS
        if arm not in rankings[qid]
    ]

    args.out.mkdir(parents=True, exist_ok=True)
    outputs = {
        "external_metrics.json": external,
        "o3_metrics.json": o3,
        "paired_comparisons.json": paired_comparisons(external, o3),
        "missingness_report.json": {
            "missing_query_arm_cells": missing,
            "unlabeled_pairs": len(pool_key) - len(used),
            **provenance,
        },
    }
    for name, content in outputs.items():
        (args.out / name).write_text(
            json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    print(json.dumps({"per_arm_mean": external["per_arm_mean"], **provenance}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
