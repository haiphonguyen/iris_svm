---
slug: parameter
title: parameter và generate
group: B. Ngôn ngữ Verilog
brief: Viết một lần, dùng cho nhiều kích thước
slides: L2.18–19, L5.11–13, L8.13–17
---
**Nói ngắn gọn:** `parameter` là hằng số đổi được ở mỗi lần dùng module. `generate` tạo nhiều instance hoặc chọn mạch theo parameter.

## Lý thuyết

### parameter

```verilog
module counter #(
  parameter W   = 8,
  parameter MAX = 255
)(
  input              clk, rst,
  output reg [W-1:0] q
);
```

Khi dùng:

```verilog
counter                     c1 (...);   // W = 8, MAX = 255
counter #(.W(4), .MAX(9))   c2 (...);   // đếm 0 đến 9
```

Giá trị được chốt lúc compile. Trên chip không có "biến W" nào cả, chỉ có một bộ đếm 4 bit và một bộ đếm 8 bit.

### Ba kiểu hằng số

| | Đổi từ ngoài | Phạm vi | Dùng cho |
|---|---|---|---|
| `parameter` | được | trong module | kích thước, giới hạn |
| `localparam` | không | trong module | tên trạng thái FSM, giá trị tính từ parameter |
| `` `define `` | – | mọi file đọc sau nó | hạn chế dùng, dễ trùng tên |

### $clog2: tính số bit cần dùng

Đếm từ 0 đến `N − 1` cần `$clog2(N)` bit. Ví dụ `$clog2(10) = 4`.

```verilog
localparam CW = $clog2(N);
reg [CW-1:0] cnt;
```

### generate for

Tạo nhiều bản của cùng một mạch. Biến chạy khai báo bằng `genvar`, khối `begin` phải có tên.

```mach {a=5 b=3} Bộ cộng N bit bằng generate
module add_n #(parameter N = 4) (input [N-1:0] a, input [N-1:0] b, output [N-1:0] sum, output cout);
  wire [N:0] c;
  assign c[0] = 1'b0;
  genvar i;
  generate
    for (i = 0; i < N; i = i + 1) begin : col
      full_adder fa (.a(a[i]), .b(b[i]), .cin(c[i]), .sum(sum[i]), .cout(c[i+1]));
    end
  endgenerate
  assign cout = c[N];
endmodule
module full_adder (input a, input b, input cin, output sum, output cout);
  assign {cout, sum} = a + b + cin;
endmodule
```

Vòng lặp này chạy lúc **compile**, không chạy trên chip. Nó giống như viết tay 4 dòng `full_adder`.

### generate if

```verilog
generate
  if (USE_REG) begin : g_reg
    always @(posedge clk) y <= t;
  end else begin : g_wire
    always @(*) y = t;
  end
endgenerate
```

Chỉ nhánh được chọn mới có trên chip.

## Thử ngay

Đổi `.N(8)` thành số khác rồi xem lại sơ đồ.

```chay [sch] Một module, hai kích thước
//== design.v
module max_n #(parameter N = 4) (
  input  [N-1:0] a, b,
  output [N-1:0] y
);
  assign y = (a > b) ? a : b;
endmodule

module top (input [3:0] p, q, input [7:0] r, s, output [3:0] y4, output [7:0] y8);
  max_n          m1 (.a(p), .b(q), .y(y4));
  max_n #(.N(8)) m2 (.a(r), .b(s), .y(y8));
endmodule
//== tb.v
module tb;
  reg  [3:0] p, q;
  reg  [7:0] r, s;
  wire [3:0] y4;
  wire [7:0] y8;
  top dut (.p(p), .q(q), .r(r), .s(s), .y4(y4), .y8(y8));
  initial begin
    p = 3; q = 9; r = 200; s = 150;
    #10 $display("y4=%0d y8=%0d", y4, y8);
    $display("clog2(10)=%0d clog2(16)=%0d clog2(17)=%0d", $clog2(10), $clog2(16), $clog2(17));
  end
endmodule
```

`$clog2` có từ Verilog-2005. Quartus và ModelSim đều hỗ trợ.

```hoi
Muốn đếm được giá trị đúng bằng N (từ 0 đến N, không phải N − 1) thì cần bao nhiêu bit?
- $clog2(N)
* $clog2(N + 1)
> Có N + 1 giá trị khác nhau. Ví dụ N = 8: $clog2(8) = 3 bit chỉ tới 7, còn $clog2(9) = 4.
```
