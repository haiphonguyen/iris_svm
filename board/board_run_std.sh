#!/bin/sh
# Program each standard board image and measure it (accuracy, latency, error handling, link metrics).
# Board in PC mode: SW4 = 0, SW0 = 0. Results: board_test/standard/measurements/<arch>/
PGM="/c/altera_lite/25.1std/qprogrammer/bin64/quartus_pgm.exe"
for arch in parallel shared; do
  OUT=board_test/standard/measurements/$arch
  mkdir -p $OUT
  "$PGM" -c "USB-Blaster [USB-0]" -m JTAG -o "p;build/quartus/sof/iris_$arch.sof@1" > $OUT/program.log 2>&1
  grep -E "checksum|succeeded|Error" $OUT/program.log
  python -B board/board_measure.py --port COM8 --arch $arch --out $OUT > $OUT/measure.log 2>&1
  tail -3 $OUT/measure.log
  python -B board/board_link_metrics.py --port COM8 --arch $arch --out $OUT/link.json > $OUT/link.log 2>&1
  tail -3 $OUT/link.log
done
echo ALL_DONE
