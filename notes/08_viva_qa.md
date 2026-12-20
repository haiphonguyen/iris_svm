# Luyện vấn đáp

Mỗi phần gồm: câu thầy có thể hỏi, đáp án ngắn (nói được trong 20-30 giây), rồi các bài sửa code tại chỗ có lời giải. Sau khi sửa code, luôn chạy lại testbench tương ứng: `python sim/run_all.py <tên>`.

---

## 1. Tổng quan và kiến trúc

**H1. Tại sao làm hai kiến trúc?**
Để đo đánh đổi giữa diện tích và tốc độ (L7.3, L8.27-31). Parallel nhận 1 mẫu mỗi chu kỳ nhưng tốn nhiều logic. Shared chỉ dùng 4 bộ nhân, nhỏ hơn khoảng 2,6 lần về LE nhưng nhận 1 mẫu mỗi 3 chu kỳ. Số đo cụ thể ở `06_results.md`.

**H2. Latency và II khác nhau thế nào?**
Latency là thời gian từ lúc nhận một mẫu đến lúc có kết quả của mẫu đó. II là khoảng cách tối thiểu giữa hai lần nhận mẫu. Parallel: latency 3, II 1. Shared: latency 6, II 3. Thông lượng phụ thuộc II, không phụ thuộc latency.

**H3. Báo cáo nói parallel có 12 bộ nhân, sao Quartus báo 0 bộ nhân nhúng?**
Mỗi phép nhân trong bản parallel là nhân với một hằng số, nên Quartus thay bằng phép dịch và cộng trong LE. Bản shared nhân với hệ số thay đổi theo chu kỳ, nên phải dùng 4 bộ nhân 18×18 thật (8 phần tử 9 bit). Bài học: số phép nhân trong thuật toán khác với số bộ nhân thật; phải đọc Fitter report.

**H4. Mạch có làm tròn hay bão hòa không?**
Không. Trong mạch mọi phép tính đều chính xác: tích giữ đủ 2N bit, tổng giữ đủ ACC_W bit (đã chứng minh không tràn). Làm tròn chỉ xảy ra một lần, khi PC đổi số đo cm sang Q4.12.

**H5. Vì sao hai điểm bằng nhau thì chọn lớp nhỏ hơn?**
Đây là quy ước của nhóm, để Python và Verilog cho cùng kết quả (báo cáo mục 3.3). Trong code thể hiện bằng `>=` ở `argmax3.v`.

**H6. Làm sao biết mạch đúng?**
So từng bit điểm số và nhãn với mô hình số nguyên trên 250 vector, cả 3 định dạng, cả 2 kiến trúc: 0 sai lệch. Thêm nữa, 35 lỗi cố ý đều bị testbench bắt (`04_verification.md`).

## 2. mul_unit

**H. Vì sao tích là 2·DATA_W bit?** Trường hợp lớn nhất (-2^15)·(-2^15) = 2^30, vẫn vừa 32 bit có dấu.
**H. Nếu quên `signed` ở một toán hạng thì sao?** Cả phép nhân thành unsigned, số âm bị hiểu thành số dương rất lớn. Lỗi cố ý `mul_unsigned_weight` làm sai 1506 kiểm tra.
**H. Vì sao có `en`?** Giữ tích khi không có mẫu, nên ít bit đổi trạng thái, giảm công suất động. Shared cũng dùng `en` để chỉ nhân trong các trạng thái MUL.

**Sửa tại chỗ 2.1: bỏ thanh ghi, biến mul_unit thành tổ hợp.**
```verilog
// thay khối always bằng:
assign p = a * b;           // và đổi "output reg" thành "output wire"
```
Hệ quả: latency của core giảm 1 (parallel còn 2, shared còn 5), đường tổ hợp dài thêm một bộ nhân. Phải sửa `EXP_LAT` trong `sim/run_all.py`, đồng thời dời các cờ valid (`v1`, `m_valid`) cho khớp.

