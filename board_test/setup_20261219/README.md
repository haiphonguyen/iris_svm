# Chuẩn bị board ngày 19/12/2026 (dùng chung cho cả hai bản)

| File | Nội dung |
|---|---|
| `wiring/` | Ảnh chụp dây USB-UART CP2102 cắm vào JP3 (`b2_*`, `jp3_*`); trang manual 41–42 (bảng chân GPIO) |
| `uart_echo_test.txt` | Thử gửi-nhận lại qua UART: 264/264 byte khớp |
| `gnd_check.txt` | Ảnh `gpio_scan` (`rtl/board_tools/gpio_scan.v`): không chân dữ liệu JP3 nào bị kéo xuống 0 V |
| `pin_finding_sw3/` | Dò chân thật của `SW3`: manual (`man_sw.png`, tr. 32) ghi `W15`; ảnh `pin_finder` (`rtl/board_tools/pin_finder.v`) đọc 405 chân, chỉ `C2` đổi mức theo nhịp gạt `SW3` (`pin_finder_run.txt`, danh sách chân `pins.txt`). `de2i150_pins_before_fix.csv` là bảng chân trước khi sửa. Bảng hiện hành: `quartus/constraints/de2i150_pins.csv` |

Lưu ý: khi sắp xếp lại thư mục ngày 20/12, `gnd_check.txt` bị công cụ thay đường dẫn sửa nhầm; nội dung chữ đã được đưa về như cũ nhưng không còn giống từng byte với bản gốc.

Công cụ chạy lại: `board/diagnostics/gpio_scan_check.py`, `board/diagnostics/pin_finder.py`.
