# Audit chuyên sâu và sửa Implementation Plan cho “Building a Paper Finder Agent”

## Kết luận điều hành và chấm theo Cazoodle

Tôi đã đọc trực tiếp cả hai tệp đính kèm. Đề bài chính thức yêu cầu ba việc độc lập nhưng liên thông: O1 phải **quan sát và so sánh Asta Find Papers với Google Scholar, đồng thời khảo sát state of the art**; O2 phải **thiết kế, code và đánh giá một agent tìm paper chạy end-to-end**; O3 phải **đề xuất, triển khai và thực nghiệm một cải tiến thực sự vượt Find Papers**. Thời gian chỉ 10–15 ngày, báo cáo tối đa 6 trang chưa tính references, cộng source code và video 5 phút. fileciteturn1file3

Plan v1.0 đã đi đúng hướng ở nhiều điểm: giữ original query cho retrieval ban đầu, dùng pipeline có trạng thái thay vì agent tự do, tách relevance khỏi constraint verification, có provenance/evidence span, có replay snapshot, có ablation, và nhận diện rõ các bước cần human evaluation. fileciteturn1file2 Tuy nhiên tôi **không khuyến nghị triển khai nguyên trạng**. Kết luận là **CONDITIONAL GO**: giữ kiến trúc lõi nhưng cần thu hẹp scope, sửa một số fact/API, đổi thiết kế O3 từ ECCL hiện tại sang một acquisition policy có uncertainty/cost rõ hơn, và giảm workload đánh giá để chắc chắn hoàn thành được O1–O3 trong 15 ngày.

Các điểm dưới đây là **đánh giá audit của tôi, không phải điểm chính thức của Cazoodle**.

| Tiêu chí | Plan v1 | Audit | Lý do chính |
|---|---:|---|---|
| C1.1 Method | 7/10 | **Khá** | Protocol có pooling/blinding, nhưng 44 queries × 3 systems × constraint annotation quá nặng cho thời gian thực |
| C1.2 Understanding | 8/10 | **Tốt** | Asta OSS được đọc đúng hướng; cần tuyệt đối tách public snapshot khỏi live product |
| C1.3 Findings | 5/10 | **Chưa chứng minh** | Findings chưa tồn tại trước khi quan sát live Asta/Scholar và error analysis |
| C1.4 SOTA | 7/10 | **Khá, cần sửa** | Citation 2026 chủ chốt tồn tại, nhưng novelty boundary với retrieval literature chưa đủ chặt |
| C2.1 Design | 8/10 | **Tốt** | Bounded workflow phù hợp với evidence từ AstaBench; một số thành phần P0 chưa tối ưu |
| C2.2 Working system | 6/10 | **Rủi ro scope** | 30 tasks + nhiều endpoint/test/optional retriever làm tăng xác suất “đẹp spec nhưng thiếu runnable demo” |
| C2.3 Evaluation | 7/10 design / 4/10 feasibility | **Thiết kế tốt, tải người quá cao** | Annotation là blocker thực tế |
| C3.1 Idea | 5/10 | **Blocker novelty** | ECCL gần với iterative retrieval + coverage-aware + exclusion-sensitive retrieval đã có |
| C3.2 Implementation | 7/10 | **Khả thi nếu thu gọn** | Một vòng follow-up bounded là hợp lý |
| C3.3 Evidence | 5/10 | **Rủi ro cao** | A4 vs A6 chưa kiểm soát “actual consumed work” đủ chặt; human qrels có thể không hoàn thành |

**Hai blocker lớn nhất không phải coding.** Blocker thứ nhất là **human evaluation**: top-10 của ba hệ thống cho 44 query có thể tạo tới hàng trăm paper cần dedup và đánh giá, sau đó plan còn muốn SAT/VIOL/UNK theo từng constraint. fileciteturn1file6 Blocker thứ hai là **C3.1 novelty**: ECCL hiện tại là “constraint evidence → detect gap → targeted query → reretrieve → verify”; đây là tổ hợp hợp lý về kỹ thuật nhưng chưa đủ mạnh để gọi là mới khi đặt cạnh Asta PaperFinder, multi-condition retrieval, query decomposition, coverage-aware retrieval và negative-constraint retrieval. fileciteturn1file0