## 3. adder_tree4

**H. Vì sao ACC_W = 2·DATA_W + 4?** Tổng 4 tích cần thêm 2 bit, cộng bias thêm 1 bit, nên cần 2N+3. Dự án lấy +4 để dư 1 bit. Testbench thử trường hợp cả 4 tích cực đại cộng bias cực đại.
**H. Mở rộng dấu là gì?** Chép bit dấu sang trái để số âm vẫn âm (L3.34). Nếu thêm 0 thay vì bit dấu thì -2 thành số dương lớn.
**H. Vì sao dùng cây?** Cây sâu 2 tầng cộng, chuỗi sâu 3 tầng. Đường ngắn hơn thì Fmax cao hơn (L8.27-28).

**Sửa tại chỗ 3.1: thêm một tầng pipeline giữa hai mức cây.**
```verilog
reg signed [ACC_W-1:0] s01_r, s23_r, b_r;
always @(posedge clk or negedge rst_n)
    if (!rst_n) begin s01_r <= 0; s23_r <= 0; b_r <= 0; end
    else if (en) begin s01_r <= e0 + e1; s23_r <= e2 + e3; b_r <= bias; end
// tầng 2: sum <= s01_r + s23_r + b_r;   cần thêm một cờ valid đi kèm
```
Hệ quả: latency +1, Fmax có thể tăng. Phải thêm một FF valid trong core và tăng `EXP_LAT`.

**Sửa tại chỗ 3.2: đổi độ rộng sang 8 bit.** Chạy core với `-GDATA_W=8` và thư mục hệ số `rtl/generated/standard/q4_4`. Lệnh có sẵn: `python sim/run_all.py q4_4`. Không phải sửa RTL, vì mọi độ rộng đều lấy từ tham số.

## 4. argmax3

**H. Viết lại điều kiện để hòa điểm chọn lớp LỚN nhất.**
```verilog
if ((s2 >= s1) && (s2 >= s0))  best = 2'd2;
else if (s1 >= s0)             best = 2'd1;
else                           best = 2'd0;
```
Testbench sẽ FAIL ở các ca hòa, vì `ref_argmax` vẫn theo quy ước cũ. Phải sửa cả hàm `ref_argmax` (đổi `>` thành `>=`). Quy ước này còn phải đổi đồng bộ trong mô hình Python của Vũ và scoreboard của Khang.

**H. Vì sao chốt cả 3 điểm số cùng nhãn?** Để `valid_out`, `pred_class` và `score0..2` luôn thuộc cùng một mẫu (FR-07). Riêng ở bản shared, `s2` đổi ngay chu kỳ sau.

## 5. coef_rom

**H. Hệ số lưu ở đâu, đổi thế nào?** Trong `rtl/generated/standard/<định dạng>/coef_data.vh`, do `model/standard/gen_data.py` sinh. Đổi hệ số thì chạy lại script, không sửa RTL.
**H. Khối `generate` với tên module lạ để làm gì?** Nếu file hệ số có độ rộng khác `DATA_W` thì việc khởi tạo một module không tồn tại làm biên dịch dừng, và tên module giải thích lý do. Nhờ vậy độ rộng sai bị chặn ngay lúc biên dịch, không bị cắt bit âm thầm.

## 6. controller và core shared

**H. Vẽ FSM.** IDLE → MUL0 → MUL1 → MUL2 → IDLE. Từ MUL2 quay lại MUL0 nếu OVERLAP=1 và có mẫu mới (xem `03_architecture.md`).
**H. Vì sao FSM tách hai always?** Đúng quy tắc L5.18: thanh ghi trạng thái dùng `<=` ở một khối riêng; khối tổ hợp tính trạng thái kế tiếp và đầu ra, dùng `=`, có giá trị mặc định nên không sinh latch.
**H. Vì sao chồng lấn (OVERLAP) không làm lẫn hai mẫu?** argmax3 đọc `s0_r` của mẫu A ở cuối c5, còn mẫu B chỉ ghi `s0_r` ở cuối c6 (bảng thời gian trong `03_architecture.md`). Testbench chạy 250 mẫu liên tiếp, 0 sai lệch.
**H. Vì sao bias phải đi qua thanh ghi m_bias?** ROM xuất bias của lớp đang nhân, nhưng cây cộng đang cộng tích của chu kỳ trước. Bias phải trễ 1 chu kỳ để gặp đúng tích của nó.

