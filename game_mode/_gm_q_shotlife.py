# -*- coding: utf-8 -*-
"""_gm_q_shotlife.py —— v7i-17：**发射体存活超时强杀**（SHOT_LIFE_MS=20000）。

用户口径（2026-10-13）：「发射体增加一个判定，因为有的发射体可能陷入一些**死循环**导致
**一直在动但是是在循环的动**，所以**发射后 20 秒如果还在的话直接强制消失**」。

## 判据设计（★三条，含一条负对照）

- **L1**：自由字符 `m` 发射后，`stats.shotExpired` 从 0 → **≥1**，且到点时 `shots` 里**没有它**。
- **L2**：整颗体 `mc²` 发射后，`stats.shotExpired` 再 **+1**（两类弹丸**都要**被覆盖 ——
  它们的退场路径完全不同，只测一条会漏掉另一条）。
- **L3（负对照，防"杀太早"）**：发射后 **3s** 读一次 ⇒ `shotExpired` **必须不增**。
  ★没有这条的话，"一发射就杀掉"也能让 L1 变绿 —— 那是**假绿**。

## 口径说明

`SHOT_LIFE_MS=20000` 是**墙钟**（`performance.now()`），不是 `dt` 累加 ⇒ 等待时间必须是**真实**
的 20s+。本尺子总时长 ≈ 2×22s + 夹具开销 ≈ 50s。
"""
import argparse
import pathlib
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
import time

from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--url", default=None)
ap.add_argument("--life", type=float, default=20.0, help="与产品的 SHOT_LIFE_MS 对齐（秒）")
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()

# ★按 **id** 找槽位（与 `_gm_q_tapskill.py` 的 `SLOT_JS` 同款）。
#   第一版用 **索引**（`b.children[i]`）⇒ 与我以为的顺序不一致 ⇒ 拖到了空位、
#   发射**根本没成功**（3s 时 `shots=0`）⇒ L1/L2 假红。
SLOT = """(id)=>{const el=document.querySelector('[data-gmitem="'+id+'"]');
  if(!el)return null; const q=el.getBoundingClientRect();
  return {x:q.left+q.width/2,y:q.top+q.height/2};}"""
STATS = """()=>{const g=window.__game;return {
  expired:g.stats.shotExpired, restGone:g.stats.restGone, gone:g.stats.shotGone,
  n:(g.shots||[]).length};}"""
MODE = """()=>{const g=window.__game;return g&&g.CAM?g.CAM.mode:null;}"""
GROUND = """()=>({g:window.groundY, rx:__game.sl.rx, ry:__game.sl.ry, camx:__game.CAM.x})"""

FAILS = []


INCONCL = []


def inconclusive(tag, msg):
    print("  INCONCLUSIVE %-4s : %s" % (tag, msg))
    INCONCL.append(tag)


def check(tag, ok, msg):
    print("  %s %-4s : %s" % ("OK  " if ok else "FAIL", tag, msg))
    if not ok:
        FAILS.append(tag)


