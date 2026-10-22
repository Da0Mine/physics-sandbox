#!/usr/bin/env bash
# 变异体验牙：对每个变异体跑 R132 BOSS 守卫，记录打了哪些判据。
# 用法： bash _tmp_mut_run.sh
cd "$(dirname "$0")"
PY=D:/python3.12.1/python.exe
OUT=_mut_r280/RESULT.txt
: > "$OUT"
for f in m1_phase m2_hold m3_scroll m4_half m5_stray m6_ekkill m7_scale m8_nofracbar m9_barnopop m10_slotnocent; do
  echo "==================== $f ====================" >> "$OUT"
  $PY _diag_r280.py "_mut_r280/$f.html" >> "$OUT" 2>&1
  echo "" >> "$OUT"
done
echo "MUT_RUN_DONE" >> "$OUT"
# 汇总：每个变异体的失败项
echo "=========== SUMMARY ===========" >> "$OUT"
grep -n "^====================\|  FAIL \|R280_ALL_OK" "$OUT" >> "$OUT.summary"
