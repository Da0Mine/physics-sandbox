# -*- coding: utf-8 -*-
"""量 #34「M 飞行中点屏 ⇒ 分裂成 3 个小 m 以不同角度继续飞行」。

用户原话：「还有给M新增一个功能，在飞行过程中，也就是在发射过程中，点击一下屏幕，
            M会分裂成3个小m以不同角度继续飞行」。

## 口径（判据都挂**产品级语义**，不挂实现位）

    ① 触发：**画布本体上的按下**（`e.target===cv/body/html`）且 `TOOL.mode` 未武装
    ② 对象：`shots` 里第一颗存活的 `_shot && ch==='M'` —— **只认 M**
    ③ 产物：**恰好 3 个**字符 `'m'`，字号 **48px**（`F`；原 M 是 `upgrade()` 后的 77px）
    ④ 方向/速率：三颗航向 = 原航向 ∓SPLIT_ANG° / 0°（扇形），**速率与分裂前逐位相同**
       （质量 3 ⇒ 1+1+1 守恒；同速 ⇒ ½·3v² = 3·½·1v² 动能也守恒）
    ⑤ 原 M 退场：分裂后的采样里 **`ch==='M'` 的条数必须为 0**

## ★★为什么判据要绕一道「精确不变量」（这是尺子问题，不是放宽阈值）

点屏发生在 `pointerdown`（**帧外**），而我能采到的最早一帧已经是**下一帧**——
那时 `stepShots` 已经给三颗各加了一帧重力（同一 `Δv`，但对不同航向的**速率投影不同**）。
实测：−9.04 / −3.23 / +2.88 px/s，三项**逐位等于** `vy·Δv/|v|` ⇒ 分裂本身速率严格不变。
⇒ 直接拿"分裂后一帧的速率"比"分裂前的速率"必然差 ~0.6%，那是**仪器误差**。

绕法：把三颗的**同一个瞬时**速度看成 `v_mid = v0 + g`、`v_± = R(±Δ)v0 + g`（g 是那一帧的重力增量，
三颗**完全相同**）。于是有两条**与 g 无关的精确不变量**：

    (A) 共点性   (v₊ + v₋)/2 − v_mid ≡ (cosΔ − 1)·v0            （g 抵消）
    (B) 差分      v₊ − v₋ = 2·sinΔ·|v0|·(−sinθ0, cosθ0)        （g 抵消）
        ⇒  |v0| = |v₊ − v₋| / (2·sinΔ)                ← **分裂瞬间的速率**
        ⇒  θ0   = atan2(−Dx, Dy)，D = v₊ − v₋          ← **分裂瞬间的航向**
    (C) 旁证     v_mid − v0_rec 必须**纯竖直**（|x|≈0）—— g 只改 y
    ★注意 (A) 的右端**不是 0**：`R(+Δ)v0 + R(−Δ)v0 = 2cosΔ·v0` ⇒ 差值恰为
      `(cosΔ−1)v0`（Δ=18° ⇒ ≈ −4.89% v0，是一百多 px/s 的**可预测非零量**，
      比"≈0"更锐：它同时否掉"三颗不是同一 v0 的 ±Δ 旋转"这种写法）。
    ★★这三条**与已经流逝了几帧无关**（三颗每帧拿到**相同**的重力增量）⇒ 可以在
      "原 M 已退场的第一帧"取值，既早（无碰撞污染）又不受帧数影响。

另外在**页面脚本之前**（`add_init_script`）注册一个 `document` 捕获监听，抢在产品那条
之前把**分裂那一刻**的原 M 速度记进 `window.__pre` ⇒ 参考真值与 (B) 反解值**同一瞬间**，
容差可以收到 0.5 px/s（不是"放水到 1%"）。

## 三臂

  A) 正臂（本文件 + `--ch M`）：必须 `VERDICT: SPLIT`
  B) 反例臂（本文件 + `--ch m`）：**不该分裂** ⇒ `splitN` 必须为 0（"只给 M"这条要真成立）
  C) 尺子校准（`--url` 指向 #34 之前的备份）：必须 `VERDICT: NO_SPLIT`（否则尺子是假绿）

用法：
  D:/python3.12.1/python.exe _gm_q_split.py --tag SPLIT --ch M
  D:/python3.12.1/python.exe _gm_q_split.py --tag NEG   --ch m
  D:/python3.12.1/python.exe _gm_q_split.py --tag CAL   --ch M --url <备份 file:// URI>
"""
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import argparse
import math
import pathlib

