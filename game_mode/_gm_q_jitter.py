# -*- coding: utf-8 -*-
"""复现「m 卡在方块上**抖个不停**」（用户录屏 `rec_2026-10-06-18-11-08.json`）。

**录屏给到的硬证据**（522 帧逐帧追踪 `fl` 里 `i=1` 的那个 `m`）：

```
x: 1663.00 ~ 1663.70  (极差 0.70)
y:  431.50 ~  432.00  (极差 0.50)      ← 只有半像素！
逐帧 dy: max 0.500  mean 0.2501
vy : 0.0 ~ 28.1
逐帧 vy 序列: 18.7 → 0 → 9.4 → 18.7 → 28.1 → 0 → 9.4 → …   （周期 = 4 采样）
持续 522 帧 / 3.6 s **完全不衰减**
```

**读数说明什么**：位置几乎不动（半像素极限环），而速度每 4 帧从 0 加到 28.1 再被清零
⇒ 典型的「被推出 → 重力再加速 → 又接触 → 再被推出」死循环。

**待验假说**：`impact()` 末尾的位置修正写的是 `rad+0.5`（**多推 0.5px**）：

```js
P.gx=C.cx+nx*(rad+0.5);
P.gy=C.cy+ny*(rad+0.5);
```

⇒ 弹丸每帧被**多推 0.5px**（悬空），重力又把它拉回来 ⇒ 净位移恰好 ≈ 0.5px/帧，
与录屏量到的 **y 极差 = 0.50** 完全对上。
若假说成立：把 `+0.5` 收掉（精确贴合）后，y 极差应塌到 ≈ 0、vy 不再循环。

用法：D:/python3.12.1/python.exe _gm_q_jitter.py [--tag X] [--settle 2500] [--frames 150]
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
ap.add_argument("--tag", default="JIT")
ap.add_argument("--settle", type=int, default=0, help="发射后先等多久再采样（ms）；0 = 立刻采")
ap.add_argument("--frames", type=int, default=400, help="采样帧数（rAF）")
ap.add_argument("--url", default=None, help="可指向备份/变异体做对照")
# ★★复现「静止贴面」必须**构造**：标准发射的弹丸一直在飞，落地前就被回收（实测只在场 79 帧）。
#   用户的残局里弹丸是**停在方块顶上**的（y 431.5↔432.0，正好贴着高度 498.04 那块的上表面）。
#   所以这里在弹丸还在空中时把它挪到塔顶上方、速度归零，让它自己落上去 ⇒ 进入贴面状态。
ap.add_argument("--drop", action="store_true", help="发射后把弹丸挪到塔顶上方，制造「贴面静止」")
ap.add_argument("--drop-x", type=float, default=1636.0, help="落点世界 x（默认塔左列）")
ap.add_argument("--drop-y", type=float, default=330.0, help="起始世界 y（默认塔顶上方）")
# ★★第七批：用户说的是 **M**（不是 m）⇒ 必须能选字符做对照。M/m 经 `upgrade()` 后同字号，
#   但字宽不同 ⇒ `P.w/P.h` 与 `rad=Math.min(P.w,P.h)*0.5` 可能不同 ⇒ 贴面行为可能不同。
ap.add_argument("--ch", default="m", help="用哪个质量字符发射（m / M），默认 m")
# ★★第七批：用户确认「弹弓发射 M，压在方块顶面上」。真发射的 M 到塔时**带水平速度**，
#   而 `--drop` 原来是"瞬移+速度归零"（垂直落）—— 少了水平分量就复现不到。
#   这里补初速度注入，让落法覆盖「斜着砸在顶面 / 擦着边角滑」这些真实姿态。
ap.add_argument("--drop-vx", type=float, default=0.0, help="注入时给的水平速度（px/s）")
ap.add_argument("--drop-vy", type=float, default=0.0, help="注入时给的竖直速度（px/s）")
ap.add_argument("--drop-wait", type=int, default=0,
                help="注入后先等多久再采样（ms）。默认 0 = 立刻采（★覆盖 impact 唤醒窗口）")
A = ap.parse_args()
if A.url:
    URL = A.url

REST_JS = """()=>{const g=window.__game;
  return {restX:g.sl.rx-g.CAM.x, restY:g.sl.ry, W:innerWidth,
          groundY:g.groundY, SQ:g.SQ, gap:g.TOWER_GAP};}"""
CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode,x:Math.round(g.CAM.x)}:null;}"""

