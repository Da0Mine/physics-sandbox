# -*- coding: utf-8 -*-
"""一次性（第五批）：给「撞碎 ⇒ 只损能量、继续往后飞」拍**连帧**证据图。

为什么单独拍：`_gm_q_smash.py` 给的是**数**（impLog 流水的 v1x 符号），
`_gm_probe.py` 的 `_gm_6_shards.png` 只抓**散架那一瞬**。用户要的手感是
「第一层碎 → 弹丸继续往后飞 → 第二层被推一下」这条**时间线**，所以按
「第一击发生」为触发点，连拍三帧（+0 / +120ms / +440ms）。

用法：D:/python3.12.1/python.exe _gm_q_smashshot.py [--dx -130 --dy 48]
"""
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import argparse
import pathlib

from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

ap = argparse.ArgumentParser()
ap.add_argument("--dx", type=float, default=-130.0)
ap.add_argument("--dy", type=float, default=48.0)
ap.add_argument("--tag", default="SLAM")
ap.add_argument("--url", default=None)
A = ap.parse_args()
if A.url:
    URL = A.url

REST_JS = """()=>{const g=window.__game;
  return {restX:g.sl.rx-g.CAM.x, restY:g.sl.ry, W:innerWidth};}"""
CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode,x:Math.round(g.CAM.x)}:null;}"""
NIMP = "()=>window.__game.stats.impLog.length"

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
    ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
    ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(1500)

    if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
        # ★★探针修缮（2026-10-08）：`TRAY_LOCKED=true` 起 `#panelToggle` 被产品**故意锁死**
        #   （第十五批②「托盘常关 + 点不开」）⇒ 点把手打不开 ⇒ 探针静默空转。
        #   产品侧只写 `touch-panel-folded` 一个类 ⇒ 直接摘类 == 展开。
        pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
        pg.wait_for_timeout(400)

    # 等开场运镜走完（装填被 CAM.mode!=='play' 门控 —— 见 FORK.md §十七）
    t = 0
    while t < 15000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
        pg.wait_for_timeout(150)
        t += 150
    assert (pg.evaluate(CAM_JS) or {}).get("m") == "play", "开场视角没回到 play"
    R = pg.evaluate(REST_JS)
    restX, restY = R["restX"], R["restY"]
    print("[%s] 弹弓屏幕位 x=%.0f y=%.0f" % (A.tag, restX, restY))

    # 拖一个 m 挂上（落点必须是**屏幕位**）
    PM = pg.evaluate("""()=>{const els=[...document.querySelectorAll('#panel .char')];
        const e=els.find(x=>x.textContent==='m')||els[0];
        const r=e.getBoundingClientRect();
        return {x:r.left+r.width/2,y:r.top+r.height/2};}""")
    pg.mouse.move(PM["x"], PM["y"])
    pg.mouse.down()
    for i in range(1, 17):
        pg.mouse.move(PM["x"] + (restX - PM["x"]) * i / 16, PM["y"] + (restY - PM["y"]) * i / 16)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(120)
    assert pg.evaluate("()=>!!window.__game.sl.load"), "m 没挂上弹弓"

    # 满拉 → 松手
    px, py = restX + A.dx, restY + A.dy
    for i in range(1, 14):
        pg.mouse.move(restX + (px - restX) * i / 13, restY + (py - restY) * i / 13)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(80)
    pg.mouse.up()

    # ★以「第一击发生」为触发点（轮询 8ms ⇒ 最坏滞后 8ms，弹丸只走 13px）
    t = 0
    while t < 5000 and pg.evaluate(NIMP) < 1:
        pg.wait_for_timeout(8)
        t += 8
    print("[%s] 第一击到达：发射后约 %d ms，impLog=%d" % (A.tag, t, pg.evaluate(NIMP)))

    pg.screenshot(path="_gm_slam_1.png")
    st1 = pg.evaluate("""()=>{const g=window.__game,l=g.stats.impLog;
        return l.length?{rel:l[0].rel,sm:l[0].sm,v1:l[0].v1,v1x:l[0].v1x}:null;}""")
    print("[%s] _gm_slam_1.png  第一击 = %s" % (A.tag, st1))

    pg.wait_for_timeout(120)
    pg.screenshot(path="_gm_slam_2.png")
    pg.wait_for_timeout(320)
    pg.screenshot(path="_gm_slam_3.png")

    fin = pg.evaluate("""()=>{const g=window.__game;return {n:g.stats.impLog.length,
        smashed:g.stats.smashed,shotMaxX:Math.round(g.stats.shotMaxX),log:g.stats.impLog};}""")
    print("[%s] 三帧已存：_gm_slam_1/2/3.png" % A.tag)
    print("[%s] impacts=%s smashed=%s shotMaxX=%s" % (A.tag, fin["n"], fin["smashed"], fin["shotMaxX"]))
    for e in fin["log"]:
        arrow = "→ 继续往后飞" if e["v1x"] > 0 else ("← 被弹回" if e["v1x"] < 0 else "· 停住")
        print("      rel=%-5s sm=%d v0=%-5s v1=%-5s v1x=%-6s %s @(%s,%s)"
              % (e["rel"], e["sm"], e["v0"], e["v1"], e["v1x"], arrow, e["bx"], e["by"]))
    print("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))

    # ---- 顺带核对：弹丸的**显示位置**是否 = `P.wx − CAM.x`（`placeShot` 的口径）----
    # ★为什么要在这一步量：第三帧里弹丸出现在画面**右缘**，而 `shotMaxX=1576` 并**没有**越过塔左缘
    #   1605 ⇒ 若"看着在右边"其实是被算错位置，那是**用户可见**的错，不能靠目测放过。
    ps = pg.evaluate("""()=>{const g=window.__game;
        return {cam:Math.round(g.CAM.x), mode:g.CAM.mode,
          shots:g.shots.map(P=>{const el=P.el||null;
            const r=(el&&el.getBoundingClientRect)?el.getBoundingClientRect():null;
            return {gx:Math.round(P.gx), gy:Math.round(P.gy),
                    wx:Math.round(P.wx!=null?P.wx:P.gx),
                    dom:r?Math.round(r.left+r.width/2):null,
                    want:Math.round((P.wx!=null?P.wx:P.gx)-g.CAM.x)};})};}""")
    print("[%s] 显示位置核对：cam=%s mode=%s 场上弹丸 %d 个"
          % (A.tag, ps["cam"], ps["mode"], len(ps["shots"])))
    for s in ps["shots"]:
        d = (s["dom"] - s["want"]) if s["dom"] is not None else None
        print("      P.gx=%-6s P.wx=%-6s 期望屏幕=%-6s DOM屏幕=%-6s 差=%s"
              % (s["gx"], s["wx"], s["want"], s["dom"],
                 "NA" if d is None else "%+d" % d))
    br.close()
