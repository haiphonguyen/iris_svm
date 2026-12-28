---
slug: mach-to-hop
title: Bảng chân trị và mạch tổ hợp
group: A. Mạch số
brief: Từ yêu cầu ra bảng, từ bảng ra mạch
slides: L2.21–22, L3.30–31
---
**Nói ngắn gọn:** mạch tổ hợp là mạch mà output chỉ phụ thuộc vào input lúc này, không nhớ gì về quá khứ. Mô tả đầy đủ nó bằng một bảng chân trị.

## Lý thuyết

### Bảng chân trị

Bảng liệt kê output cho **mọi** trường hợp input. `n` input có 2ⁿ hàng.

Ví dụ: có ba người biểu quyết `a`, `b`, `c`. Output `y = 1` khi có ít nhất hai người đồng ý.

### Từ bảng ra công thức

1. Tìm các hàng có `y = 1`.
2. Mỗi hàng viết thành một phép AND: bit bằng 1 giữ nguyên, bit bằng 0 thì đảo.
3. OR các hàng lại.

Với mạch biểu quyết, bốn hàng có `y = 1` là 011, 101, 110, 111:

`y = (~a & b & c) | (a & ~b & c) | (a & b & ~c) | (a & b & c)`

### Rút gọn

Hàng 011 và 111 chỉ khác nhau ở `a`, nên gộp thành `b & c`. Làm tương tự, công thức còn:

`y = (a & b) | (a & c) | (b & c)`

```mach {bang} Biểu quyết 2 trên 3
module vote (input a, input b, input c, output y);
  assign y = (a & b) | (a & c) | (b & c);
endmodule
```

Phần mềm tổng hợp tự rút gọn giúp ta. Khi viết Verilog, hãy viết công thức dễ đọc nhất.

### Độ trễ

Input đổi thì output không đổi ngay. Tín hiệu mất một khoảng thời gian rất ngắn để đi qua mỗi cổng. Đường đi qua nhiều cổng nhất quyết định mạch chạy được nhanh đến đâu. Bài [timing](bai:timing) nói kỹ phần này.

## Thử ngay

Hai cách viết có cho cùng kết quả không? Testbench thử cả 8 trường hợp.

```chay So sánh hai công thức
module tb;
  reg a, b, c;
  wire y1, y2;
  integer i;

  assign y1 = (~a & b & c) | (a & ~b & c) | (a & b & ~c) | (a & b & c);
  assign y2 = (a & b) | (a & c) | (b & c);

  initial begin
    for (i = 0; i < 8; i = i + 1) begin
      {a, b, c} = i;
      #10 $display("%b %b %b  y1=%b y2=%b", a, b, c, y1, y2);
      if (y1 !== y2) $display("  khac nhau!");
    end
  end
endmodule
```

```hoi
Mạch tổ hợp có 5 input 1 bit. Bảng chân trị có bao nhiêu hàng?
- 10
- 25
* 32
> 2 mũ 5 bằng 32.
```
