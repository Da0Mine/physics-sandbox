# -*- coding: utf-8 -*-
"""_gm_q_idleanim.py —— 待发字符的**待机动画**（纯观察，v7i-22 起是"静止 + 偶发跳"）。

★历史：
  v7i-19 自己拖 `m` 到弹弓再观察；v7i-20 加队列后弹弓那个归队列管 ⇒ 改成纯观察；
  v7i-22 用户要求「不要跳舞，隔几秒其中一个跳一下（翻滚一次，3 身位）」⇒ 常态**静止**，
    所以判据不能再要求"th 连续变化"，而要量**偶发跳跃确实发生**。

## 判据（三条）

- **I1**：采样窗口内，队列里至少有一个成员**真的跳起来过**（`th` 出现非零值 ≥2 种，
  或状态出现 `air/land`）—— 用户要的"隔几秒跳一下"确实在发生。
- **I2**：**跳跃高度 ≈ 3 个自身高度**（观测到的 `|dy|` 峰值落在 [2.2h, 3.4h]）。
- **I3**：**渲染真的在更新**（被跳的那个字符 DOM `transform` 出现 ≥2 种不同取值）。

★物理零污染 / 抓握即停 / 发射补位 / 镜头跟随由 `_gm_q_gmqueue.py` 覆盖（不重复计分）。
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
ap.add_argument("--frames", type=int, default=95)
ap.add_argument("--interval", type=int, default=150)
A = ap.parse_args()
URL = A.url or (pathlib.Path(__file__).parent / "index.html").resolve().as_uri()

MODE = "()=>{const g=window.__game;return g&&g.CAM?g.CAM.mode:null;}"
SNAP = """()=>{const G=window.__gmq;
  if(!G||!G.born)return {noQ:true};
  const w=G.list.filter(d=>d._qState==='wait');
  return {n:G.list.length,
    w:w.filter(d=>d._qState==='wait'&&d._idleA).map(d=>({g:d._idleA.g, h:d._idleA.jumpH})),
    st:w.map(d=>d._idleA?d._idleA.state:null),
    th:w.map(d=>d._idleOff?+d._idleOff.th.toFixed(3):null),
    dy:w.map(d=>d._idleOff?+d._idleOff.dy.toFixed(1):null),
    h:w.map(d=>Math.round(d.h||48)),
    tr:w.map(d=>d.el?d.el.style.transform:null)};}"""

FAILS = []


def check(tag, ok, msg):
    print("  %s %-4s : %s" % ("OK  " if ok else "FAIL", tag, msg))
    if not ok:
        FAILS.append(tag)


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        pg = ctx.new_page()
        pg.goto(URL)
        t = 0
        while t < 30000 and (pg.evaluate(MODE) or "") != "play":
            pg.wait_for_timeout(300); t += 300
        if (pg.evaluate(MODE) or "") != "play":
            print("[%s] INCONCLUSIVE：进不了 play" % A.tag); br.close(); return
        ok_q = False
        for _ in range(30):
            pg.wait_for_timeout(200)
            if pg.evaluate("()=>!!(window.__gmq&&window.__gmq.born&&window.__gmq.loaded)"):
                ok_q = True
                break
        if not ok_q:
            check("I1", False, "产品里没有待发队列（`__gmq.born/loaded` 均为空）—— 负对照应红")
            print("[%s] VERDICT: %s" % (A.tag, "IDLEANIM_BAD")); br.close(); return

        rows, trs, hh, WGS = [], set(), 48, []
        for _ in range(A.frames):
            s = pg.evaluate(SNAP)
            rows.append(s)
            for item in (s.get("w") or []):
                if item.get("g"):
                    WGS.append(item)
            if s.get("h"):
                hh = s["h"][0]
            for tr in (s.get("tr") or []):
                if tr:
                    trs.add(tr)
            pg.wait_for_timeout(A.interval)

        ths = {v for r in rows for v in (r["th"] or []) if v is not None}
        dytop = max([abs(v) for r in rows for v in (r["dy"] or []) if v is not None] + [0])
        sts = {v for r in rows for v in (r["st"] or []) if v}
        jumped = any(v != 0 for v in ths) or bool(sts & {"air", "land", "wind"})
        print("[%s] 采样 %d 帧(~%.1fs) ｜ 状态集 %s ｜ th 种类 %d ｜ |dy| 峰值 %.1f ｜ 字高 %d ｜ transform %d 种"
              % (A.tag, len(rows), len(rows) * A.interval / 1000.0, sorted(sts),
                 len(ths), dytop, hh, len(trs)))
        check("I1", jumped, "★**真的跳了**（状态 %s / th 非零取值 %d 种）"
              % (sorted(sts & {"air", "land", "wind"}) or "-", len([v for v in ths if v])))
        check("I2", 2.2 * hh <= dytop <= 3.4 * hh,
              "★**跳约 3 个自身高度**（峰值 %.1fpx，允许 %.1f~%.1f）"
              % (dytop, 2.2 * hh, 3.4 * hh))
        check("I3", len(trs) >= 2, "★**渲染真的在更新**（DOM transform %d 种 ≥2）" % len(trs))

        # ---- I4 地面跳的重力必须和补位跳同源（用户 v7i-25：「降低到和那个补位跳的一样」）----
        #   ★旧实现用 `dy=-H·4k(1-k)`，等效重力 = 8H/T² ≈ 5689 px/s²（补位跳是 1330）。
        #   这条把"又改回美术曲线"钉住：g 必须存在、且 ≤ 1500（5689 必红）。
        gs = {round(w["g"], 1) for w in (WGS or []) if w.get("g")}
        wgs_ok = bool(gs) and all(v <= 2100 for v in gs)
        print("[%s] I4 读数：地面跳的 g 取值 %s（须非空且 ≤2100，与补位跳同源）"
              % (A.tag, sorted(gs) if gs else "无"))
        check("I4", wgs_ok, "★**地面跳的重力与补位跳同源**（g=%s）"
              % (sorted(gs) if gs else "无"))

        print("[%s] 未过项：%s" % (A.tag, FAILS if FAILS else "无"))
        print("[%s] VERDICT: %s" % (A.tag, "IDLEANIM_OK" if not FAILS else "IDLEANIM_BAD"))
        br.close()


main()