Asta OSS cũng củng cố một lựa chọn đúng của plan: phiên bản public dùng pipeline gồm các component code thủ công, LLM ở các decision point, query analyzer, planner, workflow và relevance judgment. AstaBench paper còn nói nhóm tác giả thấy cách manual-coded này hiệu quả và đáng tin hơn một flow trao nhiều quyền điều khiển cho LLM. Vì vậy **bounded StateGraph hoặc orchestrator tường minh là hợp lý hơn ReAct/multi-agent** ở bài trial này. citeturn883941view1turn883941view13

## Kiểm chứng SOTA, citation 2026, API và giả định phần cứng

Ba citation 2026 mà plan dựa vào **đều có thật**, nhưng cách dùng chúng cần tinh chỉnh.

**Stage-Aware Query Decomposition** tồn tại tại Findings of EMNLP 2026, DOI `10.18653/2026.findings-emnlp.1644`. Công trình nghiên cứu multi-condition retrieval và xác nhận decomposition cần xét theo từng stage, thay vì coi decomposition luôn có lợi. Đây là evidence tốt để giữ nguyên full query trong first-stage retrieval và chỉ dùng decomposition/constraint matching ở rerank hoặc verification. citeturn883941view14 Tôi đánh giá đây là **bằng chứng trực tiếp, peer-reviewed, mạnh** cho quyết định architecture của plan.

**CoveR / Search for Coverage** cũng tồn tại, tại SIGIR 2026, trang 723–733, DOI `10.1145/3805712.3809752`. Nó học retriever theo mục tiêu coverage của các sub-question/answerability. citeturn445716view4 Đây là lý do quan trọng để **không claim “coverage-aware retrieval” là novelty** của ECCL. ECCL vẫn có thể khác ở mức per-paper evidence state và cost-aware acquisition, nhưng claim phải hẹp hơn.

**E-SENS** tồn tại trong GroundLM 2026 và trực tiếp xử lý negative-constraint retrieval bằng exclusion-sensitive penalization. citeturn445716view5 Thêm nữa, **ExcluIR** đã đặt negative constraints thành benchmark riêng từ AAAI 2025, còn **MultiConIR** ở Findings EMNLP 2025 tập trung vào retrieval khi một query có nhiều điều kiện đồng thời. citeturn445716view6turn445716view7 Vì vậy `SAT/VIOL/UNK` là một engineering choice tốt, nhưng “có xử lý negation” hay “có constraint coverage” không thể là novelty claim.

Các benchmark nền cũng ủng hộ việc ưu tiên semantic retrieval và reranking. LitSearch, EMNLP 2024, có 597 query literature-search thực tế và được thiết kế riêng cho tìm tài liệu khoa học. citeturn883941view15 BRIGHT, ICLR 2025, có 1.384 query cần reasoning và cho thấy retrieval trên query reasoning-intensive vẫn rất khó ngay cả với model mạnh. citeturn445716view9 Điều này hỗ trợ việc benchmark riêng các nhóm semantic/compositional/negative thay vì chỉ nhìn một nDCG tổng.

Một lỗi factual quan trọng trong plan là mô tả **OpenAlex semantic search**. Plan nói semantic phải là call hoàn toàn riêng và ngụ ý không thể kết hợp với các filter khác. fileciteturn1file8 Docs cập nhật ngày 3/11/2026 nói chính xác hơn: mỗi request chỉ được có **một search mode** trong `search`, `search.exact`, `search.semantic`, nhưng `search.semantic` **có thể kết hợp với 17 filter**, gồm publication year, author, institution, source, type, language, OA, `has_abstract`, `has_fulltext`, `is_retracted`. citeturn106414view0turn883941view10 Đây không chỉ là sửa wording; nó làm OpenAlex semantic hữu ích hơn cho các query có constraint metadata.

