# Rà soát nhãn cho tập 20 truy vấn

Mở `labeling_review_ai.html`. Phiếu hiện 287 cặp bài–truy vấn, không hiện hệ
thống hoặc thứ hạng. Các giá trị điền sẵn chỉ là gợi ý. Mỗi mục cần được kiểm
tra và đánh dấu **Tôi đã kiểm tra mục này** trước khi xuất JSONL. Phiếu lưu tiến
độ trong trình duyệt theo dấu vân tay của tập dữ liệu; không đổi tệp pool trong
lúc rà soát.

## Thứ tự nên kiểm tra

1. 20 mục `degraded` trong `ai_labels_for_owner_review.jsonl`: mô hình không
   xử lý được, các trạng thái đang là `UNKNOWN`.
2. 15 mục không có abstract trong `pool_blinded_ready.jsonl`: mở liên kết bài
   gốc để đọc. Thiếu abstract không có nghĩa là bài không phù hợp.
3. Các mục có `year_candidates`: năm hiển thị khác nhau giữa nguồn; kiểm tra
   phiên bản xuất bản trước khi chấm ràng buộc năm.
4. `test-comp-02`, cặp `pair_8cccfd3ed13951fd`: mô hình gợi ý bài survey vi
   phạm điều kiện loại trừ. Đây chưa phải nhãn xác nhận.
5. Các cặp trong `artifacts/v5/evaluation/violation_candidates_for_adjudication.jsonl`:
   xem trích dẫn toàn văn và xác định bài *sử dụng* phương pháp bị cấm hay chỉ
   mô tả công trình khác. Không dùng cờ của chính hệ thống làm nhãn vàng.

## Sau khi rà soát

Nhập tên người chấm, đảm bảo bộ đếm đạt `287 / 287`, rồi bấm **Xuất file nhãn
(JSONL)**. Lưu tệp xuất trong `data/annotations/` để chạy lại phân tích. Các
chỉ số hiện có trong `ai_draft_analysis/` chỉ giúp phát hiện lỗi quy trình;
không dùng chúng làm kết luận khoa học trước khi đủ dữ liệu Asta/Scholar và
nhãn được xác nhận.
