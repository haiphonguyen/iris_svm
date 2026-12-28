---
slug: bo-cong
title: Bộ cộng
group: A. Mạch số
brief: Cộng từng bit và truyền số nhớ
slides: L2.21–24, L2.30–31
---
**Nói ngắn gọn:** cộng nhị phân làm giống cộng tay: cộng từng cột từ phải sang, nhớ 1 sang cột bên trái.

## Lý thuyết

### Cộng một cột

Một cột có ba bit cần cộng: `a`, `b` và số nhớ từ cột bên phải `cin`. Tổng từ 0 đến 3 nên cần 2 bit kết quả: `sum` ở cột này và `cout` nhớ sang cột bên trái. Mạch này gọi là **full adder**.

| a + b + cin | cout | sum |
|---|---|---|
| 0 | 0 | 0 |
| 1 | 0 | 1 |
| 2 | 1 | 0 |
| 3 | 1 | 1 |

- `sum = 1` khi số bit 1 là lẻ: `a ^ b ^ cin`
- `cout = 1` khi có ít nhất hai bit 1: `(a & b) | (a & cin) | (b & cin)`

```mach {bang} Full adder
module full_adder (input a, input b, input cin, output sum, output cout);
  assign sum  = a ^ b ^ cin;
  assign cout = (a & b) | (a & cin) | (b & cin);
endmodule
```

### Cộng nhiều cột

Nối `cout` của cột này vào `cin` của cột kế tiếp. Ghép 4 full adder được bộ cộng 4 bit. Kiểu này gọi là **ripple carry**.

```mach {a=5 b=3} Bộ cộng 4 bit
module add4 (input [3:0] a, input [3:0] b, output [3:0] sum, output cout);
  wire c1, c2, c3;
  full_adder fa0 (.a(a[0]), .b(b[0]), .cin(1'b0), .sum(sum[0]), .cout(c1));
  full_adder fa1 (.a(a[1]), .b(b[1]), .cin(c1),   .sum(sum[1]), .cout(c2));
  full_adder fa2 (.a(a[2]), .b(b[2]), .cin(c2),   .sum(sum[2]), .cout(c3));
  full_adder fa3 (.a(a[3]), .b(b[3]), .cin(c3),   .sum(sum[3]), .cout(cout));
endmodule
module full_adder (input a, input b, input cin, output sum, output cout);
  assign sum  = a ^ b ^ cin;
  assign cout = (a & b) | (a & cin) | (b & cin);
endmodule
```

Số nhớ phải đi lần lượt qua từng full adder, nên bộ cộng càng nhiều bit thì càng chậm.

### Vì sao tổng cần thêm 1 bit

Hai số 4 bit lớn nhất: 15 + 15 = 30, cần 5 bit. Cộng hai số `n` bit thì kết quả đủ là `n + 1` bit. Nhân hai số `n` bit thì cần `2n` bit: 15 × 15 = 225, cần 8 bit.

### Trừ

`a − b = a + (~b) + 1`, vì `~b + 1` chính là `−b` trong bù hai. Mạch trừ là mạch cộng có thêm cổng đảo ở `b` và `cin = 1`.

## Thử ngay

Trong Verilog chỉ cần viết `+`. Phần mềm tổng hợp tự tạo mạch cộng. Ghép `{cout, sum}` ở vế trái để giữ bit nhớ.

```chay Cộng có và không giữ bit nhớ
module tb;
  reg  [3:0] a, b;
  wire [3:0] sum4;
  wire [4:0] sum5;
  assign sum4 = a + b;          // mất bit nhớ
  assign sum5 = a + b;          // đủ 5 bit

  initial begin
    $monitor("%0d + %0d :  4 bit = %0d   5 bit = %0d", a, b, sum4, sum5);
    a = 5;  b = 3;
    #10 a = 9;  b = 8;
    #10 a = 15; b = 15;
    #10 $finish;
  end
endmodule
```

```hoi
Cộng bốn số 8 bit không dấu. Kết quả cần ít nhất bao nhiêu bit để không tràn?
- 9
* 10
- 32
> 4 × 255 = 1020, cần 10 bit. Mỗi lần gấp đôi số lượng số hạng thì thêm 1 bit.
```
