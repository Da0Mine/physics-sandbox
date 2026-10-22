#!/usr/bin/env bash
# GitHub "Git Operations" 故障恢复后自动重推 88080d7（README + LICENSE + 118 条 bug 清单）
# 只做 git push，永不 --force。每次尝试都先用 ls-remote 确认远端仍是 76cf6a6（纯 fast-forward）。
cd "$(dirname "$0")/_push_r413" || exit 1
LOG=../_tmp_push_retry.log
: > "$LOG"
echo "start $(date '+%F %T')" >> "$LOG"

for i in $(seq 1 40); do
  TS=$(date '+%H:%M:%S')

  # 前置：远端必须是我们的父提交，否则立即停（绝不 force）
  REM=$(timeout 60 git ls-remote origin refs/heads/main 2>/dev/null | awk '{print $1}')
  if [ "$REM" != "76cf6a653d50903232cc26d17148a46a6bbdb792" ]; then
    echo "[$TS] try#$i ABORT remote_moved=$REM" >> "$LOG"
    echo "PUSH_RETRY_RESULT: ABORT_REMOTE_MOVED $REM"
    exit 2
  fi

  OUT=$(timeout 180 git push origin main 2>&1)
  RC=$?
  if [ $RC -eq 0 ]; then
    echo "[$TS] try#$i PUSH_OK" >> "$LOG"
    echo "$OUT" >> "$LOG"
    NEW=$(timeout 60 git ls-remote origin refs/heads/main 2>/dev/null | awk '{print $1}')
    echo "[$TS] remote_main=$NEW" >> "$LOG"
    echo "PUSH_RETRY_RESULT: OK tries=$i sha=$NEW"
    exit 0
  fi
  echo "[$TS] try#$i rc=$RC :: $(printf '%s' "$OUT" | grep -E 'remote:|rejected|error' | head -2 | tr '\n' ' ')" >> "$LOG"
  sleep 100
done

echo "PUSH_RETRY_RESULT: GAVE_UP_AFTER_40TRIES"
exit 3
