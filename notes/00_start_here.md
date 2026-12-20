# Bắt đầu từ đây

Tài liệu cho Phong (Nguyễn Hải Phong, 20233928): phần RTL và phần cứng của đồ án "Bộ phân loại hoa Iris bằng SVM tuyến tính trên FPGA", GVHD TS. Võ Lê Cường.

Bộ tài liệu này giả định bạn **chưa đọc dòng code nào**. Đọc theo thứ tự dưới đây là đủ để hiểu dự án, tự chạy lại, sửa code tại chỗ và trả lời thầy.

## 1. Dự án làm gì, trong một đoạn

Hoa Iris có 3 loài (setosa, versicolor, virginica). Mỗi bông hoa được mô tả bằng 4 số đo: dài đài, rộng đài, dài cánh, rộng cánh (cm). Nhóm huấn luyện trên máy tính một mô hình **SVM tuyến tính one-vs-rest**: với mỗi loài k có 4 trọng số và 1 bias, điểm của loài k là `s_k = w_k0*x0 + w_k1*x1 + w_k2*x2 + w_k3*x3 + b_k`, loài nào điểm cao nhất thì chọn loài đó. Phần của Phong là **làm phép tính này bằng mạch số** trên FPGA (board Terasic DE2i-150), theo hai cách:
- **parallel**: 12 phép nhân cùng lúc, mỗi chu kỳ nhận một mẫu mới;
- **shared**: chỉ 4 bộ nhân, dùng lần lượt cho 3 loài, nhỏ hơn nhưng chậm hơn.

Mạch có ba chế độ (giống hệt bản đã chạy board ngày 15/12): nhận mẫu từ PC qua UART (bộ chuyển USB-UART đấu vào GPIO JP3, hoặc cổng RS-232), chọn 1 trong 8 mẫu có sẵn bằng công tắc (không cần máy tính), và tự kiểm tra 150 hoặc 30 mẫu trên chip (HEX hiện "P142").

## 2. Nhiệm vụ của Phong và trạng thái

| Hạng mục | Trạng thái | Ở đâu |
|---|---|---|
| RTL: nhân, cộng, argmax, ROM hệ số, bộ điều khiển | XONG, mô phỏng PASS | `rtl/standard/` |
| Hai kiến trúc parallel và shared | XONG, khớp 100 % mô hình | `rtl/standard/iris_svm_parallel.v`, `iris_svm_shared.v` |
| Cải tiến datapath: shared II 4 xuống 3 | XONG, có số đo trước/sau | tham số `OVERLAP`, `notes/06_results.md` |
| UART, khung truyền, top cho DE2i-150 (tạm coi là của Phong) | XONG, mô phỏng PASS | `rtl/common/`, `rtl/board_tools/` |
| Đặc tả phần cứng có mã yêu cầu | XONG (bản nháp, chờ nhóm duyệt các mục TẠM) | `notes/02_hardware_spec.md` |
| Mô tả kiến trúc từng module | XONG | `notes/03_architecture.md` |
| Testbench tự kiểm tra cho từng module | XONG: 23 testbench (22 trong hồi quy chạy thành 35 cấu hình, 1 cho co-sim), 35/35 PASS; thử lỗi cố ý: 46/46 bị bắt (`results/verification/mutation_results.txt`); so khớp lockstep với RTL đã chạy board | `tb/`, `notes/04_verification.md`, `notes/12_board_run_and_refactor.md` |
| Bảng gắn cú pháp với slide | XONG | `notes/05_slide_mapping.md` |
| Quartus: biên dịch, timing, tài nguyên | XONG (xem số liệu) | `notes/06_results.md`, `results/fpga/standard/results_summary.md` |
| Chạy trên board | 15/12: đã chạy file nạp của gói `last_run` (142/150, 0 lệch, cả 2 kiến trúc). File nạp của mình: **CHỜ BOARD** | `notes/12_board_run_and_refactor.md`, `board/board_test_plan.md` |
| Báo cáo hoàn chỉnh (.docx, tiếng Anh) | XONG, bản cuối | `report/project_report/iris_svm_fpga_report.docx`; thiếu sót còn lại: `report/project_report/known_gaps.md` |
| Câu hỏi vấn đáp và bài sửa code tại chỗ | XONG | `notes/08_viva_qa.md` |
| Phần của Khang (Phong kiêm từ 2026-12-15): testbench top, scoreboard, hồi quy, ràng buộc, đo đạc | XONG trong mô phỏng; nạp board và đo trên board **CHỜ BOARD** | `tb/standard/tb_de2i150_top.v`, `sim/`, `quartus/`, `notes/09_team_interface.md` |
| Kiểm tra code phần mềm của gói tham khảo mà Vũ sẽ dùng | XONG: dữ liệu và hệ số đạt (tái tạo 45/45), chương trình PC nói chuyện đúng với RTL; thiếu script huấn luyện | `notes/10_reference_software_audit.md` |
| Thống nhất với Vũ (Q format, hệ số, khung UART, các điểm sửa P1-P4) | **CHỜ VŨ** | `notes/09_team_interface.md`, `notes/10_reference_software_audit.md` |
| Khảo sát phần của Phong: bài báo 5-7, repo 4-7, nền tảng 4-6 | CHƯA LÀM (week2: repo 4-7 chạy dở dang hoặc bị chặn) | xem mục 6 |
| Khảo sát phần của Khang: bài báo 8-10, repo 8-10, nền tảng 7-10, sản phẩm thương mại | XONG, có bảng tiếng Anh dán được vào báo cáo; bài 9-10 chỉ kiểm theo tóm tắt | `notes/11_survey_khang_items.md` |