# ★★原子取数：在一个 evaluate 里用 rAF 连采 N 帧，避免"脚本↔浏览器"往返把相位采丢
#   （这是本项目的常态教训：逐帧量必须在页面内完成）。
SAMPLE_JS = """(n)=>new Promise(res=>{
  const g=window.__game; const out=[];
  let k=0;
  function step(){
    const P=(g.shots&&g.shots.length)?g.shots[g.shots.length-1]:null;
    out.push(P?{x:+P.gx.toFixed(3),y:+P.gy.toFixed(3),
                vx:+P.gvx.toFixed(2),vy:+P.gvy.toFixed(2),
                w:P.w||0,h:P.h||0,ch:P.ch||'?'}:null);
    if(++k<n)requestAnimationFrame(step); else res(out);
  }
  step();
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
        #   （第十五批②用户拍板「托盘常关 + 点不开」；十六批①「折起+锁死，完全同手机版」）
        #   ⇒ 点把手这条展开路径**永远打不开**，探针会静默空转（面板在 y≈−236 屏外，
        #      后面所有拖动全部落空 ⇒ 本支原报 "m 没挂上弹弓"）。
        #   产品侧 `setPanelFolded()` 也只写 `touch-panel-folded` 这一个类
        #   ⇒ **直接摘类 == 展开**，与其余 13 支探针的写法一致。
        pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
        pg.wait_for_timeout(400)

    t = 0
    while t < 15000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
        pg.wait_for_timeout(150)
        t += 150
    assert (pg.evaluate(CAM_JS) or {}).get("m") == "play", "开场视角没回到 play"
    R = pg.evaluate(REST_JS)
    print("[%s] 语法/常量自检：groundY=%s SQ=%s TOWER_GAP=%s 屏宽=%s"
          % (A.tag, R["groundY"], R["SQ"], R["gap"], R["W"]))
    restX, restY = R["restX"], R["restY"]

    PM = pg.evaluate("""(ch)=>{const els=[...document.querySelectorAll('#panel .char')];
        const e=els.find(x=>x.textContent===ch)||els[0];
        const r=e.getBoundingClientRect();
        return {x:r.left+r.width/2,y:r.top+r.height/2,ch:e.textContent};}""", A.ch)
    print("[%s] 面板拖出 '%s' 从 (%g,%g)" % (A.tag, PM["ch"], PM["x"], PM["y"]))
    pg.mouse.move(PM["x"], PM["y"])
    pg.mouse.down()
    for i in range(1, 17):
        pg.mouse.move(PM["x"] + (restX - PM["x"]) * i / 16, PM["y"] + (restY - PM["y"]) * i / 16)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(120)
    assert pg.evaluate("()=>!!window.__game.sl.load"), "m 没挂上弹弓"

    px, py = restX + A.dx, restY + A.dy
    for i in range(1, 14):
        pg.mouse.move(restX + (px - restX) * i / 13, restY + (py - restY) * i / 13)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(80)
    pg.mouse.up()
    if A.drop:
        pg.wait_for_timeout(120)          # 弹丸刚出膛、还在半路（到塔要 ~940ms）
        ok = pg.evaluate("""(a)=>{const g=window.__game;
            const P=g.shots&&g.shots.length?g.shots[g.shots.length-1]:null;
            if(!P)return false;
            P.gx=a.x; P.gy=a.y; P.gvx=a.vx; P.gvy=a.vy;
            if('wx' in P)P.wx=a.x; if('wy' in P)P.wy=a.y;
            return true;}""", {"x": A.drop_x, "y": A.drop_y,
                               "vx": A.drop_vx, "vy": A.drop_vy})
        print("[%s] 注入弹丸到 (%g,%g) 初速 (%g,%g) 让它落到塔上：%s"
              % (A.tag, A.drop_x, A.drop_y, A.drop_vx, A.drop_vy, ok))
        # ★★第七批：原来这里硬编码 `wait_for_timeout(900)`「等它落定」——
        #   而 `impact()` 首次接触会**唤醒全场塔块**，之后约 1s 内 Matter 求解器每帧
        #   还在微调方块（`sleepCounter` 归零后要重新累积才睡）。等 900ms 再采样
        #   **正好把这个窗口跳过去了**。改成可配、默认 0（注入后立刻采样全程）。
        pg.wait_for_timeout(A.drop_wait)
    print("[%s] 已发射，等 %d ms …" % (A.tag, A.settle))
    pg.wait_for_timeout(A.settle)

    sm = pg.evaluate(SAMPLE_JS, A.frames)
    # ★保留 null：弹丸被回收后 `shots[last]` 为 null，但**前面那段活着的采样**才是证据所在
    alive = [k for k, s in enumerate(sm) if s]
    print("[%s] 采样 %d 帧，弹丸在场 %d 帧（第 %s ~ %s 帧）"
          % (A.tag, len(sm), len(alive),
             alive[0] if alive else "-", alive[-1] if alive else "-"))
    if len(alive) < 10:
        print("[%s] ⇒ 弹丸几乎没被采到，本轮复现不到该现象" % A.tag)
        print("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        br.close()
        raise SystemExit(0)

    # 只分析「弹丸活着的那一段连续帧」
    seg = sm[alive[0]:alive[-1] + 1]
    seg = [s for s in seg if s]
    xs = [s["x"] for s in seg]
    ys = [s["y"] for s in seg]
    vys = [s["vy"] for s in seg]
    vxs = [s["vx"] for s in seg]

    # ★找「贴面」窗口：滑窗 30 帧，位置几乎不动（x/y 极差 < 2px），但段内速度非零帧占比高
    best = None
    W = 30
    for a in range(0, max(1, len(seg) - W)):
        wx = xs[a:a + W]; wy = ys[a:a + W]; wv = vys[a:a + W]
        spx = max(wx) - min(wx); spy = max(wy) - min(wy)
        nz = sum(1 for v in wv if abs(v) > 1e-6)
        if spx < 2 and spy < 2 and nz >= W * 0.5:
            score = (spy, -nz)
            if best is None or score < best[0]:
                best = (score, a, spx, spy, nz, max(wv) - min(wv))

    print("[%s] 全程：x 极差 %.2f  y 极差 %.2f  vy %.2f~%.2f"
          % (A.tag, max(xs) - min(xs), max(ys) - min(ys), min(vys), max(vys)))
    ws = [s.get("w", 0) for s in seg]
    hs = [s.get("h", 0) for s in seg]
    rads = [max(16, min(w or 48, h or 48) * 0.5) for w, h in zip(ws, hs)]
    print("[%s] 弹丸 %s：w=%g h=%g ⇒ rad=%.2f（`shotVsBox` 判据用 rad）"
          % (A.tag, seg[0].get("ch", "?"), ws[0], hs[0], rads[0]))
    if best:
        _, a, spx, spy, nz, vspan = best
        print("[%s] ★贴面窗口（帧 %d~%d）：x 极差 %.3f  **y 极差 %.3f**  非零 vy 帧 %d/%d  vy 极差 %.2f"
              % (A.tag, a, a + W, spx, spy, nz, W, vspan))
        print("[%s]   该窗口 y/vy：" % A.tag)
        print("      " + " ".join("%.2f/%.1f" % (seg[i]["y"], seg[i]["vy"])
                                  for i in range(a, a + W)))
        print("[%s] ⇒ 抖动 = True（滑窗内位置近乎不动却持续出力）" % A.tag)
    else:
        print("[%s] ⇒ 未找到「贴面抖动」窗口（位置一直在变，或速度全为零）" % A.tag)
    print("[%s] 末尾 20 帧 y/vy：" % A.tag)
    print("      " + " ".join("%.2f/%.1f" % (s["y"], s["vy"]) for s in seg[-20:]))
    # ★★第七批：**水平方向**也要看 —— 塔是两列（缝 2px），弹丸若跨在两列上，
    #   每帧可能被"左边推一下、右边推一下" ⇒ 水平极限环。用户说的"抽搐"可能在这里。
    print("[%s] 末尾 20 帧 x/vx：" % A.tag)
    print("      " + " ".join("%.3f/%.2f" % (s["x"], s["vx"]) for s in seg[-20:]))
    print("[%s] 后 2/3 段（跳过入射瞬态）x 极差 %.3f  vx 极差 %.2f"
          % (A.tag, max(xs[len(xs) // 3:]) - min(xs[len(xs) // 3:]),
             max(vxs[len(vxs) // 3:]) - min(vxs[len(vxs) // 3:])))
    print("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
    br.close()
