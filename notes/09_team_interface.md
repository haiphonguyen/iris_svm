# Những gì cần thống nhất với Vũ (và các mục trước đây của Khang)

CLAUDE.md: hỏi nhóm trước khi chốt định dạng Q, làm tròn, thứ tự lớp, khung UART (với Vũ) và giao diện core, testbench top, timing (với Khang). Hiện mọi mục dưới đây đang ở trạng thái **TẠM**: lấy theo gói tham khảo để mạch chạy được, và đổi được mà không phải sửa RTL lớn.

## 1. Với Vũ (mô hình Python, hệ số, vector, chương trình PC)

| # | Câu hỏi | Giá trị TẠM đang dùng | Ảnh hưởng nếu đổi |
|---|---|---|---|
| V1 | Định dạng Q chính thức? | Q4.12 trên board; Q4.4 và Q4.8 để so sánh | Đổi `DATA_W` và thư mục hệ số. Nếu trọng số nào vượt ±8 thì phải đổi số bit phần nguyên (ví dụ Q5.11) và sinh lại hệ số |
| V2 | Lượng tử hóa đặc trưng và hệ số: làm tròn kiểu gì, có bão hòa không? | làm tròn nửa lên, rồi bão hòa (như `pc_demo`) | Chỉ ảnh hưởng `gen_data.py` và chương trình PC; trong mạch không có làm tròn |
| V3 | Bias đã nhân 2^(2·FRAC) chưa? | Có (bias cùng thang với tích) | Nếu không thì phải dịch bias trong mạch, cần đổi `adder_tree4` |
| V4 | Thứ tự lớp | 0 setosa, 1 versicolor, 2 virginica | Đổi hệ số và nhãn mong đợi, không đổi RTL |
| V5 | Hệ số đã gộp chuẩn hóa chưa? | Đã gộp (folded) | Nếu không gộp thì cần khối chuẩn hóa trên chip, ngoài phạm vi hiện tại |
| V6 | File xuất hệ số: định dạng nào? | Đọc `coeffs_folded_q4_*.vh` của gói tham khảo | Chỉ cần sửa hàm `parse_coeffs` trong `model/standard/gen_data.py` |
| V7 | Vector kiểm thử chính thức: có những vector biên nào? | 150 Iris + 16 biên của gói + 84 ngẫu nhiên | Thêm dòng vào file `.mem`, tăng `NVEC` |
| V8 | Khung UART giữ nguyên như `pc_demo`? | Vào: `AA, x0..x3 (int16 big-endian), XOR`. Ra: `55, lớp, latency, lớp XOR latency` | Nếu đổi: sửa `frame_parser`, `resp_sender` và testbench của chúng |
| V9 | Chương trình PC dùng latency trả về làm gì? | Hiện tại `pc_demo` dùng cố định 3/6 khi chạy offline | Byte latency đã là số đo thật trên chip |

Đề nghị gửi Vũ: hệ số chính thức kèm một file kiểm tra (x đã lượng tử, 3 điểm số nguyên, nhãn) cho 150 mẫu. Mạch cần khớp 100 % với file đó (NFR-01).

## 2. Phần trước đây của Khang (Phong kiêm từ 2026-12-15)

Không cần thống nhất với ai nữa: Phong tự quyết. Trạng thái hiện tại:

| # | Hạng mục | Quyết định / trạng thái |
|---|---|---|
| K1 | Giao diện core | Giữ như `02_hardware_spec.md` mục 3 (giống báo cáo) |
| K2 | Scoreboard | So cả 3 điểm số và nhãn (`tb_iris_core`). Nếu làm cải tiến "12 phép nhân xuống 8" thì scoreboard phải đổi sang so hiệu điểm |
| K3 | Quy ước đo latency | Từ chu kỳ handshake đến chu kỳ có valid_out: parallel 3, shared 6 |
| K4 | Testbench top chính thức | `tb/standard/tb_de2i150_top.v` (30 mẫu demo, 166 khung PC, lỗi khung, reset) và `tb/standard/tb_pc_link.v` (dùng hàm thật của chương trình PC, xem `10_reference_software_audit.md`) |
| K5 | Hồi quy | `python sim/run_all.py` (29 cấu hình), `python sim/run_mutation.py` (35 lỗi cố ý), `python sim/cosim_pc_demo.py` |
| K6 | Ràng buộc và ký duyệt timing | `quartus/constraints/de2i150.sdc`; 0 đường chưa ràng buộc; slack dương ở mọi corner; đường tới hạn trong `06_results.md` mục 1.1 |
| K7 | Công suất | Ước lượng vectorless của Power Analyzer. Muốn chính xác hơn: xuất VCD từ mô phỏng làm activity file (phần mở rộng) |
| K8 | Nạp board, đo trên board, thời gian đầu cuối | **CHỜ BOARD**, theo `board_test_plan.md`. Công cụ đo đã sẵn: `board/board_pc_run.py` (thử bằng `--mock`) |
| K9 | Ảnh dạng sóng, log cho báo cáo | XONG: 4 giản đồ dạng sóng + 1 biểu đồ trong `notes/figures/` (`analysis/make_figures.py`); log ở `results/verification/logs/` |
| K10 | Khảo sát bài báo 8-10, repo 8-10, nền tảng 7-10, sản phẩm thương mại | XONG: `11_survey_khang_items.md`. Số liệu báo cáo đúng với bài 8 (toàn văn); bài 9-10 chỉ kiểm được theo tóm tắt. **Cần sửa báo cáo:** repo 8 (link chết, repo thay thế không đóng được vai trò cũ), nền tảng 10 và mục 2.1.2 vẫn ghi DE2-115 |

## 3. Với cả nhóm

- **Board:** báo cáo vẫn ghi DE2-115, cần sửa thành DE2i-150 (EP4CGX150DF31, 149 760 LE, 720 phần tử nhân 9 bit = 360 bộ 18×18, 6 480 Kbit RAM). Số liệu đã đối chiếu với manual và với Quartus.
- **Câu "12 multipliers vs 4" trong báo cáo** nên viết lại theo số đo (`06_results.md`): bản parallel không dùng bộ nhân nhúng nào.
- **Ai viết RTL UART và top:** CLAUDE.md tạm coi là Phong. Nếu nhóm chốt khác, các file `rtl/common/*` và `rtl/board_tools/*` có thể bàn giao.
