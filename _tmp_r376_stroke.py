# -*- coding: utf-8 -*-
"""_tmp_r376_stroke.py —— 复现录屏场景：**手绘开放笔画**（V 形）+ q 落在**质心**。

录屏里目标是 `s:'poly'` 的手绘笔画，体心 (580,563.7)，q 落点离体心 5~16px。
V/C/S 形笔画的质心落在空处 ⇒ 旧判据（离墨迹≤22px）找不到目标。
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center  # noqa: E402
from _rig import Rig  # noqa: E402

SHAPES = {
    "V形笔画": [[500,300],[560,430],[620,300]],
    "C形笔画": [[640,320],[560,300],[520,360],[520,420],[560,470],[640,450]],
    "波浪笔画": [[480,380],[520,330],[560,380],[600,330],[640,380],[680,330]],
    "长直线(>420)": [[300,560],[1100,600]],
}
FIX = r"""(pts)=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var B=mkBoundary(pts,{shape:'poly',closed:false});
  Matter.Sleeping.set(B.mb,false);
  window.__T=B;
  return {ok:true,nPts:B.pts.length,closed:!!B.closed,cx:+B.x.toFixed(1),cy:+B.y.toFixed(1),
          hullMax:420};}"""

TGT = r"""()=>{var T=window.__T;return {charge:(T&&T.charge!==undefined)?T.charge:'undef',
  nBodies:bodies.length,kinds:bodies.map(function(b){return b.kind;}).join(',')};}"""

NEAREST = r"""()=>{  /* 落点到墨迹的最近距离（**本地系**，和判据同口径） */
  var T=window.__T,x=window.__TX,y=window.__TY,best=1e9;
  var c=Math.cos(T.th||0),sn=Math.sin(T.th||0),dx=x-T.x,dy=y-T.y;
  x=dx*c+dy*sn; y=-dx*sn+dy*c;      /* 转到本地系 */
  var P=T.pts;
  function d2seg(px,py,ax,ay,bx,by){var vx=bx-ax,vy=by-ay,L2=vx*vx+vy*vy;
    var t=(L2>1e-9)?((px-ax)*vx+(py-ay)*vy)/L2:0; t=Math.max(0,Math.min(1,t));
    var dx=px-(ax+vx*t),dy=py-(ay+vy*t);return Math.sqrt(dx*dx+dy*dy);}
  for(var i=0;i<P.length-1;i++)best=Math.min(best,d2seg(x,y,P[i][0],P[i][1],P[i+1][0],P[i+1][1]));
  return +best.toFixed(1);}"""

def drop_q_at(pg, r, x, y):
    c = dock_center(pg, "q")
    pg.mouse.move(c[0], c[1]); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(60)
    pg.mouse.move((c[0]+x)/2, (c[1]+y)/2, steps=12)
    pg.mouse.move(x, y, steps=12); pg.wait_for_timeout(80)
    pg.mouse.up(); pg.wait_for_timeout(220)
    r.tick(10)
    return pg.evaluate(TGT)

with Rig(html=sys.argv[1] if len(sys.argv)>1 else "index.html", viewport=(1400,900)) as r:
    pg = r.page
    print("="*92); print("_tmp_r376_stroke —— 手绘开放笔画 + q 落在质心"); print("="*92)
    for tag, pts in SHAPES.items():
        info = r.build(FIX, pts)
        cx, cy = info["cx"], info["cy"]
        pg.evaluate("([x,y])=>{window.__TX=x;window.__TY=y;return 1;}", [cx, cy])
        gap = pg.evaluate(NEAREST)
        res = drop_q_at(pg, r, cx, cy)
        ok = res.get("charge") not in (None,"undef")
        print("  %-14s 体心=(%.0f,%.0f) 落点离墨迹=%5.1fpx  ⇒ %s"
              % (tag, cx, cy, gap, ("charge=%s ✔" % res["charge"]) if ok else ("**赋不上** %s" % res)))
