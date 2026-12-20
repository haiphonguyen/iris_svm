# Kiểm tra bằng mắt trên board – bản standard parallel sau khi sửa chân SW3 (19/12/2026)

Ảnh: `build/quartus/sof/iris_parallel.sof`, checksum `0x00878D64` (SW3 = PIN_C2). Phong thao tác và xác nhận.

| Bước | Thao tác | Mong đợi | Kết quả Phong thấy |
|---|---|---|---|
| 1 | SW4 = 1, bấm KEY1 (BIST 150 mẫu) | `P142` | `P142` – ĐÚNG |
| 2 | Giữ SW4 = 1, gạt SW3 = 1 | `L-03` | `L-03` – ĐÚNG (trước khi sửa chân: vẫn `P142`) |
| 3 | SW4 = 0, SW0 = 1, SW3 SW2 SW1 = 1 0 0, bấm KEY1 (mẫu 4 = Iris#93) | ` C-1` | ` C-1` – ĐÚNG (trước khi sửa chân: ` C-0`) |

Kết luận: chân thật của SW[3] là PIN_C2; manual (tr. 32, bảng 3-2) ghi sai PIN_W15.
