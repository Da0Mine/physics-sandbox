#!/bin/bash
# 撤销 2026-10-05 的目录归档（按 _reorg_manifest.tsv 逐条 mv 回原位）。
# 清单是移动前生成的「旧路径<TAB>新路径」，所以本脚本与是否已经被部分撤销无关：
# 只在 new 存在时搬回，目录结尾带 "/" 的走目录分支。
cd "$(dirname "$0")" || exit 1
n=0
while IFS=$'\t' read -r from to; do
  [ -z "$from" ] && continue
  if [ "${to%/}" != "$to" ]; then
    [ -d "$to" ] && mv "$to" "${from%/}" && n=$((n + 1))
  else
    [ -f "$to" ] && mv "$to" "$from" && n=$((n + 1))
  fi
done < _reorg_manifest.tsv
echo "已搬回 $n 项"
find archive mutants -type d -empty -delete 2>/dev/null
exit 0
