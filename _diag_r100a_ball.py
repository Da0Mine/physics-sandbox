# -*- coding: utf-8 -*-
"""_diag_r100a_ball.py —— 量「球放到传送带上会往回滚」（用户 R100 报告的产品 bug）。

用户原话：「还有这个传送带怎么放球上去，球会往回滚？」

先把「球」的两种可能都量一遍，别猜：
  K1 画出来的**圆**（W 体，wshape='circle'，有真实 ω —— 只有圆有滚动语义）
  K2 **公式体**（和 R99 探针里一样的 m(g+gμ) 块）
对照组：conv=0（带子不动）。若 conv=0 也会滚，那根因不在牵引；
        若只有 conv≠0 才滚，就要看牵引/滚动两条通道谁把符号搞反了。

量：x 位移、vx、ω（圆的角速度）、以及它是否在带上（y 对比带面高度）。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

MAKE = """(a)=>{
  ensureMatter&&ensureMatter();clearAll();
  var B=mkBoundary([[370,520],[630,520],[630,540],[370,540]],{shape:'poly',closed:true});
  if(bodies.indexOf(B)<0)bodies.push(B);
  B.belt=true;B.conv=0;B.fixed=true;
  if(B.mb){Matter.Body.setStatic(B.mb,true);Matter.Sleeping.set(B.mb,false);}
  B.wFrict=0.6;applyWFrict(B);
  window.__B=B;
  if(a.kind==='circle'){
    var pts=[],r=26;
    for(var i=0;i<32;i++){var t=i/32*6.2832;pts.push([500+Math.cos(t)*r,440+Math.sin(t)*r]);}
    var C=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
    window.__K=C;
  }else{
    window.__K=spawnWhole(WHOLE_PRESETS[9],500,440);
  }
  return {belt:!!window.__B,ball:!!window.__K,kind:window.__K.kind||'formula'};
}"""

READ = """()=>{var K=window.__K,B=window.__B;
  var r={kx:+K.x.toFixed(1),ky:+K.y.toFixed(1),kvx:+(K.vx||0).toFixed(1),
         ky0:(K.hh!=null?+(K.y+K.hh).toFixed(1):null),beltTop:+(B.y-B.hh).toFixed(1),
         om:+(K.om||0).toFixed(3),sleep:!!(K.mb&&K.mb.isSleeping)};
  if(K.mb)r.mbv={x:+K.mb.velocity.x.toFixed(2),y:+K.mb.velocity.y.toFixed(2),
                 w:+K.mb.angularVelocity.toFixed(3)};
  return r;}"""

with Suite(viewport=(1400, 900)) as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(900)

    for kind in ("circle", "formula"):
        print("\n========== %s ==========" % ("画出来的圆（W, 有 ω）" if kind == "circle" else "公式体 m(g+gμ)"))
        print("  MAKE %s" % pg.evaluate(MAKE, {"kind": kind}))
        pg.wait_for_timeout(1600)
        a = pg.evaluate(READ)
        print("  安定后 %s" % a)
        for conv in (0, 260, -260):
            pg.evaluate("(v)=>{window.__B.conv=v;}", conv)
            pg.wait_for_timeout(700)
            b = pg.evaluate(READ)
            print("  conv=%+5d ⇒ x=%7.2f (Δx=%+7.2f) vx=%7.1f ω=%+7.3f 球底=%s 带面=%s mb.w=%s"
                  % (conv, b["kx"], b["kx"] - a["kx"], b["kvx"], b["om"], b["ky0"],
                     b["beltTop"], b.get("mbv", {}).get("w")))
        print("  pageerror: %s" % (s.pageerrors[:2] if s.pageerrors else "无"))
