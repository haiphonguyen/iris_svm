---
slug: pipeline
title: Pipeline
group: D. Thiết kế
brief: Chia việc thành nhiều tầng
beyond: 1
slides:
---
**Nói ngắn gọn:** chèn thanh ghi vào giữa một mạch tổ hợp dài để chia nó thành nhiều tầng. Clock chạy nhanh hơn, và mỗi tầng xử lý một mẫu khác nhau trong cùng một lúc.

## Lý thuyết

### Hai con số cần phân biệt

- **Latency:** số chu kỳ từ lúc đưa một mẫu vào đến lúc có kết quả của mẫu đó.
- **Initiation interval (II):** số chu kỳ giữa hai lần nhận mẫu liên tiếp.

Pipeline 3 tầng có latency 3 nhưng II bằng 1: mỗi chu kỳ vẫn nhận một mẫu mới.

```hinh pipeline
```

Kéo thời gian của một tầng lên cao: tầng chậm nhất quyết định clock. Chia đều công việc cho các tầng mới có lợi.

### Viết pipeline

Mỗi tầng ghi kết quả vào thanh ghi riêng bằng `<=`. Tín hiệu `valid` đi cùng dữ liệu, qua cùng số thanh ghi:

```mach {x=3 w=5 b=2 in_valid=1} Nhân rồi cộng, 2 tầng
module mul_add (input clk, input in_valid, input [3:0] x, input [3:0] w, input [3:0] b,
                output reg out_valid, output reg [8:0] y);
  reg [7:0] p;
  reg [3:0] b_d;
  reg       v1;
  always @(posedge clk) begin
    // tầng 1
    p   <= x * w;
    b_d <= b;
    v1  <= in_valid;
    // tầng 2
    y         <= p + b_d;
    out_valid <= v1;
  end
endmodule
```

`b` cũng phải đi qua một thanh ghi (`b_d`). Nếu cộng thẳng `p + b` thì tích của mẫu cũ được cộng với `b` của mẫu mới.

**Quy tắc:** mọi tín hiệu gặp nhau ở một phép tính phải đi qua cùng số thanh ghi.

### Được và mất

| | |
|---|---|
| Được | Fmax cao hơn, nhiều mẫu mỗi giây hơn |
| Mất | thêm flip-flop, một mẫu mất nhiều chu kỳ hơn |
| Khó | khi mẫu sau cần kết quả của mẫu trước |

## Thử ngay

Đưa 3 mẫu liên tiếp vào. Kết quả ra liên tiếp, trễ 2 chu kỳ. Rồi thử thay `b_d` bằng `b` để thấy kết quả sai.

```chay [wave] Ba mẫu liên tiếp
//== mul_add.v
module mul_add (
  input            clk,
  input            in_valid,
  input      [3:0] x, w, b,
  output reg       out_valid,
  output reg [8:0] y
);
  reg [7:0] p;
  reg [3:0] b_d;
  reg       v1;

  always @(posedge clk) begin
    p   <= x * w;
    b_d <= b;
    v1  <= in_valid;

    y         <= p + b_d;
    out_valid <= v1;
  end
endmodule
//== tb.v
module tb;
  reg clk = 0, in_valid = 0;
  reg [3:0] x = 0, w = 0, b = 0;
  wire out_valid;
  wire [8:0] y;

  mul_add dut (.clk(clk), .in_valid(in_valid), .x(x), .w(w), .b(b),
               .out_valid(out_valid), .y(y));
  always #5 clk = ~clk;

  always @(negedge clk)
    if (out_valid) $display("t=%0t  y=%0d", $time, y);

  initial begin
    @(negedge clk) in_valid = 1; x = 3; w = 5; b = 1;   // 16
    @(negedge clk) x = 2; w = 7; b = 6;                 // 20
    @(negedge clk) x = 9; w = 9; b = 9;                 // 90
    @(negedge clk) in_valid = 0;
    repeat (4) @(negedge clk);
    $finish;
  end
endmodule
```

```hoi
Pipeline 4 tầng, II = 1, clock 100 MHz. Xử lý 1000 mẫu mất bao nhiêu chu kỳ?
- 4000
- 1000
* 1003
> Mẫu đầu ra sau 4 chu kỳ, sau đó mỗi chu kỳ một mẫu: 4 + 999 = 1003.
```
