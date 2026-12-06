"""Interactive demo page for the video. Serves http://127.0.0.1:8001; live calls run on this machine.

Three tabs, one per objective:
  1 Compare  (O1)  Asta, Google Scholar and the agent on one query. Saved top-ten results (collected
                   25-30 Nov 2026) plus buttons that open the real Google Scholar and Asta, and that
                   run the agent live on the same query.
  2 Agent    (O2)  live search against the API on :8000 (any query, any variant), or a saved run
  3 REFINE   (O3)  a lab: type a request and paste a paper (or pick a real one), then run the
                   repository's own inspector live with generic and REFINE passage targeting

Labels in tab 1 merge AI drafts and human judgments (see the report). The agent code is not touched.

  python scripts/demo_ui.py
"""

from __future__ import annotations

import asyncio
import json
import re
import sys
import time
import urllib.error
import urllib.request
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

API = "http://127.0.0.1:8000"
DEFAULT_QUERY = "RAG methods for scientific search that do not use citation graphs"
DEFAULT_RUN = "run_20261205T083330Z_da57d02e"

V5 = ROOT / "artifacts/v5"
PRIMARY = V5 / "full_20261203/primary"
EVAL = V5 / "full_20261203/evaluation_ai_draft"
SHOTS = ROOT / "data/collection/screenshots"
ARMS = [("asta", "Asta Find Papers"), ("scholar_A_natural", "Google Scholar"), ("agent_refine", "Our agent (REFINE)")]
# The assistant's reading of the 12 quotes flagged in real_violators/rows.jsonl, in file order
# (generic arm before refine arm per paper). Same table as attribution_gate_experiment.py.
READING = {1: True, 2: True, 3: True, 4: True, 5: False, 6: False,
           7: True, 8: False, 9: False, 10: False, 11: False, 12: False}


def jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


@lru_cache(maxsize=1)
def queries() -> dict[str, dict]:
    rows = jsonl(ROOT / "data/queries/test_queries_primary.jsonl") + jsonl(ROOT / "data/queries/test_queries_o3.jsonl")
    return {r["query_id"]: {"query_id": r["query_id"], "category": r["category"], "query": r["query"]} for r in rows}


@lru_cache(maxsize=1)
def pool() -> tuple[list[dict], dict, dict, dict]:
    key = json.loads((PRIMARY / "pool_key.json").read_text(encoding="utf-8"))
    papers = {x["pair_id"]: x for x in jsonl(PRIMARY / "pool_blinded_ready.jsonl")}
    labels = {x["pair_id"]: x for x in jsonl(PRIMARY / "ai_labels_extended.jsonl")}
    metrics = json.loads((EVAL / "external_metrics.json").read_text(encoding="utf-8"))["per_query"]
    return key, papers, labels, metrics


def compare(query_id: str) -> dict:
    key, papers, labels, metrics = pool()
    query = queries()[query_id]
    columns, sets = [], {}
    for arm, name in ARMS:
        rows = []
        for entry in key:
            rank = entry["best_rank_per_arm"].get(arm)
            if entry["query_id"] != query_id or rank is None or rank > 10:
                continue
            paper, label = papers[entry["pair_id"]], labels[entry["pair_id"]]
            texts = {c["id"]: c for c in paper["constraints"]}
            notes = [{"text": texts[s["constraint_id"]]["text"], "kind": texts[s["constraint_id"]]["kind"],
                      "state": s["state"], "why": (s.get("rationale") or "")[:260]}
                     for s in label["states"] if s["constraint_id"] in texts]
            violated = any(n["state"] == "VIOLATED" and n["kind"] == "exclusion" for n in notes)
            rows.append({"rank": rank, "pair_id": entry["pair_id"], "title": paper["title"], "year": paper["year"],
                         "grade": label["topical_grade"], "violated": violated, "notes": notes,
                         "abstract": (paper.get("abstract") or "")[:700]})
        rows.sort(key=lambda r: r["rank"])
        sets[arm] = {r["pair_id"] for r in rows}
        stat = metrics.get(query_id, {}).get(arm, {})
        columns.append({"arm": arm, "name": name, "rows": rows, "ndcg": stat.get("nDCG@10"), "p5": stat.get("P@5")})
    for col in columns:
        others = set.union(*(s for a, s in sets.items() if a != col["arm"]))
        col["only_here"] = len(sets[col["arm"]] - others)
    exclusions = [c["text"] for c in next(p for p in papers.values() if p["query_id"] == query_id)["constraints"]
                  if c["kind"] == "exclusion"]
    return {**query, "exclusions": exclusions, "columns": columns, "shared_by_all": len(set.intersection(*sets.values())),
            "screenshot": (SHOTS / f"asta_{query_id}.png").is_file()}


