---
slug: testbench
title: Testbench
group: C. Mô phỏng và kiểm thử
brief: Đưa input vào, xem output ra
slides: L3.7–20, L4.4–6
---
**Nói ngắn gọn:** testbench là một module không có cổng. Nó tạo tín hiệu, đưa vào mạch cần thử (DUT) và xem kết quả. Nó chỉ chạy trong mô phỏng, không nạp vào chip.

## Lý thuyết

### Năm phần của một testbench

```verilog
module tb;                              // 1. không có cổng
  reg  a, b;                            // 2. input của DUT: reg
  wire y;                               //    output của DUT: wire

  my_and dut (.a(a), .b(b), .y(y));     // 3. gọi DUT

  initial begin                         // 4. đưa dữ liệu vào
    a = 0; b = 0;
    #10 a = 1;
    #10 b = 1;
    #10 $finish;                        // 5. kết thúc
  end
endmodule
```

`initial` chạy một lần từ thời điểm 0. Nhiều khối `initial` và `always` chạy song song.

### Thời gian

- `#10` nghĩa là đợi 10 đơn vị thời gian.
- `` `timescale 1ns/1ps `` ở đầu file đặt đơn vị là 1 ns, độ chính xác 1 ps.
- `@(posedge clk)`: đợi đến cạnh lên kế tiếp.
- `wait (done)`: đợi đến khi `done = 1`.

### Clock và reset

```verilog
reg clk = 0;
always #10 clk = ~clk;       // chu kỳ 20 ns = 50 MHz
```

Đổi input ở cạnh **xuống** (`@(negedge clk)`), để input đứng yên lúc clock lên. Đổi đúng lúc cạnh lên thì DUT có thể thấy giá trị cũ hoặc mới tùy thứ tự chạy, gọi là **race**.

### Các lệnh hệ thống

| Lệnh | Tác dụng |
|---|---|
| `$display("a=%b", a)` | in một dòng ngay lúc đó |
| `$monitor("a=%b", a)` | in mỗi khi có tín hiệu trong danh sách đổi, chỉ gọi một lần |
| `$strobe(...)` | in vào cuối thời điểm hiện tại |
| `$time` | thời gian hiện tại |
| `$random` | số ngẫu nhiên 32 bit có dấu |
| `$finish` | kết thúc mô phỏng |

Định dạng: `%b` nhị phân, `%h` hex, `%d` thập phân, `%0d` thập phân không có khoảng trắng thừa, `%t` thời gian, `%s` chuỗi.

## Thử ngay

Module đếm có `en`. Hãy thêm vào testbench một đoạn tắt `en` trong 3 chu kỳ rồi bật lại.

```chay [wave] Testbench cho bộ đếm
//== counter.v
module counter (input clk, input rst, input en, output reg [3:0] q);
  always @(posedge clk)
    if (rst)     q <= 0;
    else if (en) q <= q + 1;
endmodule
//== tb.v
`timescale 1ns/1ps
module tb;
  reg clk = 0, rst = 1, en = 0;
  wire [3:0] q;

  counter dut (.clk(clk), .rst(rst), .en(en), .q(q));

  always #10 clk = ~clk;

  initial begin
    $monitor("t=%0t  rst=%b en=%b q=%0d", $time, rst, en, q);
    repeat (2) @(negedge clk);
    rst = 0;
    en  = 1;
    repeat (5) @(negedge clk);
    $finish;
  end
endmodule
```

Bạn có thể nhờ trang tạo testbench mẫu: viết một module ở trang [Viết code tự do](#/thu-code), chạy, rồi bấm *tạo testbench mẫu*.

## Lỗi hay gặp

- Quên `$finish`: có `always #10 clk = ~clk;` thì mô phỏng không bao giờ dừng.
- Khai báo input của DUT là `wire` rồi gán trong `initial`: lỗi kiểu.
- Quên đặt giá trị đầu cho `clk`: `~x` vẫn là `x`, clock không chạy.

```hoi
always #5 clk = ~clk; với timescale 1ns. Tần số clock là bao nhiêu?
- 200 MHz
* 100 MHz
- 50 MHz
> #5 là nửa chu kỳ. Chu kỳ 10 ns, tần số 1 / 10 ns = 100 MHz.
```
