# -*- coding: utf-8 -*-
"""一次性诊断：面板拖出的 m **落到画布**之后，物理体(B.x)与 DOM 字形(屏幕)是否在同一坐标系。

为什么查这个：修完"拖到弹弓挂不上"（字符路径 `tickLoad` 混用屏幕/世界）后，探针 C 段转绿、
而 F 段（先落地、再拖到弹弓的**体路径**）转红。F 段的落点从"世界坐标当屏幕用"改成
真正的屏幕位（屏心 700）后就不装了 ⇒ 说明体路径有自己的口径错位。

本脚本量三步：
  ① 面板 m 拖到 clientX=430 松手（落成质量体）；
  ② 读它的 `B.x`（世界）与 DOM 字形中心（屏幕）—— 两者相差 CAM.x 才对；
  ③ 再抓起来拖到**弹弓的屏幕位**，看 sl.load / kind / 终态 B.x。
"""
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import json
from playwright.sync_api import sync_playwright

URL = ("file:///D:/Workbuddy%20%E5%B7%A5%E4%BD%9C%E6%96%87%E4%BB%B6/"
       "2026-09-03-15-20-58/game_mode/index.html")
VW, VH = 1400, 900

GEOM = """()=>{const g=window.__game;
  return {camX:g.CAM.x, mode:g.CAM.mode, slX:g.sl.x, restY:g.sl.restY,
          slScreenX:g.sl.x-g.CAM.x, W:W,
          loaded:!!g.sl.load, kind:g.loadKind(), pull:Math.round(g.sl.pull)};}"""

FREE = """()=>{const g=window.__game;
  return (typeof ALL!=='undefined'?ALL:[])
    .filter(d=>!d.dead&&(d.ch==='m'||d.ch==='M')&&d.state!=='dock')
    .map(d=>{const r=d.el.getBoundingClientRect();
      const bx=(d.body&&d.body.x!=null)?Math.round(d.body.x):null;
      const by=(d.body&&d.body.y!=null)?Math.round(d.body.y):null;
      return {ch:d.ch,state:d.state,hasBody:!!d.body,
              Bx:bx,By:by,
              wx:Math.round(d.wx!=null?d.wx:NaN),wy:Math.round(d.wy!=null?d.wy:NaN),
              domX:+(r.left+r.width/2).toFixed(1),domY:+(r.top+r.height/2).toFixed(1),
              /* 若 DOM 是"世界当成屏幕"画的，domX 会等于 Bx；若 DOM 是屏幕口径，domX = Bx − CAM.x */
              domMinusB:(bx==null)?null:+(r.left+r.width/2-bx).toFixed(1)};});}"""


def drag(pg, fx, fy, tx, ty, steps=16, hold=160):
    pg.mouse.move(fx, fy)
    pg.mouse.down()
    for i in range(1, steps + 1):
        pg.mouse.move(fx + (tx - fx) * i / steps, fy + (ty - fy) * i / steps)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(hold)


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": VW, "height": VH})
    ctx.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop');window.__gmSkipTitle=true;}catch(e){}")
    ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.goto(URL, wait_until="load", timeout=60000)
    pg.wait_for_timeout(250)
    t = 0
    while t < 15000:
        if pg.evaluate("()=>window.__game.CAM.mode") == "play":
            break
        pg.wait_for_timeout(150)
        t += 150
    # ★★第十六批 ①（#62）：桌面档托盘从此**恒折起且点不开**（用户口径「折起+锁死，
    #   完全同手机版」）⇒ 原「点一次把手展开」这条兜底在正臂上必然空转。而本支要测的是
    #   **别的机制**，它需要一个符号上场 ⇒ 只把**纯表现层**的那个类摘掉（`#panel` 的折起
    #   就是这一条 CSS 规则，没有任何玩法代码读它），玩法状态一个都没动。托盘自身的行为
    #   由 `_gm_q_panel.py` 专管，那一支不许用这段。
    #   ★对上一代（没有这个类的备份臂）是**空操作** ⇒ 老校准臂继续有效。
    if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
        pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
        pg.wait_for_timeout(420)

    g0 = pg.evaluate(GEOM)
    print("机位 CAM.x=%.0f | 弹弓世界 x=%.0f ⇒ 屏幕位 x=%.0f | 屏心 %.0f"
          % (g0["camX"], g0["slX"], g0["slScreenX"], g0["W"] / 2))
    box = pg.evaluate("""()=>{const els=[...document.querySelectorAll('#panel .char')];
        const e=els.find(x=>x.textContent==='m')||els[0];
        const r=e.getBoundingClientRect();
        return {x:r.left+r.width/2,y:r.top+r.height/2};}""")

    # ① 落到画布（屏幕 430,250）
    drag(pg, box["x"], box["y"], 430, 250)
    pg.mouse.up()
    pg.wait_for_timeout(500)
    print("\n① 在屏幕 (430,250) 松手之后：")
    for d in pg.evaluate(FREE):
        print("   %s state=%s hasBody=%s | 体世界坐标=(%s,%s) wx/wy=(%s,%s)"
              % (d["ch"], d["state"], d["hasBody"], d["Bx"], d["By"], d["wx"], d["wy"]))
        print("      DOM 屏幕中心=(%s,%s)  ‖ DOM − B.x = %s（应≈ %d = −CAM.x）"
              % (d["domX"], d["domY"], d["domMinusB"], -g0["camX"]))
    pg.screenshot(path="_gm_q_bodyframe_1_drop.png")

    # ② 抓起来拖到弹弓的**屏幕位**
    cand = [d for d in pg.evaluate(FREE) if d["hasBody"]]
    if not cand:
        print("没有质量体，后续跳过")
    else:
        m = min(cand, key=lambda d: abs(d["domX"] - 430) + abs(d["domY"] - 250))
        print("\n② 重新抓起 %s（DOM 中心 %s,%s）拖到弹弓屏幕位 x=%.0f"
              % (m["ch"], m["domX"], m["domY"], g0["slScreenX"]))
        drag(pg, m["domX"], m["domY"], g0["slScreenX"], g0["restY"], steps=20)
        r = pg.evaluate(GEOM)
        print("   ⇒ loaded=%s kind=%s pull=%s" % (r["loaded"], r["kind"], r["pull"]))
        for d in pg.evaluate(FREE):
            if d["hasBody"]:
                print("     终态 体世界 x=%s  DOM 屏幕 x=%s  (差 %s)"
                      % (d["Bx"], d["domX"], d["domMinusB"]))
        pg.mouse.up()
        pg.wait_for_timeout(120)
        r2 = pg.evaluate(GEOM)
        print("   松手后 loaded=%s kind=%s" % (r2["loaded"], r2["kind"]))

    print("errors = %s" % ("无" if not errs else errs[:3]))
    br.close()
