"""Paired statistics for the external comparison (exploratory, AI-draft labels).

Reads external_metrics.json from analyze_evaluation.py and compares arms on the
queries both have, using the analyzer's own exact sign-flip test and bootstrap
over queries. Holm correction over the declared family. Also reports how many
top-10 items were unjudged (point values exist only when that count is zero).

  python scripts/external_pairwise_stats.py --metrics <external_metrics.json> --out <file.json>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_evaluation import bootstrap_interval, sign_flip_p

FAMILY = [("agent_refine", "asta"), ("agent_refine", "scholar_A_natural"), ("asta", "scholar_A_natural")]
METRICS = ("nDCG@10", "P@5")


def holm(pvalues: list[float]) -> list[float]:
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    adjusted = [0.0] * len(pvalues)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvalues) - rank) * pvalues[i]))
        adjusted[i] = running
    return adjusted


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    per_query = json.loads(args.metrics.read_text(encoding="utf-8"))["per_query"]
    rows = []
    for metric in METRICS:
        for a, b in FAMILY:
            diffs, wins = [], [0, 0, 0]
            for qid, arms in sorted(per_query.items()):
                x, y = arms.get(a, {}), arms.get(b, {})
                if x.get(metric) is None or y.get(metric) is None:
                    continue
                d = x[metric] - y[metric]
                diffs.append(d)
                wins[0 if d > 1e-9 else 2 if d < -1e-9 else 1] += 1
            if len(diffs) < 3:
                continue
            rows.append({
                "metric": metric, "a": a, "b": b, "n_queries": len(diffs),
                "mean_difference_a_minus_b": round(sum(diffs) / len(diffs), 4),
                "win_tie_loss": wins, "bootstrap_95": bootstrap_interval(diffs),
                "exact_sign_flip_p": round(sign_flip_p(diffs), 4),
            })
    for metric in METRICS:
        idx = [i for i, r in enumerate(rows) if r["metric"] == metric]
        for i, p in zip(idx, holm([rows[i]["exact_sign_flip_p"] for i in idx]), strict=True):
            rows[i]["holm_p"] = round(p, 4)
    unjudged = {
        arm: sum(1 for arms in per_query.values() if arms.get(arm, {}).get("unjudged_top10"))
        for arm in {a for pair in FAMILY for a in pair}
    }
    result = {"scope": "exploratory; AI-draft labels; not confirmatory", "comparisons": rows,
              "queries_with_unjudged_top10_by_arm": unjudged}
    args.out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
