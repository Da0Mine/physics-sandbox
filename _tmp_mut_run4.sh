#!/usr/bin/env bash
# R290：全套 11 个变异体（含 m11_nomenubar → A29）。单进程串行，禁并发写同一文件。
cd "$(dirname "$0")"
PY=D:/python3.12.1/python.exe
OUT=_mut_r280/RESULT4.txt
: > "$OUT"
echo "### FROZEN md5 ###" >> "$OUT"
md5sum index.html _diag_r280.py _mk_mut_r280.py >> "$OUT"
echo "" >> "$OUT"
for f in m1_phase m2_hold m3_scroll m4_half m5_stray m6_ekkill m7_scale m8_nofracbar m9_barnopop m10_slotnocent m11_nomenubar; do
  echo "==================== $f ====================" >> "$OUT"
  $PY _diag_r280.py "_mut_r280/$f.html" >> "$OUT" 2>&1
  echo "" >> "$OUT"
done
echo "MUT_RUN4_DONE" >> "$OUT"
