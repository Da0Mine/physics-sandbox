# -*- coding: utf-8 -*-
"""_tmp_r357_seesaw_move.py —— 跷跷板「动不动得了」：四种激励 × 改前/改后。

为什么还要量：R132-9o 修完「抽搐」后，必须确认板不是被**锁死**（用户要的是
「不抽搐就可以弹起来」，即还要能动）。这里给四种激励，各量 3s 内的 θ 最大偏离：
    A 绕销 +1.5 rad/step   B 绕销 −1.5 rad/step
    C 质心水平冲量 (+1200, 0)px/s   D 质心竖直冲量 (0, −1200)px/s
只读，不改产品。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var gY=groundY, ax=700, ay=gY-96, hgt=gY-6-ay;
  var half=Math.tan(36.25*Math.PI/180)*hgt;
  var tri=mkBoundary([[ax,ay],[ax+half,gY-6],[ax-half,gY-6]],{shape:'poly',closed:true});
  tri.fixed=true;try{Matter.Body.setStatic(tri.mb,true);}catch(e){}
  Matter.Sleeping.set(tri.mb,false);Matter.Body.setAngle(tri.mb,0);tri.th=0;
  var L=420,T=26,cx=ax+88,cy=ay-13;
  var plank=mkBoundary([[cx-L/2,cy-T/2],[cx+L/2,cy-T/2],[cx+L/2,cy+T/2],[cx-L/2,cy+T/2]],
                       {shape:'poly',closed:true});
  plank.th=0;Matter.Body.setAngle(plank.mb,0);Matter.Sleeping.set(plank.mb,false);
  var q0=hostCornerSnapPoint(tri,ax,ay)||hostClosestPoint(tri,ax,ay)||{x:ax,y:ay};
  var q0p=hingeSurfacePoint(tri,q0);
  var H=makeHinge(ax,ay);
  H.e0.x=q0p.x;H.e0.y=q0p.y;H.anc[0]={B:tri};springAnchorOffset(H,0);
  var q1=hingeSurfacePoint(plank,hostClosestPoint(plank,ax,ay)||{x:ax,y:ay});
  H.e1.x=q1.x;H.e1.y=q1.y;H.anc[1]={B:plank};springAnchorOffset(H,1);
  refreshSpringGeom(H);ensureMatter();
  try{if(H.mb)Matter.Sleeping.set(H.mb,false);}catch(e){}
  window.__T=tri;window.__P=plank;window.__H=H;
  return {ok:true};}"""

KICK = r"""(k)=>{
  var P=window.__P,H=window.__H;
  Matter.Sleeping.set(P.mb,false);
  if(k.type==='spin'){
    var rx=P.x-H.e0.x,ry=P.y-H.e0.y;
    Matter.Body.setAngularVelocity(P.mb,(P.mb.angularVelocity||0)+k.v);
    Matter.Body.setVelocity(P.mb,{x:-k.v*ry,y:k.v*rx});
  }else{
    Matter.Body.setVelocity(P.mb,{x:k.vx,y:k.vy});
  }
  return 1;}"""

SAMPLE = r"""()=>{var P=window.__P;return {thDeg:+(P.th*57.29578).toFixed(3),
  x:+P.x.toFixed(2),y:+P.y.toFixed(2)};}"""

REBUILD = r"""()=>{return 1;}"""

CASES = [
    ("A 绕销 +1.5rad/step", {"type": "spin", "v": 1.5}),
    ("B 绕销 −1.5rad/step", {"type": "spin", "v": -1.5}),
    ("C 水平冲量 +1200px/s", {"type": "lin", "vx": 20.0, "vy": 0}),
    ("D 竖直冲量 −1200px/s", {"type": "lin", "vx": 0, "vy": -20.0}),
]


def main():
    print("=" * 100)
    print("_tmp_r357_seesaw_move —— 固定三角 + 铰接板：四种激励下「动不动」")
    print("=" * 100)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        for name, k in CASES:
            r.build(FIX)
            r.tick(600)
            s0 = pg.evaluate(SAMPLE)
            pg.evaluate(KICK, k)
            mx = s0["thDeg"]
            mn = s0["thDeg"]
            dpos = 0.0
            for _ in range(12):
                r.tick(15)
                s = pg.evaluate(SAMPLE)
                mx = max(mx, s["thDeg"])
                mn = min(mn, s["thDeg"])
                dpos = max(dpos, abs((s["x"] - s0["x"], s["y"] - s0["y"])[0]),
                           abs(s["y"] - s0["y"]))
            print("  %-22s 静置 θ=%+8.3f° ⇒ θ 区间 [%+8.3f°,%+8.3f°]（行程 %6.3f°）"
                  "  位置最大偏移 %.2fpx"
                  % (name, s0["thDeg"], mn, mx, mx - mn, dpos))
        print("TMP_R357_DONE")


main()
