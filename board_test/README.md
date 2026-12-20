# board_test – mọi thứ đo trên board DE2i-150

Chỉ chứa **bằng chứng đo** (số liệu, log, ảnh, video, file nạp đã dùng) và kết luận. Không chứa code: code ở `rtl/`, `tb/`, `model/`, `board/`… của dự án. Không sửa tay các file đo.

| Đọc gì | Ở đâu |
|---|---|
| **Kết luận standard vs optimized** | `comparison_and_conclusion.md` (+ `comparison_figures/` f01–f08, `comparison_data.json`) |
| Chuẩn bị board ngày 19/12: dây JP3, echo UART, GND, dò chân `SW3` | `setup_20261219/` |
| Bản standard (code chính thức) | `standard/` |
| Bản optimized (biến thể thử nghiệm) | `optimized/` |
| Các lần chạy cũ (giữ làm bằng chứng) | `archive/` |

`standard/` và `optimized/` có **cùng cấu trúc**, mở hai bên cạnh nhau để so:

```
<bản>/
├── README.md               ảnh nào, checksum, bảng số chính
├── manual_board_check.md   Phong xác nhận bằng mắt (HEX, LED, công tắc)
├── bitstreams/             các .sof đã nạp + sha256.txt
├── fpga_reports/           báo cáo Quartus (map, fit, sta, pow) của các ảnh đã nạp
└── measurements/<ảnh>/     results.json, samples.csv (độ chính xác, latency, khung lỗi),
                            link.json (RTT, thông lượng), stress.json (45.000 khung), *.log
```

Ảnh được đo:
- standard: `measurements/parallel`, `measurements/shared` (115200 baud), `measurements/baud_sweep/std_par_b*` (standard chỉ đổi baud, để tách tác động của tốc độ link);
- optimized: `measurements/opt_b<baud>` từ 115200 đến 3M; ảnh chính là `opt_b1500000`.

Chạy lại phép đo: `board/board_run_std.sh`, `board/board_run_opt.sh`, `board/board_stress.py` (xem `board/board_test_guide.md`). Vẽ lại hình so sánh: `python analysis/opt_compare.py`.
