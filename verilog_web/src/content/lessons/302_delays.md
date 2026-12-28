---
slug: do-tre
title: Độ trễ trong mô phỏng
group: C. Mô phỏng và kiểm thử
brief: Dấu # đặt ở đâu thì có nghĩa gì
slides: L2.41–50, L5.30–35
---
**Nói ngắn gọn:** `#` chỉ có tác dụng trong mô phỏng, phần mềm tổng hợp bỏ qua nó. Đặt `#` ở các vị trí khác nhau thì ý nghĩa khác nhau.

## Lý thuyết

### Ba vị trí của #

| Viết | Nghĩa |
|---|---|
| `#5 a = b;` | đợi 5, rồi mới đọc `b` và gán |
| `a = #5 b;` | đọc `b` ngay, đợi 5, rồi gán |
| `a <= #5 b;` | đọc `b` ngay, hẹn gán sau 5, và chạy tiếp câu sau mà không đợi |

### Độ trễ của dây và cổng

```verilog
assign #3 y = a & b;      // y đổi sau 3 đơn vị
and #(2, 3) g1 (y, a, b); // lên 1 trễ 2, xuống 0 trễ 3
```

Độ trễ kiểu này có tính **quán tính**: xung vào ngắn hơn độ trễ thì bị bỏ qua, không ra tới output. Cổng thật cũng lọc mất các xung quá ngắn như vậy.

### Gai (glitch)

Khi hai đường tới cùng một cổng có độ trễ khác nhau, output có thể nhảy sai trong chốc lát rồi mới về đúng. Đó là gai.

Trong mạch dùng flip-flop, gai ở giữa hai cạnh clock không gây hại, miễn là tín hiệu đã ổn định trước cạnh lên. Nhưng **không được** dùng tín hiệu tổ hợp làm clock hoặc reset bất đồng bộ, vì một gai cũng đủ kích hoạt.

## Thử ngay

`y = a | ~a` về lý thuyết luôn bằng 1. Cổng NOT trễ 2 nên khi `a` xuống 0, có 2 ns cả hai input đều bằng 0.

```chay [wave] Gai do lệch độ trễ
`timescale 1ns/1ps
module tb;
  reg a = 1, p = 0;
  wire n, y, q;

  assign #2 n = ~a;
  assign    y = a | n;      // lẽ ra luôn bằng 1
  assign #4 q = p;          // xung ngắn hơn 4 ns bị lọc

  initial begin
    #10 a = 0;
    #10 a = 1;
    #5  p = 1;
    #2  p = 0;              // xung 2 ns
    #10 p = 1;
    #8  p = 0;              // xung 8 ns
    #10 $finish;
  end
endmodule
```

Phóng to quanh t = 10 ns để thấy gai ở `y`. Với `q`: xung 2 ns biến mất, xung 8 ns đi qua.

```chay [step] Ba vị trí của #
module tb;
  reg [3:0] b = 1, x, y, z;
  initial begin
    #5 x = b;
    y = #5 b;
    z <= #5 b;
    $display("t=%0t  x=%0d y=%0d z=%0d", $time, x, y, z);
    #6 $display("t=%0t  x=%0d y=%0d z=%0d", $time, x, y, z);
    $finish;
  end
  initial #7 b = 9;
endmodule
```

`y` đọc `b` ở t = 5 nên được 1, dù gán ở t = 10. `z` đọc `b` ở t = 10 nên được 9.

```hoi
assign #5 y = a; a lên 1 trong 3 ns rồi về 0. y có xung không?
- Có, trễ 5 ns
* Không
> Xung ngắn hơn độ trễ bị lọc mất.
```