from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="SPLIT")
ap.add_argument("--url", default=None, help="可指向备份/变异体做对照")
ap.add_argument("--ch", default="M", help="发射哪个质量字符（m / M）")
ap.add_argument("--dx", type=float, default=-130.0)
ap.add_argument("--dy", type=float, default=48.0)
ap.add_argument("--flight", type=int, default=260, help="发射后飞多久（ms）再点屏")
ap.add_argument("--frames", type=int, default=60, help="点屏后采样帧数（rAF）")
ap.add_argument("--click-x", type=float, default=700.0)
ap.add_argument("--click-y", type=float, default=620.0)
ap.add_argument("--tol-ang", type=float, default=0.3, help="反解航向 θ0 的容差（度）")
ap.add_argument("--tol-sp", type=float, default=0.5, help="反解速率 |v0| 与 __pre 的容差（px/s）")
A = ap.parse_args()
if A.url:
    URL = A.url

# ★★在页面脚本之前注册：抢在产品那条捕获监听之前，把**分裂瞬间**的原 M 速度记下来。
#   只读观察者，不改任何产品状态。
PRE_HOOK = """
window.__pre=null;
document.addEventListener('pointerdown',function(e){
  try{
    var g=window.__game;
    if(!g||!g.shots)return;
    for(var i=0;i<g.shots.length;i++){
      var P=g.shots[i];
      if(P&&!P.dead&&P._shot&&P.ch==='M'){
        window.__pre={vx:P.gvx,vy:P.gvy,x:P.gx,y:P.gy,
          sp:Math.hypot(P.gvx,P.gvy),a:Math.atan2(P.gvy,P.gvx)*180/Math.PI,
          fs:(P.el&&P.el.style)?P.el.style.fontSize:null};
        return;
      }
    }
  }catch(_e){}
},true);
"""

REST_JS = """()=>{const g=window.__game;return {restX:g.sl.rx-g.CAM.x, restY:g.sl.ry,
  SPLIT_ANG:g.SPLIT_ANG, SPLIT_N:g.SPLIT_N};}"""
CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode,x:Math.round(g.CAM.x)}:null;}"""
STATE_JS = """()=>{const g=window.__game;
  return {n:g.shots.length, splitN:g.stats.splitN||0, lastSplit:g.stats.lastSplit||null,
          ch:g.shots.map(P=>P.ch),
          vx:g.shots.map(P=>+P.gvx.toFixed(3)), vy:g.shots.map(P=>+P.gvy.toFixed(3)),
          x:g.shots.map(P=>+P.gx.toFixed(2)), y:g.shots.map(P=>+P.gy.toFixed(2)),
          fs:g.shots.map(P=>(P.el&&P.el.style)?P.el.style.fontSize:null),
          big:g.shots.map(P=>!!P._bigFont)};}"""
HIT_JS = """(p)=>{const e=document.elementFromPoint(p.x,p.y);
  return e?{tag:e.tagName,id:e.id||'',cls:(e.className&&e.className.toString)?e.className.toString():''}:null;}"""
PRE_JS = "()=>window.__pre"

# 点屏后逐帧原子采样（页面内 rAF）
SAMPLE_JS = """(n)=>new Promise(res=>{
  const g=window.__game; const out=[]; let k=0;
  function snap(){
    return {splitN:g.stats.splitN||0,
            ch:g.shots.map(P=>P.ch),
            vx:g.shots.map(P=>+P.gvx.toFixed(4)), vy:g.shots.map(P=>+P.gvy.toFixed(4)),
            x:g.shots.map(P=>+P.gx.toFixed(2)),
            fs:g.shots.map(P=>(P.el&&P.el.style)?P.el.style.fontSize:null),
            big:g.shots.map(P=>!!P._bigFont)};
  }
  function step(){ out.push(snap()); if(++k<n)requestAnimationFrame(step); else res(out); }
  step();
})"""


def deg(dx, dy):
    return math.degrees(math.atan2(dy, dx))


def ang_diff(a, b):
    d = (a - b) % 360.0
    return d - 360.0 if d > 180.0 else d


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
        ctx.add_init_script(PRE_HOOK)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(1500)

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
        while t < 15000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
            pg.wait_for_timeout(150)
            t += 150
        assert (pg.evaluate(CAM_JS) or {}).get("m") == "play", "开场视角没回到 play"

        hit = pg.evaluate(HIT_JS, {"x": A.click_x, "y": A.click_y})
        print("[%s] 点屏坐标 (%g,%g) 命中：%s" % (A.tag, A.click_x, A.click_y, hit))
        if not hit or hit.get("tag") != "CANVAS":
            print("[%s] ★★该点不在画布上 ⇒ `e.target===cv` 不成立，换 --click-x/y" % A.tag)

        R = pg.evaluate(REST_JS)
        restX, restY = R["restX"], R["restY"]
        print("[%s] 产品常量：SPLIT_ANG=%s  SPLIT_N=%s" % (A.tag, R["SPLIT_ANG"], R["SPLIT_N"]))
        ang = float(R["SPLIT_ANG"]) if R["SPLIT_ANG"] else 18.0   # 旧版无此出口 ⇒ 按产品口径兜底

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
        assert pg.evaluate("()=>!!window.__game.sl.load"), "%s 没挂上弹弓" % PM["ch"]

        px, py = restX + A.dx, restY + A.dy
        for i in range(1, 14):
            pg.mouse.move(restX + (px - restX) * i / 13, restY + (py - restY) * i / 13)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(80)
        pg.mouse.up()

        pg.wait_for_timeout(A.flight)
        s0 = pg.evaluate(STATE_JS)
        print("[%s] 点屏前：shots=%d ch=%s fs=%s" % (A.tag, s0["n"], s0["ch"], s0["fs"]))
        if s0["n"] != 1 or s0["ch"][0] != A.ch:
            print("[%s] ★★点屏前天上不是恰好一颗 '%s' ⇒ 本臂读数无效" % (A.tag, A.ch))
            print("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
            br.close()
            raise SystemExit(3)

        # ---- 点屏 ----
        pg.mouse.click(A.click_x, A.click_y)
        pre = pg.evaluate(PRE_JS)        # ★分裂**那一瞬间**的原 M 真值（帧外捕获）
        sm = pg.evaluate(SAMPLE_JS, A.frames)

        # ★在「原 M 已退场的第一帧」取值：既最早（远离碰撞），又不影响不变量（它们与帧数无关）
        k0 = None
        for i, s in enumerate(sm):
            if "M" not in s["ch"]:
                k0 = i
                break
        if k0 is None:
            k0 = len(sm) - 1
        f0 = sm[k0]
        n_m, n_M = f0["ch"].count("m"), f0["ch"].count("M")
        print("[%s] __pre（分裂瞬间真值）= %s" % (A.tag, pre and
              {k: (round(pre[k], 3) if isinstance(pre[k], float) else pre[k]) for k in
               ("vx", "vy", "sp", "a", "fs")}))
        print("[%s] 点屏后第 1 帧：splitN=%s ch=%s fs=%s big=%s"
              % (A.tag, sm[0]["splitN"], sm[0]["ch"], sm[0]["fs"], sm[0]["big"]))
        print("[%s] 原 M 在第 %d 帧退场（第 %d 帧起 ch=%s）" % (A.tag, k0, k0, f0["ch"]))

        idx = [i for i, c in enumerate(f0["ch"]) if c == "m"]
        ok = False
        if len(idx) == 3 and n_M == 0 and f0["splitN"] == 1 and pre:
            a0p, sp0p = float(pre["a"]), float(pre["sp"])
            pts = [(f0["vx"][i], f0["vy"][i]) for i in idx]
            # 按相对原航向的偏角排序：最负 / 中间 / 最正
            pts.sort(key=lambda p: ang_diff(deg(p[0], p[1]), a0p))
            vq, vm, vp = pts[0], pts[1], pts[2]           # v_minus(−Δ), v_mid, v_plus(+Δ)
            Dx, Dy = vp[0] - vq[0], vp[1] - vq[1]
            sp_rec = math.hypot(Dx, Dy) / (2 * math.sin(math.radians(ang)))
            th_rec = deg(Dy, -Dx)                        # 反解分裂瞬间航向：θ0 = atan2(−Dx, Dy)
            v0x = math.cos(math.radians(th_rec)) * sp_rec
            v0y = math.sin(math.radians(th_rec)) * sp_rec
            G = (vm[0] - v0x, vm[1] - v0y)               # 应 = 已流逝帧数 × 一帧重力（纯竖直）
            # ★(A)：S − v_mid 应恰为 (cosΔ−1)·v0，而不是 0
            Sx, Sy = (vp[0] + vq[0]) / 2, (vp[1] + vq[1]) / 2
            cx = (math.cos(math.radians(ang)) - 1)
            rA = (Sx - vm[0] - cx * v0x, Sy - vm[1] - cx * v0y)
            dsp, dang = abs(sp_rec - sp0p), abs(ang_diff(th_rec, a0p))
            print("[%s] 不变量(A) (v₊+v₋)/2 − v_mid 的**残差**（已扣 (cosΔ−1)v0）= (%.4f, %.4f) |·|=%.4f"
                  % (A.tag, rA[0], rA[1], math.hypot(*rA)))
            print("[%s] 不变量(B) 反解分裂瞬间：速率 %.3f（__pre %.3f，差 %.3f）  航向 %.3f°（__pre %.3f°，差 %.3f°）"
                  % (A.tag, sp_rec, sp0p, dsp, th_rec, a0p, dang))
            print("[%s] 不变量(C) v_mid − v0_rec（= 已流逝帧的重力增量）= (%.3f, %.3f) ⇒ |x| 应≈0"
                  % (A.tag, G[0], G[1]))
            raw = sorted(round(ang_diff(deg(p[0], p[1]), a0p), 3) for p in pts)
            print("[%s] 原始观测偏角（含重力的扰动）：%s" % (A.tag, raw))
            print("[%s] 三颗速率（观测，含重力扰动）：%s" % (A.tag, sorted("%.2f" % math.hypot(*p) for p in pts)))
            fs_ok = all((f0["fs"][i] or "") == "48px" for i in idx)
            big_ok = not any(f0["big"][i] for i in idx)
            a_ok = math.hypot(*rA) <= 0.5
            b_ok = (dsp <= A.tol_sp) and (dang <= A.tol_ang)
            c_ok = abs(G[0]) <= 0.5 and G[1] > 0
            ok = fs_ok and big_ok and a_ok and b_ok and c_ok
            print("[%s] 分项：字号48px=%s 无_bigFont=%s  共点=%s  速率/航向=%s  竖直重力=%s"
                  % (A.tag, fs_ok, big_ok, a_ok, b_ok, c_ok))
        else:
            print("[%s] 分项：构成不满足（需 m×3 / M×0 / splitN==1 / __pre 有值）" % A.tag)

        print("[%s] splitN 轨迹 %s" % (A.tag, [s["splitN"] for s in sm[:6]]))
        print("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        print("[%s] VERDICT: %s" % (A.tag, "SPLIT" if ok else "NO_SPLIT"))
        br.close()


main()
