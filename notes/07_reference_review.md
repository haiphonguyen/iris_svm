# Review gói tham khảo `reference/iris_svm_de2_115`

Ngày review: 2026-12-15. Người làm: Claude Code, cho phần RTL và kiến trúc của Phong.
Phạm vi: toàn bộ `rtl/`, `tb/`, `sim/`, `quartus/` của gói. Đối chiếu với slide Lecture 1-8, báo cáo `docs/project_report.pdf` (chương 3-5), 7 yêu cầu của thầy và quy tắc code trong `CLAUDE.md`. Tham khảo thêm `reference/week2/WEEK2_EVIDENCE.md`.

## 0. Kết luận

Gói này **chạy đúng về chức năng nhưng chưa nộp được**. Nên dùng nó làm mô hình đối chứng và nguồn ý tưởng, rồi viết lại RTL theo quy trình trong CLAUDE.md.

- Đúng chức năng: chạy lại trên ModelSim của máy Phong, cả 9 cấu hình đều PASS (mục 2). Thuật toán đúng với báo cáo: OvR, argmax, hòa điểm chọn lớp nhỏ nhất, handshake `valid_in && ready_in`, có hai kiến trúc, có 3 độ rộng 8/12/16 bit, có bản gộp chuẩn hóa (folded) và bản không gộp (unfolded).
- Chưa đạt slide: 4 FSM viết gộp trong một always, trái với quy tắc L5.18.
- Chưa đạt yêu cầu của thầy: chưa có bảng đặc tả có mã yêu cầu, chưa có tài liệu kiến trúc, chưa có testbench cho từng module con, chưa có bảng gắn cú pháp với slide, chưa có số đo trước và sau cải tiến.
- Chưa đạt yêu cầu của dự án: thiếu script sinh hệ số và vector (không tái tạo được), không có báo cáo tài nguyên hay timing, toàn bộ phần board viết cho DE2-115.
- Testbench top có lỗ hổng, đã chứng minh bằng thử lỗi: cố ý làm sai ROM demo, hoặc làm UART lấy mẫu lệch khỏi giữa bit, testbench vẫn báo PASS (mục 2.2).
- Phát hiện quan trọng cho phần so sánh kiến trúc: bản parallel **không dùng bộ nhân nhúng nào**, vì Quartus biến 12 phép nhân với hằng số thành logic (1.638 LE). Bản shared4 dùng 4 bộ nhân 18x18 (mục 2.3). Báo cáo đang mô tả là "12 bộ nhân so với 4 bộ nhân" thì chưa đúng với thực tế tổng hợp.

## 1. Đã làm gì để review

| Việc | Cách làm | Kết quả ở mục |
|---|---|---|
| Đọc mã | Đọc hết 7 file RTL, 2 testbench, 4 file .do, .qsf, .sdc, các file .vh sinh tự động | 3, 4 |
| Chạy lại mô phỏng | ModelSim Intel Starter 2020.1, trên bản sao trong scratchpad (không sửa `reference/`) | 2.1 |
| Thử lỗi (mutation) | Cố ý sửa sai 1 dòng RTL, xem testbench có báo FAIL không | 2.2 |
| Tổng hợp thử | Quartus 20.1.1 Lite, EP4CGX150DF31C7, ràng buộc 50 MHz, riêng từng core Q4.12 | 2.3 |
| Đối chiếu slide | Mở đúng trang slide bằng PyMuPDF, đọc nội dung trước khi ghi số slide | 3 |
| Đối chiếu manual | `docs/de2i_150_manual.pdf` trang 30-34 (KEY, SW, LED, HEX) | 3, 4.4 |

## 2. Số đo trên máy Phong

### 2.1 Mô phỏng gói gốc (ModelSim 2020.1)

