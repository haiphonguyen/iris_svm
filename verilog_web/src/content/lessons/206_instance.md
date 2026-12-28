---
slug: instance
title: Dùng module trong module
group: B. Ngôn ngữ Verilog
brief: Ghép mạch lớn từ mạch nhỏ
slides: L2.25–39
---
**Nói ngắn gọn:** đặt một module vào trong module khác gọi là tạo một instance. Mỗi instance là một mạch riêng trên chip.

## Lý thuyết

### Cú pháp

```verilog
full_adder fa0 (.a(x[0]), .b(y[0]), .cin(1'b0), .sum(s[0]), .cout(c1));
//   │      │     │  │
//   │      │     │  └ tín hiệu ở module cha
//   │      │     └ tên cổng của module con
//   │      └ tên của instance này
//   └ tên module
```

Nối theo tên `.cổng(tín_hiệu)` thì thứ tự không quan trọng và dễ kiểm tra. Verilog cũng cho nối theo thứ tự `full_adder fa0 (x[0], y[0], ...)`, nhưng chỉ cần nhầm một vị trí là mạch sai mà không báo lỗi. Hãy luôn nối theo tên.

### Quy tắc nối cổng

- Input của con: nối với `wire`, `reg`, hằng số hoặc biểu thức đều được.
- Output của con: phải nối với `wire`.
- Bỏ trống output không dùng: `.cout()`. Bỏ trống input thì input đó là `z`, gần như luôn là lỗi.

### Ví dụ: full adder từ hai half adder

```mach {a=1 b=1} Full adder ghép từ half adder
module full_adder (input a, input b, input cin, output sum, output cout);
  wire s1, c1, c2;
  half_adder ha1 (.a(a),  .b(b),   .s(s1),  .c(c1));
  half_adder ha2 (.a(s1), .b(cin), .s(sum), .c(c2));
  assign cout = c1 | c2;
endmodule
module half_adder (input a, input b, output s, output c);
  assign s = a ^ b;
  assign c = a & b;
endmodule
```

### Cổng có sẵn

Verilog có sẵn `and`, `or`, `not`, `xor`, `nand`, `nor`, `xnor`, `buf`. Output viết đầu tiên:

```verilog
and g1 (y, a, b);        // y = a & b
xor g2 (p, a, b, c);     // XOR ba input
```

Mô tả mạch chỉ bằng instance và cổng gọi là **structural**. Ngày nay ít ai viết từng cổng, nhưng module cấp cao nhất thường chỉ gồm instance.

### Đọc tên tín hiệu bên trong

Trong testbench có thể đọc tín hiệu bên trong bằng đường dẫn: `dut.ha1.s`. Chỉ dùng khi kiểm tra, không dùng trong thiết kế.

## Thử ngay

Tab *Sơ đồ mạch* có hộp chọn để xem bên trong từng module.

```chay [sch] Hai mức module
//== design.v
module full_adder (input a, input b, input cin, output sum, output cout);
  wire s1, c1, c2;
  half_adder ha1 (.a(a),  .b(b),   .s(s1),  .c(c1));
  half_adder ha2 (.a(s1), .b(cin), .s(sum), .c(c2));
  assign cout = c1 | c2;
endmodule

module half_adder (input a, input b, output s, output c);
  assign s = a ^ b;
  assign c = a & b;
endmodule
//== tb.v
module tb;
  reg a, b, cin;
  wire sum, cout;
  integer i;
  full_adder dut (.a(a), .b(b), .cin(cin), .sum(sum), .cout(cout));
  initial
    for (i = 0; i < 8; i = i + 1) begin
      {a, b, cin} = i;
      #10 $display("%b+%b+%b = %b%b   ben trong ha1.s=%b", a, b, cin, cout, sum, dut.ha1.s);
    end
endmodule
```

```hoi
Module top gọi half_adder 4 lần. Trên chip có bao nhiêu mạch half adder?
- 1, dùng lại 4 lần
* 4
- tùy tốc độ clock
> Mỗi instance là một mạch riêng. Muốn dùng lại một mạch nhiều lần thì phải tự thiết kế mux và bộ điều khiển.
```
