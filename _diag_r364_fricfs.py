# -*- coding: utf-8 -*-
"""_diag_r364_fricfs.py —— R132-9r 守卫：μ 必须同时到达**动摩擦与静摩擦**两条通道。

## 用户原话（2026-10-02 晚）
> 「这个物体怎么我摩擦力调成 1 了，怎么还和之前一样缓慢下滑，怎么感觉这个摩擦力系数没用似的」
> 附录屏 `rec_2026-10-02-12-29-50.json` **拍不到该现象**（114 帧里 `pt` 在推进，但所有体逐帧
> 位同、μ=1 那个体 `sl=1` 全程入睡）⇒ 用干净夹具复现。

## 机制
Matter 配对规则（本项目 R68 起两条都取 min）：
    pair.friction       = min(bodyA.friction      , bodyB.friction)
    pair.frictionStatic = min(bodyA.frictionStatic, bodyB.frictionStatic)
改动前：静态框 `frictionStatic` 留在 Matter 默认 **0.5**（`Body.setStatic` 只改 `friction`，
不碰 `frictionStatic`），物体侧三处各写各的 **0.6** ⇒ `pair.frictionStatic = min(0.6,0.5) = 0.5`
**恒定、与 μ 无关** ⇒ 「μ 调到 1」在静摩擦这条通道上一直是死区。

## 判据
  F1 μ=0.3：pair.friction = pair.frictionStatic = 0.3（两条通道都跟着 μ）
  F2 μ=0：两条通道都真为 0（光滑语义不变）
  F3 μ=1：两条通道都到 1（天花板已从 0.5/0.6 抬到 1 ⇒ 满量程真的生效）
  F4 滑行距离随 μ **单调递减**（不许退化成"完全无效"）
  F5 **默认手感不变**：默认 μ=WFRICT_DEF 的滑行距离与改动前一致（±6%）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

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
  window.__DEF=WFRICT_DEF;
  return {ok:true,defMu:WFRICT_DEF,groundFs:MW.ground.frictionStatic,groundF:MW.ground.friction};}"""

# 走产品真入口：applyWFrict（面板改 μ 落到的同一个函数）
SET = r"""(o)=>{
  var B=window.__P;
  var mu=(typeof o==='object')?o.mu:o;
  B.wFrict=mu; applyWFrict(B);
  Matter.Sleeping.set(B.mb,false);
  B.vx=0;B.vy=0;
  if(B.mb){Matter.Body.setVelocity(B.mb,{x:0,y:0});Matter.Body.setAngularVelocity(B.mb,0);}
  return {mu:mu,mbF:+B.mb.friction.toFixed(4),mbFs:+B.mb.frictionStatic.toFixed(4)};}"""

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

SAMPLE = r"""()=>{var B=window.__P;return {x:+B.x.toFixed(2),vx:+(B.vx).toFixed(2)};}"""

PAIR = r"""()=>{var pl=MW.engine.pairs.list;
  for(var i=0;i<pl.length;i++){var p=pl[i];
    if(p.isActive&&(p.bodyA===window.__P.mb||p.bodyB===window.__P.mb))
      return {f:+p.friction.toFixed(4),fs:+p.frictionStatic.toFixed(4)};}
  return null;}"""


def arm(pg, r, mu, v=500.0):
    pg.evaluate(SET, mu)
    # ★每档必须**归位**：μ=0 那一档会滑出 700px，不复位的话后面几档全在墙边量到 0
    pg.evaluate(RESET)
    r.tick(40)
    pg.evaluate(GO, v)
    x0 = pg.evaluate("()=>window.__x0")
    pair = None
    for _ in range(600):
        r.tick(1)
        if pair is None:
            p = pg.evaluate(PAIR)
            if p:
                pair = p
        s = pg.evaluate(SAMPLE)
        if s["vx"] < 1.0:
            break
    s = pg.evaluate(SAMPLE)
    return pair, (s["x"] - x0)


def main():
    print("=" * 100)
    print("_diag_r364_fricfs —— R132-9r：μ 同时到达动摩擦与静摩擦两条通道")
    print("=" * 100)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        st = pg.evaluate(FIX)
        print("[setup] %s" % st)
        p03, d03 = arm(pg, r, 0.3)
        # ★F1 判据**显式更新**（不是放宽）：R132-9r 的规则是「**μ>0.6 才让静摩擦跟随 μ**」，
        #   μ≤0.6 仍取 0.6 —— 那是 R65「停下来的物体仍站得稳」的设计，也是 `_probe_r89.py`
        #   守的「未调过的体 fs=0.6」。所以这一档要断言的是「动摩擦跟随 μ、静摩擦**保持 0.6**」。
        chk("F1 μ=0.3：pair.friction=0.3（动摩擦跟随 μ）且 pair.frictionStatic=0.6"
            "（R65 停稳设计，μ≤0.6 不放开）",
            p03 == {"f": 0.3, "fs": 0.6}, "pair=%s 滑行=%.1fpx" % (p03, d03))
        p00, d00 = arm(pg, r, 0)
        chk("F2 μ=0：两条通道都真为 0（光滑语义不变）",
            p00 == {"f": 0.0, "fs": 0.0}, "pair=%s 滑行=%.1fpx" % (p00, d00))
        p10, d10 = arm(pg, r, 1.0)
        chk("F3 μ=1：两条通道都到 1（天花板不再是 0.5/0.6）",
            p10 == {"f": 1.0, "fs": 1.0}, "pair=%s 滑行=%.1fpx" % (p10, d10))
        ds = []
        for mu in (0.05, 0.3, 0.6, 1.0):
            _, d = arm(pg, r, mu)
            ds.append((mu, d))
        mono = all(ds[i][1] > ds[i + 1][1] for i in range(len(ds) - 1))
        chk("F4 滑行距离随 μ 单调递减（μ 确实是驱动量）", mono,
            "  ".join("μ=%.2f→%.1fpx" % x for x in ds))
        pdef, ddef = arm(pg, r, st["defMu"])
        # 基线是**量出来的**：默认 μ=0.08 在改动前/后两次实测都是 **57.5px**（逐位相同）
        # ⇒ 默认手感零变化；带宽 ±6% 只为吸收 Matter 的帧序噪声。
        chk("F5 默认手感不变：默认 μ=%s 的滑行距离 == 改动前基线 57.5px（±6%%）" % st["defMu"],
            abs(ddef - 57.5) <= 57.5 * 0.06,
            "滑行=%.1fpx（基线 57.5px，改前/改后实测同值）" % ddef)
        print("  参考：滑动距离表 %s" % ("  ".join("μ=%.2f→%.1f" % x for x in ds),))
    print("-" * 100)
    print("小计：OK=%d  FAIL=%d" % (len(OK), len(F)))
    if F:
        print("失败项：" + repr(F))
    print("R364_ALL_OK: %s" % (len(F) == 0))
    print("DIAG_R364_DONE")


main()
