---
slug: tong-hop
title: Code nào thành mạch nào
group: D. Thiết kế
brief: Những gì tổng hợp được và không được
slides: L1.22–23, L8.3–12, L8.18–21, L8.25–26
---
**Nói ngắn gọn:** phần mềm tổng hợp đọc code và nhận ra các mẫu quen thuộc. Viết đúng mẫu thì ra đúng mạch. Mô phỏng đúng chưa chắc tổng hợp được.

## Lý thuyết

### Mẫu và mạch

| Viết | Ra mạch |
|---|---|
| `assign`, `always @(*)` gán đủ | cổng logic |
| `always @(*)` gán thiếu | latch |
| `always @(posedge clk)` | flip-flop |
| `? :`, `if`, `case` | mux |
| `+`, `-`, `<` | bộ cộng, bộ so sánh |
| `*` | bộ nhân có sẵn trên FPGA |
| `* hằng_số` | thường là dịch và cộng |
| mảng `reg` đọc theo clock | khối RAM |
| dịch với số bit cố định | chỉ nối dây |

### Chỉ dùng trong mô phỏng

| Viết | Tổng hợp |
|---|---|
| `#10` | bị bỏ qua |
| `$display`, `$monitor`, `$random` | bị bỏ qua hoặc báo lỗi |
| `initial` | không dùng để thay reset. Ngoại lệ: nạp ROM |
| `===`, `!==` | không có mạch tương ứng |
| `fork ... join`, `wait`, `forever` | không tổng hợp được |
| `/`, `%` với số không phải 2ⁿ | được nhưng rất lớn |

### Giá trị x trong thiết kế

Gán `x` ở nhánh không bao giờ xảy ra nghĩa là "tùy chọn giá trị nào cũng được". Phần mềm tổng hợp dùng điều này để rút gọn mạch:

```verilog
default: y = 8'bx;
```

Mô phỏng sẽ hiện `x` nếu nhánh đó lỡ xảy ra. Mới học thì nên gán một giá trị cụ thể.

### Không tự tạo clock

```verilog
assign gclk = clk & en;            // không nên
always @(posedge gclk) q <= d;
```

`en` đổi lúc `clk = 1` sẽ tạo một cạnh lên giả. Dùng enable:

```verilog
always @(posedge clk)
  if (en) q <= d;
```

## Thử ngay

Đổi code và xem *Sơ đồ mạch* thay đổi. Thử: `a * 4`, `a >> 2`, `a * b`, `(a > b) ? a : b`, thêm `always @(posedge clk)`.

```chay [sch] Từ code ra sơ đồ
module what_is_this (
  input            clk,
  input            sel,
  input      [7:0] a, b, c,
  output reg [7:0] y
);
  always @(posedge clk)
    if (sel) y <= a + b;
    else     y <= a + c;
endmodule
```

Mạch trên có hai bộ cộng và một mux. Viết lại thành `y <= a + (sel ? b : c);` thì chỉ còn một bộ cộng, vì mux đứng trước.

> [!note] Sơ đồ trên trang này suy ra trực tiếp từ code để dễ học. Quartus còn rút gọn và đổi sang phần tử thật của chip, nên con số tài nguyên phải lấy từ báo cáo của Quartus.

```hoi
Câu nào KHÔNG tạo ra mạch trên FPGA?
- assign y = a * b;
* #10 y = a;
- always @(posedge clk) y <= a;
> Độ trễ # chỉ có trong mô phỏng. Muốn đợi trên chip thì phải đếm chu kỳ clock.
```
