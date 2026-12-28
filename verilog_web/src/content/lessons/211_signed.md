---
slug: signed
title: Số có dấu và độ rộng bit
group: B. Ngôn ngữ Verilog
brief: Tính toán không sai dấu, không mất bit
beyond: 1
slides:
---
**Nói ngắn gọn:** khai báo `signed` cho **mọi** toán hạng. Chỉ một toán hạng unsigned là cả biểu thức thành unsigned. Kết quả phải khai báo đủ bit.

## Lý thuyết

### Mở rộng bit

Khi số 4 bit được dùng ở chỗ cần 8 bit, Verilog thêm 4 bit phía trước:

- unsigned: thêm 0
- signed: chép bit dấu

```hinh signext
```

### Một toán hạng unsigned làm hỏng cả biểu thức

```verilog
reg signed [7:0] a;     // a = -5
reg        [7:0] b;     // b = 3, không signed
if (a < b) ...          // so sánh 251 < 3: sai
```

Các chi tiết hay bị quên, kết quả đều là **unsigned** dù tín hiệu gốc là signed:

- lấy đoạn bit: `a[7:0]`
- ghép bit: `{a, b}`
- hằng số có ghi hệ đếm nhưng không có `s`: `8'd3`. Viết `8'sd3`, hoặc `3` không ghi gì thì vẫn là signed.

Dùng `$signed(...)` để đọc lại thành có dấu.

### Số bit của kết quả

| Phép tính | Số bit đủ để không tràn |
|---|---|
| `a` (m bit) + `b` (n bit) | max(m, n) + 1 |
| cộng K số n bit | n + ⌈log₂K⌉ |
| `a` (m bit) × `b` (n bit) | m + n |

Ví dụ: 4 tích, mỗi tích 16 bit. Cộng lại cần 16 + 2 = 18 bit.

### Verilog tính với bao nhiêu bit

Với `+ - *`, Verilog lấy số bit lớn nhất trong các toán hạng **và vế trái**, mở rộng tất cả lên số bit đó rồi mới tính. Nên `sum9 = a8 + b8` giữ được bit nhớ.

Nhưng nếu phép tính nằm trong `{ }`, hoặc là một vế của phép so sánh, thì vế trái không được tính vào. `{a8 + b8}` chỉ có 8 bit và mất bit nhớ.

### Số fixed-point

Mạch không có dấu phẩy. Ta tự quy ước vị trí của nó. Định dạng **Q4.12** dùng 16 bit: 4 bit phần nguyên (tính cả bit dấu), 12 bit phần lẻ. Số thực = số nguyên trong mạch ÷ 2¹².

- 1,5 → 1,5 × 4096 = 6144
- cộng hai số cùng định dạng: cộng như số nguyên
- nhân Q4.12 với Q4.12: tích có 24 bit phần lẻ (Q8.24)

Muốn đưa tích về Q4.12 thì dịch phải 12 bit bằng `>>>`, và phải kiểm tra kết quả còn nằm trong khoảng cho phép không.

## Thử ngay

```chay Sai dấu và đúng dấu
module tb;
  reg signed [7:0] a, b;
  reg        [7:0] u;
  reg signed [15:0] p_ok, p_bad;
  reg        [8:0]  s9;
  reg        [7:0]  x, y;
  reg signed [15:0] q1, q2;
  reg signed [31:0] q;

  initial begin
    a = -5; b = 3; u = 3;
    $display("a < b (cung signed)      = %b", a < b);
    $display("a < u (co unsigned)      = %b", a < u);

    p_ok  = a * b;
    p_bad = a * u;
    $display("a*b = %0d    a*u = %0d", p_ok, p_bad);

    x = 200; y = 100;
    s9 = x + y;     $display("s9 = x + y     : %0d", s9);
    s9 = {x + y};   $display("s9 = {x + y}   : %0d", s9);

    $display("-20 >>> 2 = %0d     -20 >> 2 = %0d", -8'sd20 >>> 2, -8'sd20 >> 2);

    q1 = 6144;      // 1.5 trong Q4.12
    q2 = -8192;     // -2.0 trong Q4.12
    q  = q1 * q2;   // Q8.24
    $display("1.5 * -2.0 = %f", q / 16777216.0);
  end
endmodule
```

```hoi
a là signed 8 bit bằng −1. Biểu thức a > 8'd0 cho kết quả gì?
* 1 (đúng), vì 8'd0 là unsigned
- 0 (sai), vì −1 nhỏ hơn 0
- x
> 8'd0 không có s nên cả phép so sánh là unsigned: 255 > 0 là đúng. Viết a > 0 hoặc a > 8'sd0.
```
