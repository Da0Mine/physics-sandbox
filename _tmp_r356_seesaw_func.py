# -*- coding: utf-8 -*-
"""_tmp_r356_seesaw_func.py —— 功能验证：固定三角的跷跷板「能不能弹起来并收住」。

用户原话：「如果把三角形固定后，整体不抽搐，那就可以弹起来了」。
所以判据是**行为**：给板一个角速度冲量后，
  ① 它要真的摆起来（θ 幅度够大）；② 幅度要**衰减**（不是自维持极限环）；③ 销残差全程小；
  ④ 销处两宿主互埋全程小（不许靠"互埋"顶住）。

对照臂：改前备份 `backups/index_2026-10-02_R132-9o_pre.html`。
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
  window.__c={fold:0,pull:0,proj:0,uf:0};
  if(!window.__wrapped){window.__wrapped=1;
    var oF=window.hingeFoldLimit,oP=window.conPull,oJ=window.conProj,oU=window.hingeContactUnfold;
    window.__of=oF;window.__op=oP;window.__oj=oJ;window.__ou=oU;
    window.hingeFoldLimit=function(){var a=arguments,r=oF.apply(null,a);
      if(r>0||r===true)window.__c.fold++;return r;};
    window.conPull=function(){window.__c.pull++;return oP.apply(null,arguments);};
    window.conProj=function(){window.__c.proj++;return oJ.apply(null,arguments);};
    window.hingeContactUnfold=function(){var r=oU.apply(null,arguments);
      if(r>0)window.__c.uf++;return r;};}
  return {ok:true,gY:gY};}"""

# 静置到稳态后给一个**绕销**的角速度冲量（只给绕质心的自转会被销约束整帧吃掉）
KICK = r"""(v)=>{
  var P=window.__P,H=window.__H;
  Matter.Sleeping.set(P.mb,false);
  var rx=P.x-H.e0.x, ry=P.y-H.e0.y;
  Matter.Body.setAngularVelocity(P.mb,(P.mb.angularVelocity||0)+v);
  Matter.Body.setVelocity(P.mb,{x:-v*ry,y:v*rx});   /* 与绕销转动自洽的质心速度 */
  P.om=v;
  return {w:+((P.mb.angularVelocity||0)*60).toFixed(3),
          vpx:+((P.mb.velocity.x)*60).toFixed(2),vpy:+((P.mb.velocity.y)*60).toFixed(2)};}"""

SAMPLE = r"""()=>{
  var P=window.__P,H=window.__H,T=window.__T,c=window.__c;
  var px=(H.e0.x+H.e1.x)/2,py=(H.e0.y+H.e1.y)/2;
  var f=Math.atan2(P.y-py,P.x-px)-Math.atan2(T.y-py,T.x-px);
  return {thDeg:+(P.th*57.29578).toFixed(3),x:+P.x.toFixed(2),y:+P.y.toFixed(2),
          dep:+hingePairDepth(T.mb,P.mb).toFixed(3),
          pinErr:+Math.hypot(H.e0.x-H.e1.x,H.e0.y-H.e1.y).toFixed(3),
          foldDeg:+(f*57.29578).toFixed(3),
          fold0Deg:(H._hFold0==null?null:+(H._hFold0*57.29578).toFixed(3)),
          nFold:c.fold,nPull:c.pull,nProj:c.proj,nUf:c.uf,sl:P.mb.isSleeping?1:0};}"""


def main():
    print("=" * 100)
    print("_tmp_r356_seesaw_func —— 固定三角 + 铰接板：给冲量后「摆起来 → 收住」？")
    print("=" * 100)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        print("[setup] %s" % r.build(FIX))
        r.tick(600)                       # 静置 10s 到稳态
        s0 = pg.evaluate(SAMPLE)
        print("  静置后：θ=%+.3f°  互埋=%.3fpx  销残差=%.3fpx" % (s0["thDeg"], s0["dep"], s0["pinErr"]))
        print("  冲量：%s" % pg.evaluate(KICK, 1.5))
        peak = s0["thDeg"]
        series = []
        for k in range(40):               # 每段 15 帧，共 10s
            r.tick(15)
            s = pg.evaluate(SAMPLE)
            series.append(s)
            peak = max(peak, s["thDeg"]) if s["thDeg"] > s0["thDeg"] else min(peak, s["thDeg"])
            print("   t=%4.2fs θ=%+8.3f° pos=(%7.2f,%7.2f) 互埋=%5.3f 销=%5.3f "
                  "fold=%+7.3f(f0=%s) nFold=%d nPull=%d nProj=%d nUf=%d sl=%d"
                  % ((k + 1) * 0.25, s["thDeg"], s["x"], s["y"], s["dep"], s["pinErr"],
                     s["foldDeg"], s["fold0Deg"], s["nFold"], s["nPull"], s["nProj"],
                     s["nUf"], s["sl"]))
        f = series[-1]
        early = series[:8]
        late = series[-8:]
        ampE = max(x["thDeg"] for x in early) - min(x["thDeg"] for x in early)
        ampL = max(x["thDeg"] for x in late) - min(x["thDeg"] for x in late)
        swing = max(abs(x["thDeg"] - s0["thDeg"]) for x in series)
        depmax = max(x["dep"] for x in series)
        pinmax = max(x["pinErr"] for x in series)
        print("-" * 100)
        print("  摆动幅度（相对静置位）峰值 = %.3f°" % swing)
        print("  前 2s 幅度 = %.3f°  末 2s 幅度 = %.3f°  （衰减比 %.2f）" % (ampE, ampL, (ampL / ampE) if ampE else 0))
        print("  全程最大互埋 = %.3fpx   全程最大销残差 = %.3fpx" % (depmax, pinmax))
        ok = swing > 0.5 and ampL < 0.5 and depmax < 0.5 and pinmax < 1.0
        print("  判定：摆得起来(>0.5°) 且 收得住(末 2s <0.5°) 且 互埋与销残差都小 ⇒ %s" % ok)
        print("R356_ALL_OK: %s" % ok)
        print("TMP_R356_DONE")


main()
