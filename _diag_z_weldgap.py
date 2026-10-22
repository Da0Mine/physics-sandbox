# -*- coding: utf-8 -*-
"""_diag_z_weldgap.py —— 锁定窗内逐帧追踪：销（e0→e1）是在哪一步被撑开的。

做法：把 `hingeWeldSolve` 包一层（保存原函数，前后各量一次 d0），并记录
`ea`（相对角误差）、位置误差 `e`、以及 `springSyncEnds` 之后的值。
★这是"探针不改产品行为"的最小侵入：只包一层量测，逻辑仍走原函数。
"""
import sys

from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""(SPIN)=>{
  clearAll(); TIME_SCALE=1; GRAV=0;
  var hw=40, hh=30, PX=540, PY=300;
  function box(cx,cy){
    var b=mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                     {closed:true,shape:'poly'});
    b.x=cx;b.y=cy;
    if(b.mb){Matter.Body.setPosition(b.mb,{x:cx,y:cy});Matter.Body.setAngle(b.mb,0);
             Matter.Body.setVelocity(b.mb,{x:0,y:0});Matter.Body.setAngularVelocity(b.mb,0);
             Matter.Sleeping.set(b.mb,false);}
    b.th=0;b.vx=0;b.vy=0;return b;
  }
  var A=box(PX-hw,PY), Bb=box(PX+hw,PY);
  var h=makeHinge(PX,PY);
  h.anc[0]={B:A};h.anc[1]={B:Bb};
  springAnchorOffset(h,0);springAnchorOffset(h,1);springSyncEnds(h);
  h.param=h.param||{};h.param.hfix=1;h._hFold0=null;h._weld=null;
  window.__G={h:h,A:A,B:Bb,log:[],n:0};
  Matter.Body.setAngularVelocity(A.mb,SPIN);
  Matter.Sleeping.set(A.mb,false);Matter.Sleeping.set(Bb.mb,false);
  /* 包一层量测 */
  var orig=hingeWeldSolve;
  window.hingeWeldSolve=function(B,h0,h1){
    var G=window.__G; if(G.n>600)return orig(B,h0,h1);
    G.n++;
    var d0=Math.hypot(B.e1.x-B.e0.x,B.e1.y-B.e0.y);
    var a=h0.mb,b=h1.mb;
    var ea=(b.angle||0)-(a.angle||0)-((B._weld&&B._weld.dth)||0);
    ea=((ea+Math.PI*3)%(Math.PI*2))-Math.PI;
    orig(B,h0,h1);
    var d1=Math.hypot(B.e1.x-B.e0.x,B.e1.y-B.e0.y);
    if(G.log.length<40||G.n%20===0)G.log.push({n:G.n,d0:+d0.toFixed(2),d1:+d1.toFixed(2),
      ea:+(ea*180/Math.PI).toFixed(2), weld:!!B._weld,
      lp:+(Math.hypot(b.position.x-a.position.x,b.position.y-a.position.y)).toFixed(2)});
  };
  return {ok:true};
}"""


SPINV=float(sys.argv[2]) if len(sys.argv)>2 else 5/60
s = Suite(viewport=(1400, 900))
with s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(500)
    pg.evaluate(SETUP, SPINV)
    pg.wait_for_timeout(1200)
    log = pg.evaluate("()=>window.__G.log")
    print("  n   d0(进)  d1(出)   ea°     两心距   weld")
    for r in log:
        print("  %3d  %7.2f %7.2f  %7.2f  %7.2f  %s"
              % (r["n"], r["d0"], r["d1"], r["ea"], r["lp"], r["weld"]))
    mx = max(r["d1"] for r in log)
    print("\n出口 d0 最大值 = %.2f" % mx)
    print("PAGEERRORS:", s.pageerrors[:3])
