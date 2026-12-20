# Kế hoạch thử trên board DE2i-150

> Hướng dẫn từng bước cho người chưa biết FPGA (nối dây, nạp, test, quay minh chứng, phiếu kết quả): xem `board/board_test_guide.md` ở thư mục gốc. File này giữ vai trò tóm tắt kế hoạch.

Cập nhật 2026-12-16: board đã chạy thật ngày 2026-12-15 với **file nạp của gói `reference/iris_svm_de2i_150_last_run`** (kết quả ở `result/`, tóm tắt ở `12_board_run_and_refactor.md`). Từ 2026-12-16, RTL của mình dùng **đúng bố trí chân, công tắc, nút, LED, HEX và khung UART** của bản đó (đã chứng minh tương đương bằng mô phỏng lockstep). Kế hoạch dưới đây là để chạy **file nạp của chính mình**: `build/quartus/sof/iris_parallel.sof`, `iris_shared.sof`.

Trạng thái các bước với file nạp của mình: **CHỜ BOARD**. Chỉ ghi kết quả khi chính Phong đã nhìn thấy.

Nguyên tắc với board mượn:
- **Chỉ nạp `.sof` qua JTAG.** Không nạp `.pof`, không gạt SW19 sang PROG, không ghi flash.
- Nạp `.sof` chỉ ghi vào RAM cấu hình của FPGA. Tắt nguồn là board quay về cấu hình gốc.

## 0. Chuẩn bị

| Việc | Cách làm |
|---|---|
| File nạp | `build/quartus/sof/iris_parallel.sof`, `iris_shared.sof` (UART qua GPIO JP3, đúng cách đấu đã dùng ngày 15/12); `iris_parallel_db9.sof`, `iris_shared_db9.sof` (UART qua cổng RS-232 DB9); `board_io_test.sof` (thử I/O). Tạo lại bằng `python quartus/scripts/run_quartus.py` |
| Testbench PASS | `python sim/run_all.py`: 35/35 PASS (`results/verification/results.txt`) |
| Driver USB-Blaster | Lần trước đã dùng được (log `program_*.log`: "USB-Blaster [USB-0]") |
| Bộ chuyển USB-UART TTL 3.3 V | CP210x (lần trước hiện là COM3). Đấu vào JP3: **chân 1 (GPIO[0], G16) nối TXD của bộ chuyển; chân 2 (GPIO[1], F17) nối RXD của bộ chuyển; chân 12 nối GND.** Không nối chân nguồn của bộ chuyển. Chân 11 là 5 V: không cắm. (Manual tr. 41 Hình 3-15, tr. 42 Bảng 3-11) |
| Phần mềm PC | `reference/iris_svm_de2i_150_last_run/OPEN_PC_DEMO_UART.bat` (GUI), hoặc `python board/board_pc_run.py` (dòng lệnh, ghi vào `measurements/`) |

## 1. Nạp `.sof`

1. Cắm nguồn, bật board. **SW19 ở RUN** (manual tr. 28).
2. Cắm cáp USB vào cổng USB Blaster của board.
3. Quartus Programmer → Hardware Setup chọn "USB-Blaster" → Mode **JTAG** → Add File → tick Program/Configure → Start.
4. Hoặc dòng lệnh: `quartus_pgm -m jtag -o "p;build/quartus/sof/iris_parallel.sof"`.
5. Log phải có "Configuration succeeded". Lần trước JTAG ID là 0x028040DD (EP4CGX150DF31).

## 2. Thử I/O (`board_io_test.sof`, tùy chọn)

Mục đích: kiểm tra chân trước khi thử SVM. UART của ảnh này cũng ở GPIO JP3.

| # | Thao tác | Mong đợi |
|---|---|---|
| 2.1 | Nạp xong | LEDG[8] nhấp nháy 1 lần/giây; HEX7-5 đếm hex |
| 2.2 | Gạt SW0 → SW17 | LED đỏ trên mỗi công tắc sáng; HEX4-0 hiện giá trị SW |
| 2.3 | Nhấn KEY0..3 | LEDG[0..3] sáng khi giữ |
| 2.4 | Terminal 115200 8N1, gõ từng phím | Ký tự được gửi lại; LEDG[7] đổi trạng thái mỗi ký tự |

## 3. Chế độ PC (`iris_parallel.sof`)

