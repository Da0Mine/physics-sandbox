#!/usr/bin/env bash
# R288：只跑本轮新增/受影响的变异体（m6/m9/m10 + 回归 m1/m5）
cd "$(dirname "$0")"
PY=D:/python3.12.1/python.exe
OUT=_mut_r280/RESULT2.txt
: > "$OUT"
for f in m6_ekkill m9_barnopop m10_slotnocent m1_phase m5_stray; do
  echo "==================== $f ====================" >> "$OUT"
  $PY _diag_r280.py "_mut_r280/$f.html" >> "$OUT" 2>&1
  echo "" >> "$OUT"
done
echo "MUT_RUN2_DONE" >> "$OUT"
