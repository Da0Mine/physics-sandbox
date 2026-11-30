#!/bin/bash
# _fastcheck.sh —— 只跑**相关**判据的快速自检（目标 60 秒级）。
#
# 为什么需要它：`_reg_all.sh quick` 一次 **35 分钟**。2026-11-26 一天跑了 6 次，
# 光等回归就 3.5 小时 —— 而其中大部分等待时，真正要验的只是刚改的那两三项。
#
# 用法：
#   bash _fastcheck.sh                            # 跑默认常用集
#   bash _fastcheck.sh _probe_r143z40_contcavity.py _verify_r69.py
#
# 规矩：**改完先跑这个，全量回归只在提交前跑一次。**
set -u
cd "$(dirname "$0")" || exit 1

PY="D:/python3.12.1/python.exe"
[ -x "$PY" ] || PY="python"
export PYTHONIOENCODING=utf-8

LIST=("$@")
if [ ${#LIST[@]} -eq 0 ]; then
  # 默认集：覆盖「合并/排版/器件录制/放置避让/R69 连续模式/修复清单」
  LIST=(
    _probe_r143z39_4bugs.py
    _probe_r143z40_contcavity.py
    _probe_r143z42_negmergegrav.py
    _probe_r143z43_orphanboom.py
    _probe_r143z44_copyneg.py
    _probe_r143z45_savefixmen.py
    _probe_r143z48_ghostsubmit.py
    _probe_r143z55_ringdrop.py
  _probe_r143z49_radcircle.py
    _verify_r69.py
    _verify_r132_10o_fixlist.py
  )
fi

pass=0; fail=0; failed=()
for f in "${LIST[@]}"; do
  if [ ! -f "$f" ]; then
    echo "SKIP $f（文件不存在）"
    continue
  fi
  t0=$(date +%s)
  if "$PY" "$f" > "/tmp/fastcheck_${f}.log" 2>&1; then
    t1=$(date +%s)
    pass=$((pass+1))
    echo "PASS $f  ($((t1-t0))s)"
  else
    t1=$(date +%s)
    fail=$((fail+1))
    failed+=("$f")
    echo "FAIL $f  ($((t1-t0))s)"
    grep -E "^(FAIL|  FAIL)" "/tmp/fastcheck_${f}.log" 2>/dev/null | head -4 | sed 's/^/     /'
  fi
done

echo "==== fastcheck: pass=$pass fail=$fail ===="
if [ $fail -ne 0 ]; then
  echo "失败：${failed[*]}"
  echo "（★先确认是不是自己改出来的：git show HEAD:<文件> 换回上一版跑同一个判据对照）"
  exit 1
fi
exit 0