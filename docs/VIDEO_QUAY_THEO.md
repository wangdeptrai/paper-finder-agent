# Quay video demo theo từng bước (5 phút)

Mỗi bước có **LÀM** (thao tác trên trang demo) và **NÓI** (câu tiếng Anh, đọc nguyên văn, đọc chậm). Toàn bộ video quay trên **một trang**, http://127.0.0.1:8001, không mở file báo cáo. Khi nói đến phần nào, bạn chỉ nhắc "details are in Section X of the report".

| Tab | Phần của đề | Bạn làm gì trên màn hình |
|---|---|---|
| 1 · Compare | O1 | Mở Google Scholar thật với cùng câu hỏi, so top 10 của Asta, Scholar, agent, bấm vào từng bài xem nhãn |
| 2 · The agent | O2 | Gửi yêu cầu thật tới dịch vụ, xem kế hoạch, vết xử lý, chứng cứ |
| 3 · REFINE lab | O3 | Chạy bộ kiểm tra exclusion thật trên văn bản bạn chọn, so hai cách đọc cạnh nhau |

## A. Chuẩn bị (không quay, khoảng 15 phút)

1. **Key OpenRouter** đã có trong `.env` (dòng `OPENROUTER_API_KEY=`). Không gửi key vào chat. File `.env` không được commit.
2. **Bật demo với model qua API.** Mở PowerShell ở `d:\paper-finder\paper-finder` và chạy:

   ```powershell
   .\scripts\start_demo.ps1
   ```
   Lệnh này tắt các server cũ rồi bật lại cả hai (cổng 8000 và 8001) với model Claude Haiku 5.5 của OpenRouter. Trang demo hiện tên model ở dưới tiêu đề. Hiện hai server đang chạy sẵn như vậy, chỉ cần chạy lại nếu khởi động lại máy.
3. Mở trình duyệt, vào **http://127.0.0.1:8001/**, bấm **Ctrl + F5** (tải lại bản mới nhất, tránh dùng tab cũ), rồi **F11** (toàn màn hình), zoom 110% nếu chữ nhỏ.
4. **Chạy thử tab 3.** Bấm "Run both arms" một lần để chắc key và model hoạt động.
5. Ở tab 2 bấm **Search live** một lần để chắc dịch vụ chạy được.
6. Nếu muốn mở Google Scholar thật: mở thử nút "Open in Google Scholar" một lần. Nếu Google hiện CAPTCHA thì **không vượt qua**, bỏ đoạn này và dùng kết quả đã thu thập.
7. Quay lại tab 1, chọn `test-comp-02`. Đóng email, thông báo, tab có tài khoản. **Không mở `.env`.**
8. Bật quay (Win + Alt + R với Game Bar; hoặc OBS quay cả màn hình). Thử mic 10 giây.

## B. Quay

### Bước 1 · Mở đầu (0:00–0:20) · tab 1

**NÓI:**
> This is my paper finder agent for the trial task. It has three parts: a comparison with Asta and Google Scholar, an agent service, and one new feature called REFINE. I demo each part here, and the details are in the report.

### Bước 2 · O1, so sánh (0:20–1:40) · tab 1

**LÀM:** Tab 1 đang hiện `test-comp-02`. Bấm **Open in Google Scholar** (mở trang Scholar thật với đúng câu hỏi), chỉ vào vài kết quả đầu, rồi quay lại tab trang demo.

**NÓI:**
> Part one. This is the same request typed into the real Google Scholar: retrieval-augmented generation for scientific question answering since 2023, excluding surveys and position papers. Scholar returns surveys at the top. Because live results change, below I use the top ten I collected for Asta, Scholar and my agent on the same day.

**LÀM:** Tick ô **only papers that violate the exclusion**. Chỉ vào ba cột (Scholar nhiều nhất). Bỏ tick. Bấm vào một bài đỏ của Scholar để mở rộng, chỉ vào dòng "Label".

