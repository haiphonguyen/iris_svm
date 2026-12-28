# Đồ án: phân loại hoa Iris trên FPGA

**Nói ngắn gọn:** mạch nhận 4 số đo của một bông hoa, tính 3 điểm số và trả về loài hoa có điểm cao nhất. Toàn bộ viết bằng Verilog, chạy trên board DE2i-150 ở 50 MHz.

Mọi đoạn code trong trang này là file thật của đồ án. Mỗi module có nút xem code và nút chạy testbench ngay tại chỗ. Bạn sửa code rồi chạy lại được. Code đầy đủ: [github.com/haiphonguyen/iris_svm](https://github.com/haiphonguyen/iris_svm).

## Tổng quan

```hinh prjmap
```

Dù mẫu đến từ nguồn nào, nó đều đi qua cùng một `infer_ctrl` và cùng một core. Các khối còn lại chỉ lo đưa dữ liệu vào và đưa kết quả ra.

| Nhóm | Module | Việc |
|---|---|---|
| Core SVM | `mul_unit`, `adder_tree4`, `coef_rom`, `class_score`, `argmax3`, `controller` | tính điểm và chọn lớp |
| Nhận dữ liệu | `uart_rx`, `frame_parser` | dây nối tiếp → 4 số đo |
| Điều khiển | `infer_ctrl` | chọn nguồn, bắt tay với core, đo latency |
| Trả kết quả | `resp_sender`, `uart_tx`, `bin2dec`, `hex7seg` | về máy tính và lên LED |
| Chạy không cần máy tính | `demo_rom`, `bist_rom`, `bist_ctrl` | mẫu lưu sẵn, tự kiểm tra |
| Tín hiệu ngoài | `reset_sync`, `sync_2ff`, `key_press` | đưa nút và công tắc vào miền clock |

## Phép tính cần làm

Mỗi bông hoa có 4 số đo tính bằng cm: `x0` đến `x3`. Có 3 loài: 0 là Setosa, 1 là Versicolor, 2 là Virginica. Mỗi loài `k` có 4 trọng số và một bias, lấy từ bước huấn luyện trên máy tính. Mạch tính:

`s_k = w_k0·x0 + w_k1·x1 + w_k2·x2 + w_k3·x3 + b_k`

Loài có `s_k` lớn nhất là kết quả. Nếu bằng nhau thì chọn chỉ số nhỏ hơn.

```hinh prjscore
```

Mỗi mẫu cần 12 phép nhân, 12 phép cộng và 3 phép so sánh. FPGA không huấn luyện: trọng số là hằng số nằm sẵn trong code.

### Số thực thành số nguyên

Mạch chỉ tính trên số nguyên. Mỗi số đo được nhân với 4096 (2¹²) rồi làm tròn. Cách ghi này gọi là **Q4.12**: 16 bit có dấu, 12 bit cuối là phần lẻ.

Ví dụ 4,9 cm: 4,9 × 4096 = 20070,4, làm tròn thành 20070 = `16'h4E66`.

| Đại lượng | Số bit | Vì sao |
|---|---|---|
| `x`, `w` | 16 | Q4.12, chứa được từ −8 đến gần 8 |
| tích `p` | 32 | 16 bit nhân 16 bit cần đủ 32 bit |
| tổng | 36 | 4 tích cần thêm 2 bit, bias thêm 1 bit: 35 là đủ, dùng 36 |

Tích có 24 bit phần lẻ, nên bias cũng phải lưu với 24 bit phần lẻ mới cộng được. Mạch không cắt bit ở bước nào, nên kết quả trùng từng bit với mô hình số nguyên trên máy tính. Xem thêm bài [Số có dấu](bai:signed).

## Các khối tính toán

Mỗi khối dưới đây tính xong thì lưu kết quả vào thanh ghi, nên mỗi khối mất đúng 1 chu kỳ.

### mul_unit: nhân hai số có dấu

Nhân một số đo với một trọng số. Khi `en = 1`, tích được lưu vào `p` ở cạnh lên của clock. Khi `en = 0`, `p` giữ nguyên.

```thu {DATA_W=4 a=3 b=2 en=1} mul_unit Thử mul_unit
```

- Cả `a` và `b` khai báo `signed`. Thiếu một trong hai, Verilog sẽ nhân như số không dấu và số âm cho kết quả sai.
- `p` rộng `2*DATA_W` nên không mất bit nào.

```khoi mul_unit tb_mul_unit
```

### adder_tree4: cộng 4 tích và bias

Tính `(p0 + p1) + (p2 + p3) + bias`. Ghép cặp như vậy chỉ cần 2 tầng cộng cho 4 tích. Cộng nối tiếp cần 3 tầng, chậm hơn.

Tích có 32 bit còn tổng có 36 bit, nên phải mở rộng trước khi cộng. Với số có dấu, 4 bit thêm vào là bản sao của bit dấu:

```verilog
wire signed [ACC_W-1:0] e0 = {{EXT_W{p0[PROD_W-1]}}, p0};
```

Nếu thêm số 0, một tích âm sẽ biến thành số dương rất lớn.

```khoi adder_tree4 tb_adder_tree4
```

### coef_rom: trọng số và bias

Đưa vào số lớp `cls`, nhận ra 4 trọng số và bias của lớp đó. Bên trong là một lệnh `case` đọc các hằng số từ file `coef_data.vh`, do script Python sinh ra.

```thu {cls=1} coef_rom Đổi cls để đổi bộ trọng số
```

- Core song song: `cls` cố định, Quartus biến cả khối thành hằng số.
- Core dùng chung: `cls` thay đổi theo chu kỳ, khối này thành một mux.
- Nếu file hằng số có độ rộng khác với parameter, khối `generate` gọi một module không tồn tại để việc biên dịch dừng ngay.

```khoi coef_rom tb_coef_rom
```

### class_score: điểm của một lớp

Ghép một `coef_rom`, bốn `mul_unit` và một `adder_tree4`. Đây là toàn bộ phép tính `s_k`, mất 2 chu kỳ: chu kỳ đầu ra 4 tích, chu kỳ sau ra tổng.

```khoi class_score tb_class_score
```

### argmax3: chọn lớp

So sánh ba điểm và đưa ra chỉ số của điểm lớn nhất.

```thu {ACC_W=5 s0=3 s1=3 s2=1 valid_in=1} argmax3 Thử argmax3
```

```verilog
if ((s0 >= s1) && (s0 >= s2)) best = 2'd0;
else if (s1 >= s2)            best = 2'd1;
else                          best = 2'd2;
```

Dấu `>=` quyết định khi hòa điểm: lớp có chỉ số nhỏ hơn thắng. Hãy mở code bên dưới, đổi `s0 >= s1` thành `s0 > s1` rồi chạy: testbench báo FAIL ở các ca hòa điểm.

```khoi argmax3 tb_argmax3
```

## Core: hai cách sắp xếp

Cùng các khối trên, có hai cách ghép. Kết quả của hai cách giống nhau hoàn toàn, chỉ khác diện tích và tốc độ.

### Core song song (iris_svm_parallel)

Ba `class_score` chạy cùng lúc, tức 12 phép nhân trong một chu kỳ. Bấm từng chu kỳ để xem một mẫu đi qua. Sau đó chọn 3 mẫu liên tiếp.

```hinh prjcore parallel
```

- `ready_in` luôn bằng 1 sau reset, nên mỗi chu kỳ nhận được một mẫu mới.
- `v1` và `v2` là hai bit đi cùng dữ liệu qua từng tầng. Nhờ chúng, `argmax3` biết lúc nào ba điểm số là thật.
- Đây là pipeline: khi mẫu C được nhân thì mẫu B đang được cộng và mẫu A đang được so sánh. Xem bài [Pipeline](bai:pipeline).

```khoi {ARCH=0 EXP_LAT=3 EXP_II=1} iris_svm_parallel tb_iris_core
```

### Core dùng chung bộ nhân (iris_svm_shared)

Chỉ có 4 bộ nhân và 1 bộ cộng. Chúng tính lớp 0, rồi lớp 1, rồi lớp 2.

```hinh prjcore shared
```

Đường đi của một mẫu:

| Chu kỳ | Việc |
|---|---|
| 0 | mẫu được nhận, lưu vào `x0_r`..`x3_r` |
| 1, 2, 3 | nhân với trọng số của lớp 0, 1, 2 |
| 2, 3, 4 | tích của từng lớp có trong `p0`..`p3`, đưa vào bộ cộng |
| 3, 4, 5 | `sum` có điểm của lớp 0, 1, 2 |
| 4, 5 | `s0_r` rồi `s1_r` giữ điểm của lớp 0 và lớp 1 |
| 6 | `argmax3` đưa ra nhãn |

- `x_r` cần thiết vì mẫu phải đứng yên suốt 3 lần nhân.
- `s0_r` và `s1_r` cần thiết vì ba điểm ra ở ba chu kỳ khác nhau, trong khi `argmax3` cần cả ba cùng lúc. Điểm lớp 2 ra cuối cùng nên đi thẳng vào `argmax3`.
- `m_cls` và `a_cls` là số lớp đi kèm dữ liệu, cho biết `sum` đang là điểm của lớp nào.

```khoi {ARCH=1 EXP_LAT=6 EXP_II=3} iris_svm_shared tb_iris_core
```

### controller: máy trạng thái của core dùng chung

```hinh prjfsm controller
```

Ở `MUL2`, bộ nhân làm nốt lớp 2 nên thanh ghi `x_r` sắp rảnh. Vì vậy `ready` đã bằng 1 và mẫu kế tiếp vào ngay, không phải quay về `IDLE`. Nhờ đó cứ 3 chu kỳ nhận một mẫu thay vì 4.

FSM viết theo hai khối `always`: một khối có clock giữ trạng thái, một khối `always @(*)` tính trạng thái kế tiếp và các output. Mọi FSM trong đồ án đều theo mẫu này. Xem bài [Viết FSM](bai:viet-fsm).

```khoi controller tb_controller
```

### So sánh hai core

| | Song song | Dùng chung |
|---|---|---|
| Phép nhân mỗi chu kỳ | 12 | 4 |
| Latency (nhận mẫu → có nhãn) | 3 chu kỳ | 6 chu kỳ |
| II (khoảng cách hai mẫu) | 1 chu kỳ | 3 chu kỳ |
| Logic element, cả hệ thống | 2.193 | 1.070 |
| Phần tử nhân 9 bit | 0 | 8 |

Core song song không dùng bộ nhân có sẵn nào của chip. Vì trọng số là hằng số, Quartus dựng phép nhân từ các bộ cộng. Ở core dùng chung, trọng số thay đổi theo chu kỳ nên cần bộ nhân thật.

## Nhận dữ liệu từ máy tính

### uart_rx: từ dây nối tiếp thành byte

Máy tính gửi 115.200 bit mỗi giây. Clock của board là 50 MHz, nên mỗi bit kéo dài 50.000.000 ÷ 115.200 ≈ 434 chu kỳ. Module đếm chu kỳ để biết lúc nào đọc.

```hinh prjfsm rx
```

- Tín hiệu `rx` đi qua `sync_2ff` trước khi được dùng.
- Từ cạnh xuống, chờ 217 chu kỳ để đến **giữa** start bit. Sau đó cứ 434 chu kỳ đọc một lần, nên luôn đọc ở giữa bit. Nhờ vậy tốc độ hai bên lệch 3% vẫn nhận đúng.
- UART gửi bit thấp trước, nên bit mới vào từ bên trái và thanh ghi dịch sang phải: `shreg <= {rx, shreg[7:1]};`

Testbench này dài hơn các testbench khác, có thể mất vài giây.

```khoi uart_rx tb_uart_rx
```

### frame_parser: từ byte thành mẫu

Một mẫu gồm 4 số 16 bit, tức 8 byte. Thêm một byte mở đầu và một byte kiểm tra là 10 byte.

```hinh prjframe
```

- Header `AA` cho biết khung bắt đầu ở đâu.
- Checksum là XOR của 8 byte dữ liệu. Module tính dần khi từng byte đến, rồi so với byte cuối.
- Nếu 20 ms không có byte nào, khung dở dang bị bỏ. Không có bước này, chỉ cần mất một byte là mọi khung sau đều lệch.

```hinh prjfsm frame
```

```khoi frame_parser tb_frame_parser
```

## infer_ctrl: điều khiển một lần tính

Có ba nơi có thể yêu cầu tính: máy tính, `demo_rom` và `bist_ctrl`. Module này nhận yêu cầu, chép mẫu vào `core_x0`..`core_x3`, đưa cho core và chờ kết quả.

```hinh prjfsm infer
```

- **Bắt tay:** giữ `core_valid = 1` cho đến khi `core_ready = 1`. Với core song song thì qua ngay; cách viết này đúng cho cả hai core. Xem bài [Valid / ready](bai:handshake).
- **Yêu cầu không bị mất:** xung yêu cầu chỉ dài 1 chu kỳ, nên được giữ trong `demo_pend`, `uart_pend`, `bist_pend` cho đến khi được xử lý. Nhiều yêu cầu cùng chờ thì xử lý tự kiểm tra trước, rồi UART, rồi `demo_rom`.
- **Đo latency:** `lat_cnt` đếm số chu kỳ ở trạng thái `WAIT`. Đây là số 3 hoặc 6 mà board gửi về máy tính.

```khoi infer_ctrl tb_infer_ctrl
```

## Trả kết quả

### resp_sender: gửi 4 byte trả lời

| Byte | Nội dung | Ví dụ |
|---|---|---|
| 0 | header | `55` |
| 1 | lớp | `01` |
| 2 | latency (chu kỳ) | `03` |
| 3 | byte 1 XOR byte 2 | `02` |

```hinh prjfsm resp
```

Module chỉ quyết định gửi byte nào. Việc đẩy từng bit do `uart_tx` làm.

```khoi resp_sender tb_resp_sender
```

### uart_tx: từ byte thành dây nối tiếp

Ghép `{1, din, 0}` thành 10 bit: start bit bằng 0 ở vị trí thấp nhất, stop bit bằng 1 ở vị trí cao nhất. Cứ 434 chu kỳ dịch phải một lần, bit thấp nhất đi thẳng ra dây `tx`.

```hinh prjfsm tx
```

```khoi uart_tx tb_uart_tx
```

### bin2dec và hex7seg: hiển thị

`hex7seg` đổi một mã 5 bit thành 7 đoạn sáng tắt. LED trên board sáng khi chân bằng 0.

```hinh prjhex
```

```khoi hex7seg tb_hex7seg
```

`bin2dec` tách một số 0 đến 255 thành hàng trăm, hàng chục, hàng đơn vị, để hiện được 142. Module dùng so sánh và trừ thay cho phép chia, vì mạch chia lớn hơn nhiều.

```thu {bin=142} bin2dec Đổi số nhị phân sang ba chữ số
```

```khoi bin2dec tb_bin2dec
```

## Chạy không cần máy tính

### demo_rom: 8 mẫu lưu sẵn

`SW[3:1]` chọn một trong 8 mẫu, bấm `KEY[1]` để chạy. Mẫu số 5 (Iris 56) được chọn có chủ ý: mô hình đoán sai mẫu này, nên có thể cho thấy cả trường hợp sai.

```khoi demo_rom tb_demo_rom
```

### bist_rom: 150 mẫu để tự kiểm tra

Mỗi ô chứa 68 bit: 4 số đo, nhãn thật và nhãn mà mô hình trên máy tính đưa ra. Việc đọc có clock, nên dữ liệu ra chậm một chu kỳ sau địa chỉ. Đổi lại, Quartus đặt được bảng này vào khối nhớ có sẵn của chip thay vì tốn logic element.

```khoi bist_rom tb_bist_rom
```

### bist_ctrl: chạy và chấm 150 mẫu

```hinh prjfsm bist
```

Với mỗi mẫu, module so kết quả của core với hai nhãn:

- So với **nhãn thật**: đếm vào `correct`. Kết quả là 142/150.
- So với **nhãn của mô hình**: khác là `mismatch = 1` và màn hình hiện chữ E. Điều này nghĩa là phần cứng tính sai, không phải mô hình đoán sai.

```khoi bist_ctrl tb_bist_ctrl
```

## Tín hiệu từ bên ngoài

Nút, công tắc và dây UART thay đổi bất cứ lúc nào, không theo clock. Nếu đổi đúng lúc clock lên, flip-flop có thể rơi vào trạng thái chưa rõ 0 hay 1.

### sync_2ff: hai flip-flop nối tiếp

Flip-flop thứ nhất có thể gặp trạng thái đó. Flip-flop thứ hai cho nó trọn một chu kỳ để ổn định. Mạch bên trong chỉ dùng output của flip-flop thứ hai. Xem hình ở bài [Đồng bộ tín hiệu ngoài](bai:dong-bo).

```khoi sync_2ff tb_sync_2ff
```

### reset_sync: vào reset ngay, thoát theo clock

Nhấn `KEY[0]` thì reset có tác dụng ngay lập tức. Khi thả ra, reset chỉ kết thúc ở một cạnh clock, để mọi flip-flop bắt đầu chạy trong cùng một chu kỳ.

```khoi reset_sync tb_reset_sync
```

### key_press: mỗi lần bấm một xung

Giữ nút 0,2 giây là 10 triệu chu kỳ, nhưng mạch chỉ được chạy một lần. Module chờ nút giữ nguyên trạng thái 10 ms rồi mới phát một xung dài đúng 1 chu kỳ.

```khoi key_press tb_key_press
```

## Ghép tất cả: de2i150_top

Module trên cùng chỉ nối dây và chọn nội dung hiển thị. Parameter `ARCH` chọn core lúc biên dịch: 0 là song song, 1 là dùng chung.

Testbench dưới đây gửi 10 byte vào chân `UART_RXD` của **cả hệ thống** rồi đọc 4 byte trả lời ở chân `UART_TXD`. Tốc độ UART được tăng lên cho chạy nhanh. Hãy đổi `ARCH = 0` thành `ARCH = 1` trong `tb.v`: byte latency đổi từ 3 thành 6, còn lớp giữ nguyên.

```khoi de2i150_top Chạy cả hệ thống
`timescale 1ns/1ns
module tb;
  parameter ARCH = 0;                 // 0: song song, 1: dùng chung
  localparam BIT = 160;               // 1 bit = 8 chu kỳ x 20 ns

  reg clk = 0, rxd = 1;
  reg [1:0] key = 2'b10;              // KEY[0] = 0: đang reset
  wire txd;
  wire [7:0] ledg, ledr;
  wire [6:0] h0, h1, h2, h3;

  de2i150_top #(.ARCH(ARCH), .BAUD(6_250_000), .DEBOUNCE(4)) dut (
    .CLOCK_50(clk), .KEY(key), .SW(6'b000000),
    .UART_RXD(rxd), .UART_TXD(txd), .LEDG(ledg), .LEDR(ledr),
    .HEX0(h0), .HEX1(h1), .HEX2(h2), .HEX3(h3));

  always #10 clk = ~clk;

  // ---- máy tính gửi ----
  reg [7:0] chk;
  task send_byte;
    input [7:0] b;
    integer i;
    begin
      rxd = 0; #BIT;                                  // start bit
      for (i = 0; i < 8; i = i + 1) begin rxd = b[i]; #BIT; end
      rxd = 1; #BIT;                                  // stop bit
      chk = chk ^ b;
    end
  endtask
  task send_x;                                        // một số 16 bit, byte cao trước
    input [15:0] v;
    begin send_byte(v[15:8]); send_byte(v[7:0]); end
  endtask

  // ---- máy tính nhận ----
  reg [7:0] r [0:3];
  integer k, j, n = 0;
  initial
    for (k = 0; k < 4; k = k + 1) begin
      @(negedge txd) #(BIT/2);                        // giữa start bit
      for (j = 0; j < 8; j = j + 1) begin #BIT r[k][j] = txd; end
      #BIT n = n + 1;
    end

  initial begin
    #100 key = 2'b11;
    #100;
    send_byte(8'hAA);  chk = 0;                       // header
    send_x(16'h4E66);                                 // 4.9 cm
    send_x(16'h2666);                                 // 2.4 cm
    send_x(16'h34CD);                                 // 3.3 cm
    send_x(16'h1000);                                 // 1.0 cm
    send_byte(chk);
    wait (n == 4);
    $display("tra loi: %h %h %h %h", r[0], r[1], r[2], r[3]);
    $display("lop = %0d, latency = %0d chu ky, checksum %s", r[1], r[2],
             (r[3] == (r[1] ^ r[2])) ? "dung" : "SAI");
    $display("LEDG[2:0] = %b", ledg[2:0]);
    $finish;
  end
endmodule
```

## Bản tối ưu

Kết quả đo trên bản đầu cho thấy ba chỗ có thể làm tốt hơn: độ chính xác, diện tích và tốc độ truyền UART.

### Bớt một phần ba số phép nhân (diff_score)

Để biết lớp nào lớn nhất, không cần biết từng điểm số, chỉ cần biết **hiệu** của chúng:

- `d0 = s0 − s2`
- `d1 = s1 − s2`

Hiệu của hai tổng cũng là một tổng, với trọng số bằng hiệu của hai trọng số: `d0 = (w0 − w2)·x + (b0 − b2)`. Phép trừ trọng số làm sẵn trên máy tính, nên mạch chỉ còn 2 tổng, tức 8 phép nhân thay vì 12.

```hinh prjscore diff
```

```khoi diff_score tb_diff_score
```

### Quyết định bằng hai hiệu (decide3)

| Câu hỏi | Bản chuẩn | Bản tối ưu |
|---|---|---|
| s0 ≥ s1? | so sánh 36 bit | `d0 >= d1`, 17 bit |
| s0 ≥ s2? | so sánh 36 bit | bit dấu của `d0` bằng 0 |
| s1 ≥ s2? | so sánh 36 bit | bit dấu của `d1` bằng 0 |

```thu {ACC_W=5 d0=2 d1=2 valid_in=1} decide3 Thử decide3
```

```khoi decide3 tb_decide3
```

### Core song song tối ưu (iris_svm_diff)

Cùng cấu trúc 3 tầng với core song song, chỉ nhỏ hơn: input 8 bit (**Q4.4**, bước 0,0625 cm), 8 phép nhân, tổng 17 bit. Latency vẫn 3, II vẫn 1.

```hinh prjcore diff
```

Trong trang này, testbench dùng 775 vector đầu của file vector gốc (150 mẫu Iris và 625 mẫu biên).

```khoi iris_svm_diff tb_iris_svm_diff
```

### Core dùng chung tối ưu (iris_svm_diff_shared)

4 bộ nhân tính `d0` rồi `d1`, nên chỉ cần 2 lượt thay vì 3.

```hinh prjcore dshared
```

```hinh prjfsm dshared
```

```khoi iris_svm_diff_shared tb_iris_svm_diff_shared
```

### Khung ngắn hơn (frame_parser8)

Số đo còn 8 bit nên khung còn 6 byte. Ở cùng tốc độ UART, số mẫu gửi được mỗi giây tăng 1,67 lần. FSM giống `frame_parser`, chỉ khác số byte.

```hinh prjframe 6
```

```khoi frame_parser8 tb_frame_parser8
```

### Trọng số chính xác hơn

Bản tối ưu lấy trọng số từ LDA thay cho SVM one-vs-rest. Công thức tính điểm vẫn là `w·x + b`, nên phần cứng giữ nguyên dạng, chỉ đổi hằng số. Tính trung bình trên 200 lần chia dữ liệu ngẫu nhiên, độ chính xác tăng từ 93,73% (SVM, 16 bit) lên 97,63% (LDA, 8 bit).

## Kết quả

Số liệu của cả hệ thống trên chip EP4CGX150DF31C7, Quartus 20.1.1.

| | Chuẩn, song song | Chuẩn, dùng chung | Tối ưu, song song | Tối ưu, dùng chung |
|---|---|---|---|---|
| Latency / II (chu kỳ) | 3 / 1 | 6 / 3 | 3 / 1 | 5 / 2 |
| Logic element | 2.193 | 1.070 | 891 | 716 |
| Thanh ghi | 847 | 619 | 478 | 446 |
| Phần tử nhân 9 bit | 0 | 8 | 0 | 4 |
| Fmax (MHz) | 81,2 | 74,7 | 114,9 | 140,9 |
| Công suất động (Quartus ước lượng) | 18,1 mW | 11,7 mW | 7,9 mW | 7,6 mW |
| Đúng trên 30 mẫu kiểm tra | 27 | 27 | 30 | 30 |
| Đúng trên cả 150 mẫu | 142 | 142 | 147 | 147 |
| Mẫu mỗi giây qua UART | 1.136 | 1.136 | 21.354 | chưa đo |
| Đã kiểm tra trên | board | board | board | mô phỏng, Quartus |

- Clock là 50 MHz và cả bốn bản đều có Fmax cao hơn, nên đều chạy kịp.
- Core song song tính được 50 triệu mẫu mỗi giây ở 50 MHz. Con số 1.136 là giới hạn của đường UART 115.200 baud, không phải của core. Bản tối ưu đạt 21.354 nhờ khung ngắn hơn và UART 1,5 Mbaud.

## Kiểm chứng

Mỗi module có testbench riêng, tự so kết quả và in PASS hoặc FAIL. Core được so với mô hình số nguyên trên máy tính với 150 mẫu Iris, các mẫu biên và mẫu ngẫu nhiên. Testbench còn thử mẫu vào liên tiếp, mẫu vào ngắt quãng và reset giữa chừng.

Để biết testbench có bắt được lỗi không, nhóm cố ý đưa 57 lỗi vào RTL, mỗi lần một lỗi. Cả 57 đều bị phát hiện.

Bạn tự thử được: mở testbench của một module ở trên, sửa một dòng trong tab code của module rồi bấm Chạy.

| Module | Sửa | Hậu quả |
|---|---|---|
| `mul_unit` | bỏ `signed` ở cổng `a` | số âm nhân sai |
| `adder_tree4` | đổi `p0[PROD_W-1]` thành `1'b0` | tích âm thành số dương lớn |
| `argmax3` | đổi `s1 >= s2` thành `s1 > s2` | hòa điểm chọn nhầm lớp 2 |
| `frame_parser` | đổi `byte_in == chk` thành `1'b1` | nhận cả khung bị lỗi |

```hoi
Core dùng chung có 4 bộ nhân, mỗi mẫu cần 12 phép nhân. Vì sao latency là 6 chu kỳ chứ không phải 3?
- Vì bộ điều khiển để bộ nhân rảnh một nửa thời gian
* Vì sau lần nhân cuối còn phải lưu tích, cộng và so sánh
- Vì mỗi phép nhân mất 2 chu kỳ
> 3 là II: cứ 3 chu kỳ nhận một mẫu. Latency tính từ lúc nhận đến lúc có nhãn, gồm 1 chu kỳ lưu mẫu, 3 lượt nhân và 2 tầng còn lại là cộng và so sánh.
```