OpenAlex hiện embed title, abstract và venue bằng **Qwen3-Embedding-0.6B, 1.024 chiều**; semantic search nhận tối đa 2.000 ký tự, trả tối đa 50 kết quả và có rate limit 1 request/s. citeturn445716view10turn883941view10 Direct API search có giá niêm yết 10 credits, tương ứng khoảng **$0.001/search** theo docs hiện tại; rerank thêm 10 credits. citeturn883941view11 Với bài trial, đây là lựa chọn rất hấp dẫn vì mang lại dense semantic retrieval mà **không chiếm VRAM local**. Tôi vì thế đề nghị **promote OpenAlex semantic từ P1 lên P0 có điều kiện**, miễn API-key smoke test ngày đầu thành công.

Semantic Scholar vẫn phù hợp làm retrieval source chính. Tutorial chính thức nêu API key cá nhân mặc định cho **1 request/s trên toàn bộ endpoints**, có thể được nâng sau review. citeturn445716view12 Vì vậy setting 1 req/s của plan là bảo thủ và đúng.

Tag Ollama `qwen3:4b-q4_K_M` **có tồn tại**; artifact được Ollama ghi là 4.02B, Q4_K_M, file model khoảng 2.6 GB và Apache-2.0. citeturn883941view12 Ollama hỗ trợ structured outputs qua JSON Schema, nên Pydantic-schema output là khả thi về interface. citeturn445716view14 Tuy nhiên **2.6 GB file size không có nghĩa là runtime VRAM 2.6 GB**. KV cache, context, runtime buffers và offload strategy ảnh hưởng footprint; vì thế giả định RTX 4050 ≈6 GB phải được xác nhận bằng `nvidia-smi` và một structured-output stress test trước khi freeze model. Tôi coi “Qwen3-4B chạy ổn trên máy này với context 4096” là **hypothesis cần đo**, không phải fact.

Điểm yếu khác là plan đang yêu cầu Qwen3-4B làm quá nhiều vai trò: parse query, relevance grade, evidence verification, gap planning. Một model 4B local có thể đủ cho prototype, nhưng không nên mặc định là judge đáng tin. Thiết kế đúng là giữ **deterministic metadata checks**, exact-substring evidence validation và `unknown` fallback như plan đã đề xuất; sau đó đo agreement với human trên dev trước khi dùng nó sâu trong O3. fileciteturn1file5

## Audit OSS và quyết định keep / change / drop

Số sao dưới đây được kiểm tra ngày **23/11/2026**; chúng là tín hiệu cộng đồng chứ không phải tiêu chí chọn công nghệ độc lập.

| Thành phần / OSS | Tín hiệu hiện tại | Mức liên quan | Quyết định |
|---|---|---:|---|
| **Asta Paper Finder** | 253★, 33 forks, Apache-2.0, chỉ 8 commits; repo tự mô tả là “frozen-in-time” | Rất cao về architecture/reference | **KEEP as reference, không fork** |
| **AstaBench** | 144★, 29 forks, 138 commits, Apache-2.0; >2.400 examples / 11 benchmarks | Rất cao về eval | **CHANGE → P1 sớm**, dùng validation nếu setup nhanh |
| **LangGraph** | ~44k★ | Cao cho bounded workflow | **KEEP**, nhưng chỉ graph mỏng |
| **OpenScholar** | 1.7k★, Apache-2.0, 27 commits | Trung bình; thiên synthesis/RAG | **REFERENCE only** |
| **PaperQA2** | 9.6k★, 962 forks, 939 commits, Apache-2.0 | Trung bình; mạnh ở document RAG/QA | **REFERENCE only**, không nhập full stack |
| **STORM** | 31.9k★, MIT | Thấp-trung bình; research/report generation | **DROP khỏi implementation** |
| **FlagEmbedding/BGE** | 12.4k★, 1.478 commits, MIT | Cao nếu cần local reranker | **P1 dev-only CPU experiment** |
| **sentence-transformers** | 19.3k★, Apache-2.0 | Cao cho embedding/reranker infrastructure | **P1 only** |
| **Pyserini** | 2.2k★, Apache-2.0 | Tốt cho IR research, nhưng thừa cho retrieved pool nhỏ | **DROP P0** |
| **rank-bm25** | 1.4k★, Apache-2.0 | Dễ tích hợp nhưng chỉ rerank pool | **OPTIONAL / downgrade** |
| **LlamaIndex / Haystack** | hệ sinh thái lớn, active | Agent/RAG generalist | **Không đổi LangGraph giữa trial** |
| **LiteLLM** | hữu ích cho multi-provider LLM | Thấp nếu chỉ Ollama | **DROP P0** |