**Sửa tại chỗ 6.1: tắt chồng lấn.** Đổi `OVERLAP` thành 0 khi khởi tạo, hoặc chạy `python sim/run_all.py overlap0`. II thành 4.

**Sửa tại chỗ 6.2: thêm trạng thái DONE để báo "đang bận" ra ngoài.**
```verilog
localparam [2:0] IDLE=0, MUL0=1, MUL1=2, MUL2=3, DONE=4;   // state rộng 3 bit
...
MUL2: begin mul_en=1; cls=2'd2; nxt_state = DONE; end
DONE: begin nxt_state = IDLE; end
```
Hệ quả: II tăng lên 5. Phải cập nhật mô hình trong `tb_controller` (phase thêm 1) và `EXP_II`.

## 7. UART

**H. 434 ở đâu ra?** 50 000 000 / 115 200 = 434,03, làm tròn thành 434, sai số 0,007 % (cách tính như L5.22).
**H. Vì sao lấy mẫu giữa bit?** Nếu đồng hồ của PC và board lệch nhau, điểm giữa bit là điểm xa mép bit nhất. Testbench thử lệch ±3 % vẫn đúng. Lỗi cố ý lấy mẫu ở mép bit bị bắt khi lệch -3 %.
**H. Vì sao bắt đầu theo cạnh xuống mà không theo mức 0?** Khi đường truyền nằm ở 0 lâu (rút cáp, lỗi stop bit), bắt theo mức sẽ "nhận" liên tục byte rác. Đây là lỗi phát hiện khi viết testbench, và testbench có ca break để kiểm tra.
**H. Vì sao RX cần 2 FF đồng bộ?** Tín hiệu từ PC không theo clock của FPGA, nên có thể gây metastability (`01_foundations.md`, C9).
**H. Vì sao TX lấy thẳng từ bit 0 của thanh ghi dịch?** Chân ra đi thẳng từ FF thì không có gai nhiễu.

**Sửa tại chỗ 7.1: đổi baud sang 9600.** Đổi tham số `BAUD` ở `de2i150_top` (khi khởi tạo hoặc `set_parameter -name BAUD 9600` trong `.qsf`). CLKS_PER_BIT = 5208, vẫn vừa bộ đếm 16 bit. Kiểm tra: chạy `tb_uart_rx` với `-GBAUD=9600`.

**Sửa tại chỗ 7.2: thêm bit parity chẵn cho TX.** Thanh ghi dịch thành 11 bit `{1'b1, ^din, din, 1'b0}`, đếm đến 10 thay vì 9 (`bit_cnt == 4'd10`). Testbench phải thêm bit parity vào khung mong đợi.

## 8. Đồng bộ, reset, nút bấm

**H. Reset bất đồng bộ nhưng nhả đồng bộ nghĩa là gì?** Nhấn nút thì mọi FF về 0 ngay, không chờ clock. Nhả nút thì `rst_n` chỉ lên 1 ở cạnh clock thứ hai, nên mọi FF ra khỏi reset trong cùng một chu kỳ.
**H. Có cần chống dội KEY không?** Trên DE2i-150 thì không: nút đã có Schmitt trigger (manual trang 30). SW không chống dội, nhưng dự án dùng SW như mức logic nên dội vài ms không gây lỗi.