Những gì ghi **TẠM**: hệ số, vector và khung UART đang lấy từ gói đã chạy board (`reference/iris_svm_de2i_150_last_run`; thư mục `iris_svm_de2_115` cũ đã bị xóa, giá trị hệ số không đổi). Mô hình số nguyên của mình (`model/standard/gen_data.py`) đã kiểm tra lại các vector đó: khớp 166/166 dòng ở cả 3 định dạng. Khi Vũ giao hệ số chính thức, chỉ cần chạy lại script, không phải sửa RTL.

## 3. Thứ tự đọc

1. `01_foundations.md`: kiến thức nền, từ SVM, số fixed-point, bù 2 đến flip-flop, FSM, pipeline, handshake, UART. **Đọc kỹ nhất.**
2. `02_hardware_spec.md`: mạch phải làm được gì, có mã FR/NFR để trỏ tới.
3. `03_architecture.md`: sơ đồ khối, bảng cổng, FSM, giản đồ thời gian của từng module, lý do chọn và các phương án đã loại.
4. Mở code song song với `05_slide_mapping.md`: mỗi dòng quan trọng nằm ở slide nào.
5. `04_verification.md`: testbench kiểm tra gì, chạy và sửa thế nào.
6. `06_results.md`: số đo tài nguyên, tốc độ, so sánh, cải tiến.
7. `board_test_plan.md`: các bước khi mượn được board.
8. `08_viva_qa.md`: luyện vấn đáp.
9. `09_team_interface.md`: những gì cần chốt với Vũ, và các mục trước đây của Khang.
11. `10_reference_software_audit.md`: phần mềm của gói tham khảo (Vũ sẽ dùng) có đạt chuẩn không.
12. `11_survey_khang_items.md`: khảo sát bài báo 8-10, repo 8-10, nền tảng 7-10 và sản phẩm thương mại (phần trước đây của Khang).
13. `figures/`: hình dạng sóng và biểu đồ dùng cho báo cáo.
14. `12_board_run_and_refactor.md`: kết quả chạy board 15/12, những gì đã sửa trong RTL cho giống bản chạy board, và báo cáo .docx. **Đọc file này trước nếu vừa quay lại dự án.**
10. `reference_review.md`: vì sao không dùng nguyên code AI.

## 4. Cây thư mục (sắp xếp lại ngày 20/12/2026)

Nguyên tắc: mỗi file chỉ ở một chỗ; tách **mã nguồn** (tự viết), **kết quả** (không sửa tay), **sản phẩm nộp** và **build** (sinh lại được, xóa thoải mái). Bản standard và optimized tách ngay trong code, phần dùng chung ở `common/`.

