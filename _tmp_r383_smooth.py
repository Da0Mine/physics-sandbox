# -*- coding: utf-8 -*-
"""_tmp_r383_smooth.py —— ① 电荷白名单（矩形/圆/三角 可，手绘笔画不可）② 场中运动是否平滑。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center
from _rig import Rig

FIX = r"""(kind)=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var T,sh=kind;
  if(sh==='stroke'){T=mkBoundary([[420,300],[560,430],[700,300]],{shape:'poly',closed:false});}
  else if(sh==='handrect'){/* ★录屏里那个物体：46×39 的**画笔画出来的闭合方框**，wshape=undefined */
    var hx=408.8,hy=579.2;
    T=mkBoundary([[hx-23,hy-19.5],[hx+23,hy-19.5],[hx+23,hy+19.5],[hx-23,hy+19.5],[hx-23,hy+19.5]],
                 {shape:'poly',closed:true});}
  else if(sh==='handcircle'){var q=[];for(var a=0;a<20;a++){var th=a/20*6.2832;
    q.push([560+40*Math.cos(th),390+40*Math.sin(th)]);}
    T=mkBoundary(q,{shape:'poly',closed:true});}
  else if(sh==='handstar'){T=mkBoundary([[560,340],[580,390],[630,395],[590,425],[605,475],
    [560,445],[515,475],[530,425],[490,395],[540,390]],{shape:'poly',closed:true});}
  else if(sh==='circle'){T=mkBoundary(shapeOutline('circle',500,330,620,450).pts,{shape:'circle',rad:60,closed:true});}
  else if(sh==='tri'){T=mkBoundary(shapeOutline('tri',460,330,660,330,560,460).pts,{shape:'tri',closed:true});}
  else if(sh==='ring'){T=mkBoundary(shapeOutline('ring',480,320,640,470).pts,{shape:'ring',closed:true});}
  else{T=mkBoundary([[500,330],[700,330],[700,450],[500,450]],{shape:'rect',closed:true});}
  if(T.mb)Matter.Sleeping.set(T.mb,false);
  window.__T=T;
  return {ok:1,wshape:T.wshape,kind:T.kind,cx:+T.x.toFixed(1),cy:+T.y.toFixed(1)};}"""

ST = r"""()=>{var T=window.__T;
  return {charge:(T.charge!==undefined)?T.charge:'undef',
          nBodies:bodies.length,
          kinds:bodies.map(function(b){return b.kind;}).join(',')};}"""

def drop_q(pg, r, pt):
    c = dock_center(pg, "q")
    pg.mouse.move(c[0],c[1]); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(60)
    pg.mouse.move((c[0]+pt[0])/2,(c[1]+pt[1])/2,steps=12)
    pg.mouse.move(pt[0],pt[1],steps=12); pg.wait_for_timeout(90)
    pg.mouse.up(); pg.wait_for_timeout(240); r.tick(12)
    return pg.evaluate(ST)

with Rig(html=sys.argv[1] if len(sys.argv)>1 else "index.html", viewport=(1400,900)) as r:
    pg = r.page
    print("="*94); print("① 电荷白名单"); print("="*94)
    for k in ("rect","circle","tri","ring","stroke","handrect","handcircle","handstar"):
        info = r.build(FIX, k)
        st = drop_q(pg, r, [info["cx"], info["cy"]])
        ok = st["charge"] != "undef"
        print("  %-7s wshape=%-7s ⇒ charge=%-6s 物体=[%s]  ⇒ %s"
              % (k, str(info.get("wshape")), st["charge"], st["kinds"],
                 "可赋电荷 ✔" if ok else "不可赋（走场源体兜底）"))

    print("\n"+"="*94); print("② 充电矩形在 E 场里的平滑度（逐帧 vx）"); print("="*94)
    info = r.build(FIX, "rect")
    pg.evaluate("()=>{window.__T.charge=3;window.__T.qsign=1;return 1;}")
    pg.evaluate("()=>{spawnField('E',window.__T.x+120,window.__T.y,0,0);return 1;}")
    r.tick(10)
    vx=[]
    for k in range(10):
        r.tick(1)
        vx.append(pg.evaluate("()=>+window.__T.vx.toFixed(1)"))
    print("  vx 序列:", vx)
    d=[round(vx[i+1]-vx[i],1) for i in range(len(vx)-1)]
    print("  逐帧增量:", d)
    inc=[x for x in d if x>0]; dec=[x for x in d if x<-0.5]
    print("  末位置 x=%.1f（墙在 %d，未撞墙则位移应单调）"
          % (pg.evaluate("()=>window.__T.x"), pg.evaluate("()=>window.W-20")))
    print("  正增量 %d 个 / 负增量 %d 个 ⇒ %s"
          % (len(inc), len(dec),
             "单调加速 ✔ 不卡" if len(dec)==0 else "**有锯齿（卡）** ✘"))
    print("TMP_R383_DONE")
