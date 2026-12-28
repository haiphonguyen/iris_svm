---
slug: always-tuan-tu
title: always tuần tự
group: B. Ngôn ngữ Verilog
brief: Mô tả flip-flop, reset, enable
slides: L4.11–16
---
**Nói ngắn gọn:** `always @(posedge clk)` tạo flip-flop. Mọi `reg` được gán trong khối này bằng `<=` đều thành thanh ghi.

## Lý thuyết

### Các mẫu cần thuộc

Có 4 mẫu. Hầu hết mạch tuần tự viết được từ đây.

```verilog
// 1. Không reset
always @(posedge clk)
  q <= d;

// 2. Reset đồng bộ: chỉ có tác dụng ở cạnh lên của clk
always @(posedge clk)
  if (rst) q <= 0;
  else     q <= d;

// 3. Reset bất đồng bộ, mức 0: có tác dụng ngay
always @(posedge clk or negedge rst_n)
  if (!rst_n) q <= 0;
  else        q <= d;

// 4. Có enable
always @(posedge clk)
  if (rst)     q <= 0;
  else if (en) q <= d;
```

Mẫu 4 không có `else` cuối. Ở đây thiếu `else` **không sinh latch**: flip-flop vốn đã nhớ, không gán thì nó giữ giá trị cũ.

### So sánh hai kiểu reset

Bấm `rst` hoặc `rst_n` mà không bấm clock, xem output nào về 0.

```mach {d=1 rst=0 rst_n=1} Đồng bộ và bất đồng bộ
module two_resets (input clk, input rst, input rst_n, input d, output reg q_sync, output reg q_async);
  always @(posedge clk)
    if (rst) q_sync <= 1'b0;
    else     q_sync <= d;

  always @(posedge clk or negedge rst_n)
    if (!rst_n) q_async <= 1'b0;
    else        q_async <= d;
endmodule
```

| | Đồng bộ | Bất đồng bộ |
|---|---|---|
| Có tác dụng | ở cạnh lên clock | ngay lập tức |
| Danh sách nhạy | chỉ `posedge clk` | thêm `negedge rst_n` |
| Cần chú ý | reset phải dài ít nhất 1 chu kỳ | lúc **nhả** reset phải đồng bộ với clock |

Trong một dự án nên thống nhất một kiểu.

### Mạch trước thanh ghi

Biểu thức ở vế phải của `<=` là mạch tổ hợp đứng trước flip-flop:

```mach {en=1 d=3} Bộ cộng dồn
module accum (input clk, input rst, input en, input [3:0] d, output reg [7:0] total);
  always @(posedge clk)
    if (rst)     total <= 8'd0;
    else if (en) total <= total + d;
endmodule
```

## Thử ngay

```chay [wave] Reset, enable và giữ giá trị
//== accum.v
module accum (
  input            clk,
  input            rst,
  input            en,
  input      [3:0] d,
  output reg [7:0] total
);
  always @(posedge clk)
    if (rst)     total <= 8'd0;
    else if (en) total <= total + d;
endmodule
//== tb.v
module tb;
  reg clk = 0, rst = 1, en = 0;
  reg [3:0] d = 0;
  wire [7:0] total;

  accum dut (.clk(clk), .rst(rst), .en(en), .d(d), .total(total));
  always #5 clk = ~clk;

  initial begin
    @(negedge clk) rst = 0; en = 1; d = 4;
    @(negedge clk) d = 7;
    @(negedge clk) en = 0; d = 15;
    repeat (2) @(negedge clk);
    en = 1; d = 1;
    @(negedge clk) $display("total = %0d", total);
    $finish;
  end
endmodule
```

Input đổi ở cạnh **xuống** để chúng đứng yên lúc clock lên. Đây là cách viết testbench an toàn.

## Lỗi hay gặp

- Viết `always @(clk)` thay vì `always @(posedge clk)`: khối chạy ở cả hai cạnh khi mô phỏng, và tổng hợp ra mạch khác.
- Gán cùng một `reg` ở hai khối `always`: hai nguồn cho một thanh ghi, tổng hợp báo lỗi.

```hoi
always @(posedge clk) if (en) q <= d; Đoạn này có sinh latch không?
- Có, vì thiếu else
* Không, đây là flip-flop có enable
> Trong khối có posedge clk, không gán nghĩa là flip-flop giữ giá trị. Đó đúng là chức năng enable.
```