```
rtl/common/        12 module dùng chung: đồng bộ, UART, điều phối, tự kiểm tra, ROM, hiển thị
rtl/standard/      bản chính thức: 8 module core SVM + frame_parser + de2i150_top
rtl/optimized/     bản tối ưu: diff_score, decide3, iris_svm_diff, frame_parser8, de2i150_top_opt
rtl/board_tools/   mạch chẩn đoán (không phải SVM): board_io_test, gpio_scan, pin_finder
rtl/generated/     hệ số và ROM sinh tự động: standard/{q4_4,q4_8,q4_12,rom}, optimized/{coef_diff.vh,rom}
tb/                tb_util.vh + testbench theo cùng nhóm: common/ standard/ optimized/ board_tools/
tb/vectors/        vector và kết quả mong đợi: standard/, optimized/
sim/               run_all.py (39 testbench), run_mutation.py, check_reproducible.py, cosim_pc_demo.py
sim/do/            file .do mở GUI: standard/, optimized/ (run_opt.do), board_tools/, gui/ (show_pc_frame.do)
model/             phía AI (Python): standard/ (gen_data, ml_report_data, check_reference_ml),
                   optimized/ (opt_ai_select, opt_ai_experiments, gen_opt_data)
quartus/           constraints/ (de2i150_pins.csv, de2i150.sdc), scripts/ (run_quartus*, dse, power, timing), wrappers/
board/             chương trình PC nói chuyện với board, board_test_guide.md, board_test_plan.md,
                   diagnostics/ (gpio_scan_check, pin_finder), recording/ (quay màn hình)
analysis/          script vẽ hình và so sánh: perf_metrics, plot_board_results, opt_compare, make_figures
results/           kết quả không cần board: verification/ (logs, results.txt, mutation...), model/, fpga/, perf_metrics/
board_test/        bằng chứng đo trên board + so sánh standard/optimized (đọc board_test/README.md)
report/            project_report/ (báo cáo chính .docx) và board_measurement_report/
notes/             tài liệu này
build/             project Quartus, thư viện mô phỏng, env_check: sinh lại được, xóa được
docs/, reference/  tài liệu môn học và gói tham khảo (không sửa)
```

## 5. Chạy lại mọi thứ trên máy

Công cụ đã kiểm tra trên máy (xem CLAUDE.md, mục MÔI TRƯỜNG MÁY): Quartus Prime 20.1.1 Lite, ModelSim Intel Starter 2020.1, Python 3.13.

```
cd C:\Users\P1\Documents\Personal\Coursework\2026.1\VHDL\iris_svm
python model/standard/gen_data.py              # 1. sinh hệ số, vector, mô hình tham chiếu (vài giây)
python model/optimized/gen_opt_data.py         #    dữ liệu của bản optimized
python sim/run_all.py                          # 2. chạy 39 testbench, in PASS/FAIL
python sim/run_mutation.py                     # 3. thử 46 lỗi cố ý, mọi lỗi phải bị bắt (khoảng 15 phút)
python quartus/scripts/run_quartus.py          # 4. biên dịch các project standard vào build/quartus/
python quartus/scripts/run_quartus_opt.py      #    các project optimized
python sim/cosim_pc_demo.py                    # 5. chương trình PC của gói nói chuyện với RTL (mô phỏng)
python analysis/make_figures.py                # 6. vẽ lại hình vào notes/figures/
python sim/check_reproducible.py               # 7. dựng lại mọi thứ trong thư mục trống và so sánh
python board/board_measure.py --port COMx --arch parallel --out <thư mục>   # ngày có board: đo từ PC
python report/project_report/make_report_figures.py  # 8. vẽ hình báo cáo
python report/project_report/build_report.py         # 9. dựng báo cáo .docx
```

Chạy một testbench và xem dạng sóng trong GUI (ví dụ core shared):
```
vsim -do sim/do/standard/core_shared_q4_12.do
```
Chạy riêng một nhóm: `python sim/run_all.py uart` (mọi test có chữ "uart" trong tên). Xem tên: `python sim/run_all.py --list`.

## 6. Việc còn lại (ngoài đợt này)

- Thống nhất các mục TẠM với Vũ (`09_team_interface.md`), và đề nghị Vũ bổ sung script huấn luyện, sửa chương trình PC (`10_reference_software_audit.md`).
- Khảo sát phần của Phong (bài báo 5-7, repo 4-7, nền tảng 4-6) chưa làm. Phần của Khang (8-10, 7-10): `11_survey_khang_items.md`.
- Chọn thêm 1-2 hướng cải tiến (`06_results.md`, mục 5) nếu muốn điểm A+.
- Khi có board: làm theo `board_test_plan.md` với file nạp của mình. Kết quả của file nạp của mình hiện là **CHỜ BOARD**.
- Đọc `report/project_report/known_gaps.md` trước khi nộp báo cáo và trước buổi bảo vệ.
