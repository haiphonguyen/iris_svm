# Kiểm tra bằng mắt trên board – bản optimized (19/12/2026)

Ảnh: `build/quartus/opt/opt_b1500000/output_files/opt_b1500000.sof`, checksum `0x007B2CEE`. Phong thao tác và xác nhận.

| Bước | Thao tác | Mong đợi | Kết quả Phong thấy |
|---|---|---|---|
| 1 | SW4 = 1, SW5 = 0, bấm KEY1 (BIST 150 mẫu) | `P147` | `P147` – ĐÚNG |
| 2 | Giữ SW4 = 1, gạt SW3 = 1 | `L-03` | `L-03` – ĐÚNG |
| 3 | SW3 = 0, SW5 = 1, bấm KEY1 (BIST 30 mẫu test) | `P030` | `P030` – ĐÚNG |
| 4 | SW4 = 0, SW5 = 0, SW0 = 1; SW3 SW2 SW1 = 000 / 011 / 110, bấm KEY1 | ` C-0` / ` C-1` / ` C-2` | ` C-0` / ` C-1` / ` C-2` – ĐÚNG |

Kết luận: BIST, hiển thị latency và chế độ độc lập của bản optimized chạy đúng trên board, khớp mô phỏng.
