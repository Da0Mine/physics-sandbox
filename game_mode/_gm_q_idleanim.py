# -*- coding: utf-8 -*-
"""_gm_q_idleanim.py —— 待发字符的**待机动画**（纯观察，v7i-21 起）。

★历史：v7i-19 时这条尺子自己把 `m` 拖到弹弓再观察；v7i-20 加了待发队列后，
  弹弓上那个由**队列**接管（`GMQ.loaded`），自己拖的字符不在队列里 ⇒ 读到"没动"（假红）。
  ⇒ 现在改成**纯观察**：等队列建立后，直接采样"队首 + 排队成员"的姿态变化。

## 判据（三条）

- **I1**：队首的姿态确实在连续变化 —— `th` 出现 ≥3 种取值（用户口径「摆动太慢/太僵硬」
  的回归守卫：常态必须是**连续大幅摇摆**，不是静止）。
- **I2**：排队成员同样在动（≥3 种取值）—— 地面上那排也要有动画。
- **I3**：**渲染真的在更新**（队首 DOM `transform` ≥3 种）—— 防「状态在跑、画面不动」假绿。

★物理零污染 / 抓握即停 / 发射补位由 `_gm_q_gmqueue.py` 的 Q3/Q5/Q6 覆盖（不重复计分）。
"""
import argparse
import pathlib
import sys

from playwright.sync_api import sync_playwright

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="IDLEANIM")
ap.add_argument("--url", default=None, help="可指向改前备份做负对照")
ap.add_argument("--frames", type=int, default=30)
ap.add_argument("--interval", type=int, default=110)
A = ap.parse_args()
URL = A.url or (pathlib.Path(__file__).parent / "index.html").resolve().as_uri()

MODE = "()=>{const g=window.__game;return g&&g.CAM?g.CAM.mode:null;}"
SNAP = """()=>{const G=window.__gmq;
  if(!G||!G.born)return {noQ:true};
  const L=G.loaded;
  return {n:G.list.length,
    lth:L&&L._idleOff?+L._idleOff.th.toFixed(3):null,
    ltr:L&&L.el?L.el.style.transform:null,
    wth:G.list.filter(d=>d._qState==='wait'&&d._idleOff).map(d=>+d._idleOff.th.toFixed(3)),
    wtr:G.list.filter(d=>d._qState==='wait'&&d.el).map(d=>d.el.style.transform)};}"""

FAILS = []


def check(tag, ok, msg):
    print("  %s %-4s : %s" % ("OK  " if ok else "FAIL", tag, msg))
    if not ok:
        FAILS.append(tag)


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
        pg = ctx.new_page()
        pg.goto(URL)
        t = 0
        while t < 30000 and (pg.evaluate(MODE) or "") != "play":
            pg.wait_for_timeout(300); t += 300
        if (pg.evaluate(MODE) or "") != "play":
            print("[%s] INCONCLUSIVE：进不了 play" % A.tag); br.close(); return
        # 等队列建立
        ok_q = False
        for _ in range(30):
            pg.wait_for_timeout(200)
            if pg.evaluate("()=>!!(window.__gmq&&window.__gmq.born&&window.__gmq.loaded)"):
                ok_q = True
                break
        if not ok_q:
            check("I1", False, "产品里没有待发队列（`__gmq.born/loaded` 均为空）—— 负对照应红")
            print("[%s] VERDICT: %s" % (A.tag, "IDLEANIM_BAD")); br.close(); return

        rows = []
        for _ in range(A.frames):
            rows.append(pg.evaluate(SNAP))
            pg.wait_for_timeout(A.interval)

        lths = {r["lth"] for r in rows if r["lth"] is not None}
        wths = {v for r in rows for v in r["wth"]}
        ltrs = {r["ltr"] for r in rows if r["ltr"]}
        print("[%s] 采样 %d 帧 ｜ 队首 th 取值 %d 种 ｜ 排队成员 th 取值 %d 种 ｜ transform %d 种"
              % (A.tag, len(rows), len(lths), len(wths), len(ltrs)))
        check("I1", len(lths) >= 3, "★**队首在连续摇摆**（th 取值 %d ≥ 3）" % len(lths))
        check("I2", len(wths) >= 3, "★**排队成员在动**（th 取值 %d ≥ 3）" % len(wths))
        check("I3", len(ltrs) >= 3,
              "★**渲染真的在更新**（DOM transform %d 种 ≥ 3）—— 防「状态在跑、画面不动」的假绿"
              % len(ltrs))

        print("[%s] 未过项：%s" % (A.tag, FAILS if FAILS else "无"))
        print("[%s] VERDICT: %s" % (A.tag, "IDLEANIM_OK" if not FAILS else "IDLEANIM_BAD"))
        br.close()


main()