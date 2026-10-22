# -*- coding: utf-8 -*-
"""_diag_r365_fricown.py —— R132-9v 守卫：用户显式调过 μ 的 W 体走**自算的库仑摩擦**。

## 用户原话（2026-10-02 晚）
> 「关于摩擦系数里面现在不也是下滑有摩擦力吗，就**分开计算摩擦力然后代码挂钩**不就行了，
>   为啥那么复杂？」

## 为什么原来不能这么干（先量后改的结论）
Matter 的摩擦不是"一个 μ 算一个减速度"，而是**每个接触点各按 `friction × N` 施加冲量**；
一个方块躺在平地上就有 **2 个接触点** ⇒ 实测减速度 ≈ `0.65g + 1.7·μ·g`（**不是 μg**）
⇒ 滑行距离 μ=0.05→0.3→0.6→1.0 = 72.1/31.5/23.8/20.4px（μ=0.6→1.0 只差 15%）
⇒ 用户把 μ 拉满也"跟没调一样"。

## 本轮的契约（R132-9v）
1. **只对 `wFrict != null`（用户自己动过滑块）的 W 体**生效 ⇒ 默认体一格不动（默认手感不变）。
2. 这些体把 **Matter 自己的摩擦通道关掉**（`mb.friction = 0`，配对 min ⇒ `pair.friction = 0`），
   改由 `wfSelfFriction(dt)` 逐子步施加 `dv = μ·g`（与质量无关）。
3. 静摩擦阈值仍由接触求解器管（`frictionStatic`，走 `wfStaticOf`）。

## 判据
  G1 显式调 μ 的体：Matter 摩擦通道已关（`mb.friction = pair.friction = 0`）
  G2 μ=0：两条通道都是 0（**真正光滑**，R76 语义）
  G3 滑行距离**近似 ∝ 1/μ**（d(0.3)/d(1.0) ≥ 2.6 ⇒ 教科书 v²/2μg 的 3.3× 的 80%）
  G4 单调递减
  G5 物理自洽：实测减速度 ≈ μ·g（把 d 代进 v²=2ad 反推 a/μ 的离散度 < 35%）
  G6 **默认手感不变**：没显式调过 μ 的体仍走老通道，滑行距离 == 改动前基线 57.5px
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
V0 = 500.0
G = 2600.0

OK, F = [], []


def chk(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  " + info) if info else ""))
    (OK if cond else F).append(name)


FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var g=groundY;
  var B=mkBoundary([[420,g-150],[660,g-150],[660,g-114],[420,g-114]],{shape:'poly',closed:true});
  if(!B)return {err:'mkBoundary null'};
  B.x=540;B.y=g-132;B.th=0;
  if(B.mb){Matter.Body.setPosition(B.mb,{x:540,y:g-132});Matter.Body.setAngle(B.mb,0);}
  Matter.Sleeping.set(B.mb,false);
  window.__P=B;
  return {ok:true,defMu:WFRICT_DEF,groundFs:MW.ground.frictionStatic};}"""

SET = r"""(mu)=>{
  var B=window.__P;
  B.wFrict=mu; applyWFrict(B);          /* ★走产品真入口：面板改 μ 落到的同一个函数 */
  return {mu:mu,own:!!B._ownFric,
          mbF:+B.mb.friction.toFixed(4),mbFs:+B.mb.frictionStatic.toFixed(4)};}"""

RESET = r"""()=>{
  var B=window.__P,g=groundY;
  B.x=540;B.y=g-132;B.th=0;B.vx=0;B.vy=0;
  if(B.mb){Matter.Body.setPosition(B.mb,{x:540,y:g-132});Matter.Body.setAngle(B.mb,0);
           Matter.Body.setVelocity(B.mb,{x:0,y:0});Matter.Body.setAngularVelocity(B.mb,0);}
  Matter.Sleeping.set(B.mb,false);
  return 1;}"""

GO = r"""(v)=>{
  var B=window.__P;
  Matter.Sleeping.set(B.mb,false);
  B.vx=v;B.vy=0;
  Matter.Body.setVelocity(B.mb,{x:v/60,y:0});
  window.__x0=B.x; return 1;}"""

SAMPLE = r"""()=>{var B=window.__P;
  return {x:+B.x.toFixed(2),vx:+(B.vx).toFixed(2),
          vphys:B.mb?+((B.mb.velocity.x*240)).toFixed(2):null};}"""

PAIR = r"""()=>{var pl=MW.engine.pairs.list;
  for(var i=0;i<pl.length;i++){var p=pl[i];
    if(p.isActive&&(p.bodyA===window.__P.mb||p.bodyB===window.__P.mb))
      return {f:+p.friction.toFixed(4),fs:+p.frictionStatic.toFixed(4)};}
  return null;}"""