**Sửa tại chỗ 8.1: thêm chống dội cho nút không có Schmitt trigger.** Sau `sync_2ff`, thêm bộ đếm: chỉ chấp nhận mức mới khi nó giữ nguyên 500 000 chu kỳ (10 ms), rồi mới bắt cạnh.
```verilog
reg [19:0] cnt; reg stable;
always @(posedge clk or negedge rst_n)
    if (!rst_n) begin cnt <= 0; stable <= 1'b1; end
    else if (key_n == stable) cnt <= 0;
    else if (cnt == 20'd499_999) begin stable <= key_n; cnt <= 0; end
    else cnt <= cnt + 1'b1;
// rồi bắt cạnh trên 'stable' thay vì 'key_n'
```

## 9. Top, board, timing

**H. Nạp mạch thế nào, có ghi flash không?** Chỉ nạp `.sof` qua JTAG, với SW19 ở RUN. Không ghi flash (`board_test_plan.md`).
**H. Đạt timing chưa?** Setup slack và hold slack đều dương ở 50 MHz (số liệu trong `06_results.md`, đọc từ `.sta.summary`).
**H. Vì sao dùng `set_false_path` cho chân vào?** KEY, SW, UART_RXD là tín hiệu bất đồng bộ, đã có 2 FF bảo vệ. Không có quan hệ thời gian nào với CLOCK_50 để đặt `set_input_delay`.
**H. Vì sao không có chân chưa gán?** Mọi cổng của top đều có trong `de2i150_pins.csv`, lấy từ manual kèm số trang. Fitter report không còn cảnh báo 169085.
**H. Quartus có cảnh báo nào không?** Có, nhưng đều có lý do (`06_results.md`, mục 4): chân vào không dùng (SW5-16, KEY2-3), chân ra cố định (LEDR8-16, HEX1, HEX4), chưa khai báo cường độ dòng ra, thông báo về license LogicLock của bản Lite.

**Sửa tại chỗ 9.1: hiện thêm lớp dự đoán bằng chữ cái trên HEX1** (ví dụ 'S', 'E', 'A' cho Setosa, vErsicolor, virginicA). Cần thêm mã chữ vào `hex7seg.v` (ví dụ 'S' giống số 5, nên có thể dùng mã 5) và gán `code1` theo `res_class` trong `de2i150_top.v`. Nhớ cập nhật bảng mong đợi trong `tb_hex7seg.v` và `tb_de2i150_top.v`.

**Sửa tại chỗ 9.2: dùng SW[16] để chọn kiến trúc khi đang chạy, thay vì hai file .sof.** Phải khởi tạo **cả hai** core và chọn đầu ra bằng mux theo SW[16] (đã đồng bộ). Diện tích tăng bằng tổng hai core. Đây là phương án đã cân nhắc và loại, vì phép so sánh tài nguyên cần mỗi kiến trúc đứng riêng.

## 10. Câu hỏi về quy trình và phân công

**H. Phần nào là của em?** Toàn bộ RTL (core, UART, khung truyền, top), đặc tả phần cứng, kiến trúc, testbench từng module, đo tài nguyên và timing. Hệ số, vector chính thức và chương trình PC là của Vũ. Em cũng kiêm phần của Khang: testbench top, scoreboard, hồi quy, ràng buộc, nạp board và đo đạc. Phần mềm của Vũ dùng lại từ gói tham khảo; em đã kiểm tra nó (`10_reference_software_audit.md`). Chỗ nào đang dùng dữ liệu tạm đều ghi nhãn TẠM.
**H. Em có dùng code AI không?** Có một gói tham khảo do AI sinh. Em đã review nó (`reference_review.md`): đúng chức năng nhưng trái slide về kiểu FSM, không tách module, testbench để lọt lỗi, và viết cho board khác. Em viết lại toàn bộ RTL. Từ gói đó em chỉ giữ: hệ số và vector (TẠM, đã kiểm lại bằng mô hình riêng), khung UART (để dùng được chương trình PC), và ý tưởng timeout cho khung dở dang.

