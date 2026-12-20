# Kết quả đo trên board DE2i-150 – 19/12/2026

Người chạy: Claude, điều khiển từ máy của Phong. Board nối qua cáp USB-Blaster và module CP2102 (COM8).
Mã nguồn đo là **bản code mới** (`rtl/`). File nạp: `quartus/sof/iris_parallel.sof` (checksum `0x00870019`) và `iris_shared.sof` (`0x007D554B`). Cả hai được build bằng Quartus 20.1.1 và nạp bằng Quartus Prime Programmer 25.1std.

Báo cáo tiếng Anh đầy đủ (khách quan, không ký hiệu nội bộ, không trỏ tài liệu local): `report/board_measurement_report.docx`. Dựng lại bằng `python report/build_measurement_report.py`.

## 1. Kết luận

Cả hai kiến trúc **đạt mọi tiêu chí, 0 lỗi**. Mỗi core có 2220 câu trả lời hợp lệ, tất cả trùng khớp mô hình số nguyên Q4.12. Latency luôn đúng 3 chu kỳ (parallel) và 6 chu kỳ (shared). Mọi khung lỗi đều bị bỏ qua, và khung hợp lệ ngay sau đó luôn được trả lời đúng.

## 2. Bảng kết quả

| Phép đo | Parallel | Shared |
|---|---|---|
| 30 mẫu test | 27/30, 0 khác mô hình | 27/30, 0 khác mô hình |
| 150 mẫu × 10 lần (1500 yêu cầu) | 142/150 ở cả 10 lần, 0 khác, 0 mất, 0 sai latency | giống parallel |
| Ma trận nhầm lẫn 150 mẫu | [[50,0,0],[0,45,5],[0,3,47]] | giống hệt |
| 500 vector góc và ngẫu nhiên, toàn dải int16 | 0 khác mô hình (155/202/143 cho lớp 0/1/2) | giống hệt |
| Latency do chip đo | 3 chu kỳ = 60 ns ở 2070/2070 câu | 6 chu kỳ = 120 ns ở 2070/2070 câu |
| RTT min / trung vị / TB / p95 / p99 / max (ms), 1500 yêu cầu, đọc cổng đúng cách | 1,597 / 1,995 / 2,001 / 2,149 / 2,282 / 2,997 | 1,640 / 1,996 / 2,016 / 2,184 / 2,897 / 3,800 |
| Số yêu cầu có RTT > 10 ms | 0 | 0 |
| Thông lượng gửi từng yêu cầu | 499 mẫu/s | 499 mẫu/s |
| Thông lượng khi gửi chồng từ 3 yêu cầu | 1148 mẫu/s (99,6 % giới hạn) | 1148 mẫu/s |
| Gửi dồn 150 khung | 150/150 câu trả lời đúng | 150/150 câu trả lời đúng |
| Giới hạn đường UART (115200 baud) | 1152 mẫu/s | 1152 mẫu/s |
| Khung sai checksum / khung thiếu / byte rác | 20/10/10 lần: 0 trả lời, khung sau đúng 40/40 | giống hệt |

Kiểm tra dây trước khi đo:
- Thử gửi-nhận lại (echo): 264/264 byte khớp.
- Quét 35 chân `JP3` trong 31 báo cáo: không chân dữ liệu nào bị kéo xuống 0 V, tức dây GND không nằm ở chân dữ liệu.

Nhận xét về RTT:
- RTT trung vị khoảng 2,0 ms ở cả hai core. Trong đó 1,215 ms là thời gian truyền 14 byte trên dây; khoảng 0,8 ms còn lại là của module USB-UART và Windows.
- Hai core chỉ chênh 0,001 ms ở trung vị, vì latency của core (60/120 ns) nhỏ hơn RTT hàng chục nghìn lần.
- **Sửa sai so với bản trước:** con số 3,8 ms và các lần chậm khoảng 55 ms trong lần đo đầu là do script đọc cổng COM sai cách:
  - `flush()` gây ra các lần chậm khoảng 50 ms;
  - gán lại `timeout` mỗi lần cộng thêm 1,5–2,7 ms.

  `scripts/board_measure.py` đã được sửa. Số RTT và thông lượng trong báo cáo giờ lấy từ `scripts/board_link_metrics.py`; dữ liệu nằm ở `<core>/link.json`. Phép so sánh bốn cách đọc cổng có trong báo cáo (Bảng 6, Hình 8).
