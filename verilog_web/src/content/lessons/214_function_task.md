---
slug: function-task
title: Vòng lặp, function và task
group: B. Ngôn ngữ Verilog
brief: Viết gọn phần lặp lại
slides: L6.3–6, L6.22–32, L8.3–7
---
**Nói ngắn gọn:** vòng `for` trong thiết kế được trải thành nhiều mạch đặt cạnh nhau, không phải chạy nhiều lần. `function` là mạch tổ hợp có tên. `task` chủ yếu dùng trong testbench.

## Lý thuyết

### for trong thiết kế

```mach {v=179} Đếm số bit 1
module popcount (input [7:0] v, output reg [3:0] n);
  integer i;
  always @(*) begin
    n = 4'd0;
    for (i = 0; i < 8; i = i + 1)
      n = n + v[i];
  end
endmodule
```

Vòng lặp 8 lần thành 8 bộ cộng nối tiếp. Cả 8 bộ cộng tính xong trong cùng một chu kỳ. Muốn "làm nhiều lần, mỗi chu kỳ một lần" thì phải dùng bộ đếm và thanh ghi.

Điều kiện để tổng hợp được: số lần lặp phải biết trước lúc compile.

### Các vòng lặp cho testbench

| Lệnh | Dùng khi |
|---|---|
| `repeat (n) câu_lệnh` | lặp đúng n lần |
| `while (điều_kiện)` | lặp khi còn đúng |
| `forever` | lặp mãi, ví dụ tạo clock |

### function

- Trả về một giá trị qua chính tên của nó
- Không có `#`, `@`, không gọi `task`
- Tổng hợp thành mạch tổ hợp, gọi mấy lần thì có mấy mạch

```mach {a=3 b=9 c=6} Function lấy số lớn hơn
module max3 (input [3:0] a, input [3:0] b, input [3:0] c, output [3:0] y);
  function [3:0] max2;
    input [3:0] p, q;
    max2 = (p > q) ? p : q;
  endfunction
  assign y = max2(max2(a, b), c);
endmodule
```

### task

- Có thể có nhiều output hoặc không có output nào
- Được chứa `#`, `@`
- Dùng trong testbench để gói một chuỗi thao tác

### automatic

Mặc định biến trong `function` và `task` là dùng chung giữa các lần gọi. Thêm `automatic` thì mỗi lần gọi có biến riêng, cần thiết khi hàm gọi chính nó hoặc khi hai nơi gọi task cùng lúc.

## Thử ngay

```chay Task gửi dữ liệu và kiểm tra
module tb;
  reg clk = 0;
  reg [7:0] data = 0;
  integer total = 0;
  always #5 clk = ~clk;

  function [3:0] ones;
    input [7:0] v;
    integer i;
    begin
      ones = 0;
      for (i = 0; i < 8; i = i + 1) ones = ones + v[i];
    end
  endfunction

  task send;
    input [7:0] value;
    begin
      @(negedge clk);
      data  = value;
      total = total + 1;
      $display("t=%0t  gui %h, co %0d bit 1", $time, data, ones(data));
    end
  endtask

  initial begin
    send(8'h0F);
    send(8'hA5);
    repeat (2) send(8'hFF);
    $display("da gui %0d byte", total);
    $finish;
  end
endmodule
```

```hoi
always @(posedge clk) có vòng for 16 lần, mỗi lần làm một phép nhân. Mạch cần bao nhiêu bộ nhân?
- 1 bộ nhân, chạy 16 chu kỳ
* 16 bộ nhân, xong trong 1 chu kỳ
> Vòng for được trải ra. Muốn dùng 1 bộ nhân trong 16 chu kỳ thì phải viết bộ đếm và thanh ghi cộng dồn.
```