Các số liệu repo nêu trên được kiểm chứng trực tiếp từ GitHub cho Asta Paper Finder, AstaBench, OpenScholar, PaperQA2, STORM, LangGraph, FlagEmbedding, sentence-transformers, Pyserini và rank-bm25. citeturn883941view0turn883941view2turn883941view3turn883941view4turn883941view5turn883941view6turn106414view5turn883941view7turn883941view8turn883941view9

Asta Paper Finder đặc biệt không nên được chọn vì “nhiều sao”: repo chỉ có 253★ và 8 commits, nhưng lại là source trực tiếp nhất để hiểu benchmark implementation; README còn khẳng định snapshot public khác live product. citeturn883941view0 Ngược lại STORM có 31.9k★ nhưng bài toán của nó là knowledge curation/report generation, không phải paper-ranking service; star count cao không biến nó thành dependency phù hợp. citeturn883941view5

**Retrieval V2:** giữ S2 + OpenAlex lexical, nhưng thêm OpenAlex semantic vào core candidate generation sau smoke test. Không thêm Crossref làm search engine chính; giá trị của Crossref ở đây chủ yếu là DOI/metadata resolution khi cần. arXiv để P1 vì nó thêm duplicate/version semantics và throttle handling nhưng không giải quyết core C2/C3. Local SPECTER2/FAISS/Qdrant không đáng chi phí engineering trong 15 ngày.

**Fusion:** giữ RRF. BM25 chỉ là local candidate-pool feature chứ không phải retrieval engine; vì vậy không nên cho nó vị trí lớn trong story. Với 60–100 candidates, RRF + semantic source + Qwen rerank dễ giải thích hơn.

**Reranking:** Qwen relevance rerank vẫn nên là main local-LLM experiment vì đề bài yêu cầu LLM. CPU BGE cross-encoder có thể được dùng **chỉ trên dev** để kiểm tra xem Qwen-4B có đang là bottleneck hay không. FlagEmbedding có cộng đồng lớn và active, nhưng nếu CPU latency cao thì bỏ, vì O3 không phụ thuộc nó. citeturn106414view5

**Agent framework:** giữ LangGraph, nhưng không để framework chi phối architecture. Một `StateGraph` với khoảng 6 node là đủ: `parse → retrieve → fuse → judge → acquire? → finalize`. Evidence từ AstaBench nghiêng về orchestrator explicit hơn dynamic autonomy. citeturn883941view13

**Cache/provenance:** SQLite + raw JSON snapshots là đúng; nó quan trọng hơn vector DB cho reproducibility. AstaBench cũng nhấn mạnh standardized execution/evaluation và ghi Git SHA để tái lập. citeturn106414view1turn106414view2

Bảng sửa ưu tiên:

| Issue | Evidence | Correction | Priority |
|---|---|---|---|
| OpenAlex semantic bị mô tả quá hạn chế | Current docs cho phép semantic + 17 filters | Sửa provider contract; promote P0 sau smoke | **P0 blocker factual** |
| ECCL novelty overclaim risk | CoveR, Stage-Aware, E-SENS, MultiConIR đã bao phủ nhiều thành phần | Đổi sang CEAA, claim hẹp | **P0 C3.1** |
| 44-query human eval quá lớn | Plan yêu cầu 3-system pooling + per-constraint judgments | 30 primary queries; constraint annotation trên subset O3 | **P0 feasibility** |
| A4/A6 chỉ match cap | Hai flow có thể tiêu thụ workload thực khác nhau | Match actual provider calls + papers judged/tokens | **P0 C3.3** |
| Qwen4B được mặc định là judge đủ tốt | Structured output ≠ semantic reliability | Human agreement dev gate | **P0** |
| OpenAlex semantic đang P1 | Hosted dense retrieval rẻ, không tốn GPU | Đưa vào B2 core | **P0/P1 gate** |
| BM25 được nhấn mạnh quá mức | Chỉ rerank candidate pool | Downgrade optional | **P1** |
| Quá nhiều API endpoints | `/metrics`, paper-detail không ảnh hưởng rubric | Chỉ `/search`, `/health` bắt buộc | **P1/drop** |
| arXiv/citation expansion | Tăng complexity, không trực tiếp C3 | Hoãn | **Drop P0** |
| AstaBench đặt quá muộn | Là nguồn eval trực tiếp nhất | Smoke validation sớm ngày 2–3 | **P1 early** |