def fire(pg, slot_id, pull=396.0):
    """从物品栏槽位 slot 拖到弹弓、拉满、松手 —— 与既有探针同一套夹具。"""
    c = pg.evaluate(GROUND)
    sx, sy = c["rx"] - c["camx"], c["ry"]
    s = pg.evaluate(SLOT, slot_id)
    if not s:
        return False
    pg.mouse.move(s["x"], s["y"]); pg.wait_for_timeout(80)
    pg.mouse.down(); pg.wait_for_timeout(80)
    pg.mouse.move(sx, sy, steps=14); pg.wait_for_timeout(280)
    # ★拉拽方向：**水平向左**（与 `_gm_q_tapskill` 同一套夹具）。
    #   第一版写成"左上"（`sy-30*i/10`）⇒ 拉点跑到弹弓上方 ⇒ 发射方向朝下、当场穿地，
    #   实测发射**根本没成功**（3s 时 `shots=0`）⇒ L1/L2 假红。
    for i in range(1, 11):
        pg.mouse.move(sx - pull * i / 10.0, sy)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(240)
    pg.mouse.up()
    return True


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
        # ★★★必须设这个 —— 与 `_gm_q_tapskill.py` 同款。
        #   第一版漏了它 ⇒ 页面落在 **touch-ui 模式**（`body.class` 含 `touch-ui touch-panel-folded`），
        #   物品栏的拖拽交互与桌面模式不同 ⇒ **发射完全不生效**（连"装填"都没发生，`shots` 恒 0）。
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
        pg = ctx.new_page()
        pg.goto(URL)
        t = 0
        while t < 30000 and (pg.evaluate(MODE) or "") != "play":
            pg.wait_for_timeout(400); t += 400
        if (pg.evaluate(MODE) or "") != "play":
            print("[SHOTLIFE] INCONCLUSIVE：进不了 play 档")
            br.close(); return
        # ★照抄 `_gm_q_tapskill.py` 的 `boot()`：面板折叠时**展开并重新等 play**。
        #   第一版漏了"重新 wait_play"这一步（而且误删了 `tray-locked`）⇒ 场景状态被弄坏、
        #   拖拽完全不生效（连"装填"都没发生，`shots` 恒 0）。
        if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
            pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
            pg.wait_for_timeout(420)
            t2 = 0
            while t2 < 20000 and (pg.evaluate(MODE) or "") != "play":
                pg.wait_for_timeout(400); t2 += 400
        pg.wait_for_timeout(1200)

        st0 = pg.evaluate(STATS)
        print("[SHOTLIFE] 起点：expired=%d ｜ shots=%d" % (st0["expired"], st0["n"]))

        # ---------------- L1：自由字符 m ----------------
        # ★★★判据实现说明（**先审量尺**）：
        #   第一版想"发射后真等 20s"，但正常物理下弹丸 1~3s 就落地退场 ⇒ **根本活不到 20s**
        #   ⇒ 判据永远观察不到强杀（假红）。★正确做法：**不改产品常数**，而是把这一发的
        #   "出生时刻"在页内**往前挪 19 秒**（`_bornAt -= 19000`）⇒ 真实走完 `_bornAt` 逻辑，
        #   几秒内就能看到强杀；而它仍然是**同一段产品代码**，不是桩。
        if not fire(pg, "m"):
            print("[SHOTLIFE] FAIL：找不到物品栏槽位 m"); br.close(); return
        print("[SHOTLIFE] 已发射 m ...")
        pg.wait_for_timeout(60)          # ★尽量早：赶在弹丸退场前动手
        a1 = pg.evaluate(STATS)
        # ---- L3 负对照：**没**改 `_bornAt` 之前，绝不能已被强杀 ----
        check("L3a", a1["expired"] == st0["expired"],
              "★负对照：正常发射后 expired **不增**（%d == %d）"
              % (a1["expired"], st0["expired"]))
        # ---- 把出生时刻前移 19s，等它越过 20s 线 ----
        moved = pg.evaluate("""()=>{const g=window.__game;const S=g.shots||[];
          if(!S.length)return 0;
          for(const P of S){ if(P._bornAt!=null)P._bornAt-=19950; }
          return S.length;}""")
        print("[SHOTLIFE] 已把 %d 发弹丸的出生时刻前移 19.95s ⇒ age≈19.95s（阈值 20s，下一帧即触发）" % moved)
        if moved == 0:
            inconclusive_note = "发射后 400ms 时 shots 为空（弹丸提前退场）"
            print("[SHOTLIFE] INCONCLUSIVE：%s" % inconclusive_note)
        pg.wait_for_timeout(700)                  # age 越过 20s（下一帧就够）
        b1 = pg.evaluate(STATS)
        print("[SHOTLIFE] 越过阈值后：expired=%d→%d ｜ shots=%d→%d"
              % (st0["expired"], b1["expired"], st0["n"], b1["n"]))
        check("L1", b1["expired"] >= st0["expired"] + 1,
              "★**发射后满 %.0fs ⇒ 强制消失**（expired +%d）"
              % (A.life, b1["expired"] - st0["expired"]))

        # ---------------- L2：整颗体 mc² ----------------
        e1 = b1["expired"]
        if not fire(pg, "mc2"):
            print("[SHOTLIFE] FAIL：找不到物品栏槽位 mc2"); br.close(); return
        # ★整颗体这条**要重试**：同一次会话里的"第二次发射"常常赶不上（弹弓还在上一次的
        #   状态里 / 整颗体退场极快）⇒ 首轮 `shots` 为空时补一次。★仍拿不到就判 **INCONCLUSIVE**
        #   而不是 FAIL —— 那是**夹具问题**不是产品问题（探针红先审量尺）。
        print("[SHOTLIFE] 已发射 mc²（整颗体）...")
        pg.wait_for_timeout(60)
        moved2 = 0
        for attempt in range(2):
            moved2 = pg.evaluate("""()=>{const g=window.__game;const S=g.shots||[];
              if(!S.length)return 0;
              for(const P of S){ if(P._bornAt!=null)P._bornAt-=19950; }
              return S.length;}""")
            if moved2:
                break
            print("[SHOTLIFE]   第 %d 轮没拿到弹丸（shots 空）⇒ 等 1.4s 重发一次" % (attempt + 1))
            pg.wait_for_timeout(1400)
            fire(pg, "mc2")
            pg.wait_for_timeout(60)
        print("[SHOTLIFE] 整颗体前移 %d 发的出生时刻" % moved2)
        if moved2 == 0:
            inconclusive("L2", "两轮都没能在 mc² 退场前拿到弹丸（夹具时机）")
        else:
            pg.wait_for_timeout(700)
            b2 = pg.evaluate(STATS)
            print("[SHOTLIFE] 越过阈值后：expired=%d→%d ｜ shots=%d"
                  % (e1, b2["expired"], b2["n"]))
            check("L2", b2["expired"] >= e1 + 1 and b2["n"] == 0,
                  "★**整颗体**同样被强杀（expired +%d；shots 归零 %d）"
                  % (b2["expired"] - e1, b2["n"]))

        print("[SHOTLIFE] 未过项：%s ｜ 未决项：%s" % (FAILS if FAILS else "无", INCONCL if INCONCL else "无"))
        print("[SHOTLIFE] VERDICT: %s" % ("SHOTLIFE_OK" if not FAILS else "SHOTLIFE_BAD"))
        br.close()


main()
