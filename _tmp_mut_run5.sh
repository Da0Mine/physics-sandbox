#!/usr/bin/env bash
# R132-9：全套 15 个变异体（单进程串行，一份输出一个文件）
cd "$(dirname "$0")"
PY=D:/python3.12.1/python.exe
OUT=_mut_r280/RESULT5.txt
: > "$OUT"
echo "### FROZEN md5 ###" >> "$OUT"
md5sum index.html _diag_r280.py _mk_mut_r280.py >> "$OUT"
echo "" >> "$OUT"
for f in m1_phase m2_hold m3_scroll m4_half m5_stray m6_ekkill m7_scale m8_nofracbar m9_barnopop m10_slotnocent m11_nomenubar m12_rowphase m13_anchor m15_barjitter m16_order; do
  echo "==================== $f ====================" >> "$OUT"
  $PY _diag_r280.py "_mut_r280/$f.html" >> "$OUT" 2>&1
  echo "" >> "$OUT"
done
echo "MUT_RUN5_DONE" >> "$OUT"