## O3: ECCL hiện tại chưa đủ mới; thay bằng CEAA

Plan v1 mô tả ECCL như vòng lặp **evidence state → gap detection → gap-specific query expansion → retrieve → reverify**, với một vòng follow-up. fileciteturn1file0 Về engineering, đây là thiết kế tốt. Về novelty, nó có bốn vùng chồng lấn rõ: Asta đã có multi-step paper-finding workflows và LLM relevance judgments; Stage-Aware đã nghiên cứu cách decomposition nên xuất hiện ở stage nào; CoveR tối ưu retrieval cho coverage; E-SENS/ExcluIR nghiên cứu exclusion constraints. citeturn883941view1turn883941view14turn445716view4turn445716view5

Do đó tôi đề xuất đổi O3 thành **CEAA — Calibrated Evidence-Aware Adaptive Acquisition**. “Calibrated” chỉ nên dùng nếu confidence thực sự được kiểm tra/calibrate trên dev; nếu Qwen/Ollama không expose logits phù hợp, gọi bản triển khai là **Evidence-Aware Adaptive Acquisition (EAAA)** và mô tả uncertainty là empirical/discrete, tránh overclaim.

Khác biệt cốt lõi không phải “query expansion”, mà là **quyết định có nên mua thêm retrieval budget hay không dựa trên evidence-grounded uncertainty của từng constraint, expected acquisition yield và actual cost**. Hệ thống có quyền **abstain** khi evidence không đủ, thay vì ép `unknown` thành satisfied hoặc cứ search thêm.

Một utility đơn giản, đủ khả thi trong trial:

\[
U(c)=
w_g G(c)
+w_u H(c)
+w_v V(c)
+w_y Y(c)
-w_a C_{\mathrm{api}}(c)
-w_l C_{\mathrm{llm}}(c)
\]

Trong đó `G(c)` là deficit của verified full-match candidates do constraint `c`; `H(c)` là uncertainty/unknown mass trên relevant papers; `V(c)` là mức negative-violation pressure; `Y(c)` là empirical expected yield ước lượng từ dev theo loại constraint; hai cost term là số API call và số papers cần LLM-judge dự kiến. Chỉ acquire nếu `max_c U(c) > τ`, budget còn và round = 0.

```text
retrieve original query from S2 + OpenAlex lexical + OpenAlex semantic
→ fuse/dedup
→ relevance judge
→ deterministic metadata checks + SAT/VIOL/UNK evidence matrix

for each hard constraint c:
    gap[c]  = target_verified_matches - verified_full_matches_due_to_c
    unc[c]  = weighted UNKNOWN mass among relevant candidates
    neg[c]  = weighted VIOL mass if c is exclusion
    yield[c]= dev-estimated probability of finding a new useful paper
    cost[c] = expected API calls + expected new papers to judge
    utility[c] = wg*gap + wu*unc + wv*neg + wy*yield - wc*cost

if max utility <= threshold:
    stop and expose unresolved constraints
else:
    choose one highest-utility constraint
    generate ≤2 contrastive, topic-preserving follow-ups
    retrieve with exactly bounded providers
    dedup; judge only newly acquired papers
    update evidence matrix
    stop after one round
```

Với negative constraint, follow-up không đơn giản là thêm từ “NOT biomedical”. Nó nên giữ positive semantic core và tạo một **contrastive acquisition objective**: tìm candidate thỏa positive criteria nhưng tránh vùng trap mà current pool đang vi phạm. E-SENS chứng minh negative constraints là failure mode thực, nhưng CEAA không nên claim invent negation-aware retrieval; claim là nó dùng violation/uncertainty **để quyết định acquisition budget ở agent level**. citeturn445716view5

Novelty matrix:

