# -*- coding: utf-8 -*-
"""第十批 bug① 守卫：**弹丸的屏幕落点必须 = 世界位置 − 相机偏移**（全程，尤其停演之后）。

## 用户原话（判据来源）

> 「还有一个bug，这里怎么字符砸到那些东西后，又突然瞬移到屏幕左边的一个位置，
>   每次发射完都是这样」  附录屏 rec_2026-10-07-06-41-39.json

## 真因（逐行证据见 `_tmp_diag_wx.py` 的拦截日志）

弹丸是 `tryLaunch()` 用 `freeLetter()` 塞进 `freeL` 的 —— **必须留在里面**，因为
`stepShots()` 开头就拿 `freeL.indexOf(P)<0` 当"被主程序回收"的判据。但它**不是普通自由字符**：
它的 `(gx,gy)` 是**世界系**，位置归 `stepShots`。

于是 `stepPhysics` 里那段自由字符循环（`index.html:8133~8149`）**每帧也在动它**，
而那段的边界钳制是**屏幕系**的：

    8145  d.wx = d.x2;                                 // 积分
    8147  if(d.wx > W-20){ d.wx = W-20; ... }          // ★屏幕右壁 ⇒ W-20 = 1412
    8149  if(d.wy > groundY-8){ d.wy = groundY-8; }    // ★地面 ⇒ 593

飞行期间 `stepShots` 每帧 `P.wx = P.gx`（`index.html:20107`）把它盖住 ⇒ 看不出；
**一旦落地 `_rest` 停演，`stepShots` 走 `if(P._rest)continue;` 不再覆盖**
⇒ 钳制值直接变成渲染真值 ⇒ 屏幕上"瞬移"。

★实测（`_tmp_diag_wx.py` 拦截日志，play 档）：
    stepPhysics:8145 → wx=1571.29
    stepPhysics:8147 → wx=1412.00   ★钳
    stepShots :20107 → wx=1569.96   （飞行期盖回）
    —— 弹丸 `_rest` 之后 ——
    stepShots :20090 → wx=1553.51   （落地最后一次同步）
    stepPhysics:8147 → wx=1412.00   ★钳，此后没人再盖
    末态 gx=1553.51 / wx=1412 ⇒ 差 141.5px

## 判据（全走**真实鼠标**，不替产品赋值；★挂**产品级语义**，不挂内部字段）

  P1（严，主判据）**停演帧**：`|rect中心x − (gx − CAM.x)| ≤ 3` 且 `|rect中心y − gy| ≤ 3`
       —— "停演后相机再怎么动，残弹都得钉在世界坐标上"。这是 #35-a 承诺的可见效应，
          也正是用户报的现象；停演态相机静止 ⇒ 与采样时序无关 ⇒ 阈值可以很严。
  P2（宽，健全性）**所有存活帧**：`|rect中心x − (gx − CAM.x)| ≤ 30`
       —— 跟随期相机一帧要动 ≈27px（1592px/s ÷ 60），`rAF` 采样与 `gameTick` 的相位差
          会让残差带上"半帧相机位移"的量级 ⇒ 阈值放宽，只用来抓**量级失控**。

  ★前提：采样窗口里必须有 ≥20 帧 `rest===true`，否则 **INCONCLUSIVE**（不是通过）。

## 校准（"尺子必须能对已知坏样本报红"）

  坏样本 = 改前的产品 `_backups/index_20261007_pre-batch10_31ccb323.html`
  ⇒ 期望 **POS_DRIFT**，P1 残差 ≈ ±(gx − (W-20)) 量级（实测 ≈140）。

用法：
  D:/python3.12.1/python.exe _gm_q_shotpos.py --tag BASE --url <file:// URI>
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
ap.add_argument("--tag", default="POS")
ap.add_argument("--url", default=None)
ap.add_argument("--frames", type=int, default=260)
ap.add_argument("--vw", type=int, default=1432)
ap.add_argument("--vh", type=int, default=751)
A = ap.parse_args()
if A.url:
    URL = A.url

# 录屏里用户的真实拖拽轨迹（CSS px）—— 中途会扫过弹弓 ⇒ 触发装填
REC_PATH = [(1226.0, 61.0), (1183.5, 124.0), (1095.5, 201.5), (998.5, 276.0),
            (862.0, 374.5), (766.5, 444.5), (732.5, 466.0), (695.0, 482.0),
            (645.5, 503.0), (606.0, 520.0), (568.0, 534.0), (498.5, 550.5),
            (474.0, 556.5), (452.5, 564.0)]

CAM_JS = "()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode,x:+g.CAM.x.toFixed(2)}:null;}"

SAMPLE_JS = """(n)=>new Promise(res=>{
  const g=window.__game; const P=window.__P||(g.shots&&g.shots[0])||null; const out=[]; let k=0;
  function step(){
    const cam=g.CAM.x;
    let q=null;
    if(P&&P.el&&P.el.parentNode){ try{ q=P.el.getBoundingClientRect(); }catch(e){} }
    out.push({
      n:k, cam:+cam.toFixed(2), mode:g.CAM.mode,
      alive:!!(P&&P.el&&P.el.parentNode),
      ch:P?P.ch:null, gx:P?+P.gx.toFixed(2):null, gy:P?+P.gy.toFixed(2):null,
      wx:P?+P.wx.toFixed(2):null, wy:P?+P.wy.toFixed(2):null,
      vx:P?+(P.gvx||0).toFixed(1):null,
      rest:P?!!P._rest:null, dead:P?!!P.dead:null, still:P?+(P._stillT||0).toFixed(2):null,
      rx:q?+(q.left+q.width/2).toFixed(2):null, ry:q?+(q.top+q.height/2).toFixed(2):null
    });
    if(++k<n)requestAnimationFrame(step); else res(out);
  }
  step();
})"""


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": A.vw, "height": A.vh}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(1600)

        # ★★第十六批 ①（#62）：桌面档托盘从此**恒折起且点不开**（用户口径「折起+锁死，
        #   完全同手机版」）⇒ 原「点一次把手展开」这条兜底在正臂上必然空转。而本支要测的是
        #   **别的机制**，它需要一个符号上场 ⇒ 只把**纯表现层**的那个类摘掉（`#panel` 的折起
        #   就是这一条 CSS 规则，没有任何玩法代码读它），玩法状态一个都没动。托盘自身的行为
        #   由 `_gm_q_panel.py` 专管，那一支不许用这段。
        #   ★对上一代（没有这个类的备份臂）是**空操作** ⇒ 老校准臂继续有效。
        if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
            pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
            pg.wait_for_timeout(420)

        t = 0
        while t < 15000:
            c = pg.evaluate(CAM_JS) or {}
            if c.get("m") == "play":
                break
            pg.wait_for_timeout(150)
            t += 150
        assert (pg.evaluate(CAM_JS) or {}).get("m") == "play", "开场视角没回到 play"

        # ---- 真实鼠标：从面板拖出一个 m，沿录屏轨迹走（中途扫过弹弓 ⇒ 装填）→ 拉开 → 松手 ----
        pg.mouse.move(*REC_PATH[0])
        pg.mouse.down()
        for i in range(1, len(REC_PATH)):
            xa, ya = REC_PATH[i - 1]
            xb, yb = REC_PATH[i]
            for s in range(1, 9):
                pg.mouse.move(xa + (xb - xa) * s / 8.0, ya + (yb - ya) * s / 8.0)
                pg.wait_for_timeout(7)
        pg.wait_for_timeout(150)
        loaded = pg.evaluate("()=>window.__game.sl.load?window.__game.sl.load.ch:null")
        pull = pg.evaluate("()=>+window.__game.sl.pull.toFixed(1)")
        print("[%s] 松手前：sl.load=%s  pull=%s" % (A.tag, loaded, pull))
        if not loaded:
            print("[%s] ★没装填上（轨迹没扫到弹弓）⇒ 本臂无效" % A.tag)
            print("[%s] VERDICT: INCONCLUSIVE" % A.tag)
            br.close()
            return
        pg.evaluate("()=>{window.__P=window.__game.shots[0]||null;}")
        pg.mouse.up()
        sm = pg.evaluate(SAMPLE_JS, A.frames)

        alive = [f for f in sm if f["alive"] and f["gx"] is not None]
        restf = [f for f in alive if f["rest"]]
        print("[%s] 采样 %d 帧：存活 %d，其中停演(rest) %d 帧" % (A.tag, len(sm), len(alive), len(restf)))

        def rxs(f):
            return None if f["rx"] is None else (f["rx"] - (f["gx"] - f["cam"]))

        def rys(f):
            return None if f["ry"] is None else (f["ry"] - f["gy"])

        p1 = [(f, rxs(f), rys(f)) for f in restf if rxs(f) is not None]
        p1max = max([max(abs(a), abs(b)) for (_f, a, b) in p1] or [0.0])
        p2 = [(f, rxs(f)) for f in alive if rxs(f) is not None]
        p2max = max([abs(a) for (_f, a) in p2] or [0.0])

        print("[%s] P1（停演帧，阈值 3px）：超限 %d / %d，最大残差 %.2f"
              % (A.tag, sum(1 for (_f, a, b) in p1 if max(abs(a), abs(b)) > 3.0), len(p1), p1max))
        print("[%s] P2（存活帧，阈值 30px）：超限 %d / %d，最大残差 %.2f"
              % (A.tag, sum(1 for (_f, a) in p2 if abs(a) > 30.0), len(p2), p2max))

        print("[%s] 停演窗口逐帧（前 12 + 后 4）：" % A.tag)
        show = p1[:12] + (p1[-4:] if len(p1) > 12 else [])
        for (f, a, b) in show:
            print("   帧%4d mode=%-8s cam=%8.2f  gx=%9.2f  wx=%9.2f  rect=(%s,%s)  "
                  "残差x=%+9.2f 残差y=%+7.2f  still=%s"
                  % (f["n"], f["mode"], f["cam"], f["gx"], f["wx"], f["rx"], f["ry"], a, b, f["still"]))

        last = alive[-1] if alive else None
        if last:
            print("[%s] 末帧：rest=%s still=%s gx=%.2f wx=%.2f rect=(%s,%s)"
                  % (A.tag, last["rest"], last["still"], last["gx"], last["wx"], last["rx"], last["ry"]))

        print("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        if len(restf) < 20:
            print("[%s] VERDICT: INCONCLUSIVE（停演帧只有 %d，采样窗口不够）" % (A.tag, len(restf)))
        elif p1max <= 3.0 and p2max <= 30.0:
            print("[%s] VERDICT: POS_OK" % A.tag)
        else:
            print("[%s] VERDICT: POS_DRIFT" % A.tag)
        br.close()


main()
