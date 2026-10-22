# -*- coding: utf-8 -*-
"""临时：把**第五批 20 条**并入 `bug_reports/bug_list.md`（插在最前，保持「最新在前」的既有形态）。

口径完全沿用 `_tmp_mk_batch3.py`：只在文档头部之后、`## 第四批` 之前做一次定点插入；
证据串全部由 `_buganalysis5.json`（`_an_bugs.py` 产物）生成，**不手抄**。
★`NAME` 是「是什么 bug」列的人工短名（`_an_bugs.py` 不产出这一列）。
★时间列取 `_an_bugs.py` 的 `time`（= 编号换算的 UTC），与既有各批**同一语义**。
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(HERE, "bug_reports", "bug_list.md")
A = json.load(io.open(os.path.join(HERE, "_buganalysis5.json"), encoding="utf-8"))

NAME = {
 "1791729903539": "画笔用量接近上限时点史瓦西半径等物理符号会卡顿并黑屏",
 "1791722371365": "弹簧无法锚到墙上的点，只能与物块诡异「协同运动」",
 "1791721182569": "特定屏幕尺寸下点「Bug 修复列表」的退出键点不到，反而打开符号面板",
 "1791717647321": "编辑器界面 UI 挡住画布区域，新字母 a 放不进去",
 "1791708678427": "物体偶尔连同整个系统从线上掉下去后消失",
 "1791708433850": "mv²/r 经球高速碰撞解体后再次结合会使 m 固定",
 "1791708363981": "未赋初速却持续运动（疑似永动），且偶发整体掉线消失",
 "1791707633105": "触屏拖动偶发失败报错",
 "1791703406601": "存在公式（如 mg）时切换全屏会导致公式位置移动",
 "1791699221264": "（手机端）编辑器 UI 挡住画布区域、字母 a 放不进去（与 1791717647321 同源）",
 "1791640441488": "同时按两个键时物体/字母乱飞",
 "1791638136530": "放一堆公式后清除不掉",
 "1791633852276": "字母乱飘",
 "1791633482241": "字母乱飘（与 1791633852276 同题）",
 "1791632395071": "g 变成重力字符",
 "1791632283307": "弹簧结点位置不对",
 "1791630347530": "疑似永动机",
 "1791607659225": "(m+a) 表达式异常",
 "1791607171902": "(m+a) 表达式异常（与 1791607659225 重复）",
 "1791544197300": "字母互相卡住",
}


def scene_of(r):
    pk = {k: v for k, v in (r.get("peak") or {}).items() if k != "弹簧/绳明细"}
    return "+".join("%s%d" % (k, v) for k, v in list(pk.items())[:4]) or "空"


def ev_of(r):
    head = "录屏 %.1fs/%d帧/%d 事件；" % (r["dur"], r["nframes"], r["nev"])
    if r.get("empty"):
        return "录屏世界为空，无画面（%.1fs/%d帧/%d 事件）" % (r["dur"], r["nframes"], r["nev"])
    flags = r.get("flags") or []
    tail = " / ".join(flags) if flags else "未量测到异常（≠ 不存在）"
    return head + "场景 " + scene_of(r) + "；%d 次操作；%s" % (r.get("n_act") or 0, tail)


def exist_of(r):
    if r.get("empty"):
        return "待验证"
    return "疑似存在" if r.get("flags") else "待验证"


rows = []
for i, r in enumerate(A, 1):
    sid = r["id"][:13]
    rows.append("| %d | `%s` | %s | %s | %s | — | %s | %s |" % (
        i, sid, r["time"].replace(" UTC", ""), r["desc"].replace("|", "\\|"),
        NAME[sid], exist_of(r), ev_of(r).replace("|", "\\|")))

n_det = sum(1 for r in A if r.get("ok") and not r.get("empty") and r.get("flags"))
n_non = sum(1 for r in A if r.get("ok") and not r.get("empty") and not r.get("flags"))
n_blk = sum(1 for r in A if r.get("ok") and r.get("empty"))
assert n_det + n_non + n_blk == 20, (n_det, n_non, n_blk)

SEC = ["## 第五批（20 条 · 2026-10-09 ~ 10-11 提交 · 录屏已下载并机器预筛，待人工复核）", "",
       "**机器预筛分布：** 疑似存在 %d · 待验证 %d（其中录屏无画面 %d）" % (n_det, 20 - n_det, n_blk),
       "★本批**尚未人工逐条复核** ⇒ 「是否存在」列只是 `_an_bugs.py` 自动预筛档位，"
       "「疑似存在」**不代表**该条所述症状已被确认。",
       "★`1791708363981` 与 `1791708678427` 症状相邻（都提到「整个系统从线上掉下去」）；"
       "`1791717647321` 与 `1791699221264` 均为「UI 挡住画布、字母 a 放不进去」（后者来自手机端），"
       "`1791607659225` / `1791607171902` 原文完全相同 ⇒ **两两互为重复/同源**（各条都留，同一口径）。", "",
       "| # | 编号 | 提交时间(UTC) | 用户原话 | 是什么 bug | 如何复现 | 是否存在 | 录屏客观证据 |",
       "|---|---|---|---|---|---|---|---|"] + rows

txt = io.open(MD, encoding="utf-8").read()
i = txt.index("## 第四批")
head, rest = txt[:i], txt[i:]

# ---- 头部计数更新（用磁盘真值，不手抄）----
jdir = os.path.join(HERE, "bug_reports", "json")
tot_files = len([f for f in os.listdir(jdir) if f.endswith(".json")])
tot_mb = sum(os.path.getsize(os.path.join(jdir, f)) for f in os.listdir(jdir)
             if f.endswith(".json")) / 1048576.0
head = head.replace(
    "来源：Bug 回收站（共 **122** 条 = 第一批 44 + 第二批 42 + 第三批 32 + **第四批 4**）",
    "来源：Bug 回收站（共 **%d** 条 = 第一批 44 + 第二批 42 + 第三批 32 + 第四批 4 + **第五批 20**）"
    % tot_files)
head = head.replace("（**122 个全部已下载**，合计约 277 MB）",
                    "（**%d 个全部已下载**，合计约 %.0f MB）" % (tot_files, tot_mb))
head = head.replace(
    "**第四批（4 条，2026-10-08 提交）机器预筛分布：**",
    "**第五批（20 条，2026-10-09 ~ 10-11 提交）机器预筛分布：** 疑似存在 %d · 待验证 %d（其中录屏无画面 %d）\n"
    "**第四批（4 条，2026-10-08 提交）机器预筛分布：**" % (n_det, 20 - n_det, n_blk))
head = head.replace(
    "★**三批口径不同**：第一批是**人工逐条判定**，第二/第三批是**机器预筛**（无人工复核）——同名列不可直接相加比较。",
    "★**各批口径不同**：第一批是**人工逐条判定**，第二~第五批是**机器预筛**（无人工复核）——同名列不可直接相加比较。")

assert "第五批（20 条，2026-10-09 ~ 10-11 提交）机器预筛分布" in head, "头部插入没生效"

out = head + "\n".join(SEC) + "\n\n" + rest
io.open(MD, "w", encoding="utf-8", newline="\n").write(out)
print("已写入 bug_list.md：第五批 %d 条（疑似存在 %d / 待验证 %d，无画面 %d）"
      % (20, n_det, 20 - n_det, n_blk))
print("头部标注：共 %d 条 / %.0f MB" % (tot_files, tot_mb))
