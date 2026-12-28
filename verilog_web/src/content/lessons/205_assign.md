---
slug: assign
title: assign
group: B. Ngôn ngữ Verilog
brief: Mạch tổ hợp trong một dòng
slides: L3.30–35, L3.41–45
---
**Nói ngắn gọn:** `assign y = biểu_thức;` tạo một mạch luôn tính biểu thức và đưa ra `y`. Vế phải đổi thì `y` đổi theo.

## Lý thuyết

### Cú pháp

```verilog
assign y = a & b;          // y phải là wire
wire z = a | b;            // cách viết gọn
assign {cout, sum} = a + b + cin;
```

### Chọn bằng ? :

`điều_kiện ? giá_trị_nếu_đúng : giá_trị_nếu_sai`

Lồng nhiều cái để có nhiều lựa chọn. Xuống dòng cho dễ đọc:

```mach {score=7} Chọn nhiều mức
module level (input [3:0] score, output [1:0] rank);
  assign rank = (score >= 12) ? 2'd3 :
                (score >= 8)  ? 2'd2 :
                (score >= 4)  ? 2'd1 :
                                2'd0;
endmodule
```

### Mỗi dây chỉ một nguồn

Hai câu `assign` vào cùng một dây là hai cổng cùng đẩy giá trị vào một dây. Khi chúng khác nhau, dây thành `x`. Trên chip, phần mềm tổng hợp sẽ báo lỗi.

```chay [wave] Hai nguồn vào một dây
module tb;
  reg a, b;
  wire y;
  assign y = a;
  assign y = b;      // sai: y đã có nguồn
  initial begin
    $monitor("a=%b b=%b  y=%b", a, b, y);
    a = 0; b = 0;
    #10 b = 1;
    #10 a = 1;
    #10 $finish;
  end
endmodule
```

### Không tự nối vòng

`assign y = en ? d : y;` đưa output quay lại chính nó. Mạch này là một **latch**, không phải mạch tổ hợp. Muốn nhớ giá trị, dùng flip-flop.

## Khi nào dùng assign, khi nào dùng always @(*)

Cả hai cho cùng loại mạch. Biểu thức ngắn thì dùng `assign`. Nhiều trường hợp thì `always @(*)` với `case` dễ đọc hơn.

```hoi
Có assign y = a + 1; ở thời điểm nào y được tính lại?
- Mỗi cạnh lên của clock
* Mỗi khi a đổi
- Một lần lúc bắt đầu
> assign là mạch tổ hợp, không liên quan đến clock.
```
