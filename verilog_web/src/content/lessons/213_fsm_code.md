---
slug: viet-fsm
title: Viết FSM trong Verilog
group: B. Ngôn ngữ Verilog
brief: Mẫu hai khối always
slides: L5.16–21
---
**Nói ngắn gọn:** một khối `always @(posedge clk)` chỉ để ghi trạng thái. Một khối `always @(*)` để tính trạng thái kế tiếp và output, có giá trị mặc định ở đầu.

## Lý thuyết

### Ví dụ: bộ điều khiển start, busy, done

Yêu cầu: khi `start = 1` thì bắt đầu làm việc trong 4 chu kỳ. Trong lúc làm, `busy = 1`. Xong thì `done = 1` đúng 1 chu kỳ rồi về chờ.

| Trạng thái | Làm gì | Chuyển khi |
|---|---|---|
| IDLE | chờ | `start = 1` → RUN |
| RUN | `busy = 1`, đếm | đếm đủ 4 → DONE |
| DONE | `done = 1` | luôn → IDLE |

### Bốn bước viết

**1. Đặt tên trạng thái** bằng `localparam`:

```verilog
localparam IDLE = 2'd0, RUN = 2'd1, DONE = 2'd2;
reg [1:0] state, next;
```

**2. Thanh ghi trạng thái**, luôn giống nhau ở mọi FSM:

```verilog
always @(posedge clk)
  if (rst) state <= IDLE;
  else     state <= next;
```

**3. Trạng thái kế tiếp và output.** Gán mặc định cho mọi output trước, rồi trong từng trạng thái chỉ viết những gì khác mặc định:

```verilog
always @(*) begin
  next = state;       // mặc định: ở yên
  busy = 1'b0;
  done = 1'b0;
  case (state)
    IDLE: if (start) next = RUN;
    RUN:  begin
            busy = 1'b1;
            if (last) next = DONE;
          end
    DONE: begin
            done = 1'b1;
            next = IDLE;
          end
    default: next = IDLE;
  endcase
end
```

**4. Bộ đếm và thanh ghi khác** để trong khối `always @(posedge clk)` riêng. FSM chỉ ra lệnh, bộ đếm chỉ đếm.

Mặc định ở đầu khối giúp không quên output nào, nên không có latch. `default` đưa FSM về IDLE nếu trạng thái rơi vào giá trị không dùng tới.

## Thử ngay

Bấm **Chạy**, xem `state`, `busy`, `done` trên dạng sóng. Rồi đổi số chu kỳ làm việc thành 6.

```chay [wave] FSM và bộ đếm
//== worker.v
module worker (
  input      clk,
  input      rst,
  input      start,
  output reg busy,
  output reg done
);
  localparam IDLE = 2'd0, RUN = 2'd1, DONE = 2'd2;
  reg [1:0] state, next;
  reg [1:0] cnt;
  wire last = (cnt == 2'd3);

  // thanh ghi trạng thái
  always @(posedge clk)
    if (rst) state <= IDLE;
    else     state <= next;

  // trạng thái kế tiếp và output
  always @(*) begin
    next = state;
    busy = 1'b0;
    done = 1'b0;
    case (state)
      IDLE: if (start) next = RUN;
      RUN: begin
        busy = 1'b1;
        if (last) next = DONE;
      end
      DONE: begin
        done = 1'b1;
        next = IDLE;
      end
      default: next = IDLE;
    endcase
  end

  // bộ đếm
  always @(posedge clk)
    if (rst || state != RUN) cnt <= 2'd0;
    else                     cnt <= cnt + 2'd1;
endmodule
//== tb.v
module tb;
  reg clk = 0, rst = 1, start = 0;
  wire busy, done;

  worker dut (.clk(clk), .rst(rst), .start(start), .busy(busy), .done(done));
  always #5 clk = ~clk;

  initial begin
    @(negedge clk) rst = 0;
    @(negedge clk) start = 1;
    @(negedge clk) start = 0;
    repeat (8) @(negedge clk);
    $finish;
  end
endmodule
```

Mở ô *Hiện cả tín hiệu bên trong module con* để thấy `dut.state` và `dut.cnt`.

## Lỗi hay gặp

- Quên `next = state;` ở đầu: nhánh nào không gán `next` sẽ sinh latch.
- Đặt bộ đếm vào khối `always @(*)`: `cnt = cnt + 1` trong mạch tổ hợp là một vòng lặp không dừng.
- Output Mealy đổi theo input ngay giữa chu kỳ. Nếu output đi ra ngoài chip, nên cho qua một flip-flop.

```hoi
Trong khối tổ hợp của FSM, câu next = state; ở đầu có tác dụng gì?
- Tăng tốc mô phỏng
* Mặc định ở lại trạng thái cũ, tránh latch cho next
- Reset FSM
> Nhánh nào không nói gì thì trạng thái không đổi, và next luôn được gán ở mọi trường hợp.
```