**NÓI:**
> Seven of Scholar's ten results violate the exclusion: they are surveys. Asta has none, my agent one. Click a result and you see the abstract and the label with its reason. These labels merge AI drafts with my own judgments, from one annotator, and the report says so.

**LÀM:** Đổi ô chọn sang `test-neg-01`. Ở hàng nút phía trên (cùng hàng với Open in Google Scholar, Copy query) bấm **Show the Asta page I collected**, chỉ vào tag "Excludes relevance judgments or labeled data" của bài đầu. Bấm để đóng.

**NÓI:**
> This is the real Asta page. Asta tags each result per criterion. The top result, OpenScholar, is tagged "excludes relevance judgments or labeled data", but its reranker is trained on relevance scores produced by a language model. That is one case, not an error rate. On this query my agent is clearly behind Asta: 0.60 against 0.96. The method, the numbers and the comparison with the state of the art are in Sections 2 and 5.2 of the report.

### Bước 3 · O2, dịch vụ (1:40–3:10) · tab 2

**LÀM:** Đổi ô chọn lại `test-comp-02`. Bấm **Run my agent live on this query** (trang tự sang tab 2 và bắt đầu tìm). Chỉ vào dòng đếm giây.

**NÓI:**
> Part two, the agent service. This is a live request to my service, the same query as before. It follows Asta's public outline: a planner, search flows, and a model that judges each paper. Mine is a bounded LangGraph behind FastAPI. For speed, this demo uses a hosted model; every result in the report comes from a local four-billion-parameter model. Retrieval removes the exclusion words so they do not steer the keyword search, and the model must quote the text it relies on, otherwise the verdict becomes unknown. This may take a minute or two, so I will skip ahead if needed.

**LÀM:** **Tạm dừng quay** (OBS có nút Pause; Game Bar thì dừng rồi quay tiếp thành clip thứ hai, nối bằng Clipchamp). Đợi kết quả. Tiếp tục quay.

**LÀM:** Chỉ vào **QUERY PLAN**, **PIPELINE TRACE**, rồi một bài có nhãn màu.

**NÓI:**
> The request became conditions, and the trace shows what ran: both providers, and which full texts were read within a fixed budget. Each paper has a certificate for the exclusion. "No violation found" is not a clearance and earns no ranking bonus, and "unknown" stays unknown. Every run is saved and can be replayed. The design is in Section 3.

*(Nếu số bài hoặc kết quả khác lời thoại, hãy nói theo đúng màn hình.)*

### Bước 4 · O3, REFINE (3:10–4:35) · tab 3

**LÀM:** Bấm tab 3. Bấm nút ví dụ **uses it**. Chỉ vào ô Request, rồi bấm **Run both arms**. Khi có kết quả, chỉ vào "passage query" của hai cột, rồi nhãn "3/3 concept words" ở cột phải.

**NÓI:**
> Part three, REFINE. To check an exclusion, search the full text for the excluded concept, not for the topic. I can run the real inspector right here. This paper uses citation-network edges in its method. The generic check reads the passages that match the topic, and never sees the sentence. REFINE reads passages that match the forbidden concept, and finds it, with the exact quote.

**LÀM:** Bấm **says it does not**, rồi **Run both arms**. Chỉ vào nhãn "EXPLICITLY EXCLUDED" ở cột phải và "NO VIOLATION FOUND" ở cột trái.

**NÓI:**
> Here the paper says it does not use the concept. REFINE reads that sentence and says so; the generic check finds nothing. Now a trickier case.

**LÀM:** Bấm **related work only**, rồi **Run both arms**. Chỉ vào nhãn "EXPLICITLY EXCLUDED" và câu trích ở cột phải.

**NÓI:**
> The concept appears only in related work, attributed to other authors. This hosted model reads who is doing what, and says the paper does not use it. The small local model I used for the report got this wrong in three of forty such texts.

**LÀM:** Cuộn xuống, mở mục **Saved results from the report**, bấm dòng thứ hai ("Mitigating Hallucinations..."), bấm **Load this paper into the lab**, rồi **Run both arms** (khoảng 10 giây). Chỉ vào câu trích của hai cột.

