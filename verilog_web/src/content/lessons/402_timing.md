---
slug: timing
title: Timing và Fmax
group: D. Thiết kế
brief: Mạch chạy nhanh nhất được bao nhiêu
slides: L7.5–7, L7.17–22
---
**Nói ngắn gọn:** giữa hai flip-flop có mạch tổ hợp. Tín hiệu phải đi qua mạch đó xong trước cạnh clock kế tiếp. Đường chậm nhất quyết định tần số tối đa Fmax.

## Lý thuyết

### Thời gian trong một chu kỳ

Từ cạnh lên này đến cạnh lên sau, tín hiệu phải làm xong ba việc:

1. ra khỏi flip-flop thứ nhất: **t_co**
2. đi qua cổng và dây: **t_logic**
3. đứng yên trước cạnh sau: **t_su** (setup)

Chu kỳ ngắn nhất: `T_min = t_co + t_logic + t_su`

`Fmax = 1 / T_min`

### Ví dụ

| | |
|---|---|
| t_co | 0,5 ns |
| t_logic | 9,0 ns |
| t_su | 0,5 ns |
| T_min | 10 ns |
| Fmax | 100 MHz |

### Slack

Slack là thời gian còn dư: `slack = chu kỳ clock − thời gian cần`.

Clock 50 MHz có chu kỳ 20 ns. Mạch trên cần 10 ns nên slack = +10 ns. Slack âm nghĩa là mạch không chạy kịp ở tần số đó.

Phần mềm chỉ kiểm tra khi ta khai báo clock. Với Quartus, trong file `.sdc`:

```verilog
create_clock -name clk -period 20.000 [get_ports CLOCK_50]
```

### Hold

Tín hiệu mới cũng không được tới **quá sớm**. Nếu hai flip-flop nối thẳng với nhau và clock tới flip-flop thứ hai trễ hơn, dữ liệu mới có thể ghi đè dữ liệu cũ trước khi nó kịp lưu.

- Vi phạm setup: giảm tần số clock là hết.
- Vi phạm hold: giảm tần số **không** có tác dụng, phải thêm độ trễ vào đường đi. Quartus thường tự xử lý.

```hinh setuphold
```

### Làm mạch nhanh hơn

- Thêm thanh ghi ở giữa để chia đường dài thành hai đường ngắn, xem bài [pipeline](bai:pipeline).
- Đổi chuỗi cộng `((a + b) + c) + d` thành cây `(a + b) + (c + d)`: từ 3 tầng còn 2 tầng.
- Giảm số bit.

```mach {a=1 b=2 c=3 d=4} Cộng kiểu chuỗi: 3 tầng
module sum_chain (input [7:0] a, input [7:0] b, input [7:0] c, input [7:0] d, output [9:0] y);
  wire [8:0] t1;
  wire [9:0] t2;
  assign t1 = a + b;
  assign t2 = t1 + c;
  assign y  = t2 + d;
endmodule
```

```mach {a=1 b=2 c=3 d=4} Cộng kiểu cây: 2 tầng
module sum_tree (input [7:0] a, input [7:0] b, input [7:0] c, input [7:0] d, output [9:0] y);
  wire [8:0] t1, t2;
  assign t1 = a + b;
  assign t2 = c + d;
  assign y  = t1 + t2;
endmodule
```

```hoi
Đường chậm nhất cần 12,5 ns. Clock 50 MHz. Slack và Fmax là bao nhiêu?
* Slack 7,5 ns, Fmax 80 MHz
- Slack −7,5 ns, Fmax 80 MHz
- Slack 12,5 ns, Fmax 50 MHz
> Chu kỳ 20 ns trừ 12,5 ns còn 7,5 ns. Fmax = 1 / 12,5 ns = 80 MHz.
```
