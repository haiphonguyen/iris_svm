# Kiến trúc phần cứng

Yêu cầu 4 của thầy: mỗi module có sơ đồ khối, bảng cổng, độ rộng bit, FSM nếu có, giản đồ thời gian, lý do chọn và phương án đã loại. Mã yêu cầu (FR/NFR) xem `02_hardware_spec.md`.

Quy ước giản đồ thời gian: mỗi cột là một chu kỳ clock. "c0" là chu kỳ có handshake (`valid_in = ready_in = 1`). Giá trị ghi trong ô là giá trị **trong suốt chu kỳ đó** (sau cạnh lên ở đầu chu kỳ).

---

## 1. Toàn hệ thống

```
                 +----------------------------------- de2i150_top -----------------------------------+
 KEY[0] ------> | reset_sync --> rst_n (đến mọi khối)                                                  |
 KEY[1] ------> | key_press ----------- demo_go --+                                                    |
 SW[4:0],SW[17]>| sync_2ff ---- demo_idx, pc_mode |                                                    |
                |      demo_rom (30 mẫu) ---------+--> infer_ctrl ==valid/ready==> SVM core            |
 UART_RXD ----> | uart_rx --> frame_parser -------+     (FSM)    <==valid_out=====  (parallel hoặc     |
                |                                        |   |                       shared, chọn bằng |
 UART_TXD <---- | uart_tx <-- resp_sender <-- send_resp -+   +--> kết quả, latency   generate ARCH)    |
                |                                                   |                                   |
 HEX0..7, LED <-| hex7seg x8, logic LED <---------------------------+                                   |
                +-------------------------------------------------------------------------------------+
```

Hai đường vào, một core:
- **Demo:** SW[4:0] chọn mẫu trong `demo_rom`, nhấn KEY[1] thì `key_press` tạo một xung, `infer_ctrl` đưa mẫu vào core, kết quả hiện ra HEX và LED.
- **PC:** `uart_rx` nhận byte, `frame_parser` ghép thành 4 đặc trưng và kiểm tra checksum, `infer_ctrl` đưa vào core, kết quả qua `resp_sender` và `uart_tx` trả về PC.

Phần của Phong: toàn bộ, kể cả testbench top và scoreboard (Phong kiêm phần của Khang từ 2026-12-15).

---

## 2. Core parallel: `iris_svm_parallel`

### Sơ đồ khối
```
 x0..x3 ──┬──> class_score (CLASS=0): coef_rom(0) → 4 × mul_unit → adder_tree4 ──> s0 ─┐
          ├──> class_score (CLASS=1): coef_rom(1) → 4 × mul_unit → adder_tree4 ──> s1 ─┼──> argmax3 ──> valid_out,
          └──> class_score (CLASS=2): coef_rom(2) → 4 × mul_unit → adder_tree4 ──> s2 ─┘              pred_class, score0..2
 valid_in & ready_in = accept ──> [v1] ──> [v2] ──────────────────────────────────────────> (valid_in của argmax3)
                        (mul_en)    (add_en)
```
Tổng cộng 3 class_score = 12 mul_unit + 3 adder_tree4, cộng 1 argmax3. Mỗi mũi tên qua một khối là một tầng thanh ghi.

### Giản đồ thời gian (3 mẫu A, B, C liên tiếp)
| | c0 | c1 | c2 | c3 | c4 | c5 |
|---|---|---|---|---|---|---|
| valid_in / x | A | B | C | - | - | - |
| ready_in | 1 | 1 | 1 | 1 | 1 | 1 |
| p (12 tích) | | A | B | C | | |
| v1 | 0 | 1 | 1 | 1 | 0 | |
| s0..s2 | | | A | B | C | |
| v2 | | | 1 | 1 | 1 | 0 |
| valid_out, pred_class | | | | **A** | **B** | **C** |

Latency 3, II 1: mỗi chu kỳ nhận một mẫu mới, kết quả ra sau 3 chu kỳ.

