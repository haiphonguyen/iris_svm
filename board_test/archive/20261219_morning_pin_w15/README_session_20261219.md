> Ghi chú 20/12/2026: README này viết trước khi sắp xếp lại thư mục; các tên `01_…`–`09_…` bên dưới nay nằm ở `board_test/setup_20261219/`, `measurements/`, `bitstreams/`, `fpga_reports/` của thư mục này và ở `results/`. Xem `board_test/archive/README.md`.

# Buổi thử board DE2i-150 – 19/12/2026

Thư mục này gom mọi thứ làm với board trong ngày 19/12/2026. Tất cả là **bản sao**: file gốc vẫn nằm nguyên chỗ cũ trong dự án, vì các script còn đọc và ghi theo đường dẫn cũ. Chưa lọc, chưa sắp xếp lại.

## 1. Diễn biến trong ngày

| # | Việc | Kết quả | Thư mục |
|---|---|---|---|
| 1 | Cắm dây UART vào JP3 (CP2102 = COM8), cài driver USB-Blaster và CP210x, cài Quartus Programmer 25.1std | Nhận board, JTAG ID `0x028040DD` | `01_bringup_wiring/` |
| 2 | Thử gửi-nhận lại (echo) qua UART | 264/264 byte khớp | `01_bringup_wiring/uart_echo_test.txt` |
| 3 | Kiểm tra GND bằng mạch quét `gpio_scan` | Không chân dữ liệu nào bị kéo xuống 0 V | `01_bringup_wiring/gnd_check.txt` |
| 4 | Nạp `board_io_test.sof` | Nạp thành công (log trong `03_measurements/program/`) | `03_measurements/program/` |
| 5 | Đo đầy đủ core **parallel**, rồi core **shared**, qua UART, có quay video | Cả hai PASS, 0 khác mô hình | `03_measurements/` |
| 6 | Đo metric hệ thống (RTT, 4 cách đọc cổng, thông lượng theo số yêu cầu chồng) | RTT trung vị khoảng 2,0 ms; 1148 mẫu/s | `03_measurements/*/link.json` |
| 7 | Phân tích hiệu năng: độ rộng bit, timing, công suất, MTBF (từ Quartus, không phải board) | 12 hình | `04_analysis/` |
| 8 | Báo cáo đo tiếng Anh | 10 trang, 9 hình, 9 bảng | `05_report/` |
| 9 | Phong tự thử trên board: BIST (`SW4` = 1, bấm `KEY1`) | **HEX hiện `P142`** (Phong xác nhận) | – |
| 10 | Phong gạt `SW3` để xem latency | **Không chuyển sang `L-03`, vẫn ở `P142`** | – |
| 11 | Phong thử chế độ độc lập: `SW0` = 1, `SW3 SW2 SW1` = `1 0 0`, bấm `KEY1` | **HEX hiện ` C-0`** (lẽ ra ` C-1`): FPGA không đọc được `SW3` | – |
| 12 | Nạp ảnh dò chân `pin_finder` (405 chân), Phong gạt `SW3` và `SW0` | **`SW3` nối vào `PIN_C2`, không phải `PIN_W15`** như manual ghi | `02_pin_finding_sw3/` |

Board đang chạy `pin_finder.sof` tại thời điểm kết thúc buổi.

## 2. Số liệu chính (đo trên board)

| Phép đo | Parallel | Shared |
|---|---|---|
| 30 mẫu test | 27/30 (90,0 %), 0 khác mô hình | giống parallel |
| 150 mẫu × 10 lần | 142/150 (94,67 %) ở cả 10 lần | giống parallel |
| Ma trận nhầm lẫn 150 mẫu | [[50,0,0],[0,45,5],[0,3,47]] | giống hệt |
| 500 vector góc và ngẫu nhiên | 0 khác mô hình | 0 khác mô hình |
| Latency do chip tự đo | 3 chu kỳ = 60 ns (2070/2070 lần) | 6 chu kỳ = 120 ns (2070/2070 lần) |
| RTT min / trung vị / p99 / max (ms) | 1,597 / 1,995 / 2,282 / 2,997 | 1,640 / 1,996 / 2,897 / 3,800 |
| Thông lượng, gửi từng yêu cầu | 499 mẫu/s | 499 mẫu/s |
| Thông lượng, gửi chồng ≥ 3 yêu cầu | 1148 mẫu/s (99,6 % giới hạn UART 1152) | 1148 mẫu/s |
| Khung lỗi (sai checksum / thiếu byte / rác) | 0 trả lời; khung kế tiếp đúng 40/40 | giống hệt |
| BIST 150 mẫu trên HEX | `P142` (Phong nhìn thấy) | chưa thử |

