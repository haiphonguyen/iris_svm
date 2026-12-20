# 12. Kết quả chạy board 15/12, chỉnh RTL theo bản đã chạy board, và báo cáo

Ngày: 2026-12-16. Nguồn: `board_test/archive/20261215_reference_package/` và `reference/iris_svm_de2i_150_last_run/` (chỉ đọc, không sửa).

## 1. Board đã chạy gì, kết quả ra sao

**Quan trọng:** lần chạy 15/12 dùng file nạp của **gói `iris_svm_de2i_150_last_run`**, không phải RTL của mình. Số đo trên board vì vậy là số của bản đó. RTL của mình được chứng minh tương đương bằng mô phỏng (mục 3). File nạp của chính mình (`build/quartus/sof/iris_*.sof`) **chưa chạy trên board**.

Cách đấu: USB-Blaster (JTAG) để nạp; bộ chuyển USB-UART TTL 3,3 V CP210x (COM3) đấu vào JP3: chân 1 = GPIO[0] (G16, FPGA nhận), chân 2 = GPIO[1] (F17, FPGA phát), chân 12 = GND. Đã đối chiếu với manual tr. 41 (Hình 3-15) và tr. 42 (Bảng 3-11).

| Hạng mục | Parallel | Shared (II 6 ở bản đó) | Nguồn |
|---|---|---|---|
| Nạp | thành công, JTAG ID 0x028040DD | như trên | `verification_20261215_run2/program_*.log` |
| 150 mẫu qua GUI | 142/150, 0 lệch so với mô hình Q4.12, latency 3 | 142/150, 0 lệch, latency 6 | `pc_demo_outputs/*/summary_report.txt` |
| Ma trận nhầm lẫn | [[50,0,0],[0,45,5],[0,3,47]] | giống hệt | như trên |
| Chạy bền (script) | 1462 giao dịch, 0 lệch, 0 sai latency | 1462, 0, 0 | `robustness_*.json`, `raw_uart_*.jsonl` |
| Khung sai checksum / khung dở / byte rác | bỏ qua, khung đúng sau đó vẫn đúng | như trên | như trên |
| Thời gian khứ hồi PC (150 mẫu) | min 1,533; trung vị 1,782; p95 2,495; max 56,3 ms | min 1,490; trung vị 1,979; p95 2,624; max 50,8 ms | `summary_report.txt` |
| Chế độ ROM độc lập, BIST, LED, HEX | **không thao tác trên board** (README của lần chạy ghi rõ) | như trên | `KET_QUA_CHAY_LAI.md` |

Ghi chú đọc số:
- 142/150 gồm cả 120 mẫu huấn luyện, không phải độ chính xác kiểm tra độc lập (tập test 30 mẫu: 27/30).
- Lõi chỉ mất 60 ns hoặc 120 ns. Khứ hồi khoảng 2 ms gần như toàn bộ là UART (1,215 ms cho 14 byte) cộng độ trễ USB và hệ điều hành.
- Các số Fmax 54 MHz, công suất 175 mW trong GUI là của Quartus 25.1 với file `.sdc` của gói đó (có input/output delay 2 ns). Mình đã biên dịch lại đúng RTL đó bằng Quartus 20.1 với `.sdc` của gói: Fmax 52,47 MHz, đường xấu nhất từ thanh ghi `bist_correct` ra chân HEX0. Tức là con số 54 MHz bị quyết định bởi đường ra LED 7 đoạn, không phải bởi core.

## 2. Đã sửa RTL thế nào (và vì sao)

Yêu cầu: code của mình chạy với chức năng như bản đã chạy board. Mình giữ cấu trúc module và quy tắc code của dự án, chỉ đổi giao diện board cho giống hệt bản đó.