**NÓI:**
> Now a real paper, full text fetched from OpenAlex. It was labeled as violating the exclusion, and with this stronger model both checks find the fine-tuning sentence, so REFINE's advantage is smaller here. In the report, with the local model, REFINE flagged eight of twenty-four control papers and the generic control none, and by an AI assistant's reading only four of eleven REFINE flags were supported. So the strength of the verifier matters, and I do not claim that REFINE helps users yet. Details are in Sections 4 and 5.3.

### Bước 5 · Giới hạn và dùng AI (4:35–5:00) · tab 3

**NÓI:**
> The main limits are in Section 6: labels from a single annotator that merge AI drafts and my own judgments, few real violations, a local model that failed my reliability gate, and ranking that does not yet demote papers from the wrong year. Section 7 explains how I used AI: assistants drafted labels, did most of the analysis and wrote the report text; I merged the labels with my own judgments, set the goals and constraints, and chose which results to use. Checking their output caught a pooling bug that had changed an early conclusion. Thank you for watching.

**LÀM:** Dừng quay.

## C. Sau khi quay

1. Xem lại cả video: nghe rõ không, có hiện API key, email hay thông báo không.
2. Nối các clip, cắt đầu cuối, xuất MP4. Thời lượng **≤ 5:00**. Nếu quá: bỏ ví dụ "says it does not" ở bước 4, hoặc bỏ đoạn mở Google Scholar ở bước 2.
3. Đoạn chờ của tìm kiếm trực tiếp đã bị cắt, và lời thoại có nói "I will skip ahead".

## D. Nếu có sự cố

- **Trang báo "API not reachable":** server cổng 8000 chưa chạy. Chạy lệnh đầu tiên ở phần A.
- **Run báo lỗi hoặc trả "UNKNOWN" cho mọi bài:** thường do key sai, hết tiền, hoặc model bị giới hạn. Kiểm tra key trong `.env` và số dư OpenRouter, rồi chạy lại `start_demo.ps1`. Có thể đổi model: `.\scripts\start_demo.ps1 -Model "tên/model"`.
- **Chế độ bài báo thật báo "Full text not readable" hoặc "not found":** chọn bài khác trong danh sách. Hai ví dụ đầu danh sách đã được thử, đọc được.
- **Google Scholar hiện CAPTCHA:** không vượt. Bỏ đoạn đó và nói "here are the results I collected".
- **Search live lỗi hoặc quá lâu:** ở tab 2 bấm **Show saved run** (run đã lưu điền sẵn) và nói "I show a saved run of a similar request".
- **Tab 1 hoặc phần saved results trống:** trang đọc kết quả lưu trong `artifacts/v5/`. Đừng đổi tên hoặc xóa thư mục đó.
- **Câu bạn cần tự kiểm tra là đúng với mình:** "I set the goals and constraints and chose which results to use" ở bước 5. Sửa hoặc bỏ nếu không đúng.
- **Semantic Scholar báo "rate limited" (degraded) trong Pipeline trace:** key Semantic Scholar bị giới hạn tốc độ khi tìm nhiều lần liên tiếp. Kết quả vẫn có (từ OpenAlex), nhưng trang hiện cảnh báo. Đợi vài phút trước khi quay lại, đừng bấm Search live nhiều lần liên tiếp.
- **Chi phí OpenRouter:** mỗi lần Search live khoảng 2 cent, mỗi lần Run ở tab 3 dưới 1 cent. Key của bạn còn khoảng 3,5 USD trên hạn mức 5 USD, đủ cho hàng chục lần quay thử.
- **Không thấy nút "Show the Asta page I collected" (hoặc nút mờ, ghi "No Asta screenshot for this query"):** chỉ có 4 câu có ảnh Asta: `test-comp-02`, `test-neg-01`, `test-neg-03`, `test-simple-01`. Hãy chọn một trong 4 câu đó. Nếu vẫn không thấy, bấm Ctrl + F5 để tải lại trang.