| Testbench | Cấu hình | Kết quả (dòng log thật) |
|---|---|---|
| tb_iris_svm_core | parallel, 8 bit | CHECKED=181, SCORE_ERR=0 LABEL_ERR=0 PROTO_ERR=0, LATENCY=3, II=1, PASS |
| tb_iris_svm_core | parallel, 12 bit | CHECKED=181, 0/0/0, LATENCY=3, II=1, PASS |
| tb_iris_svm_core | parallel, 16 bit | CHECKED=181, 0/0/0, LATENCY=3, II=1, PASS |
| tb_iris_svm_core | shared4, 8 bit | CHECKED=181, 0/0/0, LATENCY=6, II=6, PASS |
| tb_iris_svm_core | shared4, 12 bit | CHECKED=181, 0/0/0, LATENCY=6, II=6, PASS |
| tb_iris_svm_core | shared4, 16 bit | CHECKED=181, 0/0/0, LATENCY=6, II=6, PASS |
| tb_iris_svm_core | unfolded, 16 bit | CHECKED=181, 0/0/0, LATENCY=5, II=1, PASS |
| tb_de2_115_top | parallel | ROM_CHECKED=8, UART_CHECKED=30, ERRORS=0, PASS |
| tb_de2_115_top | shared4 | ROM_CHECKED=8, UART_CHECKED=30, ERRORS=0, PASS |

Biên dịch `vlog`: 0 lỗi, 0 cảnh báo. 181 ca = 166 vector (150 mẫu Iris và 16 vector biên) + 15 mẫu sau reset. Ngoài ra có 2 DUT riêng để kiểm tra hòa điểm.

### 2.2 Thử lỗi: testbench có bắt được không

| Lỗi cố ý | File, dòng | Testbench | Kết quả | Ý nghĩa |
|---|---|---|---|---|
| Hòa điểm: `s0_r >= s1_r` đổi thành `s0_r > s1_r` | iris_svm_parallel.v:119 | core | **FAIL** (LABEL_ERR=1, ca s0==s1==s2) | Bắt được |
| Demo ROM: core nhận `rom_x1` thay cho `rom_x0` | de2_115_top.v:323 | top | **PASS** (lọt) | Testbench không kiểm tra nhãn ở chế độ ROM, chỉ kiểm tra LEDR tăng và HEX2 hiện "C" |
| UART RX lấy mẫu ngay sau cạnh xuống của start bit (`clk_cnt == 1` thay cho `HALF_BIT - 1`) | uart_rx.v:57 | top | **PASS** (lọt) | Testbench phát UART lý tưởng (đúng 20 chu kỳ/bit, không lệch baud), nên lấy mẫu sai vị trí vẫn đọc đúng. Trên board thật, baud lệch sẽ làm hỏng |

Kết luận: testbench core tốt. Testbench top yếu ở chế độ demo và ở phần UART. Cần testbench riêng cho `uart_rx` có mô phỏng lệch baud, và testbench top phải kiểm tra nhãn ở chế độ demo.

### 2.3 Tổng hợp thử riêng từng core (số đo thăm dò, chưa chính thức)

Cách làm: bọc core bằng một wrapper chỉ để truyền hệ số Q4.12, nối thẳng ra chân, Quartus 20.1.1 Lite, EP4CGX150DF31C7, `create_clock` 20 ns. Báo cáo nằm trong scratchpad (`q_parallel/output_files/core.fit.summary`, `core.sta.rpt`; `q_shared4/...` tương tự). Đây là thư mục tạm, có thể bị xóa; khi làm chính thức sẽ đặt project trong `quartus/`.

| Chỉ số | parallel | shared4 |
|---|---|---|
| Logic element | 1.638 | 489 |
| Thanh ghi | 533 | 283 |
| Bộ nhân nhúng 9 bit | **0** | **8** (= 4 bộ 18x18) |
| Fmax (Slow 1200mV 85C) | 100,47 MHz | 97,52 MHz |
| Setup slack ở 50 MHz | 10,047 ns | 9,746 ns |
| Latency / II (từ mô phỏng) | 3 / 1 | 6 / 6 |

Đọc kết quả:
- Bản parallel nhân đặc trưng với **hằng số** (hệ số đặt bằng parameter), nên Quartus thay bộ nhân bằng mạch dịch-cộng trong LE. Vì vậy bản này không dùng bộ nhân nhúng nào. Ở bản shared4, mỗi bộ nhân phải nhận 3 hệ số khác nhau qua mux, nên Quartus phải dùng bộ nhân thật.
- Vì vậy so sánh đúng phải là "12 phép nhân hằng bằng LE, II=1" với "4 bộ nhân nhúng, II=6". Không được trình bày là "12 bộ nhân với 4 bộ nhân". Báo cáo mục 3.2 đã cảnh báo đúng điều này ("multiplication counts describe the algorithmic architecture, not the number of physical DSP blocks"), giờ đã có số đo xác nhận.
- Cả hai đều dư timing rất nhiều ở 50 MHz.
- Công suất: chưa đo.

