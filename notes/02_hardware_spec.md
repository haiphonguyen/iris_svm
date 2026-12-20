# Đặc tả phần cứng (hardware specification)

Yêu cầu 3 của thầy: bảng đặc tả có mã yêu cầu, chức năng và phi chức năng, chỉ tiêu bằng số, cách đo, trạng thái. Mỗi module (`rtl/`) và testbench (`tb/`) ghi ở dòng đầu file mã yêu cầu mà nó phục vụ.

Trạng thái:
- **ĐẠT (mô phỏng):** đã đạt trong mô phỏng, có log trong `results/verification/logs/`.
- **ĐẠT (Quartus):** đã đạt theo báo cáo biên dịch.
- **TẠM:** chạy được nhưng phụ thuộc thứ chưa chốt với nhóm.
- **CHỜ BOARD:** chỉ kiểm tra được khi có board.

Nguồn yêu cầu: báo cáo `project_report.pdf` (mục 3.1-3.7, chương 4), CLAUDE.md, manual DE2i-150.

## 1. Yêu cầu chức năng (FR)

| Mã | Yêu cầu | Chỉ tiêu | Cách đo | Module | Testbench | Trạng thái |
|---|---|---|---|---|---|---|
| FR-01 | Phân loại 3 loài Iris từ 4 đặc trưng bằng SVM tuyến tính one-vs-rest | 3 điểm số và 1 nhãn mỗi mẫu | So với mô hình số nguyên | iris_svm_parallel, iris_svm_shared | tb_iris_core | ĐẠT (mô phỏng) |
| FR-02 | Hệ số lấy từ mô hình đã huấn luyện, đã gộp chuẩn hóa, sinh tự động, không gõ tay | 12 trọng số, 3 bias mỗi định dạng | tb so ROM với file do script sinh | coef_rom, model/standard/gen_data.py | tb_coef_rom | TẠM (hệ số từ gói tham khảo, chờ Vũ) |
| FR-03 | Tính `s_k = sum(w_k,i * x_i) + b_k` chính xác, không cắt bit, không tràn | Sai số 0 so với số nguyên | Mô hình số nguyên; kiểm tra trường hợp tràn xấu nhất | mul_unit, adder_tree4, class_score | tb_mul_unit, tb_adder_tree4 | ĐẠT (mô phỏng) |
| FR-04 | Nhãn = lớp có điểm lớn nhất | | | argmax3 | tb_argmax3 | ĐẠT (mô phỏng) |
| FR-05 | Hòa điểm chọn lớp có chỉ số nhỏ nhất | Mọi kiểu hòa: 0=1=2, 0=1>2, 0=2>1, 1=2>0 | Ca có chủ đích + 200 ca ngẫu nhiên dải hẹp | argmax3 | tb_argmax3 | ĐẠT (mô phỏng) |
| FR-06 | Handshake: nhận mẫu tại cạnh clock có `valid_in = ready_in = 1`; bên gửi giữ dữ liệu khi `ready_in = 0`; `ready_in = 0` khi reset | | Scoreboard đếm handshake; valid ngẫu nhiên | controller, iris_svm_*, infer_ctrl | tb_iris_core (T2, T3), tb_controller, tb_infer_ctrl | ĐẠT (mô phỏng) |
| FR-07 | `valid_out` = 1 đúng 1 chu kỳ, đi kèm `pred_class` và 3 điểm số của cùng mẫu | | Scoreboard so cả 4 giá trị mỗi lần valid_out | argmax3 | tb_iris_core, tb_argmax3 | ĐẠT (mô phỏng) |
| FR-08 | Hai kiến trúc parallel và shared: cùng cổng, cùng kết quả | Kết quả giống nhau từng bit | Cùng testbench, cùng vector | iris_svm_parallel, iris_svm_shared | tb_iris_core (ARCH 0 và 1) | ĐẠT (mô phỏng) |
| FR-09 | Chạy được với 8, 12, 16 bit (Q4.4, Q4.8, Q4.12) | Một tham số `DATA_W` và một thư mục hệ số | Chạy cả 3 định dạng | toàn bộ core | tb_iris_core ×3, tb_coef_rom ×3 | ĐẠT (mô phỏng) |
| FR-10 | KEY[0] reset toàn mạch, kể cả mẫu đang tính dở | Không còn kết quả cũ sau reset | Reset giữa chừng trong mọi testbench | reset_sync, mọi module | tb_iris_core (T4), tb_de2i150_top (T11), ... | ĐẠT (mô phỏng); file nạp của mình CHỜ BOARD |
| FR-11 | Chế độ độc lập (SW4=0, SW0=1): SW[3:1] chọn 1 trong 8 mẫu test, KEY[1] chạy, HEX hiện " C-k", LED one-hot | 8 mẫu (giống bản đã chạy board), đúng nhãn như mô hình | tb kiểm tra cả 8 mẫu qua chân board và 4 đặc trưng core nhận | demo_rom, key_press, hex7seg, de2i150_top | tb_de2i150_top (T2), tb_demo_rom, tb_hex7seg | ĐẠT (mô phỏng); CHỜ BOARD |
| FR-12 | Chế độ PC (SW4=0, SW0=0): UART 115200 8N1 qua GPIO JP3 (bản DB9: RS-232); khung vào 10 byte `[AA, x0..x3 int16 big-endian, XOR]`, khung ra 4 byte `[55, lớp, latency, lớp XOR latency]` | Tương thích `pc_demo/iris_fpga_gui.py` | tb gửi 166 khung, kiểm tra từng câu trả lời; lockstep với bản đã chạy board | uart_rx, uart_tx, frame_parser, resp_sender | tb_de2i150_top (T3), tb_uart_*, tb_frame_parser, tb_resp_sender, tb_lockstep_ref | ĐẠT (mô phỏng); bản đã chạy board ĐẠT trên board 15/12; khung là TẠM |
| FR-13 | Bỏ khung hỏng: checksum sai, stop bit sai, khung dở dang quá 20 ms, byte rác; checksum sai thì LEDG[7] sáng | Không trả lời khung hỏng; khung sau vẫn đúng | Ca có chủ đích | uart_rx, frame_parser | tb_uart_rx, tb_frame_parser, tb_de2i150_top (T4, T5) | ĐẠT (mô phỏng); bản đã chạy board ĐẠT trên board |
| FR-14 | Đo latency của core trên chip, gửi về PC trong byte thứ 3; ở chế độ BIST gạt SW3 thì HEX hiện "L-03"/"L-06" | Bằng latency thiết kế (3 hoặc 6) | So với NFR-02/03 | infer_ctrl, bist_ctrl | tb_infer_ctrl, tb_de2i150_top | ĐẠT (mô phỏng); bản đã chạy board: byte latency 3/6 trên board |
| FR-15 | Tự kiểm tra trên chip (SW4=1): KEY[1] chạy 150 mẫu (SW5=0) hoặc 30 mẫu test (SW5=1) qua core thật; HEX hiện "P142"/"P027" ("E..." nếu có câu trả lời khác mô hình), LEDR = số mẫu đã chạy | 142/150, 27/30, 0 lệch | tb đọc kết quả mong đợi từ tb/vectors/standard/bist_rom.mem | bist_rom, bist_ctrl, bin2dec, infer_ctrl | tb_bist_rom, tb_bist_ctrl, tb_bin2dec, tb_de2i150_top (T8, T9) | ĐẠT (mô phỏng); CHỜ BOARD |

