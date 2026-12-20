# Kiểm chứng (verification)

Yêu cầu 5 của thầy: module con nào cũng có testbench tự kiểm tra, cộng với testbench top. Phong phải chạy lại được trên máy mình, biết sửa tham số và thêm ca kiểm thử.

## 1. Cách tổ chức

- Mỗi testbench là một file `tb/tb_<module>.v`, include `tb/tb_util.vh` (L6.33). File này cung cấp task `check(got, expected, "tên")` để đếm số kiểm tra và số lỗi, và task `report("tên")` để in **một dòng**:
  `PASS: tb_xxx <n> checks, 0 errors` hoặc `FAIL: tb_xxx <n> checks, <e> errors`. Khi có lỗi, 20 lỗi đầu tiên được in kèm thời điểm, giá trị nhận được và giá trị mong đợi.
- Giá trị mong đợi luôn tính theo **cách khác** với RTL (mô hình độc lập). Nếu dùng cùng một biểu thức với RTL thì lỗi trong biểu thức đó sẽ không bao giờ lộ ra.
- `sim/run_all.py` biên dịch và chạy từng testbench trong một thư viện riêng (`build/sim/lib/<tên>`), ghi log vào `results/verification/logs/<tên>.log`, tổng kết vào `results/verification/results.txt`, và sinh `sim/do/standard/<tên>.do` để mở bằng giao diện đồ họa.

## 2. Kết quả (ModelSim Intel Starter 2020.1, chạy ngày 2026-12-15)

Nguyên văn `results/verification/results.txt` (mỗi dòng là một lần chạy):

| Test | Testbench | Yêu cầu | Số kiểm tra | Lỗi | Ghi chú |
|---|---|---|---|---|---|
| mul_unit_w16 | tb_mul_unit | FR-03 | 2039 | 0 | 25 cặp góc + 2000 ngẫu nhiên, hold, reset |
| mul_unit_w4_exhaustive | tb_mul_unit (DATA_W=4) | FR-03 | 270 | 0 | **mọi** cặp 4 bit (256 cặp) |
| adder_tree4 | tb_adder_tree4 | FR-03 | 4026 | 0 | trường hợp tràn xấu nhất, 2000 ngẫu nhiên |
| argmax3 | tb_argmax3 | FR-04, FR-05, FR-07 | 11059 | 0 | mọi kiểu hòa, số âm, 2200 ngẫu nhiên |
| coef_rom_q4_4 / q4_8 / q4_12 | tb_coef_rom | FR-02, FR-09 | 21 mỗi định dạng | 0 | so với file do script sinh |
| controller_overlap0 / 1 | tb_controller | FR-06, FR-08, NFR-03 | 1392 mỗi bản | 0 | mô hình chu kỳ, đo II |
| core_parallel_q4_4 / q4_8 / q4_12 | tb_iris_core | FR-01..09, NFR-01, NFR-02 | 2245 mỗi định dạng | 0 | 558 kết quả, latency 3, II 1 |
| core_shared_q4_4 / q4_8 / q4_12 | tb_iris_core | FR-01..09, NFR-01, NFR-03 | 2249 mỗi định dạng | 0 | 559 kết quả, latency 6, II 3 |
| core_shared_overlap0_q4_12 | tb_iris_core | NFR-03 | 2253 | 0 | latency 6, II 4 |
| sync_2ff | tb_sync_2ff | NFR-06 | 302 | 0 | |
| reset_sync | tb_reset_sync | NFR-06 | 81 | 0 | nhả reset ở 20 thời điểm khác nhau |
| key_press | tb_key_press | FR-11 | 35 | 0 | nhấn 1 chu kỳ đến 200 chu kỳ |
| uart_tx | tb_uart_tx | FR-12 | 147615 | 0 | kiểm tra **từng chu kỳ** của đường truyền ở 115200 baud |
| uart_rx | tb_uart_rx | FR-12, FR-13, NFR-11 | 73 | 0 | lệch baud ±3 %, gai nhiễu, lỗi stop bit, break, reset |
| frame_parser | tb_frame_parser | FR-12, FR-13 | 97 | 0 | checksum sai, rác, timeout, payload chứa 0xAA |
| resp_sender | tb_resp_sender | FR-12 | 346 | 0 | qua uart_tx thật, giải mã đường truyền |
| hex7seg | tb_hex7seg | FR-11 | 32 | 0 | mã mong đợi dựng từ **tên đoạn** |
| demo_rom | tb_demo_rom | FR-11 | 212 | 0 | |
| infer_ctrl | tb_infer_ctrl | FR-06, FR-11, FR-12, FR-14 | 56 | 0 | core giả có latency tùy chỉnh |
| top_parallel / top_shared | tb_de2i150_top | FR-10..14 | 1593 mỗi bản | 0 | 30 mẫu demo + 166 khung PC qua chân board |
| board_io_test | tb_board_io_test | sẵn sàng board, mục 4 | 66 | 0 | |
| **Tổng** | | | | | **29 lần chạy, 29 PASS, 0 FAIL** |

