#!/bin/sh
# Program and measure optimization images on the board.
# usage: sh board/board_run_opt.sh <project> <proto std|opt> <arch> <baud> [repeat]
PGM="/c/altera_lite/25.1std/qprogrammer/bin64/quartus_pgm.exe"
name=$1; proto=$2; arch=$3; baud=$4; rep=${5:-10}
case $name in
  std_par_*) OUT=board_test/standard/measurements/baud_sweep/$name ;;   # standard, only BAUD changed
  *)         OUT=board_test/optimized/measurements/$name ;;
esac
mkdir -p $OUT
sof=build/quartus/opt/$name/output_files/$name.sof
sha256sum $sof > $OUT/sof_sha256.txt
"$PGM" -c "USB-Blaster [USB-0]" -m JTAG -o "p;$sof@1" > $OUT/program.log 2>&1
grep -E "checksum|succeeded|Error" $OUT/program.log | sed "s/^/$name: /"
python -B board/board_measure.py --port COM8 --arch $arch --proto $proto --baud $baud --repeat $rep --out $OUT > $OUT/measure.log 2>&1
echo "$name: $(grep -E 'RESULT|no answer' $OUT/measure.log)"
grep -q RESULT $OUT/measure.log && python -B board/board_link_metrics.py --port COM8 --arch $arch --proto $proto --baud $baud --skip-method --out $OUT/link.json > $OUT/link.log 2>&1
grep -E "^RTT|window  1|window  4|window 64|answer errors" $OUT/link.log | sed "s/^/$name: /"
