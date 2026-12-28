---
slug: tu-kiem-tra
title: Testbench tự kiểm tra
group: C. Mô phỏng và kiểm thử
brief: Máy tự báo PASS hoặc FAIL
slides: L3.14–17, L6.11–21, L6.32–34
---
**Nói ngắn gọn:** testbench tốt tự tính đáp án, tự so sánh và in ra PASS hoặc FAIL. Người không phải ngồi soi dạng sóng.

## Lý thuyết

### Mẫu cơ bản

```verilog
task check;
  input [7:0] got, expected;
  begin
    total = total + 1;
    if (got !== expected) begin
      errors = errors + 1;
      $display("FAIL t=%0t got=%h expected=%h", $time, got, expected);
    end
  end
endtask
```

Ba điểm cần có:

1. Dùng `!==`, không dùng `!=`. Nếu output là `x`, `got != expected` cho ra `x` và `if` coi là sai, nên lỗi bị bỏ qua.
2. In đủ thông tin để tìm lỗi: thời gian, input, giá trị nhận được, giá trị đúng.
3. Cuối cùng in tổng số ca và số lỗi. Nếu tổng số ca bằng 0 thì testbench chưa kiểm tra gì cả.

### Đáp án lấy từ đâu

| Cách | Khi nào dùng |
|---|---|
| Tính lại trong testbench theo cách khác | mạch nhỏ |
| Tính trước bằng Python, ghi ra file, đọc bằng `$readmemh` hoặc `$fscanf` | mạch tính toán |
| So với một thiết kế cũ đã đúng | khi tối ưu lại mạch |

Không chép lại y nguyên công thức của DUT vào testbench. Nếu công thức sai thì cả hai cùng sai và vẫn PASS.

### Chọn dữ liệu thử

- **Thử hết** nếu ít bit: 2 input 4 bit chỉ có 256 trường hợp.
- **Giá trị biên:** 0, lớn nhất, nhỏ nhất, −1, hai số bằng nhau.
- **Ngẫu nhiên:** nhiều trường hợp bằng `$random`.
- **Trình tự:** reset giữa chừng, `en` tắt bật, dữ liệu liên tiếp không nghỉ.

### Testbench có bắt được lỗi không

Sửa sai một dòng của DUT rồi chạy lại. Testbench phải báo FAIL. Nếu vẫn PASS thì testbench còn thiếu.

## Thử ngay

DUT dưới đây có lỗi. Chạy, đọc dòng FAIL để tìm ra, rồi sửa.

```chay [out] Tìm lỗi nhờ testbench
//== max2.v
module max2 (
  input  signed [7:0] a,
  input  signed [7:0] b,
  output signed [7:0] y
);
  assign y = (a[7:0] > b[7:0]) ? a : b;
endmodule
//== tb.v
module tb;
  reg  signed [7:0] a, b;
  wire signed [7:0] y;
  reg  signed [7:0] expected;
  integer i, total, errors;

  max2 dut (.a(a), .b(b), .y(y));

  task check;
    begin
      #1 expected = b;
      if (a > b) expected = a;
      total = total + 1;
      if (y !== expected) begin
        errors = errors + 1;
        if (errors <= 3)
          $display("FAIL a=%0d b=%0d  got=%0d expected=%0d", a, b, y, expected);
      end
    end
  endtask

  initial begin
    total = 0; errors = 0;
    a = 5;    b = 3;    check;
    a = -1;   b = 1;    check;
    a = 127;  b = -128; check;
    a = -7;   b = -7;   check;
    for (i = 0; i < 200; i = i + 1) begin
      a = $random; b = $random; check;
    end
    if (errors == 0) $display("PASS: %0d ca, 0 loi", total);
    else             $display("FAIL: %0d ca, %0d loi", total, errors);
    $finish;
  end
endmodule
```

### Đọc file dữ liệu

```chay [out] Đọc vector từ file
//== add.v
module add (input [7:0] a, b, output [8:0] s);
  assign s = a + b;
endmodule
//== tb.v
module tb;
  reg  [7:0] a, b;
  reg  [8:0] expected;
  wire [8:0] s;
  integer fd, n, total = 0, errors = 0;

  add dut (.a(a), .b(b), .s(s));

  initial begin
    fd = $fopen("vectors.txt", "r");
    if (fd == 0) begin
      $display("FAIL: khong mo duoc file");
      $finish;
    end
    n = $fscanf(fd, "%d %d %d", a, b, expected);
    while (n == 3) begin
      #1 total = total + 1;
      if (s !== expected) begin
        errors = errors + 1;
        $display("FAIL %0d + %0d = %0d, dung ra %0d", a, b, s, expected);
      end
      n = $fscanf(fd, "%d %d %d", a, b, expected);
    end
    $fclose(fd);
    $display("%0d ca, %0d loi", total, errors);
    $finish;
  end
endmodule
//== vectors.txt
0 0 0
1 2 3
200 100 300
255 255 510
```

```hoi
Testbench in "PASS: 0 ca, 0 lỗi". Kết luận gì?
- Mạch đúng
* Testbench chưa kiểm tra gì
> Không có ca nào thì không có lỗi nào. Luôn in và xem cả tổng số ca.
```
