view wave
delete wave *
add wave -label CLOCK_50 -radix binary /tb_de2i_150_top/CLOCK_50
add wave -label UART_RXD -radix binary /tb_de2i_150_top/UART_RXD
add wave -label rx_valid -radix binary /tb_de2i_150_top/u_top/u_iris_svm_system/rx_valid
add wave -label rx_byte -radix hexadecimal /tb_de2i_150_top/u_top/u_iris_svm_system/rx_byte
add wave -label valid_in -radix binary /tb_de2i_150_top/u_top/u_iris_svm_system/core_valid_in
add wave -label ready_in -radix binary /tb_de2i_150_top/u_top/u_iris_svm_system/core_ready_in
add wave -label valid_out -radix binary /tb_de2i_150_top/u_top/u_iris_svm_system/core_valid_out
add wave -label pred_class -radix unsigned /tb_de2i_150_top/u_top/u_iris_svm_system/core_pred_class
add wave -label lat_cnt -radix unsigned /tb_de2i_150_top/u_top/u_iris_svm_system/lat_cnt
add wave -label resp_latency -radix unsigned /tb_de2i_150_top/u_top/u_iris_svm_system/resp_lat
add wave -label tx_start -radix binary /tb_de2i_150_top/u_top/u_iris_svm_system/tx_start
add wave -label tx_data -radix hexadecimal /tb_de2i_150_top/u_top/u_iris_svm_system/tx_data
add wave -label UART_TXD -radix binary /tb_de2i_150_top/UART_TXD
add wave -label inference_count -radix unsigned /tb_de2i_150_top/LEDR
configure wave -namecolwidth 210
configure wave -valuecolwidth 100
configure wave -font {Consolas 14}
configure wave -rowmargin 6
configure wave -timelineunits ns
view -undock wave
wave zoom range 89600ns 90200ns
wave cursor active 1
wave cursor time -time 89810ns
wave cursor add -time 89870ns -name {valid_out +60 ns}

