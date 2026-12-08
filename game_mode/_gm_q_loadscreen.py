# -*- coding: utf-8 -*-
"""一次性诊断：把面板 m 拖到「屏幕上看到的弹弓」到底能不能挂上。

背景：第四批把 play 态机位改成 `sl.x − W/2`（弹弓居中）后，弹弓**画在屏幕中部**，
而 `sl.rx` 仍是世界坐标 170。`tickLoad()` 里 `Math.hypot(L.wx - sl.rx, …) <= LOAD_R`
把「屏幕的 wx」和「世界的 sl.rx」直接相减 ⇒ 用户必须拖到屏幕 x≈170 才有反应。

本脚本量三件事：
  ① 弹弓**实际画在屏幕的哪个 x**（= sl.x − CAM.x，由产品机位决定）；
  ② 拖到**那个 x**（用户唯一能看到的位置）时 loaded/pull；
  ③ 拖到屏幕 x = sl.x（= 探针当前用的世界坐标当屏幕用）时 loaded/pull。
②③ 的差就是"探针假绿"的幅度。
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

GEO = """()=>{
  const g=window.__game; if(!g) return {noGame:true};
  const grabbed=(typeof ALL!=='undefined'?ALL:[]).filter(d=>d.state==='grab');
  return {
    camX: g.CAM.x, mode: g.CAM.mode,
    slX: g.sl.x, restY: g.sl.restY,
    slingScreenX: g.sl.x - g.CAM.x,          // 弹弓真正画在屏幕上的 x
    W: W,
    loaded: !!g.sl.load, kind: g.loadKind(), pull: Math.round(g.sl.pull),
    grabbed: grabbed.map(d=>{
      const r=d.el.getBoundingClientRect();
      return {ch:d.ch, wx:Math.round(d.wx), wy:Math.round(d.wy),
              domX:+(r.left+r.width/2).toFixed(1), domY:+(r.top+r.height/2).toFixed(1)};
    })
  };
}"""


def drag(pg, box, tx, ty, steps=16, hold_ms=140):
    pg.mouse.move(box["x"], box["y"])
    pg.mouse.down()
    for i in range(1, steps + 1):
        pg.mouse.move(box["x"] + (tx - box["x"]) * i / steps,
                      box["y"] + (ty - box["y"]) * i / steps)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(hold_ms)
    return pg.evaluate(GEO)


def wait_play(pg, timeout_ms=15000):
    t = 0
    while t < timeout_ms:
        s = pg.evaluate("()=>window.__game&&window.__game.CAM?window.__game.CAM.mode:null")
        if s == "play":
            return True
        pg.wait_for_timeout(150)
        t += 150
    return False


def mbox(pg):
    return pg.evaluate("""()=>{
      const els=[...document.querySelectorAll('#panel .char')];
      const e=els.find(x=>x.textContent==='m')||els[0];
      const r=e.getBoundingClientRect();
      return {ch:e.textContent,x:r.left+r.width/2,y:r.top+r.height/2};}""")


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": VW, "height": VH})
    ctx.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop');window.__gmSkipTitle=true;}catch(e){}")
    ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)

    for name, use_visual in (("VISUAL 拖到屏幕上看到的弹弓", True),
                             ("PROBE  拖到世界坐标当屏幕用 ", False)):
        pg.goto(URL, wait_until="load", timeout=60000)
        pg.wait_for_timeout(250)
        assert wait_play(pg), "没进 play"
        if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
            # ★★探针修缮（2026-10-08）：`TRAY_LOCKED=true` 起 `#panelToggle` 被产品**故意锁死**
            #   （第十五批②「托盘常关 + 点不开」）⇒ 点把手打不开 ⇒ 面板留在 y≈−236 屏外。
            #   产品侧只写 `touch-panel-folded` 一个类 ⇒ 直接摘类 == 展开。
            pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
            pg.wait_for_timeout(400)
        g0 = pg.evaluate(GEO)
        tx = g0["slingScreenX"] if use_visual else g0["slX"]
        ty = g0["restY"]
        box = mbox(pg)
        r = drag(pg, box, tx, ty)
        print("---- %s ----" % name)
        print("  弹弓世界 x=%.0f  机位 CAM.x=%.0f  ⇒ **画在屏幕 x=%.0f**（屏宽 %d，屏心 %d）"
              % (g0["slX"], g0["camX"], g0["slingScreenX"], g0["W"], g0["W"] // 2))
        print("  鼠标落点 clientX=%.0f  面板 m 起点=(%.0f,%.0f)" % (tx, box["x"], box["y"]))
        print("  ⇒ loaded=%s kind=%s pull=%s" % (r["loaded"], r["kind"], r["pull"]))
        for d in r["grabbed"]:
            print("     被拖字符 %s：wx=%s wy=%s | DOM 中心=(%s,%s)"
                  % (d["ch"], d["wx"], d["wy"], d["domX"], d["domY"]))
        pg.mouse.up()
        pg.wait_for_timeout(80)

    print("errors = %s" % ("无" if not errs else errs[:3]))
    br.close()
