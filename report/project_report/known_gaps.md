# Báo cáo: những thiếu sót còn lại

Báo cáo `report/project_report/iris_svm_fpga_report.docx` được viết lại ngày 2026-12-21. Trình tự phần theo bản mẫu
`reference/report/Full/Report_Final.tex` (TASK ASSIGNMENT, PREFACE, ABSTRACT, CONTENTS, I-VI, CONCLUSION, REFERENCES),
thêm chương VII. DESIGN OPTIMIZATION: phân tích điểm nghẽn của bản chuẩn, các phương án đã cân nhắc, mô hình, số học
8 bit, datapath dạng hiệu, đường truyền, kiểm chứng, kết quả, so sánh và giới hạn còn lại. Chương IV-VI chỉ còn bản chuẩn. Số liệu board là lần đo ngày 19/12/2026 (bản chuẩn và bản tối ưu). Báo cáo không nhắc lần đo cũ, không
nhắc việc chỉnh board trước khi đo, không dùng nhãn nội bộ, không trỏ tới file hay thành phần chỉ có ở máy local.

## 1. Những gì đã bỏ khỏi báo cáo (cố ý)
1. So sánh với gói code tham khảo ("initial version"): bảng so sánh tài nguyên, mô phỏng lockstep, lịch sử phiên bản.
   Lý do: gói đó không công khai. Kết quả lockstep vẫn ở `results/verification/results.txt`.
2. Mạch chẩn đoán board (board_io_test, gpio_scan, pin_finder), kiểm tra dây, GND, echo, việc tìm chân SW3.
3. Hai ảnh build dùng cổng DB9 (không đo trên board).
4. Checksum file nạp, JTAG ID; ghi chú về cách đọc cổng COM ảnh hưởng RTT.
5. Lỗi cố ý của các testbench không báo cáo (lockstep, io_test): bảng mutation còn 43/43.
6. Phụ lục hướng dẫn đặt switch, nối dây (Appendix A cũ).

## 2. Điểm cần nhóm xác nhận
1. PREFACE dùng nguyên văn FOREWORD nhóm đã viết trong bản online (5 đoạn, có cảm ơn SigM Lab cho mượn board).
   Các chỉnh sửa khác của bản online cũng đã đưa vào: tên khoa, tài liệu tham khảo đầy đủ, chính tả Mỹ,
   ô trống trong bảng, ghi chú core-only, CSD/CSE trong hướng phát triển. Phần chỉ liên quan đến bản cũ
   (lockstep, bitstream 25.1std ban đầu, so sánh initial/final, Appendix A) không đưa vào.
2. Bảng Task assignment chia theo phân công ban đầu (Vũ: mô hình, PC; Phong: RTL; Khang: kiểm thử, board).
   Tuần 8 (tối ưu) chia theo cùng nguyên tắc. Nhóm kiểm tra lại có đúng với thực tế không.
3. Bản tối ưu đổi mô hình (LDA) và khung UART: báo cáo trình bày như một thiết kế đã đánh giá, không nói nhóm đã
   chọn nó làm bản chính.
4. Cấu hình huấn luyện (bảng Training configuration) tìm lại bằng cách huấn luyện lại, tái tạo đúng 45/45 hệ số;
   Vũ nên xác nhận.

## 3. Số liệu và cách diễn giải
1. 142/150 và 147/150 gồm cả mẫu huấn luyện; số độc lập là tập held-out và trung bình 200 lần chia.
2. Công suất là ước lượng vectorless của Power Analyzer, không phải đo.
3. Q4.4/Q4.8 giữ đủ nhãn trên 150 mẫu nhưng không có bảo đảm; chỉ Q4.12 có bảo đảm.
4. Trung bình 200 lần chia có thiên lệch nhẹ do chọn mô hình trên cùng các lần chia.
5. 7,93 chu kỳ/mẫu của đường yêu cầu on-chip là kết quả mô phỏng (tb_bist_cycles), không đo trên board.
6. Chế độ độc lập và self-test của ảnh shared không được thao tác tay trên board (chỉ parallel và optimized).
9. Bản optimized shared (iris_svm_diff_shared) CHƯA ĐO TRÊN BOARD (CHỜ BOARD). Số liệu của nó là mô phỏng toàn thiết kế
   board (tb_opt_sequence, đúng chuỗi yêu cầu, 1,5 Mbaud) và Quartus; báo cáo nêu cách đánh giá từng bản một lần ở VII.7,
   các ô phụ thuộc PC/USB để "—".
   Khi có board, từ thư mục gốc:
     sh board/board_run_opt.sh opt_shared_b1500000 opt opt_shared 1500000
     python board/board_stress.py --port COM8 --proto opt --baud 1500000 --lat 5 --bursts 300 --out board_test/optimized/measurements/opt_shared_b1500000/stress.json
     python analysis/opt_compare.py ; python report/project_report/build_report.py
   Có đủ results/link/stress.json thì các bảng tự chuyển sang số đo thật và câu ở VII.7 tự bỏ.
7. Mutation check chỉ chạy trên module của bản chuẩn; diff_score, decide3, frame_parser8, iris_svm_diff_shared chưa được mutation
   (báo cáo ghi rõ ở VII.7 và đưa vào hướng phát triển).
8. Giải thích vì sao LDA hơn OvR SVM (VII.3) là lập luận định tính, không có thí nghiệm riêng chứng minh.

## 4. Khảo sát
1. Bảng bài báo và repo lấy từ báo cáo nhóm; tài liệu tham khảo [1]-[28] theo bản online nhóm đã sửa.

## 5. Hình thức
1. Mục lục, danh mục hình và bảng có số trang theo bản dàn trang LibreOffice. Nếu Word dàn trang khác, chuột phải
   vào mục lục, chọn Update Field, rồi Update page numbers only (làm tương tự cho hai danh mục).
