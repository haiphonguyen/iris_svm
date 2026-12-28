---
slug: cong-logic
title: Cổng logic
group: A. Mạch số
brief: NOT, AND, OR, XOR và ký hiệu
slides: L1.30, L2.25–27
---
**Nói ngắn gọn:** cổng logic nhận vài bit và cho ra một bit theo quy tắc cố định. Mọi mạch số đều ghép từ các cổng này và flip-flop.

## Lý thuyết

| Cổng | Output bằng 1 khi | Verilog |
|---|---|---|
| NOT | input bằng 0 | `~a` |
| AND | tất cả input bằng 1 | `a & b` |
| OR | có ít nhất một input bằng 1 | `a \| b` |
| XOR | hai input khác nhau | `a ^ b` |
| NAND | ngược với AND | `~(a & b)` |
| NOR | ngược với OR | `~(a \| b)` |
| XNOR | hai input giống nhau | `~(a ^ b)` |

Vòng tròn nhỏ ở đầu ra của ký hiệu nghĩa là đảo.

Bấm vào `a`, `b` để đổi giá trị. Hàng đang xét trong bảng được tô màu.

```mach {bang} AND, OR, XOR
module gates (input a, input b, output y_and, output y_or, output y_xor);
  assign y_and = a & b;
  assign y_or  = a | b;
  assign y_xor = a ^ b;
endmodule
```

```mach {bang} NAND, NOR, XNOR
module gates_n (input a, input b, output y_nand, output y_nor, output y_xnor);
  assign y_nand = ~(a & b);
  assign y_nor  = ~(a | b);
  assign y_xnor = ~(a ^ b);
endmodule
```

### Hai cách dùng hay gặp

- **AND để cho qua hoặc chặn:** `d & en`. Khi `en = 1`, output bằng `d`. Khi `en = 0`, output bằng 0.
- **XOR để đảo có điều kiện:** `d ^ inv`. Khi `inv = 0`, output bằng `d`. Khi `inv = 1`, output bằng `~d`.

```mach Chặn và đảo có điều kiện
module use_gates (input d, input en, input inv, output passed, output flipped);
  assign passed  = d & en;
  assign flipped = d ^ inv;
endmodule
```

### Cổng có nhiều input

XOR của nhiều bit bằng 1 khi số bit 1 là **số lẻ**. Đây là cách tính bit parity.

## Thử ngay

Đổi công thức của `y` rồi chạy lại. Tab *Sơ đồ mạch* vẽ lại theo code của bạn.

```chay [live] Tự ghép cổng
module my_gate (input a, input b, input c, output y);
  assign y = (a & b) | ~c;
endmodule
```

```hoi
a ^ a bằng bao nhiêu?
* 0
- 1
- a
> Hai input của XOR luôn giống nhau nên kết quả luôn bằng 0.
```
