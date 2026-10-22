
# -*- coding: utf-8 -*-
import math, sys
from _harness import Suite
HTML = sys.argv[1]
JS_SETUP = """()=>{
  var r=shapeArcPts(560,420,150,150,0,Math.PI/2);
  var B=mkBoundary(r.pts,{shape:"arc",closed:false,ell:r.ell});
  if(!B)return null;
  window.__ARC=B; B.vx=0;B.vy=0;B.om=0; B.fixed=true; B.editLock=true;
  if(B.mb)Matter.Body.setStatic(B.mb,true);
  var th=141.73*Math.PI/180;
  var bc=arcWorldCenter(B);
  B.th=th; if(B.mb)Matter.Body.setAngle(B.mb,th);
  var ac=arcWorldCenter(B);
  B.x+=bc.x-ac.x; B.y+=bc.y-ac.y;
  if(B.mb)Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});
  arcResample(B);
  return {x:B.x,y:B.y,a1:B.ell.a1};
}"""
JS_READ = """()=>{
  var B=window.__ARC; if(!B||B.dead)return null;
  var e=B.ell,c=Math.cos(B.th||0),s=Math.sin(B.th||0);
  return {x:B.x,y:B.y,a1:e.a1,wcx:B.x+e.lcx*c-e.lcy*s,wcy:B.x*0+e.lcx*s+e.lcy*c+B.y,
          lcx:e.lcx,lcy:e.lcy,
          finite:isFinite(B.x)&&isFinite(B.y)&&isFinite(e.a1)};
}"""
JS_STEP = """(pt)=>{
  var Ab=window.__ARC;
  var wcA=arcWorldCenter(Ab);
  arcSetAngle(Ab,1,arcParamFromWorldAng(Ab,snapAngle90(Math.atan2(pt[1]-wcA.y,pt[0]-wcA.x))));
  return 1;
}"""

with Suite(viewport=(1400,900), html=HTML) as s:
    pg=s.page; pg.goto(s.url); pg.wait_for_timeout(800)
    st=pg.evaluate(JS_SETUP)
    if st is None:
        print("SETUP_FAIL"); sys.exit(2)
    r0=pg.evaluate(JS_READ)
    tgt=r0["a1"]+math.radians(40)-r0["a1"]+0   # 目标 param 角 = a0+40°
    # a0 未读出，按初始 0..90° 的 a0=0 取
    tgt=math.radians(40)
    tw=tgt+math.radians(141.73)
    px=r0["wcx"]+math.cos(tw)*150.0
    py=r0["wcy"]+math.sin(tw)*150.0
    print("setup x=%.3f y=%.3f a1=%.3f° wc=(%.3f,%.3f)  指针=(%.2f,%.2f)"
          % (st["x"],st["y"],math.degrees(st["a1"]),r0["wcx"],r0["wcy"],px,py))
    wc0=(r0["wcx"],r0["wcy"])
    wcmax=0.0
    for k in range(24):
        pg.evaluate(JS_STEP,[px,py])
        r=pg.evaluate(JS_READ)
        d=math.hypot(r["wcx"]-wc0[0], r["wcy"]-wc0[1])
        if lambda v: isinstance(v,float) and v==v(d) and d>wcmax: wcmax=d
        if k in (0,3,7,11,15,19,23):
            print("  k=%-3d x=%16.4f y=%16.4f lc=(%14.3f,%14.3f) wc=(%10.3f,%10.3f)"
                  % (k,r["x"],r["y"],r["lcx"],r["lcy"],r["wcx"],r["wcy"]))
    print("RESULT x=%r y=%r finite=%s wc_drift=%.4f" % (r["x"],r["y"],r["finite"],wcmax))