| Ý tưởng | Closest prior art | Novelty an toàn để claim | Feasibility 15 ngày | Rủi ro |
|---|---|---|---:|---|
| ECCL v1 | Asta iterative workflow, CoveR, Stage-Aware | Tích hợp evidence states vào paper finder | Cao | **Novelty yếu** |
| Pure negation reranker | E-SENS, ExcluIR | Gần như không | Rất cao | **Không đạt C3.1** |
| Coverage-only acquisition | CoveR | Agent-level implementation | Cao | Overlap cao |
| **CEAA/EAAA** | iterative retrieval + multi-condition IR | **Cost-aware adaptive acquisition driven by explicit evidence uncertainty and abstention** | **Cao** | Cần calibration/ablation cẩn thận |

Cách viết claim trong report nên là: **“We investigate a bounded evidence-aware acquisition policy that uses unresolved user constraints and estimated search cost to decide when and where to spend an additional scholarly-search round.”** Không dùng các câu kiểu “first active retrieval method”, “first coverage-aware paper finder”, hay “novel negative retrieval algorithm” nếu không có literature review rộng hơn để chứng minh.

Ba giả thuyết thực nghiệm phù hợp C3.3 là: CEAA tăng `verified hard-constraint satisfaction@5` so với no-acquisition; CEAA giảm negative-constraint violation rate so với generic expansion; và với resource-matched comparison, CEAA đạt nDCG/constraint quality tốt hơn generic follow-up trên compositional/negative subset. Đây là **hypotheses**, chưa phải findings.

## Evaluation V2 và roadmap thực thi khả thi

Plan v1 có nhiều nguyên tắc đúng: freeze test trước final outcomes, blind pool, human qrels, nDCG@10, paired statistics, tách reranking fixed-pool khỏi expansion. fileciteturn1file6 Tôi giữ những nguyên tắc đó nhưng giảm tải.

**Primary test nên là 30 query frozen**, phân tầng trước khi nhìn kết quả: khoảng 5 lexical/simple semantic, 4 navigational, 4 metadata, 7 compositional, 5 negative, 3 emerging/rare, 2 cross-disciplinary. Dev giữ 10–12 query hoàn toàn tách biệt. Nếu có hai annotator và tiến độ tốt, mới mở rộng lên 44; không nên coi 44 là P0. Lý do là mục tiêu của trial là evidence credible, không phải benchmark lớn.

External baseline nên chạy **cùng natural-language query** trên Asta, Scholar và agent làm primary comparison. Với Google Scholar, thêm một sensitivity experiment nhỏ khoảng 10 query với keyword translation được tạo **trước khi xem results**; không trộn protocol đó với primary table. Điều này giúp công bằng hơn vì interface/search assumptions khác nhau mà vẫn trả lời đúng C1.1.

Pooling top-10 từ ba systems là chấp nhận được trong thời gian trial, nhưng pooled recall phải gọi đúng là **pooled judged recall**, không phải corpus recall. Trên khoảng 10 query ngẫu nhiên, nên lấy thêm ranks 11–20 để làm **pool-depth sensitivity check**; nếu conclusions đổi mạnh khi pool sâu hơn, phải nói rõ bias.

Constraint annotation không cần làm cho toàn bộ 30 query. Chỉ làm chi tiết `SAT/VIOL/UNK + evidence` trên **12 query O3** thuộc compositional/negative nhóm; các query khác chỉ grade relevance 0–3. Cách này giảm rất nhiều workload mà vẫn trực tiếp test C3.

Experimental matrix V2:

| ID | Thành phần | Mục đích |
|---|---|---|
| **B0** | S2 only | API baseline |
| **B1** | S2 + OpenAlex lexical + RRF | Multi-source lexical contribution |
| **B2** | B1 + OpenAlex semantic | Hosted dense contribution |
| **B3** | B2 + Qwen relevance rerank | LLM ranking contribution |
| **B4** | B3 + evidence constraint scoring, no acquisition | Constraint verification |
| **B5** | B4 + CEAA/EAAA | **O3 primary** |
| **B6** | B4 + generic follow-up | Control for “just search more” |
| **B7** | B5 nhưng collapse/disable abstention-unknown logic | Isolate uncertainty/abstention contribution |