### Lý do chọn và phương án đã loại
- **3 tầng (nhân | cộng | so sánh):** mỗi tầng chỉ có một phép toán lớn, nên đường dài nhất ngắn. Phương án đã loại: làm cả nhân, cộng và so sánh trong một chu kỳ (latency 1). Khi đó đường tổ hợp gồm bộ nhân 16×16, ba tầng cộng 36 bit và hai bộ so sánh 36 bit nối tiếp, khó đạt 50 MHz khi đổi sang bộ nhân bằng logic.
- **Cây cộng thay vì chuỗi** (L8.27-28): `(p0+p1)+(p2+p3)` sâu 2 tầng cộng, còn `((p0+p1)+p2)+p3` sâu 3 tầng.
- **`ready_in = rst_n`:** core không bao giờ bận, nên không cần FSM. `ready_in = 0` khi reset để bên ngoài thấy rõ core chưa sẵn sàng.
- **Tách `class_score`:** gom 4 bộ nhân và 1 cây cộng của một loài vào một module, để parallel chỉ cần 3 dòng khởi tạo, dễ đọc và giải thích được "12 = 3 × 4".

---

## 3. Core shared: `iris_svm_shared` và `controller`

### Sơ đồ khối
```
            +-- controller (FSM) --+   cls, mul_en, load_x, ready
 valid_in ->|  IDLE→MUL0→MUL1→MUL2 |-------------------+
            +----------------------+                   |
 x0..x3 --[x_r]--(load_x)--> 4 × mul_unit --> p0..p3 --+--> adder_tree4 --> sum --+--> s0_r (a_cls=0)
                    ^          (en = mul_en)           |      (en=m_valid)        +--> s1_r (a_cls=1)
                    |                                  |                          |
           coef_rom(cls) -- w0..w3 ------------------+ |                          +--------> s2 (a_cls=2, đi thẳng)
           coef_rom(cls) -- bias --[m_bias]-------------+                                    |
           tag: mul_en,cls --[m_valid,m_cls]--[a_valid,a_cls]                    argmax3(s0_r, s1_r, sum)
```
Chỉ có 4 `mul_unit` và 1 `adder_tree4`, dùng lần lượt cho loài 0, 1, 2 (ý tưởng dùng chung bộ nhân ở L8.29-31).

### FSM của controller (viết theo L5.18)
```
          valid_in=0
           +--+
           v  |
        +------+  valid_in   +------+      +------+      +------+
 reset->| IDLE |------------>| MUL0 |----->| MUL1 |----->| MUL2 |
        +------+  (load_x)   +------+      +------+      +------+
           ^                    ^                           |  |
           |                    +--- valid_in (OVERLAP=1) --+  |
           +-------------------- còn lại ----------------------+
```
| Trạng thái | ready | load_x | mul_en | cls |
|---|---|---|---|---|
| IDLE | 1 | = valid_in | 0 | 0 |
| MUL0 | 0 | 0 | 1 | 0 |
| MUL1 | 0 | 0 | 1 | 1 |
| MUL2 | OVERLAP | OVERLAP & valid_in | 1 | 2 |

Mã hóa trạng thái 2 bit bằng `localparam` (L2.18-19). Có nhánh `default` đưa về IDLE.

### Giản đồ thời gian, OVERLAP=1, hai mẫu A và B liên tiếp
| | c0 | c1 | c2 | c3 | c4 | c5 | c6 | c7 | c8 | c9 |
|---|---|---|---|---|---|---|---|---|---|---|
| state | IDLE | MUL0 | MUL1 | MUL2 | MUL0 | MUL1 | MUL2 | IDLE | | |
| ready_in | 1 | 0 | 0 | **1** | 0 | 0 | 1 | 1 | | |
| handshake | A | | | **B** | | | | | | |
| x_r | | A | A | A | B | B | B | | | |
| p (cls) | | | A0 | A1 | A2 | B0 | B1 | B2 | | |
| sum (cls) | | | | A0 | A1 | A2 | B0 | B1 | B2 | |
| s0_r / s1_r | | | | | A0 / - | A0 / A1 | A0 / A1 | B0 / A1 | B0 / B1 | |
| valid_out | | | | | | | **A** | | | **B** |