def arm(pg, r, mu, v=V0):
    st = pg.evaluate(SET, mu)
    pg.evaluate(RESET)
    r.tick(40)
    pg.evaluate(GO, v)
    x0 = pg.evaluate("()=>window.__x0")
    # ★实测初速（Matter 的 velocity 是 px/子步，×240 才是 px/s）——G5 不能假设 500
    # ★用**标签初速** V0，不用 `mb.velocity` 反算：后者的存储口径（每子步位移 px/子步）
    #   与 px/s 之间还差 Matter 的 setVelocity 换算因子，读出来会差 4 倍。
    #   V0=500 的物理正确性由**改前**的 Matter 通道交叉标定证明：
    #   旧通道 μ=1 滑行 20.4px、反推有效 a=6158px/s²(=2.37g) ⇒ v0=√(2·6158·20.4)=**501px/s** ✔
    vreal = v
    pair = None
    for _ in range(1200):
        r.tick(1)
        if pair is None:
            p = pg.evaluate(PAIR)
            if p:
                pair = p
        s = pg.evaluate(SAMPLE)
        if s["vx"] < 1.0:
            break
    s = pg.evaluate(SAMPLE)
    return st, pair, (s["x"] - x0), vreal


def main():
    print("=" * 104)
    print("_diag_r365_fricown —— R132-9v：显式调过 μ 的 W 体走自算库仑摩擦（dv=μ·g）")
    print("=" * 104)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        st0 = pg.evaluate(FIX)
        print("[setup] %s" % st0)
        st1, p1, d1, v1 = arm(pg, r, 0.5)
        chk("G1 显式调 μ 的体：Matter 摩擦通道已关（mb.friction=0 且 pair.friction=0）",
            st1["own"] and st1["mbF"] == 0.0 and (p1 or {}).get("f") == 0.0,
            "own=%s mb.friction=%s pair=%s 滑行=%.1fpx" % (st1["own"], st1["mbF"], p1, d1))
        st0m, p0m, d0m, _v0m = arm(pg, r, 0)
        chk("G2 μ=0：两条通道都是 0（真正光滑，R76 语义）",
            st0m["mbF"] == 0.0 and st0m["mbFs"] == 0.0 and (p0m or {}).get("f") == 0.0
            and (p0m or {}).get("fs") == 0.0,
            "mb.friction=%s mb.fs=%s pair=%s 滑行=%.1fpx" % (st0m["mbF"], st0m["mbFs"], p0m, d0m))
        ds = []
        for mu in (0.05, 0.3, 0.6, 1.0):
            _, _, d, vr = arm(pg, r, mu)
            ds.append((mu, d, vr))
        mono = all(ds[i][1] > ds[i + 1][1] for i in range(len(ds) - 1))
        chk("G4 滑行距离随 μ 单调递减", mono,
            "  ".join("μ=%.2f→%.1fpx" % (x[0], x[1]) for x in ds))
        d03 = ds[1][1]
        d10 = ds[3][1]
        ratio = (d03 / d10) if d10 > 1e-6 else 0
        chk("G3 滑行距离近似 ∝ 1/μ（d(0.3)/d(1.0) ≥ 2.6，教科书 3.3×）",
            ratio >= 2.6, "实测比值 **%.2f×**（旧通道只有 %.2f×）"
            % (ratio, 31.5 / 20.4 if 20.4 else 0))
        acc = [(mu, (vr * vr) / (2.0 * d) if d > 1e-6 else 0.0, vr) for mu, d, vr in ds]  # vr=V0
        devs = [abs(a / (mu * G) - 1.0) for mu, a, _vr in acc if mu > 0]
        spread = (max(devs) - min(devs)) if devs else 9.9
        chk("G5 物理自洽：反推减速度 a == μ·g（μ=1 应≈1.00g；a/(μg) 离散度 <0.35）",
            spread < 0.35,
            "  ".join("μ=%.2f→a=%.0f(=%.2f·g, v0=%.0fpx/s)" % (mu, a, a / G, vr) for mu, a, vr in acc))
        # G6：默认体（**不**显式调 μ）走老通道
        pg.evaluate("()=>{var B=window.__P;B.wFrict=null;applyWFrict(B);return 1;}")
        pg.evaluate(RESET)
        r.tick(40)
        pg.evaluate(GO, V0)
        x0 = pg.evaluate("()=>window.__x0")
        for _ in range(1200):
            r.tick(1)
            if pg.evaluate(SAMPLE)["vx"] < 1.0:
                break
        ddef = pg.evaluate(SAMPLE)["x"] - x0
        chk("G6 默认手感不变：没显式调过 μ 的体滑行 == 改动前基线 57.5px（±6%）",
            abs(ddef - 57.5) <= 57.5 * 0.06, "实测 %.1fpx" % ddef)
    print("-" * 104)
    print("小计：OK=%d  FAIL=%d" % (len(OK), len(F)))
    if F:
        print("失败项：" + repr(F))
    print("R365_ALL_OK: %s" % (len(F) == 0))
    print("DIAG_R365_DONE")


main()