## 3. Đối chiếu với slide

Ký hiệu: ✅ đúng slide, ⚠️ đúng nhưng phải giải thích thêm, ❌ trái slide, ➖ không thấy trong slide.

| Điểm trong code | Ở đâu | Slide | Đánh giá |
|---|---|---|---|
| Thanh ghi trạng thái và logic chuyển trạng thái viết chung một always `<=`, không có `nxt_state` | shared4.v:106-181, uart_rx.v:32-100, uart_tx.v:33-97, top.v:223-395 (2 FSM: RX parser và TX) | L5.18 quy tắc 1-2: "Keep state assignment in separate always block... Code state transition logic and output logic together in a always block using blocking assignments" | ❌ Cả 4 FSM đều trái quy tắc. Phải viết lại |
| Tên trạng thái dùng `localparam`, case có nhánh `default` | các FSM trên | L2.18-19, L5.11 (localparam); L5.18 quy tắc 4 (default) | ✅ |
| Mở rộng dấu bằng `{{EXT_W{p[MSB]}}, p}` | parallel.v:63-78, shared4.v:96-99 | L3.34: "to sign extend a 2's complement number you just replicate the MSB" | ✅ Ví dụ trong slide gần như giống hệt |
| Nhân có dấu `x0 * W0_0` với `signed` | parallel.v:100-102 | Slide không dạy `signed` trong tính toán (chỉ xuất hiện ở L6.15, đoạn đọc file) | ➖ Phải tự giải thích: hai toán hạng đều `signed` thì phép nhân mới theo bù 2 |
| Pipeline 3 tầng có cờ valid đi kèm (`v_s1`, `v_s2`) | parallel.v:98-114 | Không có trong slide | ➖ Phần mở rộng, phải giải thích từ đầu |
| Dùng chung 4 bộ nhân, mux hệ số theo trạng thái | shared4.v:68-90 | L8.29-31 (Multi-Cycle Shared Multiplier, Shared Conditional Multiplier) | ✅ Liên hệ tốt để giải thích parallel với shared. L8.30 có số diện tích 15990 so với 47500 để minh họa |
| Cây cộng `(e0 + e1) + (e2 + e3)` | parallel.v:108-110 | L8.27-28 (chain và tree multiplier, delay 8.37 so với 5.75) | ✅ Cùng ý tưởng, slide minh họa bằng phép nhân |
| Số chu kỳ mỗi bit UART `CLK_FREQ / BAUD_RATE` | uart_rx.v:16, uart_tx.v:17 | L5.22: 4 MHz / 57600 = 69 chu kỳ | ✅ Ở đây 50e6 / 115200 = 434 (làm tròn xuống từ 434,03, sai lệch 0,007%) |
| UART TX dạng FSM có start, data, stop | uart_tx.v | L5.22-23 (usart_tx, có `strt_tx`, `tx_done`) | ⚠️ Đúng ý tưởng nhưng sai kiểu FSM (xem dòng đầu) |
| Giải mã 7 đoạn `seg = {g,f,e,d,c,b,a}`, tích cực mức thấp | hex7seg.v | L5.28 xếp `abc_defg`, a ở bit cao nhất | ⚠️ **Code đúng với board, slide xếp ngược**. Manual DE2i-150 trang 34, Hình 3-11: HEX0[0] là đoạn a (trên cùng), HEX0[6] là đoạn g (giữa). Phong phải giải thích được vì sao không chép nguyên bảng mã của slide |
| `generate if` chọn kiến trúc | top.v:150-194 | L8.13-17 | ✅ |
| `function sat_data` trong RTL | unfolded.v:90-100 | L6.22-25 (function dùng cho mạch tổ hợp, chỉ dùng `=`) | ✅ |
| `` `include `` file hệ số `.vh` bên trong module | top.v:25, 86 | L6.33 | ✅ |
| Vòng `for` xóa mảng `rx_buf` trong reset | top.v:231 | L8.1-5 (for loop tổng hợp được) | ✅ |
| Reset bất đồng bộ `posedge clk or negedge rst_n` | mọi file | L4.14-16 | ✅ |
| Mạch đồng bộ 2 tầng FF cho SW, KEY, UART RX; đồng bộ reset | top.v:34-76, uart_rx.v:43-44 | Không có trong slide | ➖ Đúng quy tắc CLAUDE.md, phải giải thích từ đầu (metastability) |
| Chống dội KEY[1] bằng bộ đếm | top.v:66-73 | Không có trong slide. L5.19-21 có FSM dùng bộ đếm giữ thời gian, có thể dùng để giải thích | ➖ Trên DE2i-150, KEY đã có Schmitt trigger chống dội (manual trang 30-31), nên bộ này không bắt buộc |
| Testbench đọc file bằng `$fopen` và `$fscanf` | tb_iris_svm_core.v:267-282 | L6.17, ví dụ L6.20 | ✅ |
| Testbench dùng `task` để phát và thu UART | tb_de2_115_top.v:62-99 | L6.27-34 | ✅ |
| `$value$plusargs` để chọn file vector | cả 2 testbench | Không tìm thấy trong slide | ➖ KHÔNG THẤY TRONG SLIDE. Nguồn khác: chuẩn IEEE 1364-2005, phần system tasks (chưa mở chuẩn để ghi số mục) |
| Ràng buộc `set_input_delay` và `set_output_delay` cho KEY, SW, UART, LED | de2_115_iris_svm.sdc | L7.6-7 | ⚠️ Cú pháp đúng slide. Nhưng KEY, SW, UART là tín hiệu bất đồng bộ đã qua 2 FF, nên `set_false_path` hợp lý hơn; con số 2 ns là tự đặt. Cần thảo luận với Khang |
| Comment gần như dòng nào cũng có, phần lớn nhắc lại lệnh (ví dụ `// Clear class 0 products`) | mọi file | Quy tắc CLAUDE.md: comment ngắn, nói lý do | ⚠️ Nhiều chữ nhưng ít thông tin. Chỗ cần lý do thì lại thiếu (ví dụ vì sao `ACC_W = 2*DATA_W + 4`) |

