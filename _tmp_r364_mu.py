# -*- coding: utf-8 -*-
"""_tmp_r364_mu.py —— 量「物体摩擦系数 μ 的天花板」。

## 用户原话（2026-10-02）
> 「这个物体怎么我摩擦力调成1了，怎么还和之前一样缓慢下滑，怎么感觉这个摩擦力系数没用似的」
> 录屏 `rec_2026-10-02-12-29-50.json`：**拍不到该现象**（114 帧里 `pt` 在推进但所有体逐帧
> 位同、μ=1 那个体 `sl=1` 全程入睡）⇒ 只能靠干净夹具复现。

## 机制（Matter 配对规则，**两边都取 min**）
    pair.friction        = Math.min(bodyA.friction       , bodyB.friction)
    pair.frictionStatic  = Math.min(bodyA.frictionStatic , bodyB.frictionStatic)   ← R68 起
而 `ensureMatter()` 造的地面静态框是 **`friction:0.6`**、`frictionStatic` 走 Matter 默认 **0.5**
（代码注释里写的是「静态框的 frictionStatic 显式放到 1.0」，**实际落地是 friction:0.6**）
⇒ **物体的 μ 一旦超过 0.5~0.6，配对系数就不再变** ⇒ 面板上把 μ 拉到 1 与拉到 0.6 完全同感
⇒ 用户观感「摩擦力系数没用」。

## 本探针
宽扁块（240×36）贴地静置后给 500px/s，量**滑行距离**（不能用固定窗口的平均减速度——会饱和）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
MUS = [0.05, 0.3, 0.5, 0.6, 0.7, 0.8, 1.0]

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var g=groundY;
  var B=mkBoundary([[420,g-150],[660,g-150],[660,g-114],[420,g-114]],{shape:'poly',closed:true});
  if(!B)return {err:'mkBoundary null'};
  B.wFrict=null;
  B.x=540;B.y=g-132;B.th=0;
  if(B.mb){Matter.Body.setPosition(B.mb,{x:540,y:g-132});Matter.Body.setAngle(B.mb,0);}
  Matter.Sleeping.set(B.mb,false);
  window.__P=B;
  return {ok:true,x:B.x,y:B.y,pad:BND_INK,g:g};}"""

# 用产品真入口调 μ（applyParam 走 wfrict 那条），再给一个纯水平初速
SET = r"""(o)=>{
  var B=window.__P;
  var mu=(typeof o==='object')?o.mu:o;
  B.wFrict=mu;                       /* 与面板写回同一字段（applyWFrict 读它） */
  applyWFrict(B);
  B.wAir=((typeof o==='object')&&o.air===0)?0:null;
  applyWAir(B);
  B.vx=0;B.vy=0;
  if(B.mb){Matter.Body.setVelocity(B.mb,{x:0,y:0});Matter.Body.setAngularVelocity(B.mb,0);}
  Matter.Sleeping.set(B.mb,false);
  return {mu:B.wFrict,mbFriction:B.mb?+B.mb.friction.toFixed(4):null,
          mbFs:B.mb?+B.mb.frictionStatic.toFixed(4):null,
          air:B.mb?+B.mb.frictionAir.toFixed(5):null,
          groundFriction:MW.ground.friction,groundFs:MW.ground.frictionStatic};}"""

GO = r"""(v)=>{
  var B=window.__P;
  Matter.Sleeping.set(B.mb,false);
  B.vx=v;B.vy=0;
  Matter.Body.setVelocity(B.mb,{x:v/60,y:0});
  window.__x0=B.x;
  return {x0:+window.__x0.toFixed(2),v:v};}"""

SAMPLE = r"""()=>{var B=window.__P;
  return {x:+B.x.toFixed(2),y:+B.y.toFixed(2),
          vx:+(B.vx).toFixed(2),sl:B.mb&&B.mb.isSleeping?1:0};}"""

PAIR = r"""()=>{                     /* 当前生效的配对摩擦（页面侧实测，不靠推断） */
  var pl=MW.engine.pairs.list,out=[];
  for(var i=0;i<pl.length;i++){var p=pl[i];
    if(!p.isActive)continue;
    if(p.bodyA===window.__P.mb||p.bodyB===window.__P.mb)
      out.push({friction:+p.friction.toFixed(4),frictionStatic:+p.frictionStatic.toFixed(4)});}
  return out;}"""


def main():
    print("=" * 100)
    print("_tmp_r364_mu —— μ 天花板：滑行距离 + 页面侧实测的配对摩擦系数")
    print("=" * 100)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        print("[setup] %s" % r.build(FIX))
        print("  %-6s %-5s %-9s %-9s %-9s %-11s %-11s %-9s %-9s" %
              ("μ", "air", "mb.fric", "mb.fs", "air_eff", "pair.fric", "pair.fs", "滑行px", "停住帧"))
        for mu in MUS:
          for air0 in (False, True):
            st = pg.evaluate(SET, {"mu": mu, "air": (0 if air0 else 1)})
            r.tick(40)                      # 静置贴地
            pg.evaluate(GO, 500.0)
            x0 = pg.evaluate("()=>window.__x0")
            n = 0
            pair = None
            while n < 600:
                r.tick(1)
                s = pg.evaluate(SAMPLE)
                if pair is None:
                    p = pg.evaluate(PAIR)
                    if p:
                        pair = p[0]
                if s["vx"] < 1.0:
                    break
                n += 1
            s = pg.evaluate(SAMPLE)
            d = s["x"] - x0
            print("  %-6.2f %-5s %-9s %-9s %-9s %-11s %-11s %-9.1f %-9d" % (
                mu, ("关" if air0 else "默认"), st["mbFriction"], st["mbFs"], st["air"],
                pair["friction"] if pair else "-",
                pair["frictionStatic"] if pair else "-",
                d, n))
        print("  地面静态框：friction=%s frictionStatic=%s"
              % (pg.evaluate("()=>MW.ground.friction"), pg.evaluate("()=>MW.ground.frictionStatic")))
        print("TMP_R364_DONE")


main()
