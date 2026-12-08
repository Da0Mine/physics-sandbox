# -*- coding: utf-8 -*-
"""一次性诊断（第六批 / 子目标②）：把**弹丸这一发的完整轨迹**逐帧打出来。

为什么必须单独量这一条：
  · `_gm_q_smash.py` 只给「命中流水」——它回答的是「撞到了谁、撞完还剩多少速度」，
    **不含弹丸飞过哪里**。而子目标②（「打碎第一个物体后，推不动后面的」）的两种可能
    成因，在命中流水里长得一模一样：
      ① 弹丸**穿过被撞碎的豁口、从塔后面飞走**了（根本没碰到第二列）；
      ② 弹丸**卡在第一列的豁口里**，把动量都交给了第一列的邻居。
    ⇒ 必须看轨迹才能区分。
  · `_gm_q_smashshot.py` 只给 3 张**连帧截图**（+0 / +120 / +440ms）——够看"观感"，
    但给不出坐标，也没有中间的转折点。

做法（**零改产品**）：页内 rAF 连采，一次 evaluate 原子取回整条轨迹
（`_gm_q_jitter.py` 的 SAMPLE_JS 同一套手法）。每帧记 `shots[0]` 的 `gx/gy` 与
塔心/塔面位置，Python 侧再折算成「弹丸相对塔的横向位置」。

★取数口径：`shots[]` 是玩法层自己的队列（`window.__game` 未直接暴露，用
  `__game.__shots` 若无则退回页内 `shots` 词法可见性 —— 见下方 SHOT_JIT 的两种取法）。
  实测 `_gm_q_smash.py` 能读到 `g.stats.impLog` ⇒ `stats` 是暴露的；
  这里优先用 `stats.shotMaxX` 交叉验证轨迹的最大 x，**两条独立的通道对不上就说明取数有问题**。

用法：D:/python3.12.1/python.exe _gm_q_traj.py [--dx -130 --dy 48 --tag X --frames 150]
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
ap.add_argument("--tag", default="TRAJ")
ap.add_argument("--frames", type=int, default=150, help="采多少帧（60fps ⇒ 150 帧 = 2.5s）")
ap.add_argument("--every", type=int, default=3, help="每几帧打一行（屏幕上别刷屏）")
ap.add_argument("--url", default=None)
A = ap.parse_args()
if A.url:
    URL = A.url

REST_JS = """()=>{const g=window.__game;
  return {restX:g.sl.rx-g.CAM.x, restY:g.sl.ry, W:innerWidth,
          camx:g.CAM.x, TOWER_GAP:g.TOWER_GAP, slx:g.sl.x};}"""
CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?g.CAM.mode:null;}"""

# ★逐帧采样：**一次 evaluate 采完 N 帧**（原子取数，避免轮询漏相位）。
#   弹丸从 `shots` 里掉出去之后（主程序回收）就记 null —— 这本身也是信息
#   （=`这一发在场上的寿命`）。
# ★★取数口径：`shots` 是玩法层 IIFE 内的变量，**全局作用域取不到**（第一版就是栽在
#   这里：裸写 `shots` 被 try/catch 吞掉 ⇒ 150 帧全是 null，看上去像"弹丸没发射"）。
#   真源是 `window.__game.shots`（20943 行的诊断出口）。
SAMPLE_JS = """(n)=>new Promise(res=>{
  const out=[]; let k=0;
  const step=()=>{
    let P=null;
    try{ const S=window.__game&&window.__game.shots; P=(S&&S.length)?S[0]:null; }catch(e){ P=null; }
    out.push(P?{x:Math.round(P.gx),y:Math.round(P.gy),
                vx:Math.round(P.gvx),vy:Math.round(P.gvy)}:null);
    if(++k<n) requestAnimationFrame(step); else res(out);
  };
  requestAnimationFrame(step);
})"""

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

    ta = 0
    while ta < 15000 and pg.evaluate(CAM_JS) != "play":
        pg.wait_for_timeout(150)
        ta += 150
    assert pg.evaluate(CAM_JS) == "play", "开场视角没回到 play"

    R = pg.evaluate(REST_JS)
    # 塔面/塔心（世界系）：与 buildTower 同源
    cxw = round(R["slx"] + R["TOWER_GAP"])
    print("[%s] 塔心 world x=%d | 塔左列面 x=%d | 塔右缘 x=%d"
          % (A.tag, cxw, cxw - 33 - 32, cxw + 33 + 32))
    print("[%s] 弹弓屏幕位 x=%.0f y=%.0f（CAM.x=%s）" % (A.tag, R["restX"], R["restY"], R["camx"]))

    PM = pg.evaluate("""()=>{const els=[...document.querySelectorAll('#panel .char')];
        const e=els.find(x=>x.textContent==='m')||els[0];
        const r=e.getBoundingClientRect();
        return {x:r.left+r.width/2,y:r.top+r.height/2};}""")
    pg.mouse.move(PM["x"], PM["y"])
    pg.mouse.down()
    for i in range(1, 17):
        pg.mouse.move(PM["x"] + (R["restX"] - PM["x"]) * i / 16,
                      PM["y"] + (R["restY"] - PM["y"]) * i / 16)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(120)
    assert pg.evaluate("()=>!!window.__game.sl.load"), "m 没挂上弹弓"

    px, py = R["restX"] + A.dx, R["restY"] + A.dy
    for i in range(1, 14):
        pg.mouse.move(R["restX"] + (px - R["restX"]) * i / 13,
                      R["restY"] + (py - R["restY"]) * i / 13)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(80)

    # ★松手的同时开始采样（同一帧起）
    pg.mouse.up()
    traj = pg.evaluate(SAMPLE_JS, A.frames)

    st = pg.evaluate("""()=>{const g=window.__game;return {smashed:g.stats.smashed,
        impacts:g.stats.impacts,shotMaxX:Math.round(g.stats.shotMaxX),
        log:g.stats.impLog};}""")

    print("[%s] 轨迹（世界系；塔左列面 x=%d、塔右缘 x=%d）：" % (A.tag, cxw - 65, cxw + 65))
    for i, f in enumerate(traj):
        if i % A.every:
            continue
        if not f:
            print("      #%-4d ——（这一发已不在场上）" % i)
            continue
        tag = ""
        if f["x"] < cxw - 65:
            tag = "塔前"
        elif f["x"] > cxw + 65:
            tag = "★已越过塔的右缘"
        else:
            tag = "在塔内"
        print("      #%-4d x=%-6d y=%-6d vx=%-6d vy=%-6d  %s"
              % (i, f["x"], f["y"], f["vx"], f["vy"], tag))
    live = [f for f in traj if f]
    print("[%s] 在场帧数 %d/%d | 轨迹 max x = %s | 产品侧 stats.shotMaxX = %s（两条通道应一致）"
          % (A.tag, len(live), A.frames,
             max((f["x"] for f in live), default=None), st["shotMaxX"]))
    print("[%s] smashed=%s impacts=%s" % (A.tag, st["smashed"], st["impacts"]))
    for e in st["log"]:
        print("      rel=%-5s sm=%d v1=%-5s v1x=%-6s @(%s,%s)"
              % (e["rel"], e["sm"], e["v1"], e["v1x"], e["bx"], e["by"]))
    print("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
    br.close()
