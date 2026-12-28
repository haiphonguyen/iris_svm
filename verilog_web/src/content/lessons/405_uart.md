---
slug: uart
title: UART
group: D. Thiết kế
brief: Gửi từng bit qua một dây
slides: L5.22–23
---
**Nói ngắn gọn:** UART gửi một byte qua một dây, từng bit một, không có dây clock. Hai bên thống nhất trước tốc độ (baud). Bên nhận dựa vào start bit để biết khi nào bắt đầu.

## Lý thuyết

### Khung 8N1

| Phần | Số bit | Mức |
|---|---|---|
| nghỉ | | 1 |
| start | 1 | 0 |
| data | 8, bit thấp trước | dữ liệu |
| stop | 1 | 1 |

8N1 nghĩa là 8 bit data, **N**o parity, 1 stop bit. Một byte tốn 10 bit trên dây.

```hinh uart
```

### Số chu kỳ clock cho mỗi bit

`số chu kỳ = tần số clock ÷ baud`

Clock 50 MHz, baud 115200: 50.000.000 ÷ 115.200 ≈ 434 chu kỳ mỗi bit.

### Bên phát

1. Ghép khung 10 bit: `{1'b1, data, 1'b0}`.
2. Đưa bit thấp nhất ra dây.
3. Đếm đủ số chu kỳ thì dịch phải một bit.
4. Làm đủ 10 lần thì xong.

### Bên thu

1. Đưa tín hiệu qua hai flip-flop để đồng bộ, xem bài [đồng bộ](bai:dong-bo).
2. Chờ dây xuống 0.
3. Đợi **nửa** bit, kiểm tra vẫn là 0. Nếu đã lên 1 thì đó là nhiễu.
4. Cứ mỗi một bit lại lấy mẫu một lần. Mẫu luôn rơi vào giữa bit.
5. Stop bit phải là 1, nếu không thì báo lỗi khung.

### Lệch tốc độ bao nhiêu thì được

Từ cạnh xuống của start bit đến giữa stop bit là 9,5 bit. Sai lệch cộng dồn phải nhỏ hơn 0,5 bit, nên hai bên lệch nhau tối đa khoảng 0,5 ÷ 9,5 ≈ 5%. Thực tế nên giữ dưới khoảng 2%.

## Thử ngay

`DIV = 4` để dạng sóng ngắn cho dễ xem. Đổi `data` thành ký tự khác.

```chay [wave] Bộ phát UART
//== uart_tx.v
module uart_tx #(parameter DIV = 4) (
  input       clk, rst,
  input       start,
  input [7:0] data,
  output      tx,
  output      busy
);
  reg [9:0]  shift;
  reg [3:0]  left;     // số bit còn phải gửi
  reg [15:0] cnt;      // đếm chu kỳ trong một bit

  assign busy = (left != 0);
  assign tx   = busy ? shift[0] : 1'b1;

  always @(posedge clk)
    if (rst) begin
      left  <= 0;
      cnt   <= 0;
      shift <= 10'h3FF;
    end else if (!busy) begin
      if (start) begin
        shift <= {1'b1, data, 1'b0};
        left  <= 10;
        cnt   <= 0;
      end
    end else if (cnt == DIV - 1) begin
      cnt   <= 0;
      shift <= {1'b1, shift[9:1]};
      left  <= left - 1;
    end else
      cnt <= cnt + 1;
endmodule
//== tb.v
module tb;
  reg clk = 0, rst = 1, start = 0;
  reg [7:0] data = "A";
  wire tx, busy;

  uart_tx dut (.clk(clk), .rst(rst), .start(start), .data(data), .tx(tx), .busy(busy));
  always #5 clk = ~clk;

  initial begin
    @(negedge clk) rst = 0; start = 1;
    @(negedge clk) start = 0;
    wait (!busy);
    #30 $display("xong luc t=%0t", $time);
    $finish;
  end
endmodule
```

```hoi
Clock 50 MHz, baud 9600. Mỗi bit dài khoảng bao nhiêu chu kỳ?
- 434
* 5208
- 9600
> 50.000.000 ÷ 9600 ≈ 5208,3.
```