def refine_cases() -> dict:
    cases, flag = [], 0
    for row in jsonl(V5 / "real_violators/rows.jsonl"):
        if not row.get("readable"):
            continue
        case = {"group": row["group"], "query_id": row["query_id"], "title": row["title"],
                "request": queries()[row["query_id"]]["query"], "exclusion": row["exclusions"][0], "arms": {}}
        for arm in ("generic", "refine"):
            work = row[arm]
            certs = [c for c in work["certificates"] if c["constraint_id"].startswith("exclu")] or work["certificates"]
            cert = next((c for c in certs if c["state"].lower() == "violated"), certs[0])
            info = {"flagged": work["flagged"], "state": cert["state"].lower(), "calls": work["calls"],
                    "tokens": work["tokens"], "passage_query": cert.get("inspection_query"),
                    "quote": (cert.get("locator") or {}).get("quote"), "rationale": cert.get("rationale")}
            if work["flagged"]:
                flag += 1
                info["own_use"] = READING[flag]
            case["arms"][arm] = info
        cases.append(case)
    cases.sort(key=lambda c: (c["group"] != "violator", not any(a["flagged"] for a in c["arms"].values())))
    planted = json.loads((V5 / "planted/summary.json").read_text(encoding="utf-8"))
    return {"cases": cases, "planted": planted}


EXAMPLES = {
    "uses": ("graph neural networks for ranking scientific papers", "citation-network edges", 2, "violator",
             "The Method section says the paper uses the concept. The topic query tends to miss it."),
    "decoy": ("graph neural networks for ranking scientific papers", "citation-network edges", 2, "decoy",
              "The paper says it does not use the concept. The topic query does not even see that sentence."),
    "related": ("keyphrase extraction from scientific articles", "pretrained transformers", 1, "related",
                "The concept appears only in Related Work, attributed to others. REFINE wrongly flags it in this example."),
}


def examples() -> dict:
    import random

    from planted_violator_experiment import make_text

    out = {}
    for key, (topic, concept, seed, condition, note) in EXAMPLES.items():
        passages, _ = make_text(random.Random(f"{topic}|{concept}|{seed}|{condition}"), topic, concept, condition)
        blocks, last = [], None
        for passage in passages:
            head = f"## {passage.section}\n" if passage.section != last else ""
            blocks.append(head + passage.text)
            last = passage.section
        out[key] = {"request": f"{topic} excluding {concept}", "text": "\n\n".join(blocks), "note": note}
    return out


def model_label() -> dict:
    from paperfinder.config import Settings

    settings = Settings.from_env()
    if settings.llm_api == "openai":
        host = (settings.llm_base_url or "").split("//")[-1].split("/")[0]
        return {"model": settings.llm_model or settings.ollama_model, "where": f"hosted API ({host})"}
    return {"model": settings.ollama_model, "where": "local, through Ollama"}


def split_paper(text: str):
    """Paragraphs separated by blank lines; a line starting with '## ' names the section."""
    from paperfinder.fulltext import TeiPassage

    section, passages = "Body", []
    for block in re.split(r"\n\s*\n", text.replace("\r", "")):
        lines = [x for x in block.strip().split("\n") if x.strip()]
        while lines and lines[0].startswith("## "):
            section = lines.pop(0)[3:].strip()
        if lines:
            passages.append(TeiPassage(section, f"/TEI/text/body/div[{len(passages)}]/p", " ".join(lines)))
    return passages