B4→B5 đo retrieval expansion; B5→B6 phải match **actual** number of provider calls và càng gần càng tốt số new candidates/Qwen judgments, chứ không chỉ match cap. Nếu B5 dừng sớm do low utility, cần report resource savings như outcome chứ không ép nó tiêu hết budget. Với B7, mục tiêu là xem `unknown`/abstention có thật sự giúp tránh false satisfaction hay chỉ làm system bảo thủ hơn.

Metrics chính: nDCG@10; P@5; MRR cho navigational; pooled judged Recall@10; `verified-hard-constraint@5`; negative-violation@5; unknown/abstention rate; acquisition yield = new judged-relevant papers per extra API call; latency; actual API calls; papers sent to LLM; token counts; OpenAlex credits. Paired bootstrap CI và paired permutation test có thể dùng, nhưng với N≈30 nên ưu tiên **effect size + per-query paired plots + category breakdown**, không biến p-value thành trọng tâm.

AstaBench đáng được thử sớm hơn TASK-029. Repo hiện có hơn 2.400 examples trên 11 benchmark và hỗ trợ standardized scoring/cost accounting. citeturn106414view1 Tuy nhiên chính PaperFinder benchmark/public agent là snapshot khác production, nên AstaBench là **secondary reproducible evidence**, còn live Asta comparison vẫn cần manual observation theo đề bài. citeturn445716view2

Roadmap V2:

| Ngày | Deliverable bắt buộc |
|---|---|
| **Day 1** | Verify APIs/model/GPU; sửa source-verification; smoke S2, OA lexical, OA semantic, Qwen JSON; bắt đầu 5 Asta/Scholar observations |
| **Day 2** | Freeze dev/test taxonomy; 30 test queries; rubric; Asta OSS/AstaBench audit; schemas |
| **Day 3** | S2 + OA adapters, raw snapshots/cache, normalization/dedup |
| **Day 4** | B0/B1/B2 runnable `/v1/search`; RRF; replay mode |
| **Day 5** | Qwen query parser + relevance rerank B3; human-vs-Qwen dev agreement gate |
| **Day 6** | Evidence constraint verifier B4; exact-span validation; negative fixtures |
| **Day 7** | CEAA utility + acquisition planner; generic control |
| **Day 8** | B5–B7 integrated; freeze prompts/configs; start/continue external collection |
| **Day 9** | Complete Asta/Scholar top-10 collection; run local frozen systems |
| **Day 10** | Pool/dedup/blind annotation package |
| **Day 11** | Human qrels, first half; O3 constraint matrix |
| **Day 12** | Complete qrels; re-audit 20–25% if single annotator |
| **Day 13** | Metrics, CIs, per-category/error analysis, O3 counterfactuals |
| **Day 14** | Six-page report + README + clean replay demo |
| **Day 15** | Video, release manifest, contingency |

48 giờ đầu phải ưu tiên **de-risking chứ không coding nhiều**: xác nhận exact Ollama tag/VRAM/JSON behavior, OpenAlex semantic key/credits/filter syntax, S2 quota; chạy 5–8 query trên live Asta/Scholar để hiểu behavior trước khi architecture bị “đóng”; sau đó freeze 30-query evaluation protocol. Nếu một trong những thứ này hỏng, còn đủ thời gian đổi thiết kế.

## Diff cụ thể cho plan gốc và quyết định cuối

Các sửa đổi quan trọng theo section/task ID:

| V1 section/task | Thay đổi V2 |
|---|---|
| §0 instruction 1 | Đổi “ECCL non-negotiable” thành **hypothesis**, không khóa innovation trước khi evidence audit |
| §1 OpenAlex semantic | Sửa factual statement: chỉ một search mode/request; semantic vẫn dùng được 17 filters |
| §1 Scope P1 | Promote OA semantic lên **P0 gated by Day-1 smoke** |
| §2 architecture | Giảm graph xuống parse/retrieve/fuse/judge/acquire/finalize; không cần nhiều node nếu không mang experimental value |
| §2.2 model budget | Giữ Qwen3 4B nhưng thêm **dev reliability gate** trước khi freeze |
| §4 arXiv | Hạ khỏi core; chỉ bật nếu baseline coverage thực sự thiếu recent preprints |
| §5 prompts | Không cần LLM `detect_gap`; gap/utility nên tính deterministic từ matrix |
| §6.5 ECCL | **Replace bằng CEAA/EAAA** |
| §6.6 score | Tránh quá nhiều hand-tuned weights; dev-only, freeze sớm |
| §7 API | P0 chỉ `/v1/search` và `/health`; paper detail/metrics optional |
| §8.1 | **44 → 30 primary**, 44 chỉ stretch |
| §8.3 | Constraint-level annotation chỉ trên 12 O3 queries |
| §8.5 | A0–A6 → B0–B7 như matrix trên; thêm OA semantic trước Qwen |
| §8.5 A4/A6 | Match **actual work**, không chỉ max caps |
| TASK-002 | Giữ, nhưng thêm explicit novelty audit với MultiConIR/ExcluIR/CoveR |
| TASK-003 | 30 test + 10–12 dev, không 44 P0 |
| TASK-009 | Thêm JSON/evidence reliability benchmark, không chỉ “no OOM” |
| TASK-014–016 | Replace bằng CEAA utility, adaptive acquisition, abstention |
| TASK-018 | Bắt đầu từ Day 1–2, không chờ Day 9 |
| TASK-020 | Giảm phạm vi constraint matrix |
| TASK-027 | **Promote trước freeze** nếu Day-1 OpenAlex semantic smoke pass |
| TASK-028 | Dev-only diagnostic |
| TASK-029 | Move earlier as secondary eval smoke |
| TASK-030 | Drop khỏi trial P0 |

Plan v1 hiện có 30 tasks và timeline để coding đến khoảng Day 8 rồi dành phần lớn thời gian cuối cho external comparison/annotation. fileciteturn1file4 Ý tưởng phân bổ thời gian là đúng, nhưng việc để TASK-018 bắt đầu muộn tạo dependency risk không cần thiết. Asta/Scholar observations không phụ thuộc code, nên phải chạy song song ngay từ đầu.

**Fact:** Asta public implementation là frozen snapshot chứ không phải live product; Asta OSS dùng bounded manually coded pipeline với LLM decision points. citeturn883941view0turn883941view1 **Inference:** điều đó làm bounded LangGraph hợp với bài trial hơn agent tự do. **Proposal:** dùng CEAA/EAAA thay ECCL. **Hypothesis:** evidence-aware adaptive acquisition sẽ cải thiện constraint satisfaction hoặc giảm cost so với generic extra search; chỉ được gọi là “helps” sau B5–B6/B7 human evaluation.

**GO / NO-GO:** **CONDITIONAL GO**. Tôi sẽ **không GO với plan v1 nguyên trạng** vì C3.1 chưa đủ phòng thủ và human-eval workload có nguy cơ phá C2.3/C3.3. Tôi **GO với V2** nếu trong 48 giờ đầu đạt bốn gate: S2+OpenAlex retrieval ổn định; OpenAlex semantic chạy được hoặc có documented fallback; Qwen3-4B structured evidence test không OOM và đạt mức agreement chấp nhận được trên dev; protocol 30-query + human workload được freeze trước khi xem final outcomes.

Rủi ro lớn nhất theo thứ tự là **không hoàn thành human qrels**, **O3 không cho gain**, **Qwen4B verifier không đáng tin**, rồi mới tới API/GPU. Nếu O3 cho kết quả âm nhưng experiment sạch, report vẫn có thể mạnh: C3.3 yêu cầu đánh giá thuyết phục “whether, and how much, it helps”, không yêu cầu phải bịa improvement. Đề bài chính thức nhấn mạnh việc chủ động kiểm chứng và giữ người nghiên cứu “in charge”, nên một negative result được phân tích tốt tốt hơn một novelty claim quá mức. fileciteturn1file3

Hai artifact đã được tạo để dùng trực tiếp cho coding agent và report workflow:

[Research Audit — 2026-11-23](sandbox:/mnt/data/PAPER_FINDER_AGENT_RESEARCH_AUDIT_2026-11-23.md)

[Implementation Plan V2](sandbox:/mnt/data/PAPER_FINDER_AGENT_IMPLEMENTATION_PLAN_V2.md)