#!/usr/bin/env bash
# L071 双版本标定：同一套（已修缮的）尺子跑两个产品版本。
#   bash _tmp_v7sym_reg.sh <OUT目录> [--url <被测URL>]
# 不给 --url ⇒ 跑本地 game_mode/index.html。
# ★纪律：串行；一份输出一个文件（并发写同一文件会插 NUL）。
cd "$(dirname "$0")" || exit 1
PY="D:/python3.12.1/python.exe"
export PYTHONIOENCODING=utf-8
OUT="$1"; shift
U="$1"; shift
mkdir -p "$OUT"
SUM="$OUT/SUMMARY.txt"
: > "$SUM"
for f in _gm_probe.py _gm_q_*.py; do
  base="${f%.py}"
  echo "=== $f ===" >> "$SUM"
  if [ -n "$U" ]; then
    "$PY" "$f" --url "$U" > "$OUT/$base.txt" 2>&1
  else
    "$PY" "$f" > "$OUT/$base.txt" 2>&1
  fi
  rc=$?
  tail -3 "$OUT/$base.txt" | sed 's/^/    /' >> "$SUM"
  echo "    rc=$rc" >> "$SUM"
done
echo "DONE" >> "$SUM"