Đủ các loại ca mà CLAUDE.md yêu cầu: ca thường, số âm, biên (min, max, -1, 0), reset giữa chừng, các mẫu liên tiếp, hòa điểm. Mỗi loại có ở các testbench liên quan.

## 3. Core: `tb_iris_core` làm gì

Một testbench dùng cho **cả hai kiến trúc và cả 3 định dạng**, chọn bằng tham số (`ARCH`, `OVERLAP`, `DATA_W`, `EXP_LAT`, `EXP_II`) và file vector (`+VEC=`).

1. Đọc `tb/vectors/standard/vectors_<fmt>.mem` bằng `$fopen`/`$fscanf` (L6.17). File có 250 dòng: 150 mẫu Iris, 16 vector biên (toàn 0, toàn max, toàn min, xen kẽ...) và 84 vector ngẫu nhiên. Mỗi dòng gồm x0..x3, 3 điểm số đúng và nhãn đúng, do `model/standard/gen_data.py` tính bằng số nguyên Python.
2. **Scoreboard:** tại mỗi cạnh clock, nếu `valid_in && ready_in` thì đẩy chỉ số mẫu và số thứ tự chu kỳ vào hàng đợi. Nếu `valid_out` thì lấy phần tử đầu hàng ra, so cả 3 điểm số và nhãn, rồi tính latency.
3. Các bài thử:
   - T1 reset: không có valid_out, `ready_in = 0`;
   - T2 `valid_in` luôn bằng 1: 250 mẫu nối nhau. Kiểm tra latency min = max = EXP_LAT, II min = max = EXP_II;
   - T3 `valid_in` ngẫu nhiên: khi đã bật thì giữ đến khi được nhận (đúng quy tắc handshake);
   - T4 reset giữa dòng dữ liệu: không có kết quả nào lọt ra sau reset;
   - T5 chạy tiếp 20 mẫu: mạch phục hồi;
   - T6 không có đầu vào thì không có đầu ra.

Quy ước thời gian để không bị tranh chấp (race): testbench **đổi đầu vào ở cạnh xuống** của clock và **lấy mẫu ở cạnh lên**, trước khi các thanh ghi cập nhật.

## 4. Thử lỗi cố ý (testbench có bắt được lỗi không)

`python sim/run_mutation.py` chép dự án sang thư mục tạm, sửa sai **một dòng** RTL, chạy testbench tương ứng và yêu cầu kết quả FAIL. File thật không bị sửa. Kết quả đầy đủ: `results/verification/mutation_results.txt`.