## 2. Yêu cầu phi chức năng (NFR)

| Mã | Yêu cầu | Chỉ tiêu | Cách đo | Trạng thái và số đo |
|---|---|---|---|---|
| NFR-01 | Khớp 100 % điểm số và nhãn với mô hình số nguyên | 0 sai lệch trên 150 mẫu Iris + 16 vector biên + 84 vector ngẫu nhiên, 3 định dạng, 2 kiến trúc | tb_iris_core, scoreboard | ĐẠT (mô phỏng): 0 sai lệch ở 7 cấu hình (`results/verification/results.txt`) |
| NFR-02 | Parallel: latency 3 chu kỳ, II 1 | Đo trong tb | tb_iris_core đo từng mẫu | ĐẠT (mô phỏng): latency 3, II 1 |
| NFR-03 | Shared: 4 bộ nhân; latency 6; II 3 (`OVERLAP=1`), II 4 (`OVERLAP=0`) | Đo trong tb; số bộ nhân đọc từ Fitter report | tb_iris_core; `.fit.summary` | ĐẠT (mô phỏng): 6/3 và 6/4. Bộ nhân: `06_results.md` |
| NFR-04 | Đạt timing ở 50 MHz trên EP4CGX150DF31C7 | Setup và hold slack ≥ 0 ở mọi corner | Timing Analyzer, `.sta.summary` | Xem `06_results.md` |
| NFR-05 | Báo cáo tài nguyên, Fmax, công suất ước lượng cho từng kiến trúc và từng độ rộng, cùng điều kiện | LE, thanh ghi, bộ nhân 9 bit, bit nhớ, Fmax, công suất | `quartus/scripts/run_quartus.py` | Xem `06_results.md` (công suất là ước lượng của công cụ) |
| NFR-06 | Mọi tín hiệu bất đồng bộ (SW, KEY, UART_RXD) qua 2 FF; reset nhả đồng bộ | | Đọc code; tb_sync_2ff, tb_reset_sync | ĐẠT |
| NFR-07 | Verilog-2001 tổng hợp được; FSM theo L5.18; không latch; không `initial`/`#` trong RTL | 0 cảnh báo `vlog -lint`; 0 latch trong báo cáo Quartus | vlog -lint; Analysis & Synthesis report | ĐẠT (lint); latch: xem `06_results.md` |
| NFR-08 | Mỗi module có testbench tự kiểm tra; testbench bắt được lỗi cố ý | 100 % lỗi cố ý bị bắt | `sim/run_mutation.py` | ĐẠT: xem `results/verification/mutation_results.txt` |
| NFR-09 | Mọi chân theo manual DE2i-150; không chân chưa gán; không critical warning chưa giải thích | | `.fit.rpt`, `quartus/constraints/de2i150_pins.csv` có số trang | Xem `06_results.md` |
| NFR-10 | Tái tạo được bằng lệnh: sinh dữ liệu, mô phỏng, biên dịch | 4 lệnh | `00_start_here.md` mục 5 | ĐẠT |
| NFR-11 | UART RX chịu được lệch baud giữa PC và board | ±3 % | tb_uart_rx quét -3 % .. +3 % | ĐẠT (mô phỏng) |

