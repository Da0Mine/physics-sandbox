#!/usr/bin/env bash
# =============================================================================
# 推送闭环 **第 0 步** —— 把临时 clone `_push_r413/` 同步到远端 main 的最新位点。
#
# 为什么必须有这一步（2026-10-07 实测）：
#   `_push_r413/` 是**上一次推送时的 clone**，远端 `main` 之后被 PR#8 的 merge 推进到
#   `6f5b9bd2`，而这个 clone 的 HEAD 还停在 `f957d28` ⇒ 直接覆盖 `index.html` 再 push
#   会被**拒收**（non-fast-forward）。规则是**永不用 `--force`** ⇒ 只能先 `fetch + reset`。
#   （「本地产品目录不是 git 仓库」只指产品目录本身；`_push_r413` 是**真的 clone**。）
#
# 本脚本**只做第 0 步**，绝不 push、绝不 add、绝不 commit：
#   ① 脏工作树 ⇒ 拒绝（避免 `reset --hard` 吃掉未知改动；除非显式 `--force`）
#   ② `git fetch origin`
#   ③ `git reset --hard origin/main`（只在 HEAD ≠ 远端时执行，否则如实说「已是最新」）
#   ④ 打印**内容口径**核对：本地产品 md5 vs 索引 blob md5 —— ★**对换行免疫**
#      （两侧都剥 `\r` 再比；另附原始 md5 与 CRLF 计数，便于人工判读）
#   ⑤ 打印「本地已改 / 远端落后」的定性结论，避免把「本来就没差」误读成「同步失败」
#
# 用法：  bash _push_step0_sync.sh             # 默认同步 ./_push_r413
#         bash _push_step0_sync.sh <clone目录>
#         bash _push_step0_sync.sh --force     # 工作树脏也照样 reset（慎用）
# 退出码：0 = 第 0 步完成（无论是否需要 reset）；1 = 前置条件不满足，**不要继续推送**
# =============================================================================
set -u

ROOT="$(cd "$(dirname "$0")" && pwd)"
LOCAL="$ROOT/index.html"
FORCE=0
CLONE=""

for a in "$@"; do
  case "$a" in
    --force) FORCE=1 ;;
    -*) echo "未知参数：$a"; exit 1 ;;
    *) CLONE="$a" ;;
  esac
done
[ -n "$CLONE" ] || CLONE="$ROOT/_push_r413"
CLONE="$(cd "$CLONE" 2>/dev/null && pwd)" || { echo "✗ clone 目录不存在：$CLONE"; exit 1; }

say() { printf '%s\n' "$*"; }
md5_of()  { md5sum  | awk '{print $1}'; }          # 从 stdin 取
nocrlf()  { tr -d '\r'; }                           # 只删 CR，保留 LF

say "=== 推送第 0 步：同步 clone 到远端 main ==="
say "clone      : $CLONE"
say "本地产品   : $LOCAL"

[ -f "$LOCAL" ] || { say "✗ 找不到本地产品 $LOCAL"; exit 1; }

say ""
say "--- ① 工作树洁净度 ---"
DIRTY="$(git -C "$CLONE" status --porcelain)"
if [ -n "$DIRTY" ]; then
  say "⚠ 工作树**不干净**（下列文件有改动）："
  printf '%s\n' "$DIRTY" | sed 's/^/    /'
  if [ "$FORCE" -ne 1 ]; then
    say "✗ 为避免 reset --hard 吃掉未知改动，**拒绝继续**。"
    say "  确认这些改动可以丢弃后，再跑：bash $0 --force"
    exit 1
  fi
  say "  （--force：按要求继续，这些改动将被丢弃）"
else
  say "✅ 洁净（无未提交改动）—— reset --hard 不会吃掉任何东西"
fi

say ""
say "--- ② fetch ---"
git -C "$CLONE" fetch origin || { say "✗ git fetch 失败（网络/凭据？）"; exit 1; }
say "✅ fetch 完成"

