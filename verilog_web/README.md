# Web học Verilog

Mở `verilog_web.html` bằng trình duyệt (bấm đúp). Không cần cài gì, không cần mạng.

| Phần | Nội dung |
|---|---|
| Tổng quan | 34 bài: mạch số, ngôn ngữ Verilog, mô phỏng, thiết kế |
| Luyện tập | 46 bài tập tự chấm |
| Đồ án mẫu | giải thích từng module của bộ phân loại hoa Iris, code và testbench lấy từ `rtl/` và `tb/` lúc build |
| Viết code tự do | soạn, compile, mô phỏng, xem dạng sóng, sơ đồ mạch, chạy từng câu lệnh |
| Tra cứu | cú pháp, toán tử, lệnh hệ thống, thuật ngữ |

Tiến độ học và code đang viết lưu trong trình duyệt của máy đang dùng.

## Thư mục

| Đường dẫn | Nội dung |
|---|---|
| `src/engine/` | `parser.js` đọc Verilog-2001, `sim.js` mô phỏng theo sự kiện 4 giá trị, `rtl.js` vẽ sơ đồ mạch |
| `src/ui/` | khung soạn code, dạng sóng, bảng công tắc, chấm bài, các trang |
| `src/figures/` | hình tương tác |
| `src/content/lessons/` | bài học, mỗi bài một file `.md` |
| `src/content/exercises/` | bài tập, file `.txt` |
| `tools/build.mjs` | ghép tất cả thành `verilog_web.html` |
| `tests/` | kiểm tra tự động |

## Sửa nội dung

1. Sửa file trong `src/content/`.
2. Chạy `node tools/build.mjs`.

Khối đặc biệt trong bài học: ` ```chay ` là code chạy được, ` ```mach ` là mạch bấm được, ` ```hinh ` là hình có sẵn, ` ```hoi ` là câu hỏi.

## Kiểm tra

```
node tests/lessons.mjs          chạy mọi đoạn code trong bài học
node tests/exercises.mjs        đáp án phải đạt, code khởi đầu phải không đạt
node tests/project.mjs          kiểm tra trang đồ án: testbench, hình từng chu kỳ, khung UART
node tests/project_tb.js        chạy các testbench của đồ án iris_svm bằng trình mô phỏng này
node tests/modelsim.mjs <dir>   so kết quả in ra với ModelSim
node tests/ui.mjs               mở mọi trang bằng Chrome, bấm mọi nút
node tests/flow.mjs             thao tác như người dùng
```

Chưa hỗ trợ: mảng instance, UDP, `specify`, SystemVerilog.

Thư viện dùng lúc build: marked 12.0.2 (giấy phép MIT), ở `tools/vendor/`.