## 3. Đặc tả giao diện core (dùng chung cho hai kiến trúc)

Giao diện giữ giống báo cáo và gói tham khảo. Trước đây là mục phải thống nhất với Khang; từ 2026-12-15 Phong kiêm phần của Khang nên tự chốt.

| Cổng | Hướng | Độ rộng | Kiểu | Ý nghĩa |
|---|---|---|---|---|
| clk | vào | 1 | | clock 50 MHz |
| rst_n | vào | 1 | | reset bất đồng bộ, tích cực thấp (đã đồng bộ ở top) |
| valid_in | vào | 1 | | x0..x3 hợp lệ |
| ready_in | ra | 1 | | core nhận được mẫu trong chu kỳ này; 0 khi reset |
| x0..x3 | vào | DATA_W | signed | 4 đặc trưng, Q4.(DATA_W-4) |
| valid_out | ra | 1 | | xung 1 chu kỳ: kết quả hợp lệ |
| pred_class | ra | 2 | | 0, 1, 2 |
| score0..2 | ra | ACC_W = 2·DATA_W+4 | signed | điểm, Q(ACC_W-2·FRAC).(2·FRAC) |

Tham số: `DATA_W` (8, 12, 16), `ACC_W` (mặc định 2·DATA_W+4); shared có thêm `OVERLAP` (0 hoặc 1).

