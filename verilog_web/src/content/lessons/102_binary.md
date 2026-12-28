---
slug: so-nhi-phan
title: Số nhị phân, hex và bù hai
group: A. Mạch số
brief: Đọc một nhóm bit thành số
slides: L2.6–7
---
**Nói ngắn gọn:** mạch chỉ lưu các bit. Cùng một nhóm bit có thể đọc thành số không dấu (unsigned) hoặc số có dấu (signed), tùy cách ta quy ước.

## Lý thuyết

### Số không dấu

Mỗi vị trí bit có một giá trị, từ phải sang trái là 1, 2, 4, 8... Số cần tìm là tổng giá trị của các vị trí có bit 1.

Ví dụ `1101`: 8 + 4 + 0 + 1 = 13.

Với `n` bit, số không dấu chạy từ 0 đến 2ⁿ − 1. 4 bit: 0 đến 15. 8 bit: 0 đến 255.

### Hex

Viết nhị phân dài dễ nhầm. Chia thành nhóm 4 bit từ phải sang, mỗi nhóm viết bằng một ký tự từ `0` đến `F`:

`1010 0101` → `A5`

### Số có dấu (bù hai)

Vị trí cao nhất mang giá trị **âm**, các vị trí còn lại giữ nguyên. Với 4 bit, các giá trị là −8, 4, 2, 1.

Ví dụ `1101` đọc có dấu: −8 + 4 + 1 = −3.

Với `n` bit, số có dấu chạy từ −2ⁿ⁻¹ đến 2ⁿ⁻¹ − 1. 4 bit: −8 đến 7. 8 bit: −128 đến 127.

Muốn đổi dấu một số: đảo tất cả các bit rồi cộng 1. Ví dụ 3 là `0011`, đảo thành `1100`, cộng 1 thành `1101`, đúng là −3.

```hinh bits 4
```

Lý do dùng bù hai: mạch cộng không cần biết số có dấu hay không. `1101 + 0001 = 1110` đúng cho cả 13 + 1 = 14 lẫn −3 + 1 = −2.

### Tràn số

Kết quả vượt quá số bit thì các bit cao bị bỏ. 4 bit không dấu: 15 + 1 = 0. 4 bit có dấu: 7 + 1 = −8. Trong hình trên, đặt `0111` rồi bấm +1 để thấy.

```hinh bits 8
```

## Thử ngay

`%b`, `%h`, `%d` in cùng một giá trị theo ba cách. `$signed()` bảo Verilog đọc các bit đó như số có dấu.

```chay Một nhóm bit, nhiều cách đọc
module tb;
  reg [7:0] v;
  initial begin
    v = 8'b1010_0101;
    $display("bin %b   hex %h   unsigned %0d   signed %0d",
             v, v, v, $signed(v));
    v = -8'd3;
    $display("bin %b   hex %h   unsigned %0d   signed %0d",
             v, v, v, $signed(v));
    v = 8'd255;
    v = v + 8'd1;
    $display("255 + 1 trong 8 bit = %0d", v);
  end
endmodule
```

## Lỗi hay gặp

- In số âm bằng `%d` mà tín hiệu không khai báo `signed` thì ra số dương lớn. Các bit vẫn đúng, chỉ có cách đọc sai.
- Chọn thiếu bit: muốn đếm đến 100 cần 7 bit (tới 127), 6 bit chỉ tới 63.

```hoi
8 bit 1000_0000 đọc có dấu là bao nhiêu?
- 128
- −0
* −128
> Chỉ có bit cao nhất bằng 1 và vị trí đó mang giá trị −128.
```