async def inspect_live(body: dict) -> dict:
    import httpx

    from paperfinder.config import Settings
    from paperfinder.fulltext import FullTextFetchResult, fetch_openalex_tei
    from paperfinder.llm_client import make_llm_client
    from paperfinder.passages import content_tokens, rank_passages, tokenize
    from paperfinder.providers import openalex_search
    from paperfinder.query_plan import parse_query, retrieval_sub_queries
    from paperfinder.refine import build_disqualifiers, inspect_candidate
    from paperfinder.schemas import Constraint, ConstraintKind, Paper

    settings = Settings.from_env()
    ollama = make_llm_client(settings)
    plan = parse_query(body["request"])
    if not any(c.kind == ConstraintKind.EXCLUSION for c in plan.constraints):
        if not body.get("exclusion"):
            return {"error": "No exclusion found. Write the request as '<topic> excluding <concept>'."}
        plan.constraints.append(Constraint(id="exclude_1", kind=ConstraintKind.EXCLUSION, text=body["exclusion"],
                                           normalized_predicate=f"NOT uses({body['exclusion']})"))
    async with httpx.AsyncClient(timeout=settings.request_timeout_s, follow_redirects=True) as http:
        if body.get("mode") == "title":
            title = body["title"].strip()

            def norm(text: str) -> str:
                return re.sub(r"[^a-z0-9]+", "", text.lower())

            found = await openalex_search(http, settings, re.sub(r"[^\w\s-]", " ", title))
            matches = [p for p in found.papers if norm(p.title) == norm(title)]
            matches.sort(key=lambda p: not (p.fulltext and p.fulltext.tei_available))
            if not matches:
                return {"error": "Paper not found in OpenAlex by exact title."}
            paper = matches[0]
            fetch = await fetch_openalex_tei(http, settings, paper)
            if fetch.status != "ok" or not fetch.passages:
                return {"error": f"Full text not readable ({fetch.status}). Pick another paper."}
            source = f"real paper from OpenAlex: {len(fetch.passages)} passages"
        else:
            passages = split_paper(body["text"])
            if not passages:
                return {"error": "Paste some paper text first."}
            paper = Paper(canonical_id="demo:text", title="Pasted text", year=2024, abstract="")
            fetch = FullTextFetchResult(status="ok", source_url="demo://pasted", passages=tuple(passages))
            source = f"your pasted text: {len(passages)} passages"
        concept = build_disqualifiers(plan)[0].query
        concept_tokens = set(content_tokens(concept))
        exclusion = next(c.text for c in plan.constraints if c.kind == ConstraintKind.EXCLUSION)
        out = {"source": source, "exclusion": exclusion, "concept": concept, "arms": {}}
        for arm in ("generic", "refine"):
            queries_ = [d.query for d in build_disqualifiers(plan)][:1] if arm == "refine" else retrieval_sub_queries(plan)[:1]
            ranked = rank_passages(fetch.passages, queries_, max_passages=settings.max_passages_per_doc,
                                   max_chars=settings.max_passage_chars_per_doc)
            started = time.time()
            work = await inspect_candidate(
                http, settings, ollama, paper, plan, targeting=arm,
                max_passages=settings.max_passages_per_doc, max_chars=settings.max_passage_chars_per_doc,
                max_calls=8, fulltext_cache={paper.canonical_id: fetch})
            certs = work.certificates
            cert = next((c for c in certs if c.state.value == "violated"), certs[0] if certs else None)
            out["arms"][arm] = {
                "passage_query": queries_[0] if queries_ else "",
                "passages": [{"section": r.passage.section, "text": r.passage.text[:300],
                              "concept_words": len(concept_tokens & set(tokenize(r.passage.text))),
                              "of": len(concept_tokens)} for r in ranked],
                "state": cert.state.value if cert else "none",
                "quote": (cert.locator.quote if cert and cert.locator else None),
                "rationale": cert.rationale if cert else None,
                "calls": work.model_calls, "tokens": work.eval_tokens, "seconds": round(time.time() - started, 1)}
    return out


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, kind: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data: object, code: int = 200) -> None:
        self._send(code, json.dumps(data).encode("utf-8"), "application/json")

    def _forward(self, request: urllib.request.Request) -> None:
        try:
            with urllib.request.urlopen(request, timeout=900) as reply:
                self._send(200, reply.read(), "application/json")
        except urllib.error.HTTPError as error:
            self._send(error.code, error.read(), "text/plain; charset=utf-8")
        except OSError as error:
            self._send(502, f"API not reachable at {API}: {error}".encode(), "text/plain; charset=utf-8")

    def do_GET(self) -> None:
        path = unquote(self.path.split("?")[0])
        try:
            if path == "/":
                html = HTML.replace("__QUERY__", DEFAULT_QUERY).replace("__RUN__", DEFAULT_RUN)
                self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")
            elif path == "/api/queries":
                self._json(list(queries().values()))
            elif path.startswith("/api/compare/"):
                self._json(compare(path.rsplit("/", 1)[1]))
            elif path == "/api/model":
                self._json(model_label())
            elif path == "/api/examples":
                self._json(examples())
            elif path == "/api/refine":
                self._json(refine_cases())
            elif path.startswith("/img/") and re.fullmatch(r"asta_test-[a-z0-9-]+\.png", path[5:]):
                self._send(200, (SHOTS / path[5:]).read_bytes(), "image/png")
            elif path.startswith("/api/replay/"):
                self._forward(urllib.request.Request(API + "/v1/replay/" + path.rsplit("/", 1)[1]))
            else:
                self._send(404, b"not found", "text/plain")
        except (KeyError, FileNotFoundError, StopIteration) as error:
            self._send(404, f"not available: {error}".encode(), "text/plain; charset=utf-8")

    def do_POST(self) -> None:
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.path == "/api/search":
            self._forward(urllib.request.Request(API + "/v1/search", body, {"Content-Type": "application/json"}))
        elif self.path == "/api/inspect":
            try:
                self._json(asyncio.run(inspect_live(json.loads(body))))
            except Exception as error:  # noqa: BLE001 - shown on the page instead of a stack trace
                self._json({"error": f"{type(error).__name__}: {error}"})
        else:
            self._send(404, b"not found", "text/plain")

    def log_message(self, *args: object) -> None:
        pass


HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Paper Finder demo</title>
<style>
 :root{--ink:#1d2433;--mute:#5b6577;--line:#dde2ea;--bg:#f6f7f9;--card:#fff;--accent:#1f4fd8}
 *{box-sizing:border-box} body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 "Segoe UI",system-ui,sans-serif}
 header{background:#fff;border-bottom:1px solid var(--line);padding:14px 28px 0}
 h1{font-size:21px;margin:0} .sub{color:var(--mute);font-size:14px;margin:2px 0 10px}
 nav{display:flex;gap:4px} nav button{background:none;color:var(--mute);border:0;border-bottom:3px solid transparent;border-radius:0;padding:8px 16px;font-size:16px}
 nav button.on{color:var(--accent);border-bottom-color:var(--accent);font-weight:600}
 main{max-width:1260px;margin:20px auto;padding:0 20px} .tab{display:none} .tab.on{display:block}
 .box{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px;margin-bottom:14px}
 textarea,select,input[type=text]{font:inherit;border:1px solid var(--line);border-radius:8px;padding:8px 10px;background:#fff}
 textarea{width:100%;resize:vertical} select{max-width:100%} label{font-size:14px;color:var(--mute)}
 .row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:10px}
 button,a.btn{font:inherit;border:0;border-radius:8px;padding:8px 15px;cursor:pointer;background:var(--accent);color:#fff;text-decoration:none;display:inline-block}
 button.alt,a.btn.alt{background:#fff;color:var(--accent);border:1px solid var(--accent)} button:disabled{opacity:.5;cursor:wait}
 h2{font-size:15px;margin:20px 0 8px;color:var(--mute);text-transform:uppercase;letter-spacing:.05em}
 .note{color:var(--mute);font-size:14px} .ai{background:#fff7e0;border:1px solid #ecd58f;border-radius:8px;padding:7px 12px;font-size:14px;margin-bottom:12px}
 .chip{display:inline-block;border:1px solid var(--line);background:#fff;border-radius:999px;padding:3px 12px;margin:0 6px 6px 0;font-size:15px}.chip b{color:var(--accent)}
 .cols{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
 .col{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px}
 .col h3{margin:0;font-size:17px} .stat{color:var(--mute);font-size:13px;margin:2px 0 8px}
 .item{border-top:1px solid var(--line);padding:6px 0;font-size:14px;line-height:1.35;cursor:pointer}.item:hover{background:#f3f6ff}
 .item .top{display:flex;gap:8px}.item .n{color:var(--mute);width:18px;flex:none} .item .t{flex:1} .item .y{color:var(--mute);font-size:12px}
 .more{display:none;margin:6px 0 4px 26px;font-size:13px;color:#33405c}.item.open .more{display:block}.more p{margin:4px 0}
 .g{flex:none;align-self:flex-start;border-radius:5px;padding:0 6px;font-size:12px;font-weight:700}
 .g3{background:#dff3e3;color:#17692e}.g2{background:#e8f4dc;color:#4a6f12}.g1{background:#fdf0cf;color:#815a00}.g0{background:#fde2e2;color:#a01818}
 .bad{display:inline-block;background:#fde2e2;color:#a01818;border-radius:5px;padding:0 6px;font-size:12px;font-weight:700;margin-top:2px}
 .badge{display:inline-block;border-radius:6px;padding:2px 9px;font-size:13px;font-weight:700;letter-spacing:.03em}
 .violated,.explicitly_excluded{background:#fde2e2;color:#a01818}.no_violation_found{background:#e4edfb;color:#244a99}
 .unknown,.none{background:#fdf0cf;color:#815a00}.unreadable{background:#e9ebef;color:#4a5260}.supported{background:#dff3e3;color:#17692e}.contradicted{background:#fde2e2;color:#a01818}
 .paper{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 18px;margin-bottom:10px}
 .paper h3{margin:0;font-size:17px} .meta{color:var(--mute);font-size:14px;margin:2px 0 8px}
 .cert{border-left:3px solid var(--line);padding:3px 0 3px 12px;margin:6px 0;font-size:15px} .quote{font-style:italic;color:#2c3550}
 .trace{font-family:Consolas,monospace;font-size:13px;color:#33405c;background:#fff;border:1px solid var(--line);border-radius:8px;padding:8px 12px}
 .cost{margin-top:12px;color:var(--mute);font-size:15px}
 .list{max-height:260px;overflow:auto;border:1px solid var(--line);border-radius:8px;background:#fff}
 .li{padding:6px 12px;border-top:1px solid var(--line);font-size:14px;cursor:pointer;display:flex;gap:8px;line-height:1.3}.li:first-child{border-top:0}
 .li.on{background:#e8eefc}.li small{color:var(--mute)}
 table{border-collapse:collapse;font-size:15px} td,th{border:1px solid var(--line);padding:5px 12px;text-align:right} th:first-child,td:first-child{text-align:left} th{background:#f0f2f6}
 .two{display:grid;grid-template-columns:1fr 1fr;gap:12px}.arm{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
 .arm h3{margin:0 0 4px;font-size:17px}.pq{background:#f0f2f6;border-radius:6px;padding:3px 9px;font-size:14px;display:inline-block}
 .read{display:inline-block;border-radius:6px;padding:1px 8px;font-size:13px;margin-top:6px}.own{background:#dff3e3;color:#17692e}.other{background:#fde2e2;color:#a01818}
 .ps{border:1px solid var(--line);border-radius:6px;padding:5px 9px;margin:5px 0;font-size:13px;background:#fafbfc}.ps b{color:var(--accent)}.hit{background:#fff2b8;border-radius:4px;padding:0 5px;font-weight:700;color:#6a4b00}
 #shot{display:none;position:fixed;inset:0;background:#000b;z-index:9;align-items:center;justify-content:center;flex-direction:column;gap:8px}
 #shot img{max-width:94vw;max-height:88vh;border-radius:8px}#shot span{color:#fff;font-size:15px}
 details summary{cursor:pointer;color:var(--accent);margin:14px 0 6px}
</style></head><body>
<header><h1>Paper Finder</h1><div class="sub">Search with exclusions, with the evidence for every verdict. Public scholarly APIs. <b id="modelnote"></b></div>
<nav><button data-t="cmp">1 · Compare with Asta and Scholar</button><button data-t="agent">2 · The agent</button><button data-t="ref">3 · REFINE lab</button></nav></header>
<main>
<section class="tab" id="cmp">
 <div class="box"><div class="row" style="margin-top:0"><b>Query</b><select id="cq"></select></div>
  <div class="row"><a class="btn alt" id="gs" target="_blank" rel="noopener">Open in Google Scholar</a>
   <a class="btn alt" id="asta" target="_blank" rel="noopener" href="https://asta.allen.ai">Open Asta</a><button class="alt" id="copyq">Copy query</button>
   <button class="alt" id="shotbtn">Show the Asta page I collected</button><button id="runagent">Run my agent live on this query</button>
   <label><input type="checkbox" id="onlybad"> only papers that violate the exclusion</label></div>
  <div id="cinfo" class="note" style="margin-top:8px"></div></div>
 <div class="ai">Top ten per system for the same text, collected 25-30 Nov 2026. Click a result to see its abstract and the label. Relevance grades (0-3) and "violates" marks are labels merged by the project owner from AI drafts and human judgments, by one annotator, not independent gold.</div>
 <div class="cols" id="ccols"></div>
</section>
<section class="tab" id="agent">
 <div class="box"><textarea id="q" rows="2">__QUERY__</textarea>
  <div class="row"><label>variant</label><select id="variant"><option value="refine">refine (full-text exclusion checks)</option><option value="generic_fulltext">generic_fulltext (control)</option><option value="baseline_abs">baseline_abs (abstracts only)</option></select>
   <label>results</label><select id="limit"><option>5</option><option>10</option></select>
   <button id="go">Search live</button><span class="note">or a saved run:</span>
   <input type="text" id="rid" value="__RUN__" size="30"><button class="alt" id="rep">Show saved run</button></div>
  <div id="status" class="note" style="margin-top:10px"></div></div>
 <div id="out"></div>
</section>
<section class="tab" id="ref">
 <div class="box">
  <b>Try the inspector yourself.</b> <span class="note">It runs the repository's own full-text exclusion check twice on one paper, with the same budget. The only difference is what text each arm is shown.</span>
  <div class="row"><label style="min-width:90px">Request</label><input type="text" id="rq" size="90" value="graph neural networks for ranking scientific papers excluding citation-network edges"></div>
  <div class="row"><label style="min-width:90px">Paper</label>
   <label><input type="radio" name="mode" value="text" checked> paste text</label><label><input type="radio" name="mode" value="title"> real paper (by title)</label>
   <span class="note">examples:</span><button class="alt" data-ex="uses">uses it</button><button class="alt" data-ex="related">related work only</button><button class="alt" data-ex="decoy">says it does not</button></div>
  <div id="exnote" class="note" style="margin-top:6px"></div>
  <textarea id="ptext" rows="9" style="margin-top:8px"></textarea>
  <input type="text" id="ptitle" size="110" list="titles" placeholder="Exact title of a paper with open-access full text" style="display:none;margin-top:8px"><datalist id="titles"></datalist>
  <div class="row"><button id="runlab">Run both arms</button><span id="labstatus" class="note"></span></div>
 </div>
 <div id="labout"></div>
 <details><summary>Saved results from the report (Section 5.3)</summary>
  <div class="ai" style="margin-top:8px">Real papers run through the same inspector earlier. "Assistant reading" is an AI assistant's judgment of the quoted sentence, not a human label.</div>
  <h2>Planted violations (synthetic texts, 40 per row)</h2><div id="planted"></div>
  <h2>Real papers: pick one (also fills the lab above)</h2><div class="list" id="cases"></div><div id="case" style="margin-top:12px"></div></details>
</section>
</main>
<div id="shot"><img id="shotimg" alt="Asta screenshot"><span id="shotcap"></span></div>
<script>
const $=s=>document.querySelector(s);
function el(t,c,x){const e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.textContent=x;return e}
const LABEL={violated:"VIOLATED",explicitly_excluded:"EXPLICITLY EXCLUDED",no_violation_found:"NO VIOLATION FOUND",unknown:"UNKNOWN",unreadable:"FULL TEXT UNREADABLE",supported:"SUPPORTED",contradicted:"CONTRADICTED",none:"NO VERDICT"};
const HINT={no_violation_found:"Inspected passages showed no violation. This is not proof the paper is clean, so it earns no bonus.",unknown:"Not enough evidence to decide.",unreadable:"Open-access full text not available."};
async function getj(u){const r=await fetch(u);if(!r.ok)throw new Error(await r.text());return r.json()}
function show(t){document.querySelectorAll(".tab").forEach(s=>s.classList.toggle("on",s.id===t));document.querySelectorAll("nav button").forEach(b=>b.classList.toggle("on",b.dataset.t===t));history.replaceState(null,"","#"+t)}
document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>show(b.dataset.t));
function timer(node,msg){const t0=Date.now();const id=setInterval(()=>{node.textContent=msg+" ("+Math.round((Date.now()-t0)/1000)+" s)"},500);node.textContent=msg;return()=>clearInterval(id)}

/* ---------- tab 1 ---------- */
let CMP=null;
function drawCompare(){
 const cols=$("#ccols");cols.replaceChildren();const only=$("#onlybad").checked;
 for(const c of CMP.columns){
  const col=el("div","col");col.append(el("h3",null,c.name),el("div","stat","nDCG@10 "+(c.ndcg??"n/a")+" · P@5 "+(c.p5??"n/a")+" · "+c.rows.filter(r=>r.violated).length+" violate the exclusion"));
  for(const r of c.rows){if(only&&!r.violated)continue;
   const it=el("div","item");const top=el("div","top");top.append(el("div","n",r.rank));const t=el("div","t",r.title);t.append(el("div","y",r.year||""));
   if(r.violated)t.append(el("span","bad","VIOLATES THE EXCLUSION"));top.append(t,el("div","g g"+r.grade,"rel "+r.grade));it.append(top);
   const more=el("div","more");more.append(el("p",null,r.abstract||"(no abstract)"));
   for(const n of r.notes)more.append(el("p",null,"Label · "+n.kind+" “"+n.text+"”: "+n.state+(n.why?" — "+n.why:"")));
   it.append(more);it.onclick=()=>it.classList.toggle("open");col.append(it)}
  cols.append(col)}
}
async function loadCompare(id){
 CMP=await getj("/api/compare/"+id);const d=CMP;
 $("#cinfo").textContent=d.category+" query. "+(d.exclusions.length?"Exclusion: "+d.exclusions.join("; ")+". ":"No exclusion. ")+d.columns.map(c=>c.name+" shows "+c.only_here+" papers no other system shows").join(" · ")+". Shared by all three: "+d.shared_by_all+".";
 const sb=$("#shotbtn");sb.dataset.q=id;sb.disabled=!d.screenshot;sb.title=d.screenshot?"":"No Asta screenshot was collected for this query (only test-comp-02, test-neg-01, test-neg-03, test-simple-01)";sb.textContent=d.screenshot?"Show the Asta page I collected":"No Asta screenshot for this query";
 $("#gs").href="https://scholar.google.com/scholar?q="+encodeURIComponent(d.query);drawCompare();
}
async function initCompare(){
 const qs=await getj("/api/queries");const sel=$("#cq");window.QS={};
 for(const q of qs){QS[q.query_id]=q;const o=el("option",null,q.query_id+" · "+q.query);o.value=q.query_id;sel.append(o)}
 sel.value="test-comp-02";sel.onchange=()=>loadCompare(sel.value);loadCompare(sel.value);
 $("#onlybad").onchange=drawCompare;
 $("#copyq").onclick=async()=>{await navigator.clipboard.writeText(CMP.query);$("#copyq").textContent="Copied";setTimeout(()=>$("#copyq").textContent="Copy query",1500)};
 $("#runagent").onclick=()=>{$("#q").value=CMP.query;show("agent");$("#go").click()};
 $("#shotbtn").onclick=()=>{$("#shotimg").src="/img/asta_"+$("#shotbtn").dataset.q+".png";$("#shotcap").textContent="Asta Find Papers page from the pilot collection (not signed in). Click anywhere to close.";$("#shot").style.display="flex"};
 $("#shot").onclick=()=>$("#shot").style.display="none";
}

/* ---------- tab 2 ---------- */
function render(run){
 const out=$("#out");out.replaceChildren();
 out.append(el("h2",null,"Query plan ("+run.query_plan.parse_status+" planner) · variant "+run.variant));const plan=el("div");
 for(const c of run.query_plan.constraints){const ch=el("span","chip");ch.append(el("b",null,c.kind+": "),document.createTextNode(c.text));plan.append(ch)}
 out.append(plan);
 out.append(el("h2",null,"Pipeline trace"));
 const tr=el("div","trace");
 const prov=(run.providers||[]).map(p=>p.provider+" "+p.status+" ("+p.candidates+" candidates)").join(" · ");
 tr.append(el("div",null,"plan → retrieve: "+prov+" → certify top abstracts"));
 if(!(run.action_trace||[]).length)tr.append(el("div",null,"inspect: none (this variant reads abstracts only)"));
 for(const a of run.action_trace||[])tr.append(el("div",null,"inspect: "+a.action+" · "+a.reason+" · calls "+a.model_calls+", full texts "+a.fulltexts_opened));
 tr.append(el("div",null,"rank: confirmed violations last, unresolved states earn no bonus"));out.append(tr);
 const ex=new Set(run.query_plan.constraints.filter(c=>c.kind==="exclusion").map(c=>c.id));
 out.append(el("h2",null,"Results"));
 run.papers.forEach((p,i)=>{
  const card=el("div","paper");const h=el("h3");const a=el("a",null,(i+1)+". "+p.title);a.href=p.url||"#";a.target="_blank";a.style.color="inherit";h.append(a);
  card.append(h,el("div","meta",[p.year,p.venue,p.citation_count!=null?p.citation_count+" citations":null].filter(Boolean).join(" · ")));
  for(const c of p.certificates){
   const isEx=ex.has(c.constraint_id);if(!isEx&&c.state==="supported")continue;
   const box=el("div","cert");const s=c.state.toLowerCase();
   box.append(el("span","badge "+s,(isEx?"EXCLUSION: ":"")+(LABEL[s]||s)));
   const loc=c.locator||{};
   if(loc.quote){box.append(el("div","quote","“"+loc.quote+"”"));box.append(el("div","note","from the "+(loc.source_depth||"text")))}
   if(c.rationale)box.append(el("div","note",c.rationale));
   if(HINT[s]&&isEx)box.append(el("div","note",HINT[s]));
   card.append(box)}
  out.append(card)});
 let ft=0,mc=0,tk=0;for(const a of run.action_trace||[]){ft+=a.fulltexts_opened||0;mc+=a.model_calls||0;tk+=a.eval_tokens||0}
 out.append(el("div","cost","Inspection cost: "+ft+" full texts opened, "+mc+" model calls, "+tk+" answer tokens. Run "+run.run_id+"."));
}
async function call(url,opt,msg){
 $("#go").disabled=$("#rep").disabled=true;const stop=timer($("#status"),msg);
 try{const r=await fetch(url,opt);if(!r.ok)throw new Error(await r.text());const d=await r.json();stop();render(d.payload?d.payload.response:d);$("#status").textContent=""}
 catch(e){stop();$("#status").textContent="Error: "+e.message}
 finally{$("#go").disabled=$("#rep").disabled=false}
}
$("#go").onclick=()=>call("/api/search",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({query:$("#q").value,limit:+$("#limit").value,variant:$("#variant").value})},"Searching: plan, retrieve, certify, read full texts, rank");
$("#rep").onclick=()=>call("/api/replay/"+encodeURIComponent($("#rid").value.trim()),{},"Loading saved run");

/* ---------- tab 3 ---------- */
let EX={};
document.querySelectorAll("[data-ex]").forEach(b=>b.onclick=()=>{const e=EX[b.dataset.ex];document.querySelector('input[name=mode][value=text]').checked=true;setMode();$("#ptext").value=e.text;$("#rq").value=e.request;window.LABEX="";$("#exnote").textContent=e.note+" (synthetic text from the planted experiment)"});
function mode(){return document.querySelector("input[name=mode]:checked").value}
function setMode(){const t=mode()==="text";$("#ptext").style.display=t?"":"none";$("#ptitle").style.display=t?"none":""}
document.querySelectorAll("input[name=mode]").forEach(r=>r.onchange=setMode);
$("#rq").oninput=()=>{window.LABEX=""};
function drawLab(d){
 const out=$("#labout");out.replaceChildren();
 if(d.error){out.append(el("div","ai",d.error));return}
 out.append(el("div","note","Source: "+d.source+". Exclusion: “"+d.exclusion+"”. Forbidden concept used by REFINE: “"+d.concept+"”."));
 const two=el("div","two");two.style.marginTop="10px";
 for(const [arm,name] of [["generic","Generic full text (shown passages that match the topic)"],["refine","REFINE (shown passages that match the excluded concept)"]]){
  const a=d.arms[arm],b=el("div","arm");b.append(el("h3",null,name));
  b.append(el("div","note","passage query:"),el("span","pq",a.passage_query||"(none)"));
  b.append(el("div","note","passages the model was shown ("+a.passages.length+"):"));
  for(const p of a.passages){const x=el("div","ps");x.append(el("b",null,p.section+" "));
   x.append(el("span",p.concept_words>0?"hit":"note",p.concept_words+"/"+p.of+" concept words"));x.append(document.createElement("br"),document.createTextNode(p.text));b.append(x)}
  b.append(el("div",null," "),el("span","badge "+a.state,LABEL[a.state]||a.state));
  if(a.quote)b.append(el("div","quote","“"+a.quote+"”"));
  if(a.rationale)b.append(el("div","note",a.rationale));
  b.append(el("div","note","model calls "+a.calls+" · answer tokens "+a.tokens+" · "+a.seconds+" s"));two.append(b)}
 out.append(two);
}
$("#runlab").onclick=async()=>{
 const body={request:$("#rq").value,mode:mode(),text:$("#ptext").value,title:$("#ptitle").value,exclusion:window.LABEX||""};
 $("#runlab").disabled=true;const stop=timer($("#labstatus"),"Running generic, then REFINE");
 try{const r=await fetch("/api/inspect",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});stop();drawLab(await r.json());$("#labstatus").textContent=""}
 catch(e){stop();$("#labstatus").textContent="Error: "+e.message}
 finally{$("#runlab").disabled=false}
};
let CASES=[];
async function initRefine(){
 const d=await getj("/api/refine");CASES=d.cases;const p=d.planted;
 const dl=$("#titles");for(const c of CASES){const o=document.createElement("option");o.value=c.title;dl.append(o)}
 const rows=[["violator","The paper uses the forbidden concept in its own method"],["related","Concept mentioned only in related work, attributed to others"],["decoy","Paper says it does NOT use the concept"],["clean","Concept never mentioned"]];
 const t=el("table");const h=el("tr");for(const x of ["Planted text","Generic topic query: marked violated","REFINE concept query: marked violated"])h.append(el("th",null,x));t.append(h);
 for(const [k,txt] of rows){const tr=el("tr");tr.append(el("td",null,k+" — "+txt));for(const a of ["generic","refine"]){const s=p[a+"/"+k];tr.append(el("td",null,s.violated+"/"+s.n))}t.append(tr)}
 $("#planted").append(t,el("div","note","Synthetic, templated texts: this supports a narrow claim only."));
 const list=$("#cases");
 CASES.forEach((c,i)=>{const li=el("div","li");li.append(el("span",null,c.group==="violator"?"labeled violator":"control"));
  const f=(c.arms.generic.flagged?"G":"")+(c.arms.refine.flagged?"R":"");const x=el("div");x.append(document.createTextNode(c.title+" "),el("small",null,"["+c.query_id+"]"+(f?" flagged by "+(f==="GR"?"both":f==="G"?"generic":"REFINE"):" not flagged")));li.append(x);
  li.onclick=()=>pick(i);list.append(li)});
 pick(0);
}
function pick(i){
 document.querySelectorAll(".li").forEach((x,j)=>x.classList.toggle("on",i===j));
 const c=CASES[i],box=$("#case");box.replaceChildren();
 box.append(el("div","note",(c.group==="violator"?"Labeled as violating the exclusion (label)":"Relevant paper not labeled as violating (a flag here is not necessarily a false alarm)")+" · exclusion: "+c.exclusion));
 const two=el("div","two");
 for(const [arm,name] of [["generic","Generic full text (topic query)"],["refine","REFINE (concept query)"]]){
  const a=c.arms[arm],b=el("div","arm");b.append(el("h3",null,name));
  b.append(el("div","note","passage query:"),el("span","pq",a.passage_query||"(none)"),el("div",null," "));
  b.append(el("span","badge "+a.state,LABEL[a.state]||a.state));
  if(a.quote)b.append(el("div","quote","“"+a.quote+"”"));
  if(a.rationale)b.append(el("div","note",a.rationale));
  if(a.flagged)b.append(el("div","read "+(a.own_use?"own":"other"),"Assistant reading of the quote: "+(a.own_use?"the paper's own use":"not shown to be the paper's own use")));
  b.append(el("div","note","model calls "+a.calls+", answer tokens "+a.tokens));two.append(b)}
 box.append(two);
 const use=el("button","alt","Load this paper into the lab");use.style.marginTop="10px";
 use.onclick=()=>{document.querySelector('input[name=mode][value=title]').checked=true;setMode();$("#ptitle").value=c.title;$("#rq").value=c.request;window.LABEX=c.exclusion;window.scrollTo(0,0)};
 box.append(use);
}

getj("/api/model").then(m=>{$("#modelnote").textContent="Language model: "+m.model+" ("+m.where+")"});
initCompare();initRefine();getj("/api/examples").then(d=>{EX=d;document.querySelector("[data-ex=uses]").click()});
const h=location.hash.slice(1);show(["cmp","agent","ref"].includes(h)?h:(h==="saved"?"agent":"cmp"));
if(h==="saved")$("#rep").click();
if(h==="ref-run"){show("ref");setTimeout(()=>$("#runlab").click(),1500)}
</script></body></html>
"""


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8001), Handler)
    print("Demo page: http://127.0.0.1:8001  (live search needs the API on :8000)")
    server.serve_forever()
