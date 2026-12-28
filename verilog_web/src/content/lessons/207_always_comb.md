---
slug: always-to-hop
title: always tổ hợp, if và case
group: B. Ngôn ngữ Verilog
brief: Viết mạch tổ hợp nhiều trường hợp, tránh latch
slides: L4.7–10, L4.32–41, L8.21
---
**Nói ngắn gọn:** `always @(*)` mô tả mạch tổ hợp bằng `if` và `case`. Dùng dấu `=`. Mọi output phải được gán ở mọi trường hợp, nếu không sẽ sinh ra latch.

## Lý thuyết

### Cú pháp

```verilog
always @(*) begin
  if (sel) y = b;
  else     y = a;
end
```

`@(*)` nghĩa là chạy lại mỗi khi có tín hiệu nào được đọc trong khối thay đổi. Kiểu cũ là liệt kê tay `@(a or b or sel)`. Quên một tín hiệu thì mô phỏng sai khác với mạch thật, nên hãy luôn dùng `*`.

Khối có từ hai câu lệnh trở lên cần `begin ... end`.

### case

```mach {a=5 b=3} ALU nhỏ
module alu (input [3:0] a, input [3:0] b, input [1:0] op, output reg [3:0] y);
  always @(*)
    case (op)
      2'b00:   y = a + b;
      2'b01:   y = a - b;
      2'b10:   y = a & b;
      default: y = a | b;
    endcase
endmodule
```

Nhìn sơ đồ: cả bốn phép tính đều có mạch riêng và luôn hoạt động. `case` chỉ là cái mux ở cuối, chọn kết quả nào được đưa ra.

`if ... else if` xét lần lượt nên thành các mux nối tiếp, điều kiện đầu được ưu tiên. `case` trên một biến thì các nhánh ngang nhau.

### casez

`casez` coi `?` trong nhãn là "bit nào cũng được", tiện khi viết bộ ưu tiên:

```verilog
casez (req)
  4'b1???: idx = 2'd3;
  4'b01??: idx = 2'd2;
  4'b001?: idx = 2'd1;
  default: idx = 2'd0;
endcase
```

`casex` coi cả `x` trong **tín hiệu** là khớp, che mất lỗi khi mô phỏng. Tránh dùng.

### Latch ngoài ý muốn

```verilog
always @(*)
  if (en) y = d;      // en = 0 thì y bằng gì?
```

Không nói `y` bằng gì khi `en = 0` thì Verilog hiểu là **giữ giá trị cũ**. Muốn giữ thì phải có phần tử nhớ, nên mạch thành latch.

Hai cách tránh:

1. Gán giá trị mặc định ở đầu khối, rồi ghi đè khi cần.
2. `if` nào cũng có `else`, `case` nào cũng có `default`.

```verilog
always @(*) begin
  y = 4'd0;           // mặc định
  if (en) y = d;
end
```

## Thử ngay

Chạy để xem cảnh báo latch và khối LATCH trên sơ đồ. Sau đó thêm `else y = 4'd0;` rồi chạy lại.

```chay [out] Tìm và sửa latch
module maybe_latch (input en, input [3:0] d, output reg [3:0] y);
  always @(*)
    if (en) y = d;
endmodule
```

Mở *Bảng công tắc*: đặt `en = 1`, đổi `d`, rồi đặt `en = 0` và đổi `d` tiếp. `y` vẫn giữ giá trị cũ, đó là latch.

## Lỗi hay gặp

- `case` với `sel` 2 bit mà chỉ viết 3 nhánh, không có `default`: latch.
- Hai output, nhưng một nhánh chỉ gán một cái: latch ở output còn lại.
- Dùng `<=` trong `always @(*)`: xem bài [blocking và non-blocking](bai:blocking).

```hoi
always @(*) có case đủ 4 nhánh cho sel 2 bit. Mỗi nhánh gán y, nhưng chỉ nhánh 0 gán z. Chuyện gì xảy ra?
- Không có latch vì case đã đủ nhánh
* z thành latch
- Cả y và z thành latch
> Phải xét từng output một. y được gán ở mọi nhánh nên ổn. z thì không, nên nó phải nhớ giá trị cũ.
```
