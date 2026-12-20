# Chạy lại DE2i-150 và phóng lớn waveform — 15/12/2026

Đã chạy lại trên FPGA thật, USB-Blaster / CP210x COM3 115200 8N1. Cuối phiên board ở Parallel. Cửa sổ Wave riêng đã được phóng lớn toàn màn hình, font Consolas 14; tên 14 tín hiệu rút gọn.

## Đoạn waveform đang hiển thị

Dải thời gian 89.600–90.200 ns (600 ns, khoảng 30 chu kỳ clock). Đây là waveform mô phỏng top Parallel, không phải trace thu từ board. UART testbench được tăng tốc 2,5 Mbps để mô phỏng nhanh; UART board thật là 115200 bps.

- `rx_valid`: nhận byte cuối, `rx_byte` từ 0x33 sang checksum 0xB3.
- Con trỏ 1 tại 89.810 ns: `valid_in` được kích hoạt.
- Con trỏ 2 tại 89.870 ns: `valid_out` được kích hoạt. Khoảng cách 60 ns = 3 chu kỳ clock.
- `lat_cnt`: 1, 2, 3; `resp_latency` được chốt bằng 3.
- `tx_start` kích hoạt, `tx_data` thành 0x55; UART_TXD bắt đầu phản hồi.
- `inference_count` tăng từ 0 lên 1.

![Waveform đã phóng lớn](waveform_zoomed.png)

Có thể tái tạo bằng cách ở thư mục V:\ chạy:

```powershell
vsim -do "do verification_20261215_run2/SHOW_FOCUSED_WAVEFORM.do"
```

Nếu đã có mô phỏng top đang mở, chạy lệnh Tcl trong Transcript:

```tcl
do verification_20261215_run2/FOCUS_UART_CORE.do
```

Sau đó maximize cửa sổ Wave để thấy toàn bộ dải 600 ns.

## Kết quả GUI trên phần cứng (đã lọc trùng)

| Lượt | Đúng/tổng | Sai khác RTL | Chu kỳ lõi | Kết quả JSON |
|---|---|---|---|---|
| Shared4 | 142/150 | 0 | 6 | [JSON](../pc_demo_outputs/20261215_193554_all150/results.json) |
| Parallel | 142/150 | 0 | 3 | [JSON](../pc_demo_outputs/20261215_193916_all150/results.json) |

Toàn bộ 150 mẫu: 94,67% (có cả dữ liệu huấn luyện, không phải tập đánh giá độc lập). Mỗi lượt GUI xuất 6 figure ở cả SVG và PNG.

## Kiểm tra bổ sung

- Parallel và Shared4: mỗi core 1.462 giao dịch hợp lệ, không sai khác Q4.12 hoặc chu kỳ; ba lượt Iris lặp lại mỗi lượt 142/150.
- Các phép thử checksum sai, khung thiếu và byte rác đều bị bỏ qua; khung hợp lệ tiếp theo được xử lý đúng. Ba lần đóng/mở COM đều thành công.
- Mô phỏng core: mỗi kiến trúc 181 giao dịch, SCORE_ERR=LABEL_ERR=PROTO_ERR=0, PASS.
- Mô phỏng top của cả hai kiến trúc: 8 ROM + 30 UART + BIST 150/30, ERRORS=0, PASS.
- Log và request/response thô được lưu trong chính thư mục này.

## Sửa lỗi trong lần chạy này

1. GUI hiện tại khởi động lỗi `_tkinter.TclError: expected integer but got "9.5"`. Sửa đúng một cỡ chữ `font=("Consolas", 9.5)` thành số nguyên 10 tại pc_demo/iris_fpga_gui.py. Đã kiểm chứng bằng khởi động thật và 5 lượt GUI; bản trước sửa nằm trong iris_fpga_gui_before_font_fix.py, traceback trong gui_stderr.log. Không sửa RTL.
2. Macro tách library ban đầu thay nhầm cả cờ -work. Đã sửa thành `vlog -work <library>`; giữ log setup_error và chạy lại PASS.
3. Cú pháp đặt cursor ban đầu thiếu `-time`; đã đối chiếu Questa SIM Command Reference cục bộ trang 1049 và sửa. Hai mốc cursor đã được quan sát trên GUI.
4. WLF mặc định đã bị một tiến trình mô phỏng cũ giữ; Questa tự dùng file thay thế và vẫn PASS. Macro tái tạo đã được đặt WLF riêng để tránh tranh file lần sau.

## Phạm vi xác minh

Các số accuracy, chu kỳ lõi và RTT có bằng chứng từ các lượt chạy này. Các mục resource/timing/power được GUI đọc hoặc nêu từ dữ liệu Quartus hiện có; phiên này không đo công suất trên board hay chạy lại biên dịch Quartus. Không coi số Power Analyzer là phép đo công suất thực tế. BIST/ROM/LED/HEX mới được xác minh trong mô phỏng; không trực tiếp thao tác SW/KEY để quan sát board.