## 11. Phần trước đây của Khang (kiểm chứng hệ thống, timing, đo đạc)

**H. Scoreboard là gì, vì sao cần?** Là một hàng đợi trong testbench lưu các mẫu đã được nhận (tại handshake). Mỗi lần `valid_out = 1` thì lấy mẫu đầu hàng ra so điểm và nhãn. Cần vì pipeline có nhiều mẫu cùng lúc (parallel có tới 3), nên không thể so "đầu vào vừa đưa" với "đầu ra vừa ra".

**H. Làm sao chắc chương trình PC của Vũ chạy được với mạch khi chưa có board?** `sim/cosim_pc_demo.py` dùng chính hàm `encode_request_frame` và `decode_response_frame` của chương trình PC để tạo khung, testbench gửi từng byte vào chân UART_RXD của top và ghi lại câu trả lời. Kết quả: 154 khung × 2 kiến trúc, 0 lệch, latency 3 và 6. Phần chưa thử được: điện áp và tốc độ 115200 thật trên cáp, chờ board.

**H. Hệ số của gói AI có đáng tin không?** Em huấn luyện lại từ đầu (StandardScaler chỉ trên tập train, LinearSVC, gộp chuẩn hóa rồi lượng tử hóa làm tròn nửa lên) và được 45/45 hệ số giống từng bit. Nhưng gói thiếu script sinh ra chúng, nên phần ML vẫn phải bổ sung script.

**H. Timing đã ký duyệt thế nào?** Đọc `.sta.summary`: setup, hold, recovery, removal, minimum pulse width đều dương ở cả 3 corner (Slow 85°C, Slow 0°C, Fast 0°C). Mục "Unconstrained Paths" bằng 0. Đường tới hạn của parallel là nhân → cây cộng (data path 9,2 ns), của shared là cây cộng → so sánh argmax (10,1 ns), đều dưới 20 ns.

**H. Hold slack 0,174 ns là nhỏ, có sao không?** Hold chỉ cần ≥ 0. Giá trị nhỏ là bình thường với hai FF đặt gần nhau, ví dụ thanh ghi tự giữ giá trị. Công cụ đã tính cả độ lệch clock và độ bất định (`derive_clock_uncertainty`).

**H. Vì sao đường tới hạn đi từ thanh ghi của lớp 1 sang bộ cộng của lớp 2?** Quartus gộp 92 thanh ghi tích có cùng giá trị giữa các lớp (báo cáo Analysis & Synthesis ghi "Merged with"). Thanh ghi còn lại mang tên của lớp 1 nhưng cũng cấp dữ liệu cho lớp 2.

**H. Đo thời gian đầu cuối thế nào?** Tách 3 phần, như báo cáo chương 4 yêu cầu: core (3 hoặc 6 chu kỳ = 60 hoặc 120 ns, đọc từ byte latency do chính chip đo), truyền UART lý thuyết (14 byte × 10 bit / 115200 = 1,215 ms), và thời gian khứ hồi đo ở PC (`board/board_pc_run.py`, gồm cả độ trễ của bộ chuyển USB). Số đo thật: CHỜ BOARD.

**H. "Tái tạo được" chứng minh thế nào?** `sim/check_reproducible.py` chép riêng mã nguồn vào thư mục trống, chạy lại sinh dữ liệu, 29 testbench và Quartus. Kết quả: file giống từng byte, kết quả mô phỏng y hệt, LE/Fmax/slack trùng khớp.

**Sửa tại chỗ 11.1: thêm một ca vào testbench top.** Trong `tb_de2i150_top.v`, sau T7 gọi `pc_query(n)` với một chỉ số mới, hoặc gửi một khung tự tạo bằng `pc_frame(16'h7fff, 16'h8000, 16'h0000, 16'h1234, 1'b0)` rồi `pc_recv` 4 byte. Nhớ tính lớp mong đợi bằng `model/standard/gen_data.py` (thêm vector) trước khi kiểm tra.
