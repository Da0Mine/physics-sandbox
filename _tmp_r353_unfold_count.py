# -*- coding: utf-8 -*-
"""_tmp_r353_unfold_count.py —— 给 hingeContactUnfold / hingeFoldLimit / conPull 装计数器，
量「抽搐帧里到底是哪一级在每帧写宿主的位姿」。只读产品（打桩只在页面内、缓存原函数）。

假设：`hingeContactUnfold` 每次成功都会 `Matter.Body.rotate` 宿主 —— **只改 angle/position、
不改 angularVelocity** ⇒ 位置/角度被写在速度通道之外 ⇒ 速度不被投影 ⇒ 逐帧注能 ⇒ 自维持极限环。
如果录制里那种「ω 恒定但 θ 以 8× 速率线性推进」的签名在本夹具里复现，就证同源。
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
  var gY=groundY, ax=700, ay=gY-96;
  var tri=mkBoundary([[ax,ay],[ax+66,gY-6],[ax-66,gY-6]],{shape:'poly',closed:true});
  tri.fixed=true;try{Matter.Body.setStatic(tri.mb,true);}catch(e){}
  Matter.Sleeping.set(tri.mb,false);Matter.Body.setAngle(tri.mb,0);tri.th=0;
  var L=420,T=26,cx=ax+88,cy=ay-13;
  var plank=mkBoundary([[cx-L/2,cy-T/2],[cx+L/2,cy-T/2],[cx+L/2,cy+T/2],[cx-L/2,cy+T/2]],
                       {shape:'poly',closed:true});
  plank.th=0;Matter.Body.setAngle(plank.mb,0);Matter.Sleeping.set(plank.mb,false);
  var H=makeHinge(ax,ay);
  H.anc[0]={B:tri};springAnchorOffset(H,0);
  H.anc[1]={B:plank};springAnchorOffset(H,1);
  refreshSpringGeom(H);ensureMatter();
  try{if(H.mb)Matter.Sleeping.set(H.mb,false);}catch(e){}
  window.__T=tri;window.__P=plank;window.__H=H;
  /* ---- 装计数器 ---- */
  window.__cnt={uf:0,ufSum:0,fold:0,foldSum:0,pull:0,proj:0,fr:0,rows:[]};
  var oU=window.hingeContactUnfold,oF=window.hingeFoldLimit,
      oP=window.conPull,oJ=window.conProj;
  window.__origU=oU;window.__origF=oF;window.__origP=oP;window.__origJ=oJ;
  window.hingeContactUnfold=function(){var r=oU.apply(null,arguments);
    if(r>0){window.__cnt.uf++;window.__cnt.ufSum+=r;}return r;};
  window.hingeFoldLimit=function(){var r=oF.apply(null,arguments);
    if(r>0){window.__cnt.fold++;window.__cnt.foldSum+=r;}return r;};
  window.conPull=function(){window.__cnt.pull++;return oP.apply(null,arguments);};
  window.conProj=function(){window.__cnt.proj++;return oJ.apply(null,arguments);};
  return {ok:true,gY:gY};}"""

SAMPLE = r"""()=>{
  var P=window.__P,H=window.__H,c=window.__cnt;
  var dep=0;try{var q=Matter.Collision.collides(P.mb,window.__T.mb);
    if(q&&q.collided)dep=+(q.depth||0).toFixed(2);}catch(e){}
  return {mode:PHYS_MODE,thDeg:+(P.th*57.29578).toFixed(3),x:+P.x.toFixed(2),y:+P.y.toFixed(2),
          w:+((P.mb.angularVelocity||0)*60).toFixed(4),
          vx:+((P.mb.velocity.x||0)*60).toFixed(2),vy:+((P.mb.velocity.y||0)*60).toFixed(2),
          dep:dep,uf:c.uf,fold:c.fold,
          pinErr:+Math.hypot(H.e0.x-H.e1.x,H.e0.y-H.e1.y).toFixed(3),con:!!H._hcon};}"""

SWITCH = r"""()=>{var b=document.querySelector('.sbtn[data-mode="high"]');
  if(!b)return {err:'no btn'};b.click();return {mode:PHYS_MODE};}"""

ZERO = r"""()=>{window.__cnt.uf=0;window.__cnt.fold=0;return 1;}"""


def main():
    print("=" * 118)
    print("_tmp_r353_unfold_count —— 逐帧：θ / ω / 互埋深度 / unfold 触发次数 / fold 触发次数")
    print("=" * 118)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        print("[setup] %s" % r.build(FIX))
        print("\n--- uni 静置 120 帧 ---")
        for k in range(8):
            pg.evaluate(ZERO)
            r.tick(15)
            s = pg.evaluate(SAMPLE)
            print("  t=%4.2fs th=%+8.3f° pos=(%8.2f,%8.2f) ω=%+8.4f v=(%+8.2f,%+8.2f) dep=%6.2f "
                  "uf=%2d fold=%2d pinErr=%5.2f con=%s"
                  % ((k + 1) * 0.25, s["thDeg"], s["x"], s["y"], s["w"], s["vx"], s["vy"],
                     s["dep"], s["uf"], s["fold"], s["pinErr"], s["con"]))
        print("\n--- 切高中 ---  %s" % pg.evaluate(SWITCH))
        print("\n--- high：逐帧（40 帧）---")
        for k in range(40):
            pg.evaluate(ZERO)
            r.tick(1)
            s = pg.evaluate(SAMPLE)
            print("  f%-3d th=%+8.3f° pos=(%8.2f,%8.2f) ω=%+8.4f v=(%+8.2f,%+8.2f) dep=%6.2f "
                  "uf=%2d fold=%2d pinErr=%5.2f"
                  % (k + 1, s["thDeg"], s["x"], s["y"], s["w"], s["vx"], s["vy"],
                     s["dep"], s["uf"], s["fold"], s["pinErr"]))
        print("\n--- high 再静置：每 15 帧 ---")
        for k in range(12):
            pg.evaluate(ZERO)
            r.tick(15)
            s = pg.evaluate(SAMPLE)
            print("  t=%4.2fs th=%+8.3f° pos=(%8.2f,%8.2f) ω=%+8.4f v=(%+8.2f,%+8.2f) dep=%6.2f "
                  "uf=%2d fold=%2d" % (5.0 + (k + 1) * 0.25, s["thDeg"], s["x"], s["y"], s["w"],
                                       s["vx"], s["vy"], s["dep"], s["uf"], s["fold"]))
        print("\nTMP_R353_DONE")


main()