## 4. Đối chiếu với báo cáo dự án

### 4.1 Mục 3.1-3.7 (thuật toán, kiến trúc)

| Yêu cầu báo cáo | Gói | Ghi chú |
|---|---|---|
| OvR, 3 điểm số, argmax (3.1, 3.3) | ✅ | |
| Hòa điểm chọn chỉ số nhỏ nhất (3.3) | ✅ | Testbench chỉ thử 2 kiểu hòa: (s0=s1=s2) và (s1=s2>s0). Thiếu (s0=s1>s2) và (s0=s2>s1) |
| Hệ số và vector sinh tự động (3.2, 3.4) | ⚠️ | File .vh ghi "Auto-generated by ml/train_and_export.py", nhưng **script này không có trong gói**. Không sinh lại được |
| Định nghĩa biểu diễn có dấu, làm tròn, tràn (3.2, 3.5) | ⚠️ | Có định dạng Q4.4, Q4.8, Q4.12. Không tràn với hệ số hiện tại: mỗi tích rộng 2*DATA_W bit, tổng 4 tích cần 2*DATA_W + 2 bit, cộng thêm bias (lớn nhất |-4,33| ở Q8.24 là khoảng 2^26, nhỏ hơn nhiều so với 2^35) cần thêm tối đa 1 bit. Vậy `ACC_W = 2*DATA_W + 4` dư khoảng 1 bit. Lý do chọn +4 không được ghi trong code. Nhưng cách làm tròn khi lượng tử hóa nằm trong script đã mất, không kiểm tra được. Bản unfolded làm tròn half-up bằng cộng 0,5 rồi dịch, có ghi chú |
| Biên đầu vào Q4.x | ⚠️ | Q4.12 chứa được tối đa 7,99976. Iris có chiều dài đài hoa lớn nhất 7,9, nên chỉ còn dư 0,1. Nếu PC gửi giá trị lớn hơn thì bị quấn dấu (wrap), top không bão hòa. Cần thống nhất với Vũ |
| Chia sẻ bộ nhân (3.2, 3.6) | ⚠️ | Có, nhưng xem mục 2.3: parallel dùng 0 bộ nhân nhúng. "Four shared MAC units" thực ra là 4 bộ nhân và 1 cây cộng, không có tích lũy kiểu MAC. Bộ nhân chỉ bận 3 trên 6 chu kỳ |
| Khảo sát độ rộng 8/12/16 bit (3.2) | ✅ ở core, ❌ ở top | Top và khung UART cố định 16 bit |
| Gộp chuẩn hóa vào hệ số (3.5, 3.7) | ✅ | Có cả bản folded và unfolded để so sánh |
| Hai kiến trúc cùng giao diện; nhận mẫu khi valid_in và ready_in; valid_out đi kèm nhãn; reset xóa trạng thái (3.6) | ✅ | Đã kiểm tra trong testbench (reset giữa chừng, handshake thưa) |
| Giao tiếp PC (3.2) | ✅ | Khung nhận: 0xAA, 8 byte (4 số int16 big-endian), XOR. Khung trả: 0x55, lớp, latency, XOR. Chưa thống nhất với Vũ |