- Lần chạy 15/12 trên một máy khác cũng có RTT trung vị khoảng 1,8–2,0 ms. Báo cáo tiếng Anh không nhắc đến lần chạy này.

## 3. Chưa làm (cần người thao tác trên board)

- **Chế độ độc lập** (bước E trong `board-test-guide.md`) và **BIST** (bước F): cần gạt `SW0–SW5` và bấm `KEY1`, quay bằng điện thoại. Lần này chưa làm.
- **Giao diện PC** (bước G2): cần bấm nút trong giao diện. Đã thay bằng script đo đầy đủ hơn (`scripts/board_measure.py`).
- Không đo công suất thật. Số công suất trong báo cáo là ước lượng của Quartus.
- Board hiện đang chạy **`iris_parallel.sof`** (nạp lại lúc 15:10 để đo metric hệ thống; log `program/program_parallel_link.log`).

## 4. File

| File / thư mục | Nội dung |
|---|---|
| `program/program_*.log` | Log nạp (UTF-16): board_io_test, parallel, shared |
| `uart_echo_test.txt`, `gnd_check.txt` | Kiểm tra dây UART và GND |
| `parallel/`, `shared/` | `results.json`, `samples.csv`, `console.txt` (độ chính xác, latency, xử lý lỗi; script `board_measure.py`) và `link.json` (RTT, cách đọc cổng, thông lượng; script `board_link_metrics.py`) |
| `summary.json` | Số liệu tổng hợp dùng cho hình và báo cáo |
| `figures/` | 7 đồ thị (ma trận nhầm lẫn, latency, phân bố RTT, RTT theo thời gian, ảnh hưởng của cách đọc cổng, ngân sách thời gian, thông lượng theo số yêu cầu chồng) và 2 ảnh waveform đã cắt |
| `sim/` | Ảnh Wave toàn màn hình và transcript mô phỏng của hai core |
| `videos/` | 6 video, liệt kê ở bảng dưới |

| Video | Nội dung | Thời lượng |
|---|---|---|
| `v01_sim_waveform_parallel.mp4` | Mô phỏng toàn bộ thiết kế board, phóng vào một khung UART, hai con trỏ cách 60 ns | 31 s |
| `v01_sim_waveform_shared.mp4` | Như trên, core shared, 120 ns | 31 s |
| `v02_program_parallel.mp4` | SHA-256 của file, lệnh nạp, checksum `0x00870019`, JTAG ID, Configuration succeeded | 15 s |
| `v03_measure_parallel.mp4` | Toàn bộ phép đo core parallel, kết thúc bằng `RESULT: PASS (0 problems)` | 22 s |
| `v04_program_shared.mp4` | Nạp core shared, checksum `0x007D554B` | 15 s |
| `v05_measure_shared.mp4` | Toàn bộ phép đo core shared, `PASS` | 23 s |
| `v06_link_parallel.mp4` | Đo RTT, bốn cách đọc cổng và thông lượng theo số yêu cầu chồng của core parallel (0 câu trả lời sai) | 23 s |

Video chỉ ghi vùng cửa sổ đang làm việc, được phóng to toàn màn hình, nên không lọt các cửa sổ khác.

## 5. Chạy lại

```powershell
# nạp (Programmer 25.1std)
& "C:\altera_lite\25.1std\qprogrammer\bin64\quartus_pgm.exe" -c "USB-Blaster [USB-0]" -m JTAG -o "p;quartus\sof\iris_parallel.sof@1"
# đo (board ở chế độ PC: SW4 = 0, SW0 = 0)
python scripts\board_measure.py --port COM8 --arch parallel --out measurements\board_YYYYMMDD\parallel
# (nạp iris_shared.sof, rồi --arch shared --out ...\shared)
python scripts\plot_board_results.py measurements\board_YYYYMMDD
python report\build_measurement_report.py measurements\board_YYYYMMDD
```
