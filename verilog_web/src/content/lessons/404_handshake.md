---
slug: handshake
title: Bắt tay valid / ready
group: D. Thiết kế
brief: Hai khối trao dữ liệu mà không mất mẫu nào
beyond: 1
slides:
---
**Nói ngắn gọn:** bên gửi bật `valid` khi có dữ liệu. Bên nhận bật `ready` khi nhận được. Dữ liệu được chuyển ở cạnh lên của clock khi **cả hai** bằng 1.

## Lý thuyết

### Quy tắc

1. Chuyển dữ liệu khi `valid = 1` và `ready = 1` ở cạnh lên.
2. Khi `valid = 1` mà `ready = 0`, bên gửi phải **giữ nguyên** `valid` và `data`.
3. Bên gửi không được đợi `ready` rồi mới bật `valid`. Nếu bên nhận lại đợi `valid` rồi mới bật `ready` thì cả hai đợi nhau mãi.

```hinh handshake
```

Thử: để `valid = 1`, `ready = 0` và chạy vài chu kỳ. Dữ liệu không đổi. Bật `ready` thì nó mới được chuyển.

### Bộ nhận xử lý nhiều chu kỳ

Một mạch cần 3 chu kỳ cho mỗi mẫu thì hạ `ready` trong lúc bận:

```mach {in_valid=1 in_data=5} Bộ đệm một ô
module buf1 (input clk, input rst,
             input in_valid, output in_ready, input [3:0] in_data,
             output reg out_valid, input out_ready, output reg [3:0] out_data);
  assign in_ready = !out_valid || out_ready;
  always @(posedge clk)
    if (rst) out_valid <= 1'b0;
    else if (in_ready) begin
      out_valid <= in_valid;
      if (in_valid) out_data <= in_data;
    end
endmodule
```

`in_ready = 1` khi ô đang trống, hoặc khi bên sau đang lấy dữ liệu ra ngay chu kỳ này. Vế thứ hai giúp dữ liệu chạy liên tục, không có chu kỳ trống.

## Thử ngay

Bên nhận trong testbench bật `ready` ngẫu nhiên. Dãy số nhận được vẫn phải đủ và đúng thứ tự 0, 1, 2...

```chay [wave] Không mất mẫu nào
//== buf1.v
module buf1 (
  input            clk, rst,
  input            in_valid,
  output           in_ready,
  input      [3:0] in_data,
  output reg       out_valid,
  input            out_ready,
  output reg [3:0] out_data
);
  assign in_ready = !out_valid || out_ready;

  always @(posedge clk)
    if (rst) out_valid <= 1'b0;
    else if (in_ready) begin
      out_valid <= in_valid;
      if (in_valid) out_data <= in_data;
    end
endmodule
//== tb.v
module tb;
  reg clk = 0, rst = 1, in_valid = 0, out_ready = 0;
  reg [3:0] in_data = 0, expected = 0;
  wire in_ready, out_valid;
  wire [3:0] out_data;
  integer errors = 0, received = 0;

  buf1 dut (.clk(clk), .rst(rst), .in_valid(in_valid), .in_ready(in_ready), .in_data(in_data),
            .out_valid(out_valid), .out_ready(out_ready), .out_data(out_data));
  always #5 clk = ~clk;

  // bên gửi: chỉ sang số mới khi số cũ đã được nhận
  always @(posedge clk)
    if (!rst && in_valid && in_ready) in_data <= in_data + 1;

  // bên nhận: kiểm tra thứ tự
  always @(posedge clk)
    if (!rst && out_valid && out_ready) begin
      received <= received + 1;
      expected <= expected + 1;
      if (out_data !== expected) errors = errors + 1;
    end

  initial begin
    @(negedge clk) rst = 0; in_valid = 1;
    repeat (25) @(negedge clk) out_ready = $random;
    $display("nhan %0d so, %0d loi", received, errors);
    $finish;
  end
endmodule
```

```hoi
valid = 1, ready = 0 kéo dài 3 chu kỳ, rồi ready = 1 trong 1 chu kỳ. Bao nhiêu dữ liệu được chuyển?
- 4
* 1
- 3
> Chỉ có một cạnh lên mà cả hai cùng bằng 1.
```
