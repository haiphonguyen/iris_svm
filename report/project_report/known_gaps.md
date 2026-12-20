# Báo cáo: những thiếu sót còn lại

Báo cáo `report/project_report/iris_svm_fpga_report.docx` đã hoàn chỉnh: không còn chỗ trống hay phần tô vàng, không trỏ tới
file nào trong dự án, mở bằng Word không bị hỏi cập nhật trường. Dưới đây là những điểm báo cáo **không** có hoặc
chỉ có một phần, để Phong biết trước khi nộp và khi bị hỏi.

## 1. Kết quả trên board
1. Số đo trên board (mục 8.5) lấy từ file nạp của **phiên bản đầu (initial version)**, tức gói `reference/iris_svm_de2i_150_last_run`.
   File nạp của bản cuối (final version, `build/quartus/sof/iris_*.sof`) chưa từng chạy trên board. Báo cáo ghi một câu ở 8.5:
   "board images were those of the initial version; ... the results apply to both", dựa trên mô phỏng lockstep
   (mục 7.5: mọi LED, HEX và byte UART giống hệt). Nếu thầy hỏi, đây là câu trả lời; muốn bỏ câu đó thì sửa
   `report/project_report/build_report.py`, nhưng khi đó báo cáo sẽ ngầm nói bản cuối đã chạy trên board, điều này không đúng.
2. Chế độ ROM độc lập và tự kiểm tra (BIST, "P142") chưa thao tác trên board, chỉ kiểm chứng bằng mô phỏng.
   Báo cáo ghi "verified in simulation".
3. Không có ảnh chụp board, ảnh HEX hay ảnh màn hình chương trình PC. Hai video có trong `board_test/archive/20261215_reference_package/videos/`
   nhưng máy không có ffmpeg nên chưa cắt được khung hình.
4. Thông lượng của core shared (II 3) chỉ đo trong mô phỏng. Trên board không đo được II vì UART là nút cổ chai,
   và board chạy bản đầu (II 6).

## 2. Khảo sát (chương 2)
5. Dòng 1-7 của bảng bài báo và bảng repo lấy nguyên từ báo cáo nhóm cũ, chưa đối chiếu lại nguồn. Với từng mục,
   yêu cầu của thầy gồm 5 ý (kiến trúc phần cứng, số liệu có nguồn, ưu điểm, nhược điểm, bài học); các bảng hiện
   chỉ có đặc điểm, số liệu và khoảng trống nghiên cứu. Bài 9 và 10 chỉ đọc được tóm tắt (đã ghi trong báo cáo).
6. Tài liệu tham khảo [4]-[10] chỉ có tên bài và DOI, chưa có tên tác giả; [26] (Lattice) chỉ là trang web.
6b. Báo cáo công khai nên đã bỏ: bảng gắn cú pháp với slide bài giảng (mục 6.8 cũ), mọi số slide, tài liệu
   tham khảo slide bài giảng, mã yêu cầu FR/NFR, tên testbench, nhãn ca kiểm thử T1-T11, tên lỗi cố ý, ký hiệu R1/R2.
   Bảng gắn cú pháp với slide vẫn ở `notes/05_slide_mapping.md` để dùng khi vấn đáp.

## 3. Số liệu và cách diễn giải
7. Độ chính xác 94,67 % (142/150) gồm cả 120 mẫu huấn luyện; trên tập test 30 mẫu là 27/30. Báo cáo đã ghi rõ.
8. Công suất là ước lượng của Power Analyzer (không có dữ liệu chuyển mạch), không phải đo.
9. Phần mô hình (chương 5): script huấn luyện gốc (`ml/train_and_export.py`) không có trong gói của nhóm. Cấu hình
   huấn luyện trong báo cáo (bảng "Training configuration") là cấu hình mình tìm lại được bằng cách huấn luyện lại
   (`model/standard/ml_report_data.py`): tái tạo đúng 45/45 hệ số, nên mô tả là đúng, nhưng Vũ nên xác nhận đây đúng là
   cấu hình đã dùng. Kiểm định chéo C (bảng "Effect of the regularization constant") do mình chạy để phân tích độ
   nhạy, không phải cách nhóm đã chọn C; báo cáo ghi rõ C = 1 là mặc định.
9b. Q4.4 và Q4.8 giữ đủ nhãn trên 150 mẫu nhưng không có bảo đảm (sai số điểm lớn hơn khoảng cách nhỏ nhất);
   chỉ Q4.12 có bảo đảm. Báo cáo đã ghi rõ.
10. Fmax của top giảm từ 107 MHz (top cũ, trước khi đổi giao diện) xuống 73 MHz; đường tới hạn là phép so sánh
    36 bit trong `argmax3`. Báo cáo chỉ nêu số cuối và đường tới hạn.

## 4. Hình thức
11. Mục lục, danh mục bảng và hình có số trang tính theo bản dàn trang của LibreOffice. Nếu Word dàn trang khác
    một chút, chuột phải vào mục lục, chọn Update Field, rồi Update page numbers only (làm tương tự cho hai danh mục).
12. Phân công (bảng 1) giữ nguyên như ban đầu. Bảng kế hoạch tuần ghi trạng thái "Completed"; slide và buổi tập
    thuyết trình không được nhắc.
13. FOREWORD dùng tên học phần theo Template ("Digital System Design with Verilog HDL"), không ghi mã học phần.
    Số nhóm (Group 47, theo tên file PDF cũ) không ghi ở trang bìa vì Template không có ô này.
