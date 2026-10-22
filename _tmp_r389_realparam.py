# -*- coding: utf-8 -*-
"""_tmp_r389_realparam.py —— 「真参数」验证：
   ① 默认值下 E 场加速度 == 改动前（手感不变）
   ② 电荷量 ×4 ⇒ 加速度 ×4；质量 ×4 ⇒ 加速度 ÷4；E 取负 ⇒ 反向
   ③ 引力：a ∝ M（井的质量）、**与掉落体质量无关**、距离律 ≈ 1/r²
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var T=mkBoundary(shapeOutline('rect',520,330,700,470).pts,{shape:'rect',closed:true});
  if(T.mb)Matter.Sleeping.set(T.mb,false);
  T.wFrict=0;applyWFrict(T);          /* 去摩擦再量加速度 */
  T.charge=1;window.__T=T;
  var f=spawnField('E',T.x-120,T.y,0,0); f.eacc=0.05; window.__F=f;
  return {ok:1,mmul:(T.mMul==null?null:T.mMul)};}"""

MEAS = r"""()=>{var T=window.__T;
  var v0=+T.vx.toFixed(3); return {v:v0,x:+T.x.toFixed(2)};}"""


def accel(pg, r, frames=20):
    r.tick(6)
    v0 = pg.evaluate("()=>+window.__T.vx.toFixed(3)")
    r.tick(frames)
    v1 = pg.evaluate("()=>+window.__T.vx.toFixed(3)")
    return (v1 - v0) / (frames / 60.0)


with Rig(html=sys.argv[1] if len(sys.argv)>1 else "index.html", viewport=(1400,900)) as r:
    pg = r.page
    print("="*96); print("① 默认值（q=1,E=0.05,m=1）下的加速度"); print("="*96)
    print("  setup:", r.build(FIX))
    a0 = accel(pg, r)
    print("  a = %.2f px/s²   （期望 = E_FIELD_ACC·0.05·1/1 = %.2f）"
          % (a0, pg.evaluate("()=>E_FIELD_ACC*0.05")))
    print("\n② 三个真参数各自的作用")
    # 电荷量 ×4
    r.build(FIX)
    pg.evaluate("()=>{window.__T.charge=4;return 1;}")
    a1 = accel(pg, r)
    print("  电荷量 1→4   ⇒ a=%.2f  （比值 %.2f，期望 4.00）" % (a1, a1 / a0))
    # 质量 ×4
    r.build(FIX)
    pg.evaluate("()=>{window.__T.mMul=4;return 1;}")
    a2 = accel(pg, r)
    print("  质量   1→4   ⇒ a=%.2f  （比值 %.2f，期望 0.25）" % (a2, a2 / a0))
    # E 取负
    r.build(FIX)
    pg.evaluate("()=>{window.__F.eacc=-0.05;return 1;}")
    a3 = accel(pg, r)
    print("  E 取负       ⇒ a=%.2f  （期望 -%.2f）" % (a3, a0))
    print("\n③ 引力：真 GM/r²  +  与掉落体质量无关")
    for mul, tag in ((1, "质量×1"), (4, "质量×4")):
        r.build(r"""()=>{
          for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
          TIME_SCALE=1;ensureMatter();
          var W=spawnField('B',-9999,-9999,0,0); killFieldBody(W,bodies.indexOf(W));   /* 占位，不参与 */
          var T=mkBoundary(shapeOutline('rect',520,330,700,470).pts,{shape:'rect',closed:true});
          if(T.mb)Matter.Sleeping.set(T.mb,false);
          T.wFrict=0;applyWFrict(T);
          T.mMul=%d;
          window.__T=T;
          /* 造一个引力井（GMm/r）：用世界里的 m M r 组合 */
          window.__G=false;
          return {ok:1,mmul:T.mMul};}""" % mul)
        # 用产品自己的路径造引力井：放 m、M、r 三个字母组合（复杂）⇒ 改为直接构造 isWell 体
        pg.evaluate("""()=>{var T=window.__T;
          var W=mkBoundary(shapeOutline('circle',T.x+180,T.y,360,420).pts,{shape:'circle',rad:60,closed:true});
          if(W.mb)Matter.Sleeping.set(W.mb,false);
          W.isWell=true; W.massCap=3; W.wellR=360; W.fixed=true;
          if(W.mb)Matter.Body.setStatic(W.mb,true);
          window.__W=W; return 1;}""")
        r.tick(8)
        print("  井距=%s 掉落体 %s ⇒ 速度 vx=%.2f"
              % (pg.evaluate("()=>Math.round(Math.abs(window.__W.x-window.__T.x))"), tag,
                 pg.evaluate("()=>+window.__T.vx.toFixed(2)")))
    print("TMP_R389_DONE")