| Thay đổi | File | Lý do |
|---|---|---|
| Top mới: KEY[1:0], SW[5:0], LEDG[7:0], LEDR[7:0], HEX0-3, cùng ý nghĩa với bản đã chạy board | `rtl/standard/de2i150_top.v` | Dùng lại được cách đấu, GUI, quy trình thử |
| Ba chế độ: PC (SW4=0, SW0=0), ROM độc lập (SW4=0, SW0=1, SW[3:1] chọn 1/8 mẫu), BIST (SW4=1; SW5 chọn 150/30; SW3 hiện latency) | top | như trên |
| UART qua GPIO JP3 (G16/F17, có điện trở kéo lên yếu) là mặc định; thêm bản DB9 (B27/H24) | `quartus/scripts/run_quartus.py`, `quartus/constraints/de2i150_pins.csv` | Cách đấu đã dùng ngày 15/12 |
| Module mới `bist_rom` (150 × 68 bit, ROM đồng bộ, Quartus đặt vào 2 khối M9K) | `rtl/common/bist_rom.v` | Tự kiểm tra trên chip |
| Module mới `bist_ctrl` (FSM IDLE/READ/SEND/WAIT theo L5.18) | `rtl/common/bist_ctrl.v` | Bản cũ nhét logic này vào một khối always 565 dòng |
| Module mới `bin2dec` (đổi 0..255 sang 3 chữ số bằng so sánh, không dùng phép chia) | `rtl/common/bin2dec.v` | Hiện "142" trên HEX |
| `infer_ctrl` thêm nguồn yêu cầu BIST; ưu tiên BIST > UART > ROM; `bist_done` | `rtl/common/infer_ctrl.v` | Một chỗ duy nhất điều khiển core |
| `demo_rom` còn 8 mẫu, đúng 8 mẫu của bản đã chạy board | `rtl/common/demo_rom.v`, `model/standard/gen_data.py` | Giống chức năng |
| `key_press` thêm tham số `DEBOUNCE` (10 ms trên board) | `rtl/common/key_press.v` | Bản đã chạy board có lọc 10 ms |
| `hex7seg` thêm chữ L (mã 18) | `rtl/common/hex7seg.v` | "L-03" |
| ROM sinh tự động, trùng từng bit với ROM của bản đã chạy board (đã so sánh 150 + 30 + 8 mẫu) | `rtl/generated/standard/rom/*.vh`, `tb/vectors/standard/*.mem` | Không gõ tay |
| Các script trỏ sang `reference/iris_svm_de2i_150_last_run` (thư mục `iris_svm_de2_115` cũ đã bị xóa) | `scripts/*.py`, `sim/*.py` | |

Hai khác biệt **cố ý** so với bản đã chạy board:
1. Khung UART đến khi board **không** ở chế độ PC: bản cũ giữ lại và trả lời muộn khi gạt về PC; bản mình bỏ khung đó. Trả lời muộn sẽ làm chương trình PC nhận nhầm.
2. Core shared của mình có II 3 (bản cũ II 6), cùng 8 phần tử nhân và cùng 379 LE.

Một điểm **bắt chước** bản cũ (để tương đương hoàn toàn): sau khi chạy BIST rồi gạt về chế độ PC, HEX0 hiện lớp của lần suy luận cuối cùng của core (có thể là của BIST). Testbench T10 kiểm tra đúng hành vi này.

## 3. Kiểm chứng

| Kiểm tra | Kết quả | File |
|---|---|---|
| Hồi quy | 35 cấu hình, 35 PASS, 197 119 lần kiểm tra | `results/verification/results.txt` |
| Testbench mới | `tb_bist_rom` (1112), `tb_bist_ctrl` (30), `tb_bin2dec` (768, vét cạn), `tb_key_press` có debounce, `tb_infer_ctrl` viết lại (76), `tb_de2i150_top` viết lại T1-T11 (2156) | `tb/` |
| So khớp lockstep với RTL đã chạy board | mỗi kiến trúc 3050 lần so, 1480 byte UART giống hệt, LED/HEX giống hệt ở mọi điểm kiểm | `tb/standard/tb_lockstep_ref.v`, test `lockstep_ref_*` |
| Mutation | 46/46 lỗi cố ý bị bắt | `results/verification/mutation_results.txt` |
| Co-sim với chương trình PC | 154 khung × 2 kiến trúc, 0 lệch, 142/150 | `results/verification/cosim_pc_demo.txt` |
| Lint | `vlog -lint` 3 định dạng: 0 lỗi, 0 cảnh báo | |
| Quartus 20.1.1 | 14 project + 1 project so sánh; 0 critical warning; timing đạt 50 MHz | `results/fpga/standard/results_summary.md`, `results_partial.md` |

