# Tra cứu Verilog

## Khung code

### Mạch tổ hợp

```verilog
module name (
  input  [7:0] a, b,
  input        sel,
  output [7:0] y
);
  assign y = sel ? b : a;
endmodule
```

### Thanh ghi có reset và enable

```verilog
always @(posedge clk)
  if (rst)     q <= 0;
  else if (en) q <= d;
```

### FSM

```verilog
localparam IDLE = 2'd0, RUN = 2'd1, DONE = 2'd2;
reg [1:0] state, next;

always @(posedge clk)
  if (rst) state <= IDLE;
  else     state <= next;

always @(*) begin
  next = state;
  case (state)
    IDLE:    if (start) next = RUN;
    RUN:     if (last)  next = DONE;
    default: next = IDLE;
  endcase
end
```

### Testbench

```verilog
module tb;
  reg clk = 0, rst = 1;
  always #5 clk = ~clk;
  initial begin
    @(negedge clk) rst = 0;
    repeat (20) @(negedge clk);
    $finish;
  end
endmodule
```

## Hằng số

| Viết | Nghĩa |
|---|---|
| `4'b1010` | 4 bit, nhị phân |
| `8'hA5` | 8 bit, hex |
| `8'd165` | 8 bit, thập phân |
| `8'sd5`, `-8'sd5` | 8 bit có dấu |
| `4'bx`, `4'bz` | toàn x, toàn z |
| `16'b1010_0101` | `_` chỉ để dễ đọc |
| `25` | 32 bit, có dấu |

## Khai báo

| Viết | Nghĩa |
|---|---|
| `wire [7:0] a;` | 8 dây |
| `wire signed [7:0] a;` | 8 dây, đọc có dấu |
| `reg [7:0] q;` | gán trong always hoặc initial |
| `reg [7:0] mem [0:15];` | 16 ô, mỗi ô 8 bit |
| `integer i;` | số nguyên 32 bit có dấu, dùng cho vòng lặp |
| `parameter N = 8;` | hằng số đổi được khi gọi module |
| `localparam S0 = 2'd0;` | hằng số trong module |
| `genvar i;` | biến chạy của generate |

## Toán tử

| Viết | Nghĩa |
|---|---|
| `+ - * / %` | cộng, trừ, nhân, chia, chia lấy dư |
| `~ & \| ^ ~^` | đảo, AND, OR, XOR, XNOR từng bit |
| `&a \|a ^a` | gộp các bit của a thành 1 bit |
| `! && \|\|` | phủ định, và, hoặc: kết quả 1 bit |
| `== !=` | so sánh, có x thì ra x |
| `=== !==` | so sánh cả x và z, chỉ dùng trong testbench |
| `< <= > >=` | lớn bé |
| `<< >>` | dịch, thêm 0 |
| `>>>` | dịch phải giữ dấu, vế trái phải signed |
| `c ? x : y` | c đúng thì x, sai thì y |
| `{a, b}` | ghép bit |
| `{4{a}}` | lặp 4 lần |
| `a[7:4]` | đoạn bit cố định |
| `a[i +: 4]` | 4 bit từ i trở lên |

## Lệnh hệ thống

| Viết | Nghĩa |
|---|---|
| `$display("...", a)` | in ngay |
| `$write("...", a)` | in, không xuống dòng |
| `$strobe("...", a)` | in ở cuối thời điểm |
| `$monitor("...", a)` | in mỗi khi có thay đổi |
| `$time` | thời gian hiện tại |
| `$random` | số ngẫu nhiên 32 bit có dấu |
| `$signed(a)`, `$unsigned(a)` | đổi cách đọc dấu |
| `$clog2(n)` | số bit cần để đếm n giá trị |
| `$readmemh("f.hex", mem)` | nạp file hex vào mảng |
| `$fopen $fscanf $fdisplay $fclose` | đọc, ghi file |
| `$finish` | kết thúc mô phỏng |

## Định dạng khi in

| Viết | Nghĩa |
|---|---|
| `%b %h %d %o` | nhị phân, hex, thập phân, bát phân |
| `%0d` | thập phân, không có khoảng trắng thừa |
| `%s %c` | chuỗi, ký tự |
| `%t` | thời gian |
| `%m` | tên module đang chạy |

## Thuật ngữ

| Từ | Nghĩa |
|---|---|
| RTL | cách viết mô tả thanh ghi và mạch tổ hợp ở giữa |
| DUT | mạch đang được thử trong testbench |
| Synthesis | tổng hợp: đổi code thành cổng và flip-flop |
| Netlist | danh sách phần tử và dây nối sau tổng hợp |
| Latch | phần tử nhớ theo mức, thường sinh ra do viết thiếu trường hợp |
| Flip-flop | phần tử nhớ theo cạnh clock |
| LE | logic element, đơn vị logic của FPGA Cyclone IV |
| LUT | bảng tra dùng để tạo hàm logic trong LE |
| Slack | thời gian dư so với chu kỳ clock |
| Fmax | tần số clock cao nhất mà mạch chạy đúng |
| Latency | số chu kỳ từ lúc vào đến lúc có kết quả |
| II | số chu kỳ giữa hai lần nhận mẫu |
| Race | kết quả phụ thuộc thứ tự chạy của các khối |
| Metastability | output flip-flop lơ lửng vì vi phạm setup hoặc hold |

## Công cụ mô phỏng của trang này

Trang có trình compile và mô phỏng Verilog-2001 riêng, chạy ngay trong trình duyệt. Những thứ chưa hỗ trợ:

- mảng nhiều chiều, mảng instance
- UDP (`primitive`), khối `specify`
- SystemVerilog (`logic`, `always_ff`, `interface`...)

Kết quả cuối cùng của một dự án vẫn phải kiểm tra lại bằng ModelSim và Quartus.
