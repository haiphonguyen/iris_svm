---
slug: thanh-ghi
title: Thanh ghi, bộ đếm và thanh ghi dịch
group: A. Mạch số
brief: Ghép flip-flop thành khối dùng được
slides: L5.5–10
---
**Nói ngắn gọn:** nhiều flip-flop dùng chung clock thành một thanh ghi. Thêm mạch tổ hợp ở phía trước để tính giá trị kế tiếp, ta có bộ đếm, thanh ghi dịch và mọi mạch tuần tự khác.

## Lý thuyết

### Mẫu chung của mạch tuần tự

Mọi mạch tuần tự đều có hai phần:

1. **Thanh ghi** giữ giá trị hiện tại.
2. **Mạch tổ hợp** tính giá trị kế tiếp từ giá trị hiện tại và input.

Ở mỗi cạnh lên, giá trị kế tiếp được ghi vào thanh ghi.

### Bộ đếm

Giá trị kế tiếp = giá trị hiện tại + 1. Bấm **Tự chạy** để clock tự chạy.

```mach Bộ đếm 3 bit
module counter3 (input clk, input rst, input en, output reg [2:0] q);
  always @(posedge clk)
    if (rst)     q <= 3'd0;
    else if (en) q <= q + 3'd1;
endmodule
```

Nhìn sơ đồ: output của thanh ghi quay lại bộ cộng rồi vào lại thanh ghi. Bộ đếm 3 bit đếm 0 đến 7 rồi về 0, vì 7 + 1 = 8 cần 4 bit nên bit cao bị bỏ.

Muốn đếm đến 9 rồi về 0 thì phải kiểm tra: nếu `q == 9` thì giá trị kế tiếp là 0.

### Thanh ghi dịch

Mỗi flip-flop lấy giá trị của flip-flop đứng trước nó. Sau mỗi chu kỳ, cả dãy dịch một vị trí.

```mach {si=1} Thanh ghi dịch 4 bit
module shift4 (input clk, input rst, input si, output reg [3:0] q);
  always @(posedge clk)
    if (rst) q <= 4'b0000;
    else     q <= {q[2:0], si};
endmodule
```

Dùng để nhận dữ liệu từng bit một (ví dụ UART) hoặc làm trễ tín hiệu vài chu kỳ.

### Phát hiện cạnh

Lưu giá trị cũ của tín hiệu vào một flip-flop. Nếu lúc này bằng 1 mà chu kỳ trước bằng 0 thì tín hiệu vừa lên.

```mach {song} Phát hiện cạnh lên
module rise (input clk, input rst, input d, output pulse);
  reg d_old;
  always @(posedge clk)
    if (rst) d_old <= 1'b0;
    else     d_old <= d;
  assign pulse = d & ~d_old;
endmodule
```

## Thử ngay

```chay [wave] Bộ đếm 0 đến 9
//== mod10.v
module mod10 (
  input            clk,
  input            rst,
  output reg [3:0] q,
  output           last
);
  assign last = (q == 4'd9);

  always @(posedge clk)
    if (rst || last) q <= 4'd0;
    else             q <= q + 4'd1;
endmodule
//== tb.v
module tb;
  reg clk = 0, rst = 1;
  wire [3:0] q;
  wire last;

  mod10 dut (.clk(clk), .rst(rst), .q(q), .last(last));

  always #5 clk = ~clk;

  initial begin
    #12 rst = 0;
    #250 $finish;
  end
endmodule
```

```hoi
Clock 50 MHz. Muốn có một xung mỗi giây thì bộ đếm phải đếm bao nhiêu chu kỳ, cần bao nhiêu bit?
- 50 chu kỳ, 6 bit
- 50.000.000 chu kỳ, 20 bit
* 50.000.000 chu kỳ, 26 bit
> 2 mũ 25 = 33.554.432 chưa đủ, 2 mũ 26 = 67.108.864 thì đủ.
```
