---
slug: wire-reg
title: wire và reg
group: B. Ngôn ngữ Verilog
brief: Chọn kiểu nào cho tín hiệu
slides: L2.13–14, L2.38–39
---
**Nói ngắn gọn:** tín hiệu được gán bằng `assign` hoặc nối từ output của module con thì là `wire`. Tín hiệu được gán trong `always` hoặc `initial` thì là `reg`.

## Lý thuyết

### Quy tắc chọn

| Gán giá trị ở đâu | Khai báo |
|---|---|
| `assign y = ...` | `wire` |
| output của module con | `wire` |
| trong `always` hoặc `initial` | `reg` |

`input` luôn là `wire`. `output` mặc định là `wire`, muốn gán trong `always` thì viết `output reg`.

### reg không có nghĩa là thanh ghi

Tên `reg` dễ gây hiểu lầm. Nó chỉ có nghĩa là "biến được gán trong khối always". Có thành flip-flop hay không phụ thuộc vào cách viết `always`:

- `always @(posedge clk)` → flip-flop
- `always @(*)` → mạch tổ hợp, không có flip-flop nào

Hai mạch dưới đây đều có `output reg`:

```mach reg nhưng là mạch tổ hợp
module comb_reg (input a, input b, output reg y);
  always @(*)
    y = a & b;
endmodule
```

```mach reg và là flip-flop
module ff_reg (input clk, input a, input b, output reg y);
  always @(posedge clk)
    y <= a & b;
endmodule
```

### Khai báo dây ở giữa

```verilog
wire       carry;          // 1 bit
wire [7:0] total;          // 8 bit
wire       big = a > b;    // khai báo và assign cùng lúc
reg  [3:0] count;
```

### Dây tự sinh

Dùng một tên chưa khai báo ở vế trái `assign` hoặc ở cổng module con thì Verilog tự tạo một `wire` **1 bit**. Gõ sai tên sẽ không báo lỗi mà ra mạch sai. Thêm dòng này ở đầu file để biến nó thành lỗi:

```verilog
`default_nettype none
```

## Thử ngay

Code dưới có lỗi. Chạy, đọc thông báo và sửa.

```chay Gán sai kiểu
module wrong (input a, input b, output y);
  always @(*)
    y = a & b;
endmodule
```

Sau khi sửa xong, thử lỗi ngược lại: khai báo `output reg y` rồi viết `assign y = a & b;`.

```hoi
Module con có output `q` khai báo là `output reg q`. Ở module cha, dây nối vào q phải là kiểu gì?
* wire
- reg
- kiểu nào cũng được
> Ở module cha, dây này do module con điều khiển chứ không gán trong always của cha, nên là wire.
```