Đọc bảng: mẫu A vào ở c0 và ra ở c6, nên latency là 6. Mẫu B vào ở c3, nên II là 3. Ở c5, argmax3 đọc `s0_r = A0`, `s1_r = A1`, `sum = A2`, và ghi kết quả của A vào thanh ghi ở cuối c5. B0 chỉ ghi vào `s0_r` ở cuối c6, **sau** khi A đã được đọc, nên hai mẫu không lẫn nhau. Đây là điều kiện để chồng lấn an toàn. Testbench kiểm tra bằng 250 mẫu liên tiếp.

Với OVERLAP=0, controller về IDLE sau MUL2 và nhận mẫu B ở c4, nên II = 4.

### Lý do chọn và phương án đã loại
- **Thanh ghi x_r:** 4 đặc trưng phải giữ nguyên trong 3 chu kỳ nhân, trong khi bên gửi được phép đổi dữ liệu ngay sau handshake.
- **Bias đi cùng tích (`m_bias`):** ROM xuất bias của loài đang **nhân**, nhưng cây cộng làm việc với tích của chu kỳ **trước**. Vì vậy bias phải được trễ 1 chu kỳ để gặp đúng tích của nó. Lỗi cố ý `shared_bias_not_aligned` (bỏ thanh ghi này) làm sai 1852 kiểm tra.
- **s2 đi thẳng vào argmax3:** không cần thanh ghi `s2_r`, nhờ vậy latency 6 thay vì 7 và tiết kiệm 36 FF.
- **Tham số OVERLAP thay vì hai module:** chỉ một dòng logic khác nhau (`ready` ở MUL2), nên so sánh trước và sau cải tiến chỉ đổi đúng một yếu tố (quy tắc so sánh trong CLAUDE.md).
- **Phương án đã loại, II 6 như gói tham khảo:** FSM có 6 trạng thái (IDLE, C0, C1, C2, ACC2, DECIDE), bộ nhân rảnh 3/6 chu kỳ. Bản này nhận mẫu mới ngay khi bộ nhân rảnh.
- **Phương án đã loại, 1 bộ nhân dùng 12 lần:** nhỏ hơn nữa nhưng II 12. Báo cáo chọn 4 bộ nhân (mục 3.6).
- **Phương án đã loại, bộ tích lũy thật (MAC 1 bộ nhân + thanh ghi cộng dồn):** cần 4 chu kỳ cho mỗi loài. Với 4 đặc trưng, nhân song song 4 rồi cộng cây là cách tự nhiên hơn.

---

## 4. Từng module core

### mul_unit (FR-03)
| Cổng | Hướng | Độ rộng | Ghi chú |
|---|---|---|---|
| clk, rst_n, en | vào | 1 | en = 1 thì nạp tích mới |
| a, b | vào | DATA_W, signed | đặc trưng, trọng số |
| p | ra | 2·DATA_W, signed | tích chính xác, có thanh ghi |

Latency 1. Lý do có thanh ghi ngay sau bộ nhân: bộ nhân là phần chậm nhất, nên ngắt đường tại đây. Phương án đã loại: không có thanh ghi (tổ hợp), khi đó đường bộ nhân + cây cộng nằm chung một chu kỳ.

### adder_tree4 (FR-03)
| Cổng | Hướng | Độ rộng | Ghi chú |
|---|---|---|---|
| p0..p3 | vào | 2·DATA_W, signed | 4 tích |
| bias | vào | ACC_W, signed | cùng thang với tích (2·FRAC bit lẻ) |
| en | vào | 1 | |
| sum | ra | ACC_W, signed | có thanh ghi |

Mở rộng dấu bằng phép ghép (L3.34), cây 2 tầng. Quy tắc độ rộng `ACC_W ≥ 2·DATA_W + 3` ghi trong chú thích đầu file; testbench kiểm tra trường hợp xấu nhất.

### argmax3 (FR-04, FR-05, FR-07)
| Cổng | Hướng | Độ rộng | Ghi chú |
|---|---|---|---|
| valid_in | vào | 1 | s0..s2 thuộc một mẫu hoàn chỉnh |
| s0, s1, s2 | vào | ACC_W, signed | |
| valid_out, pred_class | ra | 1, 2 | có thanh ghi |
| score0..2 | ra | ACC_W | chốt cùng lúc với nhãn |

