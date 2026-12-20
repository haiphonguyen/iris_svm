# Kết quả DE2i-150 — lần chạy thứ 2, 15/12/2026

[Mở báo cáo và ảnh waveform](verification_20261215_run2/KET_QUA_CHAY_LAI.md)

[Ảnh waveform toàn màn hình](verification_20261215_run2/waveform_zoomed.png)

## Các lượt chạy trên board thật

| Core | Dataset | Kết quả | Thư mục |
|---|---|---|---|
| Shared4 | 150 mẫu | 142/150, 0 sai khác RTL | [Mở kết quả](pc_demo_outputs/20261215_193554_all150/summary_report.txt) |
| Parallel | 150 mẫu | 142/150, 0 sai khác RTL | [Mở kết quả](pc_demo_outputs/20261215_193916_all150/summary_report.txt) |

Thư mục `pc_demo_outputs` chứa đủ kết quả JSON, báo cáo từng mẫu và biểu đồ SVG/PNG của 2 lượt GUI được giữ lại trong lần chạy thứ 2: một Parallel và một Shared4, đều 150 mẫu.

Thư mục `verification_20261215_run2` chứa log nạp FPGA/mô phỏng/kiểm thử UART, dữ liệu UART thô, trace VCD, ảnh waveform, macro và các bằng chứng debug. File WLF là bản chụp cơ sở dữ liệu của phiên mô phỏng; VCD là trace độc lập đã lưu.

Đã sao chép từ thư mục dự án và kiểm tra SHA256 cho từng file gốc. Giữ cấu trúc đường dẫn tương đối để các liên kết trong báo cáo hoạt động. Các script/macro cần RTL và dữ liệu trong dự án gốc để chạy lại; thư mục này là bộ kết quả, không phải toàn bộ dự án.

Đã loại khỏi bộ kết quả hai thư mục test 30 mẫu và lượt Parallel 150 mẫu cũ. Hai lượt Parallel có cùng dự đoán nhưng thời gian RTT khác nhau; giữ lượt mới nhất. Các thư mục bị loại được chuyển sang thư mục bên cạnh: `Kết quả 20261215 - Đã loại`.
