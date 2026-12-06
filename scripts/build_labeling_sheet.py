"""Turn a blinded pool into a self-contained HTML labeling sheet for a HUMAN.

  python scripts/build_labeling_sheet.py                 # all queries
  python scripts/build_labeling_sheet.py --o3-only

Open the HTML file in a browser, enter your name, label, then press the export
button. The exported JSONL is what analyze_evaluation.py reads. The sheet shows
no system, rank or model output.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVALUATION = ROOT / "artifacts" / "v5" / "evaluation"

PAGE = """<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Chấm nhãn Paper Finder</title>
<style>
body{font:15px/1.5 system-ui,sans-serif;max-width:860px;margin:0 auto;padding:16px}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #ccc;padding:8px 0}
article{border:1px solid #ccc;border-radius:8px;padding:14px;margin:16px 0}
article.done{border-color:#2e7d32;background:#f4faf4}
fieldset{border:0;padding:6px 0;margin:0}label{margin-right:12px;white-space:nowrap}
input[type=text]{width:100%;box-sizing:border-box}.meta{color:#555}
</style></head><body>
<header>
 Người chấm: <input id="who" size="16">
 <button id="export">Xuất file nhãn (JSONL)</button>
 <span id="progress"></span>
</header>
__DRAFT_NOTICE__
<details open><summary>Quy tắc chấm</summary>
<p>Mức liên quan chủ đề, bỏ qua ràng buộc: 0 không liên quan, 1 liên quan lề,
2 liên quan đáng kể, 3 đáp ứng trực tiếp.</p>
<p>Ràng buộc loại trừ: VIOLATED khi có đoạn văn cho thấy bài DÙNG thứ bị cấm
(chỉ nhắc tới là chưa đủ). EXPLICITLY_EXCLUDED khi tác giả nói rõ là không dùng.
Không thấy dấu hiệu thì chọn NO_VIOLATION_FOUND hoặc UNKNOWN, không bao giờ
coi là đã thoả. Mọi khẳng định về ngữ nghĩa cần trích nguyên văn.
Bạn được mở link để đọc bài.</p></details>
<main id="items"></main>
<script id="data" type="application/json">__DATA__</script>
<script>
const items = JSON.parse(document.getElementById('data').textContent);
const KEY = 'paperfinder-labels-__POOL__';
const draft = __DRAFT__;
let saved = {};
try { saved = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) {}
if (draft) items.forEach(item => {
  if (saved[item.pair_id]) return;
  const row = draft[item.pair_id];
  if (!row) return;
  saved[item.pair_id] = {
    grade: row.topical_grade,
    states: Object.fromEntries(row.states.map(s => [s.constraint_id, {
      state: s.state.toUpperCase(), quote: s.quote || ''
    }]))
  };
});
const who = document.getElementById('who');
who.value = saved.__who || '';
const POSITIVE = ['SUPPORTED','CONTRADICTED','UNKNOWN'];
const EXCLUSION = ['VIOLATED','EXPLICITLY_EXCLUDED','NO_VIOLATION_FOUND','UNKNOWN','UNREADABLE'];
const ASSERTED = ['SUPPORTED','CONTRADICTED','VIOLATED','EXPLICITLY_EXCLUDED'];
function el(tag, text, parent) {
  const node = document.createElement(tag);
  if (text !== undefined && text !== null) node.textContent = text;
  if (parent) parent.appendChild(node);
  return node;
}
function complete(item) {
  const v = saved[item.pair_id];
  return !!v && (!draft || v.reviewed === true) && v.grade !== undefined && item.constraints.every(c => {
    const s = (v.states || {})[c.id];
    if (!s || !s.state) return false;
    return c.kind === 'metadata' || !ASSERTED.includes(s.state) || !!(s.quote || '').trim();
  });
}
function persist(item, card) {
  saved.__who = who.value;
  try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch (e) {}
  if (card) card.className = complete(item) ? 'done' : '';
  document.getElementById('progress').textContent =
    items.filter(complete).length + ' / ' + items.length + ' mục đã đủ';
}
function radios(parent, name, values, current, onChange) {
  const set = el('fieldset', null, parent);
  values.forEach(value => {
    const label = el('label', null, set);
    const input = el('input', null, label);
    input.type = 'radio'; input.name = name; input.checked = current === value;
    input.onchange = () => onChange(value);
    label.appendChild(document.createTextNode(' ' + value));
  });
}
items.forEach(item => {
  const card = el('article', null, document.getElementById('items'));
  if (draft) {
    const row = draft[item.pair_id];
    el('div', row?.review_status === 'owner_reviewed_prior_label'
      ? 'Nhãn cũ đã được chủ dự án rà soát; hãy kiểm tra lại trong tập mới.'
      : row?.degraded
      ? 'Mô hình không gán được nhãn; cần chấm thủ công.'
      : 'Nhãn mô hình đề xuất; cần kiểm tra bài và trích dẫn.', card).className = 'meta';
    const checkLabel = el('label', null, card);
    const check = el('input', null, checkLabel);
    check.type = 'checkbox'; check.checked = !!saved[item.pair_id]?.reviewed;
    check.onchange = () => { value().reviewed = check.checked; persist(item, card); };
    checkLabel.appendChild(document.createTextNode(' Tôi đã kiểm tra mục này'));
  }
  el('div', item.query_id + ' — ' + item.query, card).className = 'meta';
  el('h3', item.title, card);
  const years = (item.year_candidates || []).length > 1
    ? 'năm cần xác minh: ' + item.year_candidates.join(' / ') : item.year;
  el('div', [years, item.venue].filter(Boolean).join(' · '), card).className = 'meta';
  if (/^https?:/.test(item.url || '')) {
    const link = el('a', item.url, card);
    link.href = item.url; link.target = '_blank'; link.rel = 'noopener noreferrer';
  }
  el('p', item.abstract || '(không có abstract, hãy mở link)', card);
  const value = () => saved[item.pair_id] || (saved[item.pair_id] = {states: {}});
  el('strong', 'Mức liên quan chủ đề', card);
  radios(card, item.pair_id + '-g', [0, 1, 2, 3], (saved[item.pair_id] || {}).grade,
         g => { value().grade = g; persist(item, card); });
  item.constraints.forEach(c => {
    el('strong', c.kind + ': ' + c.text, card);
    const suggested = draft?.[item.pair_id]?.states?.find(s => s.constraint_id === c.id);
    if (suggested?.rationale) {
      el('div', 'Lý do AI: ' + suggested.rationale, card).className = 'meta';
    }
    const old = (((saved[item.pair_id] || {}).states) || {})[c.id] || {};
    const state = () => value().states[c.id] || (value().states[c.id] = {});
    radios(card, item.pair_id + '-' + c.id, c.kind === 'exclusion' ? EXCLUSION : POSITIVE,
           old.state, s => { state().state = s; persist(item, card); });
    if (c.kind !== 'metadata') {
      const quote = el('input', null, card);
      quote.type = 'text'; quote.placeholder = 'Trích nguyên văn (bắt buộc nếu khẳng định)';
      quote.value = old.quote || '';
      quote.oninput = () => { state().quote = quote.value; persist(item, card); };
    }
  });
  card.className = complete(item) ? 'done' : '';
});
who.oninput = () => persist(items[0]);
persist(items[0]);
document.getElementById('export').onclick = () => {
  const name = who.value.trim();
  if (!name) { alert('Nhập tên người chấm trước.'); return; }
  const lines = items.filter(complete).map(item => JSON.stringify({
    pair_id: item.pair_id, query_id: item.query_id, annotator: 'human:' + name,
    topical_grade: saved[item.pair_id].grade,
    states: item.constraints.map(c => ({
      constraint_id: c.id, state: saved[item.pair_id].states[c.id].state,
      quote: saved[item.pair_id].states[c.id].quote || ''
    })),
    title: item.title,
    review_status: 'human_reviewed'
  }));
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([lines.join('\\n') + '\\n'], {type: 'text/plain'}));
  link.download = 'human_labels_' + name.replace(/\\W+/g, '_') + '.jsonl';
  link.click();
};
</script></body></html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the human labeling sheet")
    parser.add_argument("--pool", type=Path, default=EVALUATION / "pool_blinded.jsonl")
    parser.add_argument("--out", type=Path, default=EVALUATION / "labeling_sheet.html")
    parser.add_argument("--o3-only", action="store_true")
    parser.add_argument("--draft", type=Path, help="AI draft to prefill for explicit human review")
    args = parser.parse_args()
    if not args.pool.is_file():
        print(f"REFUSING: {args.pool} does not exist; run canonicalize_pool.py first")
        return 1
    lines = args.pool.read_text(encoding="utf-8").splitlines()
    items = [json.loads(line) for line in lines if line.strip()]
    if args.o3_only:
        items = [i for i in items if i["query_id"].startswith(("test-neg", "test-comp"))]
    if not items:
        print("REFUSING: the pool is empty")
        return 1
    items.sort(key=lambda i: (i["query_id"], i["blind_position"]))
    draft = None
    if args.draft:
        draft = {row["pair_id"]: row for row in (
            json.loads(line) for line in args.draft.read_text(encoding="utf-8").splitlines() if line
        )}
        if set(draft) != {item["pair_id"] for item in items}:
            print("REFUSING: draft does not cover the selected pool exactly")
            return 1
    # "<" is escaped so paper text can never close the data script element.
    data = json.dumps(items, ensure_ascii=False).replace("<", "\\u003c")
    fingerprint = hashlib.sha256(args.pool.read_bytes()).hexdigest()[:16]
    draft_data = json.dumps(draft, ensure_ascii=False).replace("<", "\\u003c") if draft else "null"
    notice = "<p><strong>Phiếu rà soát nhãn AI:</strong> mỗi mục phải được xác nhận thủ công trước khi xuất.</p>" if draft else ""
    page = (PAGE.replace("__POOL__", fingerprint).replace("__DATA__", data)
            .replace("__DRAFT__", draft_data).replace("__DRAFT_NOTICE__", notice))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page, encoding="utf-8")
    print(f"{len(items)} items -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
