---
slug: blocking
title: Blocking = và non-blocking <=
group: B. Ngôn ngữ Verilog
brief: Hai kiểu gán và khi nào dùng
slides: L4.17–25
---
**Nói ngắn gọn:** trong `always @(posedge clk)` dùng `<=`. Trong `always @(*)` dùng `=`. Không trộn hai kiểu cho cùng một tín hiệu.

## Lý thuyết

### Hai kiểu gán khác nhau thế nào

- `=` (blocking): tính vế phải và gán **ngay**. Câu lệnh sau thấy giá trị mới.
- `<=` (non-blocking): tính vế phải ngay, nhưng **chờ** đến khi mọi khối ở thời điểm đó chạy xong mới gán. Câu lệnh sau vẫn thấy giá trị cũ.

Bấm **Bước tiếp** để chạy song song hai kiểu:

```hinh blocking
```

### Vì sao flip-flop cần <=

Trên chip, mọi flip-flop lấy giá trị ở **cùng một** cạnh clock. Flip-flop thứ hai lấy giá trị **cũ** của flip-flop thứ nhất, vì giá trị mới chưa kịp tới. `<=` mô tả đúng điều này.

Hai module dưới đây chỉ khác nhau dấu gán. Xem sơ đồ: với `=`, cả hai thanh ghi cùng nối thẳng với `d`, nên `b` không còn trễ hơn `a` một chu kỳ.

```mach {song d=1} Dùng <= : hai thanh ghi
module shift_ok (input clk, input d, output reg a, output reg b);
  always @(posedge clk) begin
    a <= d;
    b <= a;
  end
endmodule
```

```mach {song d=1} Dùng = : d tới b sau một cạnh
module shift_bad (input clk, input d, output reg a, output reg b);
  always @(posedge clk) begin
    a = d;
    b = a;
  end
endmodule
```

Nguy hiểm hơn: nếu hai câu nằm ở hai khối `always` khác nhau, dùng `=` thì kết quả phụ thuộc khối nào chạy trước. Trình mô phỏng này có thể ra một kiểu, trình khác ra kiểu khác.

### Vì sao mạch tổ hợp cần =

Mạch tổ hợp hay có biến trung gian. Câu sau phải thấy giá trị mới của câu trước:

```verilog
always @(*) begin
  t = a & b;
  y = t | c;      // cần t mới
end
```

Dùng `<=` ở đây, `y` tính theo `t` cũ, khối phải chạy lại lần nữa mới đúng. Kết quả cuối thường vẫn đúng nhưng mô phỏng chậm hơn và dễ gây lỗi khó tìm.

### Bốn quy tắc

1. Mạch tuần tự: `<=`
2. Mạch tổ hợp trong `always`: `=`
3. Không trộn `=` và `<=` trong cùng một khối
4. Không gán một tín hiệu ở hai khối `always`

## Thử ngay

Bấm **Chạy**, mở tab *Từng bước*. Mỗi bước là một câu lệnh, có hàng đợi các giá trị chờ gán.

```chay [step] Xem từng câu lệnh
module tb;
  reg clk = 0;
  reg [3:0] a = 1, b = 2;

  always @(posedge clk) begin
    a <= b;
    b <= a;
  end

  initial begin
    #5 clk = 1;
    #1 $display("a=%0d b=%0d", a, b);
    $finish;
  end
endmodule
```

Đổi hai dấu `<=` thành `=` rồi chạy lại để so sánh.

```hoi
always @(posedge clk) begin a <= a + 1; b <= a; end   Trước cạnh lên a = 3, b = 0. Sau cạnh lên?
- a = 4, b = 4
* a = 4, b = 3
- a = 3, b = 3
> b lấy giá trị cũ của a, vì a mới chỉ được gán sau khi cả khối chạy xong.
```