### 4.2 Chương 4 (đánh giá)

| Chỉ số | Gói | Ghi chú |
|---|---|---|
| Sai lệch RTL so với mô hình tham chiếu trên 150 mẫu và vector bổ sung | ✅ 0 sai lệch | Mô hình tham chiếu là file .mem; không sinh lại được |
| Latency, II | ✅ đo trong testbench | 3/1 và 6/6 |
| Tài nguyên | ❌ | Gói không kèm báo cáo nào. Số ở mục 2.3 do mình đo thăm dò |
| Timing | ❌ | Như trên |
| Thời gian đáp ứng đầu cuối | ⚠️ | Byte latency chỉ đếm chu kỳ trong core. Chưa đo thời gian truyền UART |
| Công suất | ❌ | |
| Tái tạo được từ đầu | ❌ | Thiếu script ML. Hướng dẫn viết cho Quartus 25.1, máy Phong có Quartus 20.1.1 |

### 4.3 Phân công (chương 5)

Gói không chia theo người. Phần thuộc Phong: các core, UART, top (tạm). Testbench top và scoreboard thuộc Khang. Hệ số, vector, PC demo thuộc Vũ. Khi viết lại phải tách rõ.

### 4.4 Board: gói viết cho DE2-115

| Mục | Gói (DE2-115) | DE2i-150 (manual 4/2016) | Hệ quả |
|---|---|---|---|
| Device trong .qsf | EP4CE115F29C7, Cyclone IV E | EP4CGX150DF31 (manual trang 8), Cyclone IV GX | Phải viết .qsf mới |
| CLOCK_50 | PIN_Y2 | PIN_AJ16 | Mọi chân đều khác |
| Đèn LED | LEDG[7:0], LEDR[7:0] | LEDG[8:0], LEDR[17:0] (trang 33) | Đổi độ rộng cổng |
| KEY, SW | KEY[1:0], SW[3:0] | 4 KEY có Schmitt trigger, 18 SW không chống dội (trang 30-31) | Có thể dùng thêm SW để chọn nhiều mẫu demo hơn 8 |
| File .sof kèm theo | cho DE2-115 | | Không được nạp lên DE2i-150 |

## 5. Đối chiếu với 7 yêu cầu của thầy

