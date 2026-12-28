---
slug: flip-flop
title: Latch và flip-flop
group: A. Mạch số
brief: Phần tử nhớ 1 bit
slides: L4.11–14
---
**Nói ngắn gọn:** flip-flop nhớ 1 bit. Nó chỉ lấy giá trị mới vào đúng lúc clock chuyển từ 0 lên 1. Đây là phần tử nhớ dùng trong hầu hết mạch số.

## Lý thuyết

### Clock

Clock là tín hiệu lặp lại 0, 1, 0, 1 đều đặn. Thời điểm nó chuyển từ 0 lên 1 gọi là **cạnh lên** (posedge). Clock 50 MHz có 50 triệu cạnh lên mỗi giây, cách nhau 20 ns.

### Hai loại phần tử nhớ

| | Khi clk = 1 | Khi clk = 0 | Lúc clk lên 1 |
|---|---|---|---|
| **Latch** | Q theo D | giữ | |
| **Flip-flop** | giữ | giữ | Q lấy giá trị của D |

```hinh latchff
```

Flip-flop dễ dùng hơn: mọi thay đổi trong mạch đều xảy ra cùng lúc, ở cạnh lên. Latch thường xuất hiện do viết code thiếu trường hợp, xem bài [always tổ hợp](bai:always-to-hop).

### Flip-flop trong Verilog

```mach {song} D flip-flop
module dff (input clk, input d, output reg q);
  always @(posedge clk)
    q <= d;
endmodule
```

Đổi `d` vài lần: `q` không đổi. Bấm **1 chu kỳ** thì `q` mới lấy giá trị của `d`. Lúc đầu `q` là `x` vì chưa ai đặt giá trị cho nó.

### Reset và enable

- **Reset** đưa flip-flop về giá trị đã biết khi khởi động.
- **Enable** cho phép giữ nguyên giá trị cũ: khi `en = 0`, cạnh lên của clock không làm đổi `q`.

```mach {en=1} Flip-flop có reset và enable
module dff_en (input clk, input rst, input en, input d, output reg q);
  always @(posedge clk)
    if (rst)     q <= 1'b0;
    else if (en) q <= d;
endmodule
```

### Setup và hold

D phải đứng yên một khoảng ngắn **trước** cạnh lên (setup) và **sau** cạnh lên (hold). Nếu không, Q có thể sai hoặc lơ lửng một lúc.

```hinh setuphold
```

Con số 2 ns và 1 ns trong hình chỉ để minh họa. Giá trị thật nằm trong tài liệu của chip.

```hoi
d đổi từ 0 lên 1 rồi về 0, tất cả giữa hai cạnh lên của clock. q của flip-flop đổi thế nào?
* Không đổi
- Lên 1 rồi về 0
- Lên 1 và giữ
> Flip-flop chỉ nhìn d ở cạnh lên. Những thay đổi ở giữa không để lại dấu vết.
```
