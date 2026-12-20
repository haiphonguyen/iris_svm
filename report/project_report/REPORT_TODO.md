# Báo cáo: các chỗ cần Phong bổ sung hoặc xác nhận

File báo cáo: `report/project_report/iris_svm_fpga_report.docx` (sinh bởi `python report/project_report/build_report.py`).
Trong file Word, mỗi chỗ dưới đây được tô vàng và ghi `[TO BE ...]`. Cách sửa: sửa nội dung trong
`report/project_report/build_report.py` rồi chạy lại (an toàn nhất, vì số liệu được đọc lại từ file kết quả),
hoặc sửa thẳng trong Word ở bản cuối cùng (chạy lại script sẽ ghi đè bản Word).

Danh sách tự sinh (mục trong báo cáo: nội dung cần làm):

1. PROJECT SCHEDULE: TO BE CONFIRMED by the team: the actual division of work. On 2026-12-15 Phong took over the verification, constraint and board tasks listed for Khang; the team should decide how Table 1 records this.
2. PROJECT SCHEDULE: TO BE ADDED: slides and rehearsal status (table row '8')
3. 2.1. Scientific papers: TO BE VERIFIED: rows 1-7 are carried over from the earlier version of the group report and were not re-checked against the papers in this revision; the course requires, for each surveyed item, the hardware architecture, sourced numbers, advantages, drawbacks and the lesson for the team.
4. 2.2. Source-code repositories: TO BE VERIFIED: rows 1-7 are carried over from the earlier report and were not re-checked in this revision.
5. 4.1. Functional requirements: TO BE OBSERVED (table row 'FR-11')
6. 4.1. Functional requirements: TO BE OBSERVED (table row 'FR-15')
7. 7.5. On-board results: TO BE ADDED: repeat Sections 7.5.1-7.5.3 with build/quartus/sof/iris_parallel.sof and iris_shared.sof of this design and record the date and results here
8. 7.5. On-board results: Figure 13: photo of the DE2i-150 board during the PC-mode run (adapter on JP3, HEX showing the class), from the demo video
9. 7.5.4. Stand-alone and self-test modes: Figure 17: photo of HEX3..HEX0 showing P142 after the 150-sample self-test (SW4=1, KEY1), and L-03 / L-06 with SW3=1
10. 7.5.4. Stand-alone and self-test modes: Figure 18: screenshot of the PC program after the 150-sample run (from the screen recording)
11. References: reference [8]: TO BE ADDED: full bibliographic data

Ghi chú thêm (không tô vàng trong báo cáo, nhưng cần biết):

- Số đo trên board ở mục 7.5 là của file nạp **bản đã chạy board** (gói `last_run`), ghi rõ trong báo cáo. Khi chạy file nạp của mình (`build/quartus/sof/iris_*.sof`), làm theo `board/board_test_plan.md`, rồi thay mục 7.5.
- Ảnh: hai video trong `board_test/archive/20261215_reference_package/videos/` có thể cắt khung hình cho các hình đang để trống (máy không có ffmpeg nên mình chưa cắt được; cắt bằng trình phát video rồi lưu PNG).
- Bảng phân công và kế hoạch tuần lấy từ bản báo cáo nhóm cũ; cột trạng thái đã cập nhật theo kết quả thật.
- Tên khóa học ở FOREWORD theo Template (Digital System Design with Verilog HDL); chưa ghi mã học phần.
- Mở bằng Word, chọn Yes khi Word hỏi cập nhật trường để mục lục, danh mục bảng/hình có số trang.