Lockstep làm thế nào: `sim/run_all.py` chép RTL của gói vào `build/sim/ref_copy/` và **chỉ đổi tên module** thành `ref_...` (vì hai bên cùng có `uart_rx`, `hex7seg`...; một mô phỏng không chứa được hai module trùng tên). Hai mạch nhận cùng KEY, SW, UART; testbench giải mã mọi byte cả hai gửi về và so từng byte.

Phát hiện khi làm mutation: đổi x0 thành x1 ở chế độ ROM thì 8 mẫu vẫn ra đúng lớp, nên testbench chỉ xem lớp sẽ không bắt được (testbench của gói cũ cũng vậy). Đã thêm đầu dò ghi lại 4 đặc trưng mà core thực sự nhận; giờ lỗi này bị bắt.

## 4. Số Quartus mới (Quartus 20.1.1, EP4CGX150DF31C7, 50 MHz)

| Build | LE | Thanh ghi | Nhân 9 bit | Bit nhớ | Fmax Slow 85C | Setup / hold slack |
|---|---|---|---|---|---|---|
| iris_parallel (GPIO) | 2 196 | 847 | 0 | 11 008 | 73,02 MHz | 6,305 / 0,174 ns |
| iris_shared (GPIO) | 1 073 | 619 | 8 | 11 008 | 76,42 MHz | 6,915 / 0,173 ns |
| bản đã chạy board, parallel (cùng công cụ, cùng .sdc của mình) | 2 300 | 849 | 0 | 11 008 | 81,41 MHz | |
| bản đã chạy board, shared | 1 159 | 609 | 8 | 11 008 | 87,33 MHz | |

Fmax của top parallel giảm từ 107 MHz (top cũ) xuống 73 MHz. Đường xấu nhất nằm trong core: từ `adder_tree4.sum` sang `argmax3.pred_class` (so sánh 36 bit), data delay 13,6 ns. Bản GPIO và bản DB9 chỉ khác vị trí 2 chân UART mà Fmax đã là 73,0 và 79,1 MHz, nên chênh lệch này đến từ placement, không phải do RTL. Slack vẫn dương 6,3 ns ở 50 MHz. Nếu thầy hỏi cách tăng Fmax: thêm một tầng thanh ghi trước `argmax3`, hoặc so sánh theo cặp qua 2 tầng.

## 5. Báo cáo (bản cuối, 2026-12-16)

- File: `report/project_report/iris_svm_fpga_report.docx` (tiếng Anh, khung `reference/report/Template.docx`, bố cục theo mẫu `reference/report/Full`). File độc lập: không trỏ tới file nào trong dự án, không có ô tô vàng, Word mở không hỏi cập nhật trường; mục lục và danh mục bảng/hình đã có số trang.
- Phân công giữ như ban đầu (Vũ / Phong / Khang). Bản đã chạy board được gọi là **phiên bản 1 (R1)**, bản cuối là **R2**; báo cáo không nhắc ngày chạy board. Mục 7.5 có một câu nói board chạy file nạp R1 và kết quả áp dụng cho cả hai nhờ mô phỏng lockstep (giữ câu này để không nói sai rằng R2 đã chạy trên board).
- Dựng lại: `python report/project_report/make_report_figures.py` rồi `python report/project_report/build_report.py` (cần LibreOffice để tính số trang).
- Báo cáo cho toàn bộ dự án: chương 2 khảo sát; chương 5 mô hình và phần mềm (dữ liệu, chia tập, huấn luyện, độ nhạy của C, gộp chuẩn hóa, hệ số, lượng tử hóa và phân tích biên, mẫu sai, vector kiểm thử, chương trình PC); chương 6 phần cứng; chương 7 kiểm chứng; chương 8 hiện thực và kết quả trên board. Số liệu chương 5 do `model/standard/ml_report_data.py` tính (chạy bằng `reference\week2\.venv\Scripts\python.exe -I model\standard\ml_report_data.py`, ghi `results/model/standard/ml_report_data.json`).
- Thiếu sót còn lại: `report/project_report/known_gaps.md`.