1. SW4 = 0, SW0 = 0 (chế độ PC; LEDG[5] tắt). Nhấn KEY0 một lần.
2. `python board/board_pc_run.py --list` để tìm cổng COM, rồi
   `python board/board_pc_run.py --port COMx --arch parallel --scope all --repeat 3`
   hoặc mở GUI, chọn Real Board, đúng COM, "Run Full Iris Dataset (150 Samples)".

| # | Mong đợi | Nếu sai | Kết quả |
|---|---|---|---|
| 3.1 | 142/150 đúng, 0 lệch so với mô hình Q4.12, byte latency = 3 | So với lần chạy 15/12 (`board_test/archive/20261215_reference_package/`): giống hệt mới đúng | CHỜ BOARD |
| 3.2 | HEX3..0 = " C-k" với k là lớp của khung cuối; LEDG[2:0] one-hot; LEDR đếm số lần suy luận | | CHỜ BOARD |
| 3.3 | Gửi khung sai checksum (GUI không có; dùng terminal hoặc script): không có trả lời, LEDG[7] sáng; khung đúng tiếp theo tắt LEDG[7] | | CHỜ BOARD |
| 3.4 | Thời gian khứ hồi: trung vị khoảng 1,8-2 ms như lần trước | Chỉ ghi số đo thật | CHỜ BOARD |

## 4. Chế độ độc lập (không cần PC)

SW4 = 0, SW0 = 1 (LEDG[5] sáng). SW[3:1] chọn mẫu 0..7, nhấn KEY1.

| SW[3:1] | Mẫu Iris | Lớp thật | Mạch phải hiện (HEX3..0) |
|---|---|---|---|
| 0 | #38 | 0 | " C-0" |
| 1 | #42 | 0 | " C-0" |
| 2 | #22 | 0 | " C-0" |
| 3 | #57 | 1 | " C-1" |
| 4 | #93 | 1 | " C-1" |
| 5 | #56 | 1 | " C-2" (mô hình đoán sai mẫu này: đúng như mong đợi) |
| 6 | #127 | 2 | " C-2" |
| 7 | #147 | 2 | " C-2" |

Kết quả: CHỜ BOARD (lần chạy 15/12 không thao tác SW/KEY).

## 5. Tự kiểm tra (BIST)

| # | Thao tác | Mong đợi | Kết quả |
|---|---|---|---|
| 5.1 | SW4 = 1, SW5 = 0, nhấn KEY1 | LEDG[2] sáng trong lúc chạy; sau đó HEX = "P142", LEDR = 150, LEDG[0] sáng | CHỜ BOARD |
| 5.2 | Giữ SW4 = 1, gạt SW3 = 1 | HEX = "L-03" (parallel) hoặc "L-06" (shared) | CHỜ BOARD |
| 5.3 | SW3 = 0, SW5 = 1, nhấn KEY1 | HEX = "P027", LEDR = 30, LEDG[6] sáng | CHỜ BOARD |
| 5.4 | Nếu thấy "E..." thay cho "P..." | Có câu trả lời khác mô hình số nguyên: ghi lại, chạy lại `tb_de2i150_top` | |

Nếu có dịp chạy lại, chụp ảnh HEX ở 5.1 và 5.2 (báo cáo hiện không có ảnh board, xem `report/project_report/known_gaps.md`).

## 6. Mạch shared (`iris_shared.sof`)

Lặp lại mục 3-5. Khác biệt: LEDG[4] sáng, byte latency = 6, HEX ở 5.2 = "L-06". Mọi nhãn phải giống hệt parallel.

## 7. Khi board sai mà mô phỏng đúng

1. Kiểm tra dây: TXD/RXD của bộ chuyển có bị đảo không; GND đã nối chưa; đúng file `.sof` (GPIO hay DB9) chưa.
2. Chạy lại bước 2 (I/O).
3. Kiểm tra `.sof` đúng phiên bản: ngày giờ và `quartus/<project>/output_files/*.flow.rpt`.
4. Chạy lại tình huống trong `tb_de2i150_top.v` hoặc `tb_pc_link.v`.

## 8. Ghi nhận

Mỗi bước: ngày, ai nhìn thấy, ảnh chụp board, "đúng như mong đợi" hoặc mô tả khác biệt. Không ghi ĐẠT nếu chưa tận mắt thấy. Sau đó cập nhật mục 7.5 của báo cáo (`report/project_report/build_report.py`).