say ""
say "--- ③ 对齐远端 main ---"
BEFORE="$(git -C "$CLONE" rev-parse HEAD)"
REMOTE="$(git -C "$CLONE" rev-parse origin/main)"
say "reset 前 clone HEAD : $BEFORE"
say "远端 origin/main    : $REMOTE"
if [ "$BEFORE" = "$REMOTE" ]; then
  say "✅ 已是最新位点 —— **不需要 reset**（这一步是幂等的，重跑不会误报失败）"
else
  if git -C "$CLONE" merge-base --is-ancestor "$BEFORE" "$REMOTE"; then
    say "→ HEAD 是远端的**祖先**（远端领先）⇒ 这正是「直接 push 会被拒收」的原因，执行 reset"
  else
    say "⚠ HEAD 与远端**不是祖先关系**（clone 上有独有提交？）⇒ reset --hard 会丢弃它们"
    if [ "$FORCE" -ne 1 ]; then
      say "✗ 形态异常，**拒绝继续**（确认后加 --force）"
      exit 1
    fi
  fi
  git -C "$CLONE" reset --hard origin/main || { say "✗ reset 失败"; exit 1; }
  say "✅ reset 完成 ⇒ HEAD = $(git -C "$CLONE" rev-parse HEAD)"
fi

AFTER="$(git -C "$CLONE" rev-parse HEAD)"
[ "$AFTER" = "$REMOTE" ] || { say "✗ reset 后 HEAD($AFTER) 仍 ≠ 远端($REMOTE)"; exit 1; }

say ""
say "--- ④ 内容口径（★对换行免疫）---"
if [ ! -f "$CLONE/index.html" ]; then
  say "（clone 里还没有 index.html —— 首次覆盖前属正常）"
else
  LOC_RAW="$(cat "$LOCAL"     | tr -d '\r' | md5_of)"
  IDX_RAW="$(git -C "$CLONE" show :index.html | tr -d '\r' | md5_of)"
  LOC_MD5="$(md5_of < "$LOCAL")"
  IDX_MD5="$(git -C "$CLONE" show :index.html | md5_of)"
  # ★CRLF 计数一律走 `tr`，**不要内联 python 读路径**：本脚本跑在 Git Bash 下，
  #   `$CLONE` 是 MSYS 形态（`/d/…`，还带空格与中文），Python 在 Windows 上打不开它
  #   （首版实测：`python -c open(r'/d/…')` 直接抛异常、被 `2>/dev/null` 吞掉 ⇒ 打印出空值）。
  LOC_CR="$(tr -cd '\r' < "$LOCAL" | wc -c | tr -d ' ')"
  IDX_CR="$(git -C "$CLONE" show :index.html | tr -cd '\r' | wc -c | tr -d ' ')"
  say "本地产品  原始 md5 = $LOC_MD5   （CRLF 行数 $LOC_CR）"
  say "索引 blob 原始 md5 = $IDX_MD5   （CRLF 行数 $IDX_CR）"
  say "本地产品  剥离 \\r md5 = $LOC_RAW"
  say "索引 blob 剥离 \\r md5 = $IDX_RAW"
  if [ -n "$LOC_RAW" ] && [ "$LOC_RAW" = "$IDX_RAW" ]; then
    say "✅ **内容一致**（剥离换行后逐位相同）—— 索引就是本次要推的内容"
  else
    say "ℹ 内容**不一致** —— 这**不代表出错**：正常时序是「第 0 步之后、push 之前」才把"
    say "  本地 index.html 覆盖进 clone，此处的差异很可能只是「还没覆盖」。"
    say "  ⚠ 若你**已经**覆盖过再来跑这一步，那这个不一致才是真问题（别 push）。"
  fi
fi

say ""
say "--- ⑤ 结论 ---"
say "clone HEAD : $AFTER"
say "远端 main  : $REMOTE"
say "远程列表值 : $(git -C "$CLONE" ls-remote origin refs/heads/main | awk '{print $1}')"
say ""
say "✅ 第 0 步完成 —— clone 已对齐远端 main。"
say "⏸  本脚本**不推送**。等待推送指令后，按 OPS.md §C 的第 1~4 步继续"
say "   （先覆盖 index.html ⇒ 校验索引 ⇒ push ⇒ api 复核 sha ⇒ 等 Pages 部署 success）。"
exit 0
