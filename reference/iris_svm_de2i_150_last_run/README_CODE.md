# Iris SVM DE2i-150 — code của lần chạy cuối 15/12/2026

Mã GUI trong gói khớp SHA256 được lưu ở lần chạy cuối. Cỡ chữ Tkinter đã được sửa thành số nguyên 10. Hai SOF GPIO-UART khớp SHA256 được ghi trong các bài kiểm thử Parallel/Shared4 của phiên đó.

Gói gồm RTL, hệ số/ROM, dữ liệu Iris và split, GUI Python cùng pyserial nhúng, cấu hình Quartus, các SOF, testbench và macro Questa. File PACKAGE_MANIFEST_SHA256.json chứa mã kiểm tra từng file nguồn trong gói.

## Chạy GUI trên board

1. Giải nén vào đường dẫn không dấu, không khoảng trắng, ví dụ C:\iris_svm_de2i_150_last_run.
2. Nạp một trong hai file quartus/output_files/board_de2i_150_gpio_uart_parallel_q4_12.sof hoặc board_de2i_150_gpio_uart_shared4_q4_12.sof bằng USB-Blaster, JTAG.
3. UART TTL 3.3 V: TXD của adapter -> JP3 pin 1 (GPIO[0], G16); RXD của adapter <- JP3 pin 2 (GPIO[1], F17); GND -> JP3 pin 12. Không nối chân cấp nguồn của adapter vào board. Chỉ dùng file trong if_using_db9_rs232 nếu kết nối đúng cổng RS232 DB9.
4. SW[4]=0, SW[0]=0; nhấn KEY[0] reset. Chạy OPEN_PC_DEMO_UART.bat, chọn Real Board và đúng COM. Cần Python 3 có Tkinter. Chọn Run Full Iris Dataset (150 Samples).

## Mô phỏng và waveform phóng lớn

Cần Quartus Prime Lite và Questa có hỗ trợ Cyclone IV GX. Phiên trước dùng Quartus 25.1std / Questa 2025.2. Mở Questa ở thư mục gốc đã giải nén, rồi chạy Tcl:

```tcl
do verification_20261215_run2/SHOW_FOCUSED_WAVEFORM.do
```

Macro chạy top Parallel và chọn đoạn waveform 89600–90200 ns với hai mốc 89810 ns / 89870 ns. Phóng lớn cửa sổ Wave để thấy đủ dải. Có thể áp dụng lại cách hiển thị trên mô phỏng đang mở:

```tcl
do verification_20261215_run2/FOCUS_UART_CORE.do
```

Các macro mô phỏng core và top cho cả hai kiến trúc nằm trong sim/ và verification_20261215_run2/. Script verification_20261215_run2/verify_uart.py chạy kiểm thử UART thực khi board đang nạp đúng kiến trúc:

```powershell
python verification_20261215_run2/verify_uart.py --arch parallel --port COM3
```

Đổi --arch shared4 sau khi nạp SOF Shared4. Chọn đúng COM trên máy nhận; ngừng lượt GUI trước khi script dùng cùng cổng.