| Lỗi cố ý | Module | Testbench bắt được |
|---|---|---|
| trọng số khai báo unsigned | mul_unit | tb_mul_unit |
| bỏ enable | mul_unit | tb_mul_unit |
| mở rộng bằng 0 thay vì mở rộng dấu | adder_tree4 | tb_adder_tree4 |
| quên bias | adder_tree4 | tb_adder_tree4 |
| `>=` thành `>` (sai quy tắc hòa) | argmax3 | tb_argmax3 |
| so sánh unsigned | argmax3 | tb_argmax3 |
| đổi chỗ hệ số giữa hai lớp | coef_rom | tb_coef_rom |
| đảo logic OVERLAP; MUL1 chọn nhầm lớp | controller | tb_controller |
| valid đi trước dữ liệu một tầng; nhầm đặc trưng | parallel, class_score | tb_iris_core |
| ghi nhầm thanh ghi điểm; bias lệch một chu kỳ; mất chồng lấn (II 4) | shared | tb_iris_core |
| chỉ 1 FF đồng bộ; nhả reset sau 1 cạnh | sync_2ff, reset_sync | tb tương ứng |
| xung theo mức thay vì theo cạnh | key_press | tb_key_press |
| gửi sai đầu khung; thiếu stop bit | uart_tx | tb_uart_tx |
| lấy mẫu ở mép bit; bắt đầu theo mức; bỏ qua stop bit | uart_rx | tb_uart_rx |
| bỏ checksum; bỏ timeout; sai thứ tự byte | frame_parser | tb_frame_parser |
| sai byte checksum trả lời | resp_sender | tb_resp_sender |
| latency thiếu 1; bỏ qua sender bận | infer_ctrl | tb_infer_ctrl |
| gửi trả lời sớm 1 chu kỳ (lỗi thật đã gặp) | infer_ctrl | tb_de2i150_top |
| bảng 7 đoạn theo thứ tự bit của L5.28 | hex7seg | tb_hex7seg |
| ô trống báo hợp lệ | demo_rom | tb_demo_rom |
| demo đưa nhầm đặc trưng (lỗi mà testbench của gói AI bỏ sót); KEY chạy cả ở chế độ PC; hiện kết quả cũ | de2i150_top | tb_de2i150_top |
| LED lệch một vị trí | board_io_test | tb_board_io_test |

Lần chạy đầu có **2 lỗi lọt**, đã xử lý:
1. `rx_level_start`: testbench chưa có ca break (đường truyền ở 0 lâu). Đã thêm ca này, giờ bắt được.
2. `ctrl_send_too_early`: lỗi cố ý ban đầu tương đương logic với mã đúng (không phải lỗi thật). Đã thay bằng một bản tái hiện đúng lỗi gốc, giờ bắt được.

Bài học để trình bày: lỗi thử cố ý cũng có thể viết sai. Một lỗi "lọt" phải được phân tích, không tự động coi là testbench yếu.

## 5. Tự chạy lại

Từ thư mục dự án:
```
python sim/run_all.py                  # tất cả
python sim/run_all.py uart             # các test có chữ 'uart'
python sim/run_all.py --list           # danh sách tên
python sim/run_mutation.py argmax      # chỉ các lỗi cố ý có chữ 'argmax'
```
Mở giao diện đồ họa và xem dạng sóng (ModelSim hoặc Questa):
```
vsim -do sim/do/core_shared_q4_12.do
```
File `.do` tạo thư viện, biên dịch, chạy với tham số đúng, thêm toàn bộ tín hiệu vào cửa sổ Wave, chạy đến hết và phóng to cho vừa màn hình. Trong cửa sổ Transcript, dòng cuối là `PASS:` hoặc `FAIL:`.

Không dùng Python, chạy tay trong ModelSim (ví dụ argmax3):
```
vlib build/sim/lib/argmax3
vlog -work build/sim/lib/argmax3 +incdir+tb rtl/standard/argmax3.v tb/standard/tb_argmax3.v
vsim -c -lib build/sim/lib/argmax3 tb_argmax3 -do "run -all; quit -f"
```

## 6. Sửa tham số và thêm ca kiểm thử

