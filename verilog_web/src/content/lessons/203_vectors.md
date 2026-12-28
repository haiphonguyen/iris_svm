---
slug: so-va-vector
title: Số và vector
group: B. Ngôn ngữ Verilog
brief: Viết hằng số, lấy bit, ghép bit
slides: L2.6–7, L2.15–16, L3.32–34
---
**Nói ngắn gọn:** vector là một nhóm dây có đánh số. Hằng số nên ghi rõ số bit và hệ đếm, ví dụ `8'hA5`.

## Lý thuyết

### Cách viết hằng số

`<số bit>'<hệ đếm><giá trị>`

| Viết | Nghĩa |
|---|---|
| `4'b1010` | 4 bit, nhị phân |
| `8'hA5` | 8 bit, hex |
| `8'd165` | 8 bit, thập phân |
| `16'b1010_0101_1111_0000` | dấu `_` chỉ để dễ đọc |
| `4'bxxxx`, `4'bz` | toàn x, toàn z |
| `-8'sd3` | số −3, 8 bit, có dấu |
| `25` | không ghi gì: 32 bit, có dấu |

Giá trị ngắn hơn số bit thì được thêm 0 ở phía cao: `8'b11` là `0000_0011`. Dài hơn thì bị cắt phía cao: `4'hA5` chỉ còn `5`.

### Vector

```verilog
wire [7:0] data;     // 8 dây: data[7] là bit cao nhất, data[0] thấp nhất
```

Nên luôn viết `[cao:thấp]` và kết thúc ở 0.

### Lấy bit và ghép bit

```hinh slice
```

- `a[3]`: một bit
- `a[7:4]`: một đoạn, hai chỉ số phải là hằng số
- `a[i]`: chỉ số được phép là tín hiệu, sinh ra mux
- `a[i +: 4]`: 4 bit bắt đầu từ `i`, `i` được phép là tín hiệu
- `{a, b}`: ghép, `a` nằm ở phía bit cao
- `{4{a}}`: lặp `a` 4 lần

Ghép bit cũng dùng được ở vế trái: `{cout, sum} = a + b;`

Lấy đoạn và ghép bit không tốn cổng logic nào, chỉ là cách nối dây.

## Thử ngay

```chay Tách và ghép byte
module tb;
  reg  [15:0] word;
  wire [7:0]  hi, lo;
  wire [15:0] swapped;
  wire [3:0]  low4;

  assign hi      = word[15:8];
  assign lo      = word[7:0];
  assign swapped = {lo, hi};
  assign low4    = word;          // 16 bit vào 4 bit: mất 12 bit cao

  initial begin
    word = 16'hBEEF;
    #1 $display("hi=%h lo=%h swapped=%h low4=%h", hi, lo, swapped, low4);
    $display("lap lai: %b", {3{2'b10}});
    $display("8'b11 = %b    4'hA5 = %h", 8'b11, 4'hA5);
  end
endmodule
```

Tab *Kết quả* có cảnh báo về chỗ mất bit. Quartus và ModelSim cũng có cảnh báo tương tự, đừng bỏ qua.

## Lỗi hay gặp

- Viết `10` khi muốn nói nhị phân: `10` là số mười. Phải viết `2'b10`.
- Thiếu số bit trong phép ghép: `{a, 1}` bị lỗi vì không biết `1` dài bao nhiêu. Viết `{a, 1'b1}`.
- Đảo chiều: khai báo `[7:0]` thì không được lấy `a[0:3]`.

```hoi
a = 8'b1111_0000. Giá trị của {a[3:0], a[7:4]} là gì?
- 8'b1111_0000
* 8'b0000_1111
- 8'b1111_1111
> Đoạn a[3:0] = 0000 viết trước nên nằm ở phía cao, a[7:4] = 1111 nằm ở phía thấp.
```