Logic: `if (s0>=s1 && s0>=s2) 0 else if (s1>=s2) 1 else 2`. Dùng `>=` (không phải `>`) để mọi kiểu hòa đều về lớp nhỏ hơn. Phương án đã loại: so sánh 2 tầng có thanh ghi giữa, không cần vì chỉ có 2 bộ so sánh.

### coef_rom (FR-02, FR-09)
| Cổng | Hướng | Độ rộng | Ghi chú |
|---|---|---|---|
| cls | vào | 2 | 0, 1, 2; 3 cho ra toàn 0 |
| w0..w3 | ra | DATA_W, signed | |
| bias | ra | ACC_W, signed | |

Mạch tổ hợp: `case` chọn hằng số (giống mux L5.25). Giá trị lấy từ `coef_data.vh` (sinh bằng `model/standard/gen_data.py`). Thư mục include quyết định định dạng. Có thêm một khối `generate` dừng biên dịch nếu độ rộng trong file không khớp `DATA_W`.
- Phương án đã loại, truyền 15 hệ số qua `parameter` (cách của gói tham khảo): danh sách tham số dài, phải lặp lại ở mọi chỗ khởi tạo.
- Phương án đã loại, đọc file bằng `$readmemh` trong `initial`: CLAUDE.md cấm `initial` trong RTL.

### class_score (FR-03, FR-08)
Gồm 1 coef_rom (cls là hằng số) + 4 mul_unit + 1 adder_tree4. Latency 2. Chỉ dùng trong parallel.

---

## 5. Module hệ thống

### sync_2ff (NFR-06)
`d_async` → FF `meta` → FF `q`. Tham số `WIDTH` và `RESET_VAL` (giá trị nghỉ: 1 cho KEY và UART, 0 cho SW). Latency 2. Chỉ dùng cho các bit độc lập với nhau. Một bus dữ liệu nhiều bit liên quan thì không đồng bộ từng bit được, nhưng dự án không có trường hợp đó.

### reset_sync (NFR-06)
Hai FF có reset bất đồng bộ từ KEY[0]. Khi nhả nút, một số 1 "đi" qua 2 FF, nên `rst_n_sync` lên 1 ở cạnh clock thứ 2. Bật reset: ngay lập tức. Nhả reset: đồng bộ.

### key_press (FR-11)
`sync_2ff` + 1 FF nhớ giá trị cũ, `press = cũ & ~mới` (cạnh xuống). Ra một xung 1 chu kỳ, trễ 3 chu kỳ sau khi nhấn. Không có bộ chống dội, vì KEY trên DE2i-150 đã có Schmitt trigger (manual trang 30). Nếu dùng nút không có chống dội thì phải thêm bộ đếm (bài sửa code ở `08_viva_qa.md`).

### uart_rx (FR-12, FR-13, NFR-11)
| Cổng | Hướng | Độ rộng | Ghi chú |
|---|---|---|---|
| rx_async | vào | 1 | chân UART_RXD, nghỉ = 1 |
| data | ra | 8 | byte nhận được |
| valid | ra | 1 | xung 1 chu kỳ |
| frame_err | ra | 1 | xung 1 chu kỳ: stop bit = 0, byte bị bỏ |

Tham số: `CLK_FREQ`, `BAUD`. `CLKS_PER_BIT = 434`, `HALF_BIT = 217`.

FSM (L5.18) điều khiển bộ đếm (L5.19):
```
 IDLE --cạnh xuống--> START --giữa start bit, rx=0--> DATA --8 bit--> STOP --giữa stop bit--> IDLE
                        |                                               (rx=1: valid; rx=0: frame_err)
                        +--giữa start bit, rx=1 (gai nhiễu)--> IDLE
```
| Trạng thái | Đầu ra của FSM |
|---|---|
| IDLE | clr_baud, clr_bit |
| START | clr_baud khi half_bit |
| DATA | khi full_bit: clr_baud, shift |
| STOP | khi full_bit: clr_baud, done hoặc ferr |