**Đổi tham số khi chạy** (không sửa file): thêm `-G<TÊN>=<giá trị>` vào lệnh vsim. Ví dụ:
- `-GDATA_W=6` cho `tb_mul_unit` thì thử **mọi** cặp 6 bit (4096 cặp);
- `-GOVERLAP=0 -GEXP_II=4` cho `tb_iris_core`;
- `-GN_RAND=10000` cho `tb_argmax3` để chạy nhiều ca ngẫu nhiên hơn.

Muốn thêm một cấu hình cố định: thêm một dòng `T(...)` vào danh sách `TESTS` trong `sim/run_all.py`.

**Thêm một ca có chủ đích**: gọi task `apply(...)` trong testbench. Ví dụ, thêm ca hòa âm vào `tb_argmax3.v` (sau dòng `apply(-9, -5, -5);`):
```verilog
apply(-7, -7, -7);    // ba điểm âm bằng nhau -> lớp 0
```
Task tự tính kết quả đúng bằng hàm `ref_argmax` và tự kiểm tra.

**Thêm vector cho core**: sửa `N_RANDOM` hoặc thêm vector trong `model/standard/gen_data.py`, chạy lại script, rồi đổi `NVEC` trong `tb_iris_core.v` (hoặc chạy với `-GNVEC=<số dòng>`).

## 7. Kiểm chứng mức hệ thống (phần trước đây của Khang)

| Bài kiểm tra | Lệnh | Kết quả | File |
|---|---|---|---|
| Chương trình PC của gói nói chuyện với RTL (dùng đúng hàm mã hóa và giải mã khung của nó) | `python sim/cosim_pc_demo.py` | PASS: 154 khung × 2 kiến trúc, 0 lệch, latency 3 và 6 | `results/verification/cosim_pc_demo.txt` |
| Audit phần mềm của gói (dữ liệu, chia tập, tái tạo hệ số, các hàm của chương trình PC) | `reference\week2\.venv\Scripts\python.exe -I model\standard\check_reference_ml.py` | 45/45 hệ số tái tạo đúng; 0 khác biệt trên 20 150 đầu vào | `results/model/standard/reference_ml_audit.txt` |
| Tái tạo từ đầu trong thư mục trống (sinh dữ liệu, 29 testbench, Quartus 2 project board) | `python sim/check_reproducible.py` | PASS: file sinh ra giống từng byte; 29/29 testbench, `results.txt` y hệt; iris_parallel và iris_shared cho cùng LE, thanh ghi, bộ nhân, Fmax, slack | `results/verification/reproducibility.txt` |
| Ký duyệt timing | `quartus_sta -t ../timing_paths.tcl <project>` | 0 đường chưa ràng buộc, slack dương ở mọi corner | `06_results.md` mục 1.1 |
| Đo trên board từ phía PC | `python board/board_pc_run.py --port COMx ...` | **CHỜ BOARD** (đã thử bằng `--mock`) | `measurements/` |

## 8. Giới hạn của kiểm chứng hiện tại

- Mô phỏng ở mức RTL, chưa mô phỏng sau tổng hợp (gate-level). Timing được kiểm bằng Timing Analyzer (`06_results.md`).
- UART ở testbench top chạy nhanh (16 chu kỳ/bit). Tốc độ 115200 thật được thử riêng ở `tb_uart_rx` và `tb_uart_tx`.
- Vector mong đợi đến từ mô hình số nguyên của mình, kiểm chéo với file của gói tham khảo (khớp 166/166). Khi Vũ có mô hình chính thức, phải so thêm một lần với file của Vũ.
- Testbench top `tb_de2i150_top.v` là bản chính thức (Phong kiêm phần của Khang). Thêm bài co-simulation với chương trình PC thật: `sim/cosim_pc_demo.py` + `tb/standard/tb_pc_link.v` (`10_reference_software_audit.md`, mục 4).