Chi tiết và cách chạy lại: `03_measurements/ket_qua_do.md`.

## 3. Lỗi phát hiện: chân `SW[3]` trong manual ghi sai

- Manual DE2i-150 (bản 4/2016), trang 32, bảng 3-2 ghi `SW[3]` = `PIN_W15`. Gói tham khảo cũ cũng dùng `W15`.
- `W15` nằm ở bank 3A, cạnh dưới chip. 17 công tắc còn lại đều ở bank 5/6, cạnh phải. Điều này rất bất thường.
- Kết quả dò chân (`02_pin_finding_sw3/pin_finder_run.txt`), 903 báo cáo trong 90 giây:
  - `C2` đổi mức 9 lần, đúng lúc Phong gạt `SW3` (giây 15,3–28,7);
  - `V28` (= `SW[0]`, dùng làm đối chứng) đổi mức 3 lần, đúng lúc Phong gạt `SW0` (giây 30,6–33,0);
  - `W15` không đổi lần nào.
  - Các chân bank 7 đổi liên tục (`E22`, `G17`, `K17`…) là tín hiệu của linh kiện khác trên board, không liên quan.
- Hệ quả cho các ảnh đã build bằng `W15`:
  - BIST không hiện được latency `L-03`/`L-06`;
  - chế độ độc lập chỉ chọn được mẫu 0–3.
  - Chế độ PC qua UART **không bị ảnh hưởng**, nên mọi số đo ở mục 2 vẫn đúng.
- Cách sửa (chưa làm): đổi `SW[3]` thành `C2` trong `quartus/de2i150_pins.csv`, build lại và nạp lại.

## 4. Thư mục

| Thư mục | Nội dung |
|---|---|
| `01_bringup_wiring/` | Ảnh chụp dây cắm JP3 (`b2_*`, `jp3_*`); ảnh trang manual 41–42 (bảng chân GPIO); kết quả echo và GND; mạch `gpio_scan` kèm testbench và script; bảng chân `de2i150_pins.csv` lúc đó |
| `02_pin_finding_sw3/` | Ảnh bảng chân công tắc trong manual; mạch `pin_finder.v`, testbench, script, `.qsf` và danh sách 405 chân được dò; kết quả dò |
| `03_measurements/` | Bản sao `measurements/board_20261219/`: log nạp, kết quả đo hai core (`results.json`, `samples.csv`, `console.txt`, `link.json`), 9 hình, ảnh mô phỏng, 7 video minh chứng, `summary.json`, `ket_qua_do.md` |
| `04_analysis/` | 12 hình metric hiệu năng (`figures/00…11`); json số liệu (metric tổng, link, công suất/MTBF, khám phá độ rộng bit); chi tiết timing |
| `05_report/` | `board_measurement_report.docx` (tiếng Anh) và script dựng |
| `06_guides_notes/` | `board-test-guide.md`, `13_performance_metrics.md`, `board_test_plan.md` |
| `07_bitstreams/` | Các file `.sof` đã nạp hôm nay kèm `sha256.txt` |
| `08_scripts/` | Các script đo, vẽ hình, phân tích; macro waveform; script quay màn hình (`record_run.py`) và script các bước board (`board_step.ps1`) lấy từ thư mục tạm |
| `09_quartus_reports/` | Báo cáo Quartus (map, fit, sta, pow, pin, metastability) của `iris_parallel`, `iris_shared`, `gpio_scan`, `pin_finder`, `mtbf_parallel` |

## 5. Lưu ý

- Script trong `08_scripts/`, `01_…` và `02_…` là bản lưu. Muốn chạy lại thì chạy bản gốc trong `scripts/` ở thư mục gốc dự án, vì đường dẫn bên trong tính từ đó.
- Checksum Quartus của các file nạp: `iris_parallel` `0x00870019`, `iris_shared` `0x007D554B`, `board_io_test` `0x0074DDE8`, `gpio_scan` `0x00747464`, `pin_finder` `0x007E869F`.
- Công suất trong `04_analysis/` là **ước lượng của Quartus**, chưa đo trên board.
- Mục 7 trong bảng diễn biến và các hình `01`–`07`, `09`, `10` trong `04_analysis/figures/` lấy từ Quartus và mô phỏng, không phải đo trên board.
