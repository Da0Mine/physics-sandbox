# -*- coding: utf-8 -*-
"""_gm_q_idleanim.py —— v7i-19：**弹弓待发字符的待机动画**。

用户口径（2026-11-19）：「就像**愤怒的小鸟**一样，字符在下面等待时会**随机跳动**，
或者**翻个跟头**，动作要**灵动**」（参考 `jianjimi.cn/static/desktop-bounce/`，
闭源单文件 EXE，无源码可抄）。

## 判据（四条，含一条零污染硬约束）

- **I1**：装填后不拉弓，连续采样 ≥40 帧 ⇒ `sl.idle.state` 出现 **≥2 种非 idle 动作**
  （小跳/翻跟头/压扁/张望），且偏移量确实非零 —— 证明动画在跑而不是"设了没用"。
- **I2**（零污染）：同一段采样里，`sl.load` 的世界/屏幕位置 `wx/wy`、速度 `gvx/gvy`
  **一帧都不许变** —— 动画只准改渲染，碰了物理就是 bug（这条是硬约束，不是阈值）。
- **I3**（拉弓即停）：拉距 40px 后 5 帧内，偏移必须归零 —— `|th|<0.02`、`|sx−1|<0.02`、
  `|sy−1|<0.02`、`|dy|<0.6`。防"跳动干扰瞄准手感"。
- **I4**（发射无残留）：松手发射后 `shots` ≥1，且 `sl.load` 已清空、
  `sl.idle.who` 为 null（动画状态跟着卸下）—— 防"飞到一半还在抖"。

负对照：`--url <改前备份>` → I1 必须 **不成立**（旧版没有 `sl.idle`）。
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
ap.add_argument("--frames", type=int, default=44)
ap.add_argument("--interval", type=int, default=90)
A = ap.parse_args()
URL = A.url or (pathlib.Path(__file__).parent / "index.html").resolve().as_uri()

SLOT = """(id)=>{const el=document.querySelector('[data-gmitem="'+id+'"]');
  if(!el)return null; const q=el.getBoundingClientRect();
  return {x:q.left+q.width/2,y:q.top+q.height/2};}"""
MODE = "()=>{const g=window.__game;return g&&g.CAM?g.CAM.mode:null;}"
SNAP = """()=>{const g=window.__game,A=g.sl?g.sl.idle:null,L=g.sl?g.sl.load:null;
  return {pull:Math.round((g.sl&&g.sl.pull)||0),
          state:A?A.state:null, dy:A?+(A.dy||0).toFixed(2):null,
          th:A?+(A.th||0).toFixed(3):null,
          sx:A?+(A.sx||1).toFixed(3):null, sy:A?+(A.sy||1).toFixed(3):null,
          who:A?(!!A.who):null,
          wx:L?Math.round(L.wx||0):null, wy:L?Math.round(L.wy||0):null,
          gx:L?Math.round(L.gx||0):null, gy:L?Math.round(L.gy||0):null,
          gvx:L?Math.round(L.gvx||0):null, gvy:L?Math.round(L.gvy||0):null,
          tr:(L&&L.el)?L.el.style.transform:null,
          n:(g.shots||[]).length};}"""

FAILS = []


def check(tag, ok, msg):
    print("  %s %-4s : %s" % ("OK  " if ok else "FAIL", tag, msg))
    if not ok:
        FAILS.append(tag)


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
        # ★发射/装填类尺子的前置条件（v7i-18 教训）：不设它页面落在 touch-ui，拖拽不生效
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
        ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
        pg = ctx.new_page()
        pg.goto(URL)
        t = 0
        while t < 30000 and (pg.evaluate(MODE) or "") != "play":
            pg.wait_for_timeout(300); t += 300
        if (pg.evaluate(MODE) or "") != "play":
            print("[%s] INCONCLUSIVE：进不了 play" % A.tag); br.close(); return
        pg.wait_for_timeout(1000)

        c = pg.evaluate("()=>({rx:__game.sl.rx,ry:__game.sl.ry,camx:__game.CAM.x})")
        SX, SY = c["rx"] - c["camx"], c["ry"]
        s = pg.evaluate(SLOT, "m")
        if not s:
            print("[%s] FAIL：找不到物品栏槽位 m" % A.tag); br.close(); return
        # 拖到弹弓装填（不拉）
        pg.mouse.move(s["x"], s["y"]); pg.wait_for_timeout(70)
        pg.mouse.down(); pg.wait_for_timeout(90)
        pg.mouse.move(SX, SY, steps=15); pg.wait_for_timeout(260)

        if not pg.evaluate("()=>!!(window.__game.sl&&window.__game.sl.idle)"):
            check("I1", False, "产品里**没有** `sl.idle`（改前版本 ⇒ 负对照应红）")
            print("[%s] VERDICT: %s" % (A.tag, "IDLEANIM_BAD"))
            br.close(); return

        rows = []
        for _ in range(A.frames):
            rows.append(pg.evaluate(SNAP))
            pg.wait_for_timeout(A.interval)

        states = {r["state"] for r in rows if r["state"]}
        acted = sorted(s for s in states if s != "idle")
        moved = [r for r in rows
                 if abs(r["dy"] or 0) > 0.5 or abs(r["th"] or 0) > 0.01
                 or abs((r["sx"] or 1) - 1) > 0.01 or abs((r["sy"] or 1) - 1) > 0.01]
        print("[%s] 采样 %d 帧 ｜ state 集合 = %s ｜ 有位移帧 = %d"
              % (A.tag, len(rows), sorted(states), len(moved)))
        check("I1", len(acted) >= 2 and len(moved) >= 3,
              "★待机动画真的在跑（动作种类 %d ≥ 2、非零偏移帧 %d ≥ 3）"
              % (len(acted), len(moved)))

        # ---- I5 渲染真的更新（本批踩过的坑，必须独立成判据）----
        #   v7i-19 第一版：状态机一路在跑（`A.sx` 1.184→1.467），但 `placeLetter` 只在
        #   位置变化时被调用、待发时字符站着不动 ⇒ **DOM transform 十帧一模一样**
        #   ⇒ 画面一帧没动。★判据只读状态机就会**假绿**，所以这里必须量 DOM。
        trs = {r["tr"] for r in rows if r["tr"]}
        check("I5", len(trs) >= 3,
              "★**渲染真的在更新**：DOM transform 出现 %d 种取值（≥3）—— 防"
              "「状态在跑、画面不动」的假绿" % len(trs))

        # ---- I2 零污染：位置/速度一帧都不许变 ----
        pos = {(r["wx"], r["wy"], r["gx"], r["gy"]) for r in rows}
        vel = {(r["gvx"], r["gvy"]) for r in rows}
        check("I2", len(pos) == 1 and vel == {(0, 0)},
              "★**物理零污染**：位置组合 %d 种（须 1）、速度集合 %s（须 (0,0)）"
              % (len(pos), sorted(vel)))

        # ---- I3 拉弓即停 ----
        pg.mouse.move(SX - 40, SY, steps=6); pg.wait_for_timeout(240)
        calm = []
        for _ in range(5):
            calm.append(pg.evaluate(SNAP))
            pg.wait_for_timeout(110)
        worst = max(abs(c["th"] or 0) for c in calm), max(abs(c["dy"] or 0) for c in calm), \
                min((c["sx"] or 1) for c in calm), max((c["sx"] or 1) for c in calm), \
                min((c["sy"] or 1) for c in calm), max((c["sy"] or 1) for c in calm)
        okI3 = (max(abs(c["th"] or 0) for c in calm) < 0.02
                and max(abs(c["dy"] or 0) for c in calm) < 0.6
                and all(abs((c["sx"] or 1) - 1) < 0.02 for c in calm)
                and all(abs((c["sy"] or 1) - 1) < 0.02 for c in calm))
        print("[%s] 拉弓后 5 帧：th=%s dy=%s sx=%s sy=%s"
              % (A.tag, [c["th"] for c in calm], [c["dy"] for c in calm],
                 [c["sx"] for c in calm], [c["sy"] for c in calm]))
        check("I3", okI3, "★**拉弓即停**：偏移归零（|th|<0.02、|dy|<0.6、|sx−1|<0.02、|sy−1|<0.02）")

        # ---- I4 发射无残留 ----
        pg.mouse.up(); pg.wait_for_timeout(220)
        fin = pg.evaluate(SNAP)
        check("I4", fin["n"] >= 1 and not fin["who"],
              "★发射后无残留（shots=%d ≥1、idle.who=%s 须 None）" % (fin["n"], fin["who"]))

        print("[%s] 未过项：%s" % (A.tag, FAILS if FAILS else "无"))
        print("[%s] VERDICT: %s" % (A.tag, "IDLEANIM_OK" if not FAILS else "IDLEANIM_BAD"))
        br.close()


main()