| Đặc tính | Parallel | Shared (OVERLAP=1) | Shared (OVERLAP=0) |
|---|---|---|---|
| Latency (chu kỳ) | 3 | 6 | 6 |
| II (chu kỳ) | 1 | 3 | 4 |
| Thông lượng ở 50 MHz | 50 triệu mẫu/s | 16,7 triệu | 12,5 triệu |
| ready_in | luôn 1 (trừ reset) | 1 ở IDLE và MUL2 | 1 ở IDLE |

## 4. Đặc tả số học

| Đại lượng | Q4.12 (mặc định trên board) | Q4.8 | Q4.4 |
|---|---|---|---|
| Đặc trưng x_i, trọng số w | signed 16 bit, 12 bit lẻ | 12 bit, 8 lẻ | 8 bit, 4 lẻ |
| Tích x·w | signed 32 bit, 24 bit lẻ, chính xác | 24 bit, 16 lẻ | 16 bit, 8 lẻ |
| Bias, điểm số | signed 36 bit, 24 bit lẻ | 28 bit, 16 lẻ | 20 bit, 8 lẻ |
| Lượng tử hóa đặc trưng | làm tròn nửa lên rồi bão hòa (theo `pc_demo`, ở phía PC) | như trên | như trên |
| Trong mạch | không làm tròn, không bão hòa, không cắt bit: mọi phép tính chính xác | | |

**TẠM:** định dạng Q, cách làm tròn, thứ tự lớp (0 setosa, 1 versicolor, 2 virginica) đang theo gói tham khảo. Chờ Vũ xác nhận.

## 5. Đặc tả board (DE2i-150)

Từ 2026-12-16, giao diện board giống hệt bản đã chạy board ngày 15/12 (`reference/iris_svm_de2i_150_last_run`).

| Tín hiệu | Chân | Chuẩn | Manual | Dùng cho |
|---|---|---|---|---|
| CLOCK_50 | AJ16 | 3.3-V LVTTL | tr. 36 | clock |
| KEY[0] | AA26 | 2.5 V | tr. 32 | reset (nhấn = 0) |
| KEY[1] | AE25 | 2.5 V | tr. 32 | chạy (mẫu ROM hoặc một lượt BIST) |
| SW[5:0] | V28, U30, V21, W15, AB30, U21 | 2.5 V | tr. 32 | SW0: ROM/PC; SW[3:1]: chọn mẫu, hoặc SW3 hiện latency ở BIST; SW4: BIST; SW5: 150/30 mẫu |
| UART_RXD / UART_TXD (mặc định) | G16 / F17 = GPIO[0] / GPIO[1] trên JP3 | 3.3-V LVTTL, RX có kéo lên yếu | tr. 41-42 | bộ chuyển USB-UART TTL 3,3 V |
| UART_RXD / UART_TXD (bản `_db9`) | B27 / H24 | 3.3-V LVTTL | tr. 46 | RS-232 qua ZT3232, đầu DB9 |
| LEDG[7:0], LEDR[7:0] | xem CSV | 2.5 V | tr. 33 | trạng thái |
| HEX0..HEX3 | xem CSV | 2.5 V | tr. 34-35 | hiển thị |

Bảng chân đầy đủ, có số trang: `quartus/constraints/de2i150_pins.csv`. `quartus/scripts/run_quartus.py` chỉ gán chân cho các cổng thật sự có trong top (55 chân). Ý nghĩa từng LED và HEX: chú thích đầu `rtl/standard/de2i150_top.v` và `board_test_plan.md`.