Giản đồ (đơn vị: bit time, mỗi bit 434 chu kỳ):
```
 rx      ‾‾‾\____start____/‾d0‾\__d1__/ ... \__d7__/‾‾stop‾‾‾‾‾
 state   IDLE |START (217)| DATA ...........................|STOP|IDLE
 lấy mẫu            ^ giữa start    ^ giữa d0 ...  ^ giữa d7      ^ giữa stop -> valid
```
Lý do:
- **Lấy mẫu giữa bit:** chịu được lệch baud (thử ±3 %).
- **Bắt đầu theo cạnh xuống chứ không theo mức thấp:** tránh nhận byte rác khi đường truyền nằm ở 0 lâu (break hoặc rút cáp). Lỗi này được phát hiện khi viết testbench và đã sửa.
- **Bộ đếm 16 bit cố định:** Verilog-2001 không có `$clog2`; 16 bit đủ cho baud từ khoảng 763 trở lên ở 50 MHz.
- Phương án đã loại, lấy mẫu 16 lần mỗi bit và bỏ phiếu: chống nhiễu tốt hơn nhưng phức tạp hơn; cáp RS-232 ngắn không cần.

### uart_tx (FR-12)
| Cổng | Hướng | Độ rộng | Ghi chú |
|---|---|---|---|
| start, din | vào | 1, 8 | start bị bỏ qua khi đang bận |
| tx | ra | 1 | lấy thẳng từ FF |
| busy | ra | 1 | |
| done | ra | 1 | xung sau stop bit (giống `tx_done` ở L5.23) |

FSM 2 trạng thái: IDLE --start--> SEND --10 bit--> IDLE. Thanh ghi dịch 10 bit `{1, data, 0}`, bit 0 nối thẳng ra chân. Dịch phải và chèn 1 từ trái, nên sau stop bit đường truyền tự ở mức nghỉ.

Lý do: chân TX lấy từ một FF thì không có gai nhiễu khi FSM đổi trạng thái. Phương án đã loại: mux theo trạng thái (gói tham khảo), cần nhiều nhánh hơn.

### frame_parser (FR-12, FR-13)
FSM: `WAIT_HDR --0xAA--> PAYLOAD --8 byte--> CHECK --byte checksum--> WAIT_HDR`. Có bộ đếm thời gian chờ: không có byte nào trong `TIMEOUT_CYCLES` (20 ms) thì bỏ khung dở dang. Dữ liệu được dịch vào thanh ghi 64 bit (byte đầu nằm ở bit cao, tức big-endian), XOR tích lũy. Đặc trưng chỉ được chép ra khi checksum đúng.
- Lý do có timeout: nếu mất một byte, khung sau sẽ lệch đi mãi mãi. `tb_frame_parser` thử đúng trường hợp này.
- Phương án đã loại, kiểm tra header bằng cách tìm 0xAA ở bất kỳ đâu: dữ liệu có thể chứa 0xAA (testbench có khung toàn 0xAA).

### resp_sender (FR-12)
FSM: `IDLE --send--> LOAD --> WAIT --tx_done--> LOAD ...` (4 byte) `--> IDLE`. Một mux chọn byte theo chỉ số: 0x55, lớp, latency, lớp XOR latency.

### infer_ctrl (FR-06, FR-11, FR-12, FR-14)
FSM: `IDLE --có yêu cầu và sender rảnh--> ISSUE --core_ready--> WAIT --core_valid_out--> IDLE`.
- Hai cờ chờ (`demo_pend`, `uart_pend`) giữ yêu cầu đến khi được phục vụ.
- Ở ISSUE, `core_valid = 1` cho đến khi core sẵn sàng, đúng quy tắc handshake.
- Bộ đếm latency về 0 tại cạnh handshake và tăng 1 mỗi chu kỳ chờ. Kết quả ghi lại là `lat_cnt + 1` (chính là chu kỳ có valid_out).
- `send_resp` là **thanh ghi**, trễ 1 chu kỳ sau khi kết quả được chốt. Lỗi thật đã gặp: bản đầu phát `send_resp` cùng chu kỳ với lúc chốt, nên `resp_sender` đọc phải lớp của lần **trước**. Lỗi cố ý `ctrl_send_too_early` tái hiện đúng lỗi này và `tb_de2i150_top` bắt được.

