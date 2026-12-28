---
slug: tin-hieu
title: Tín hiệu số và bốn giá trị
group: A. Mạch số
brief: 0, 1, x, z nghĩa là gì
slides: L1.12–13, L2.10–12
---
**Nói ngắn gọn:** một dây trong mạch số chỉ mang mức 0 hoặc 1. Verilog thêm hai giá trị nữa để mô phỏng: `x` là chưa biết, `z` là không ai đưa giá trị vào.

## Lý thuyết

### Mức 0 và mức 1

Dây trong mạch có điện áp. Mạch số không quan tâm điện áp chính xác, chỉ xét nó thuộc vùng nào:

- điện áp thấp được đọc là **0**
- điện áp cao được đọc là **1**

Nhờ vậy, nhiễu nhỏ làm điện áp lệch một ít vẫn không làm sai giá trị. Một dây mang được một giá trị 0 hoặc 1, gọi là **1 bit**.

### Bốn giá trị trong Verilog

| Giá trị | Nghĩa | Khi nào gặp |
|---|---|---|
| `0` | mức thấp | |
| `1` | mức cao | |
| `x` | chưa biết là 0 hay 1 | thanh ghi chưa được reset, hai nguồn đưa giá trị trái nhau |
| `z` | dây hở, không có nguồn nào | quên nối cổng, bộ đệm ba trạng thái đang tắt |

`x` và `z` có trong mô phỏng. Trên chip thật, dây luôn có một điện áp nào đó, nên `x` trong mô phỏng nghĩa là "chip có thể ra 0 hoặc 1, không đoán trước được".

```hinh fourval
```

### x lan truyền thế nào

Cổng logic cho ra `x` khi kết quả phụ thuộc vào bit chưa biết. Nếu kết quả đã chắc chắn thì không:

- `0 & x = 0`, vì AND với 0 luôn bằng 0
- `1 & x = x`, vì kết quả bằng chính bit chưa biết
- `1 | x = 1`
- `x + 1 = x`: phép cộng có một bit `x` thì cả kết quả thành `x`

## Thử ngay

`q` không được gán giá trị đầu nên mang `x`. Bấm **Chạy** rồi xem tab *Dạng sóng*: phần đỏ là `x`.

```chay x và z trong mô phỏng
module tb;
  reg  a, q;
  wire y_and, y_or, floating;

  assign y_and = a & q;
  assign y_or  = a | q;

  initial begin
    $monitor("t=%0t  a=%b q=%b  and=%b or=%b  floating=%b",
             $time, a, q, y_and, y_or, floating);
    a = 0;
    #10 a = 1;
    #10 q = 0;
    #10 q = 1;
    #10 $finish;
  end
endmodule
```

Ở t = 0, `a = 0` và `q = x`, nhưng `a & q` vẫn ra 0. Ở t = 10, `a = 1` nên `a & q` thành `x`.

## Lỗi hay gặp

- Thấy `x` trên dạng sóng: tìm thanh ghi đầu tiên có `x`, thường nó chưa được reset.
- Thấy `z` ở input của module con: gần như chắc chắn là quên nối cổng hoặc gõ sai tên dây.

```hoi
a = 1 và b = x. Giá trị của a | b là gì?
- x
* 1
- 0
> OR với 1 luôn bằng 1, dù bit còn lại là gì. Kết quả không phụ thuộc vào b nên không phải x.
```