| # | Yêu cầu | Gói đáp ứng? | Còn thiếu |
|---|---|---|---|
| 1 | Phân công rõ phần của từng người | ❌ | Không có chỗ nào ghi phần của Phong |
| 2 | Khảo sát (kiến trúc, số liệu có nguồn, ưu nhược, bài học) và sản phẩm thương mại | ❌ (ngoài phạm vi code) | Week2: repo 4-7 của Phong có repo-04, 05, 06 PARTIAL, repo-07 BLOCKED. Chưa có IP core hay bộ tăng tốc thương mại |
| 3 | Bảng đặc tả có mã yêu cầu, chỉ tiêu số, cách đo, trạng thái | ❌ | Chưa có. Module và testbench chưa trỏ về mã yêu cầu nào |
| 4 | Mỗi module có sơ đồ khối, bảng cổng, độ rộng, FSM, giản đồ thời gian, lý do chọn | ❌ | Chỉ có comment đầu file. Core viết liền một khối, không tách mac_unit, adder_tree, argmax3 |
| 5 | Testbench tự kiểm tra cho mọi module con và cho top | ⚠️ | Có testbench core (tốt) và top (yếu, mục 2.2). Không có testbench riêng cho uart_rx, uart_tx, hex7seg. Core không có module con để kiểm tra riêng |
| 6 | Gắn cú pháp với slide | ❌ | Chưa có. Mục 3 ở trên là điểm xuất phát |
| 7 | Cải tiến có số đo trước và sau, chạy trên board | ❌ | Chưa có số đo nào trong gói. Shared4 để bộ nhân rảnh 50% thời gian, đây là ứng viên cải tiến II 6 xuống 3 |

## 6. Kết quả week2 liên quan đến Phong

- Mô hình: `week2/scripts/iris_ovr_sanity.py` dùng cùng thiết lập với `data/split_indices.json` của gói (stratified, test_size 0.2, random_state 42). Script cho độ chính xác test 27/30, ma trận nhầm lẫn [[10,0,0],[0,8,2],[0,1,9]], gộp chuẩn hóa sai số 1,3e-15. Con số 27/30 khớp với số CLAUDE.md đã tính từ hệ số của gói. Chưa đối chiếu từng hệ số giữa hai nguồn. Script này có thể làm nền cho bộ xuất hệ số của Vũ.
- Repo 4-7 (phần khảo sát của Phong): repo-04 không có testbench cho SVM; repo-05 cần Vitis và board ZCU102; repo-06 cần Vitis HLS, thiếu header; repo-07 cần MaxCompiler và Maia DFE. Khi viết khảo sát, phần "số liệu có nguồn" của các repo này chỉ dẫn được từ README hoặc bài báo của tác giả, không tái tạo được.
- Week2 ghi Quartus 20.1.1 Lite và ModelSim 2020.1, khớp với môi trường đã kiểm tra hôm nay.

## 7. Giữ lại gì, làm lại gì

| Thành phần | Đề xuất | Lý do |
|---|---|---|
| Thuật toán, độ rộng, cách mở rộng dấu, quy tắc hòa điểm | Giữ ý tưởng, viết lại | Đúng báo cáo và slide; cần tách module con |
| iris_svm_parallel | Viết lại thành mac_unit, adder_tree, argmax3 và module ghép | Yêu cầu 4 và 5 |
| iris_svm_shared4 | Viết lại FSM theo L5.18, tách controller | Trái L5.18; cơ hội cải tiến II 3 |
| iris_svm_unfolded | Để sau, chỉ dùng nếu nhóm làm phần so sánh gộp chuẩn hóa | Không bắt buộc cho demo |
| uart_rx, uart_tx | Viết lại FSM theo L5.18, có testbench riêng mô phỏng lệch baud | Trái L5.18; lỗ hổng mục 2.2 |
| hex7seg | Giữ bảng mã (đúng manual DE2i-150), viết testbench riêng | Bảng mã đúng; thiếu testbench |
| Top | Viết mới cho DE2i-150, tách frame_parser, reset_sync, bộ điều phối | Sai board; một always quá lớn, khó giải thích |
| tb_iris_svm_core (scoreboard FIFO, đọc file .mem, thử reset giữa chừng) | Dùng làm ý tưởng, thống nhất với Khang | Thiết kế scoreboard tốt; testbench top thuộc Khang |
| File .mem (166 vector) và .vh | Dùng tạm, ghi nhãn TẠM, đến khi Vũ giao bản chính thức | Không sinh lại được |
| .qsf, .sdc, .sof | Bỏ | Sai board |

Khi lấy lại đoạn nào, ghi trong code và ghi chú: lấy từ file nào, dòng nào, vì sao dùng được, đã sửa gì.