### demo_rom (FR-11)
`case` tổ hợp, 30 mẫu test (sắp theo chỉ số Iris: 0-9 setosa, 10-19 versicolor, 20-29 virginica) cùng nhãn thật. `valid = (idx < 30)`. Nội dung: `rtl/generated/standard/rom/demo_rom_data.vh`, sinh tự động.

### hex7seg (FR-11)
`case` tổ hợp: mã 0-15 hiện chữ số hex, 16 hiện '-', 17 hiện 'P', còn lại tắt. Đầu ra `{g,f,e,d,c,b,a}`, tích cực thấp, theo Hình 3-11 của manual (khác thứ tự trong L5.28).

---

## 6. Top: `de2i150_top`

Tham số: `ARCH` (0 parallel, 1 shared), `OVERLAP`, `CLK_FREQ`, `BAUD`, `RX_TIMEOUT`. Core được chọn bằng `generate if` (L8.13-17), nên hai kiến trúc là hai file `.sof` từ cùng một mã nguồn.

| Điều khiển | Ý nghĩa |
|---|---|
| KEY[0] | reset |
| KEY[1] | chạy một lần (chế độ demo) |
| SW[4:0] | mẫu 0..29 |
| SW[17] | 0 demo, 1 PC |

| Hiển thị | Ý nghĩa |
|---|---|
| HEX7 HEX6 | số mẫu (thập phân); "--" nếu > 29; "PC" ở chế độ PC |
| HEX5 | lớp thật của mẫu demo |
| HEX3 HEX2 | latency đo được (hex): 03 hoặc 06 |
| HEX0 | lớp dự đoán; '-' nếu chưa chạy mẫu đang chọn |
| LEDG[2:0] | lớp dự đoán, một LED cho mỗi lớp (one-hot) |
| LEDG[3] | đang hiện kết quả |
| LEDG[4] / LEDG[5] | dự đoán đúng / sai (demo) |
| LEDG[6] | khung PC lỗi (checksum hoặc stop bit) |
| LEDG[7] | đảo mỗi lần nhận một byte UART |
| LEDG[8] | kiến trúc: tắt parallel, sáng shared |
| LEDR[7:0] | số lần suy luận |
| LEDR[17] | đang ở chế độ PC |

Quyết định thiết kế:
- **Ẩn kết quả cũ:** khi gạt SW sang mẫu khác, HEX0 hiện '-' cho đến khi nhấn KEY[1]. Nhờ vậy người xem không bị nhầm kết quả của mẫu trước là của mẫu đang chọn.
- **Số mẫu dạng thập phân bằng 2 phép so sánh** (`>= 20`, `>= 10`), không dùng phép chia.
- **Board chỉ chạy Q4.12:** khung UART cố định 16 bit. Các bản 8 và 12 bit được đo ở mức core (`06_results.md`).

## 7. `board_io_test`
Mạch riêng để thử từng chân trước khi nạp mạch SVM: SW đến LEDR, KEY đến LEDG[3:0], HEX4-0 hiện SW ở dạng hex, HEX7-5 hiện bộ đếm 0,5 s, LEDG[8] nhấp nháy 1 Hz, UART gửi lại nguyên byte nhận được (echo). Xem `board_test_plan.md`.

## 8. Khác biệt chính so với gói tham khảo

| Điểm | Gói AI | Thiết kế này |
|---|---|---|
| Phân rã module | core liền một khối | 8 module core, 10 module hệ thống |
| Kiểu FSM | gộp một always | theo L5.18, ở cả 6 FSM |
| Shared II | 6 | 3 (OVERLAP=1) hoặc 4 |
| Hệ số | 15 parameter truyền qua mọi tầng | `coef_rom` + include theo định dạng |
| UART RX bắt đầu | theo mức | theo cạnh, có thử lệch baud và break |
| Khung PC dở dang | có timeout | có timeout (giữ ý tưởng của gói) |
| KEY | có bộ chống dội 10 ms | không cần (board có Schmitt trigger) |
| Board | DE2-115 | DE2i-150, chân lấy từ manual có số trang |
| Hiển thị | 3 HEX, 8+8 LED | 8 HEX (số mẫu, lớp thật, latency, dự đoán), 9+18 LED |
