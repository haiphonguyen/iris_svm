---
slug: toan-tu
title: Toán tử
group: B. Ngôn ngữ Verilog
brief: Bảng toán tử và mạch tương ứng
slides: L3.36–38, L3.41, L3.46
---
**Nói ngắn gọn:** mỗi toán tử thành một khối mạch. `&` tính trên từng bit, `&&` cho một kết quả đúng hoặc sai, `&a` gộp các bit của một tín hiệu.

## Lý thuyết

| Nhóm | Toán tử | Kết quả | Mạch |
|---|---|---|---|
| Số học | `+ -` | nhiều bit | bộ cộng, bộ trừ |
| | `*` | nhiều bit | bộ nhân |
| | `/ %` | nhiều bit | rất lớn và chậm, tránh dùng trừ khi chia cho hằng số 2ⁿ |
| Từng bit | `~ & \| ^ ~^` | nhiều bit | một cổng cho mỗi bit |
| Gộp bit | `&a \|a ^a ~&a ~\|a` | 1 bit | một cổng nhiều input |
| Logic | `! && \|\|` | 1 bit | kiểm tra khác 0 rồi AND, OR |
| So sánh | `== != < <= > >=` | 1 bit | bộ so sánh |
| So sánh cả x, z | `=== !==` | 1 bit | chỉ dùng trong testbench |
| Dịch | `<< >>` | nhiều bit | chỉ nối dây nếu dịch số bit cố định |
| | `>>>` | nhiều bit | dịch phải giữ dấu, vế trái phải là signed |
| Chọn | `? :` | nhiều bit | mux |
| Ghép | `{ } {n{ }}` | nhiều bit | nối dây |

### Phân biệt &, && và &a

Với `a = 4'b0110`, `b = 4'b1001`:

- `a & b` = `0000`: AND từng cặp bit
- `a && b` = `1`: cả hai đều khác 0
- `&a` = `0`: AND bốn bit của `a` với nhau
- `|a` = `1`: có ít nhất một bit 1
- `^a` = `0`: số bit 1 là chẵn

```mach {a=6 b=9} Ba kiểu AND
module and3 (input [3:0] a, input [3:0] b, output [3:0] bitwise, output logical, output reduce);
  assign bitwise = a & b;
  assign logical = a && b;
  assign reduce  = &a;
endmodule
```

### == và ===

`==` cho ra `x` nếu có bit `x` hoặc `z` làm kết quả không chắc chắn. `if (x)` được coi là sai. Vì vậy testbench phải dùng `===` hoặc `!==`: chúng so sánh cả `x` và `z` và luôn cho 0 hoặc 1.

### Thứ tự ưu tiên

Từ cao đến thấp:

1. `! ~` và các toán tử một ngôi
2. `* / %`
3. `+ -`
4. `<< >> >>>`
5. `< <= > >=`
6. `== != === !==`
7. `&`, rồi `^`, rồi `|`
8. `&&`, rồi `||`
9. `? :`

Không cần nhớ hết. Khi trộn nhiều loại, hãy thêm ngoặc.

## Thử ngay

```chay Thử các toán tử
module tb;
  reg [3:0] a, b;
  reg       q;      // chưa gán nên là x
  initial begin
    a = 4'b0110; b = 4'b1001;
    $display("a & b  = %b", a & b);
    $display("a && b = %b", a && b);
    $display("&a |a ^a = %b %b %b", &a, |a, ^a);
    $display("a << 1 = %b   a >> 1 = %b", a << 1, a >> 1);
    $display("a + b * 2 = %0d", a + b * 2);
    $display("a == b : %b   q == 1 : %b   q === 1 : %b", a == b, q == 1'b1, q === 1'b1);
    $display("-8 >>> 1 = %0d   (unsigned) %0d", -4'sd8 >>> 1, 4'd8 >>> 1);
  end
endmodule
```

## Lỗi hay gặp

- `if (a & b)` khi muốn hỏi "cả hai khác 0". Với `a = 1`, `b = 2`, `a & b` bằng 0 nên điều kiện sai. Dùng `&&`.
- `a & b == c` được hiểu là `a & (b == c)`.

```hoi
a = 4'b1111. Giá trị của !a và ~a là gì?
- 0000 và 0
* 0 và 0000
- cùng bằng 0000
> ! là phép logic nên ra 1 bit: a khác 0 nên !a = 0. ~ đảo từng bit nên ra 4 bit 0000.
```
