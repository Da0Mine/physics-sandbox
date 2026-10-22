# -*- coding: utf-8 -*-
"""_probe_r105.py —— R105 整轮探针（登记 _reg_all.sh 用）。

★★2026-10-07 **重建**：本套原是**整支恒红**的聚合器（登记在 `_reg_all.sh` 的 `KNOWN_STALE` 里）。
   恒红的代价不只是「这一支没用」—— 它把**名下 8 把子尺子里还活着的那几把的牙齿也一起拔了**
   （聚合器永远 False ⇒ 子尺子再怎么坏都看不出来）。实测 8 把里 **5 把红**，而登记册只写了 3 把。
   ⇒ 重建为 **LIVE / STALE 两档**，`R105_ALL_OK` 只由 LIVE 决定（明细见下方 `LIVE`/`STALE` 定义处的长注释）。
   ⇒ 外面 `KNOWN_STALE` 里的 `_probe_r105.py` 已**移除**（它现在会真判红/判绿）。

⚠️ **2026-09-21 / R107 登记（历史，已并入下面的 STALE 档）**：Q 组与 T 组是过期夹具 ——
**判据 = 本套自己的负对照**：
  · `A1`：「负对照α复现穿模（pair1 穿透 ≥5px）」 —— 实测 **0.095px**；
  · `A5a`：「应力夹具 pair4 负对照必须红（穿透 ≥5px）」 —— 实测 **0.087px**；
  · `T1/T2/T9`：EPS 扫描那组的前提是「展开在 EPS=0.15 下每帧都超阈」，实测 over=8/150（远不到每帧）。
即：**把补丁关掉也复现不出 R105 当年要守的那个 bug**（「铰链把两端强制对压 ⇒ 互埋 26.6~36.6px」）。
按项目纪律（§0.1-2「改前也绿 = 尺子失效」），这是**尺子没牙了**，不是产品回归。

**A/B 证据**（证明不是 R107-5 铰链改动引入）：
  对 `backups/index_20260921_R107e_pre.html`（真 Matter.Constraint 之前）与当前 `index.html` 各跑一次：
  **两边都是 12 条 FAIL，且逐条对应、数值同一量级**（A1 0.095 vs 0.093；T1 跨度 146.0° vs 146.2°；A5a 0.087 vs 0.087）。

**下一次要做什么**（不是改产品，是重建夹具）：
  1. 先弄清「铰链强制对压互埋」现在还不会发生（很可能是 R106/R107 已经从结构上消除了它）；
  2. 若真不会发生 ⇒ 重新设计一个能复现的应力场景，或者直接把 R105 的守护目标改为「新的互埋来源」；
  3. 在没重建之前，它们在 `STALE` 档里、默认不跑，但**不许删**（`_diag_*` 纪律：不入册不删）。


## 形态说明（**先说清楚它不是单浏览器整轮探针**）

R72..R104 的整轮探针是「一个文件、一次浏览器启动覆盖本轮全部需求」，那是为了省掉
「一条需求启动一次浏览器」的开销。**R105 这一轮不适用**：本轮 7 条需求里有 4 条
（穿模/抖动、弹簧吸附、拖杆、拖绳）的尺子**必须走真实鼠标手势**，而且各自的夹具、
GIF 时序、判据形态都不一样 —— 它们在 18:55~19:33 已经各自成形（`_diag_r105a..j`），
每条都是「一次启动覆盖该条需求」。把它们的**组体**搬进单浏览器需要把 5 个 diag 的
`main()` 拆成 `xxx_group(s, pg)`，那是纯重构、不增加覆盖。

所以本文件是**聚合器**：逐个 subprocess 跑那几把已经验收过的尺子，读它们的
`DIAG_*_ALL_OK` 结论行，汇总成一个 `R105_ALL_OK`。代价与「逐条登记进 QUICK/CORE」
**完全一样**（同样 7 次浏览器启动），换来的是一个单一入口与单一定论。
★这一条如实登记，不许读成「R105 有一个单浏览器整轮探针」。

## 覆盖 ⇄ 七条投诉

  R105-1 铰链连两物体仍抖动 + 穿模（★本轮主战场，两个机制）
     · 机制① 锚点落**碰撞面**（不是墨迹中线）             <- _diag_r105j.py
     · 机制② **绕销展开**（销保持精确、把插进去的角转出来） <- _diag_r105q.py
     · 机制② 阈值的两端夹逼（含「当年为什么会红」的复现）   <- _diag_r105t.py
  R105-2 弹簧吸边中点：真实鼠标流程下要显示、要吸附        <- _diag_r105c.py
  R105-3 轻质杆的铰链标记要画在**被连接的那一端**           <- _diag_r105a.py
  R105-4 拖杆到高处不松手：连接的物体不许自己脱离下落       <- _diag_r105b.py（组 B）
  R105-5 拖绳到高处不松手：绳不许被拉长                     <- _diag_r105b.py（组 C）
  R105-6 铰链参数「限位角」→「固定铰链」开关（默认关）      <- _diag_r105d.py
  R105-7 高中模式弹簧大初速撞击的反常                       <- _diag_r105v.py

用法： D:/python3.12.1/python.exe _probe_r105.py
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = r"D:/python3.12.1/python.exe"

# ★★2026-10-07 **重建**（用户：「顺便检查一下其他尺子有无类似问题，有没有尺子是冗余重复的，
#   如果有的话可以进行重建之类的」）—— 本套原先**整支恒红**（登记为 KNOWN_STALE），
#   而恒红的代价是：**它名下 8 把子尺子里还活着的那几把，彻底失去了牙齿**。
#
# 【实测（2026-10-07，逐把单跑）】8 把子尺子里 **5 把红**，但登记册（`KNOWN_STALE` 注释）
#   只写了 3 把（Q / T / R105-7）—— 另外两把的红**被聚合器的单一 `R105_ALL_OK: False` 掩盖**，
#   既没被登记、也看不出来：
#     · `_diag_r105c.py`（R105-2 弹簧吸边中点）：4 条红，全部是「拖动时边中点标记没画出来 /
#        锚点没吸到中点」⇒ 该行为**已被 R106 的 `_diag_r106c.py`（边中点吸附：杆/绳/弹簧 × 近/远）
#        与 `_diag_r106f.py`（作用半径）取代**，而这两把都在 CORE 里且**全绿**。
#     · `_diag_r105d.py`（R105-6 固定铰链开关）：只红 A1 一条，根因是判据写死「面板**只有一行**」，
#        而面板在 **R133b 加了「运动轨迹」行**之后合法地变成两行 ⇒ **已就地修复**（见该文件 A1 注释），
#        现在整把**全绿**，回归 LIVE。
#
# 【重建方案】按**实测**把子尺子分成 LIVE / STALE 两档，`R105_ALL_OK` **只由 LIVE 决定**：
#   · LIVE 4 把 ⇒ 聚合器不再恒红，这 4 把重新有牙（坏了会被 core 判红并重试）；
#   · STALE 4 把 ⇒ 默认**不跑**（省时间），要诊断时 `R105_INCLUDE_STALE=1`；
#   · 两档都**如实打印**在汇总里，不许静默。
# 【耗时】8 把 ≈77.5s ⇒ 4 把 ≈39s（2026-10-07 实测）。
LIVE = [
    ("R105-1①", "铰链锚点落在**碰撞面**上（不是墨迹中线）",
     "_diag_r105j.py", r"DIAG_R105J_ALL_OK:\s*(\w+)"),
    ("R105-3", "轻质杆的铰链标记画在**连接的那一端**",
     "_diag_r105a.py", r"DIAG_R105A_ALL_OK:\s*(\w+)"),
    ("R105-4/5", "拖杆/拖绳到高处不松手：杆不被脱离、绳不被拉长（真鼠标）",
     "_diag_r105b.py", r"DIAG_R105B_ALL_OK:\s*(\w+)"),
    ("R105-6", "铰链参数行 = 「固定铰链」开关（默认关；开启后角度定死）",
     "_diag_r105d.py", r"DIAG_R105D_ALL_OK:\s*(\w+)"),
]

# STALE：**红是预期状态**，不是产品回归。逐条给证据（纪律：录 KNOWN_STALE 必须附 A/B 证据）。
STALE = [
    ("R105-1②", "铰链绕销展开：销保持精确、把插进去的角转出来（含负对照 α/β）",
     "_diag_r105q.py", r"DIAG_R105Q_ALL_OK:\s*(\w+)"),
    ("R105-1②′", "展开阈值的两端夹逼（0.97px / 4.4px）+ 当年那套回归的复现（含负对照）",
     "_diag_r105t.py", r"DIAG_R105T_ALL_OK:\s*(\w+)"),
    ("R105-2", "弹簧吸边中点：真实鼠标流程下**显示**标记并**吸附**"
                "（★已被 R106 的 _diag_r106c/f 取代，两把在 CORE 且全绿）",
     "_diag_r105c.py", r"DIAG_R105C_ALL_OK:\s*(\w+)"),
    ("R105-7", "高中模式弹簧：过大初速撞击不许退化成「完全非弹性 + 整体反向」"
                "（★R117 起挡板已按用户要求回退成「两端各自反号」旧语义）",
     "_diag_r105v.py", r"DIAG_R105V_ALL_OK:\s*(\w+)"),
]

RULERS = LIVE + STALE
INCLUDE_STALE = os.environ.get("R105_INCLUDE_STALE") == "1"


def run_one(path):
    if not os.path.exists(os.path.join(HERE, path)):
        return None, "(尺子不在磁盘上)"
    # ★透传基线参数（`_probe_r105.py <基线.html>` ⇒ 每把子尺子也拿到），否则变异体/历史快照
    #   上的判别力自证做不了。
    r = subprocess.run([PY, os.path.join(HERE, path)] + sys.argv[1:], capture_output=True,
                       text=True, cwd=HERE, errors="replace")
    return (r.stdout or "") + (r.stderr or ""), None


def run_group(group, ok_all, missing):
    """跑一档子尺子。`ok_all` 只被 LIVE 档改写（STALE 档的结论照打，但不进判定）。"""
    for tag, desc, path, pat in group:
        print("\n" + "#" * 78)
        print("# %s  %s" % (tag, desc))
        print("# 尺子 %s" % path)
        print("#" * 78)
        out, err = run_one(path)
        if err:
            print("MISS %s %s  —— 本轮**不覆盖**这一条" % (path, err))
            missing.append(tag)
            ok_all = False
            continue
        # 只回显断言行与结论行，避免刷屏
        for ln in out.splitlines():
            s = ln.strip()
            if (s.startswith("OK ") or s.startswith("FAIL ") or "ALL_OK" in s
                    or s.startswith("!!")):
                print("   " + s[:150])
        m = re.search(pat, out)
        if not m:
            print("   !! 没读到结论行（正则 %s）—— 这把尺子可能崩了" % pat)
            ok_all = False
            continue
        v = m.group(1)
        print("   >> %s 结论行 = %s" % (tag, v))
        if v != "True":
            ok_all = False
    return ok_all


def main():
    ok_all = True
    missing = []
    print("=" * 78)
    print("R105 整轮探针（聚合器 —— 逐个跑已验收的分组尺子，读它们自己的结论行）")
    print("=" * 78)
    print("判定档 LIVE（%d 把，**只有这一档决定 R105_ALL_OK**）：%s"
          % (len(LIVE), " ".join(t[2] for t in LIVE)))
    print("过期档 STALE（%d 把，红是**预期状态**）：%s%s"
          % (len(STALE), " ".join(t[2] for t in STALE),
             "  ⇒ 本次**跳过**（设 R105_INCLUDE_STALE=1 才跑）" if not INCLUDE_STALE else "  ⇒ 本次**也跑**（诊断模式）"))
    ok_all = run_group(LIVE, ok_all, missing)
    if INCLUDE_STALE:
        print("\n" + "!" * 78)
        print("!! 诊断模式：下面这 %d 把是**已知过期**的，它们的红**不进** R105_ALL_OK" % len(STALE))
        print("!" * 78)
        run_group(STALE, True, missing)          # 结论不进判定 ⇒ ok_all 传 True 且不接收返回
    print("\n" + "=" * 78)
    if missing:
        print("⚠ 缺席的尺子（**不覆盖**，别读成全绿）：%s" % ", ".join(missing))
    print("R105_VERDICT_ON: %s" % " ".join(t[0] for t in LIVE))
    print("R105_STALE_SKIPPED: %s" % (" ".join(t[0] for t in STALE)
                                      if not INCLUDE_STALE else "(none -- 跑了)"))
    print("R105_ALL_OK: %s" % ok_all)
    return ok_all


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
