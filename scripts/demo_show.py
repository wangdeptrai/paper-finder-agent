"""Print a search or a saved run from the local API in a compact form for demos.

  python scripts/demo_show.py --query "..."      # live search
  python scripts/demo_show.py --replay RUN_ID    # saved run
"""

from __future__ import annotations

import argparse
import json
import sys
import textwrap
import urllib.request

API = "http://127.0.0.1:8000"


def wrap(text: str, indent: str = "     ") -> str:
    return textwrap.fill(text, width=90, initial_indent=indent, subsequent_indent=indent)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--query")
    group.add_argument("--replay", metavar="RUN_ID")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if args.query:
        body = {"query": args.query, "limit": 5, "variant": "refine"}
        request = urllib.request.Request(
            f"{API}/v1/search", json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
    else:
        request = urllib.request.Request(f"{API}/v1/replay/{args.replay}")
    with urllib.request.urlopen(request, timeout=900) as reply:
        data = json.load(reply)
    run = data["payload"]["response"] if "payload" in data else data

    print(f"\nRUN {run['run_id']}")
    print("\nPLAN")
    for c in run["query_plan"]["constraints"]:
        print(f"  {c['kind']:<10} {c['text']}")
    print("\nRESULTS")
    exclusions = {c["id"] for c in run["query_plan"]["constraints"] if c["kind"] == "exclusion"}
    for rank, paper in enumerate(run["papers"], 1):
        print(f"\n{rank}. {paper['title']} ({paper['year']})")
        for cert in paper["certificates"]:
            if cert["constraint_id"] not in exclusions:
                continue
            locator = cert.get("locator") or {}
            print(f"   exclusion: {cert['state'].upper()}")
            if locator.get("quote"):
                print(wrap(f'quote: "{locator["quote"]}"'))
            if cert.get("rationale"):
                print(wrap(textwrap.shorten(cert["rationale"], 220, placeholder=" ...")))
    if "payload" in data:
        budgets = data["payload"]["budgets"]
        print(
            f"\nINSPECTION COST  full texts {budgets['fulltexts_opened']}, "
            f"model calls {budgets['model_calls']}, answer tokens {budgets['eval_tokens']}"
        )


if __name__ == "__main__":
    main()
