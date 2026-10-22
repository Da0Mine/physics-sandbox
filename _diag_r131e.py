# -*- coding: utf-8 -*-
# _diag_r131e.py —— 杆摆「越摆越低」能量审计（确定性，固定 dt 手步进）。
#   用户：「那个轻杆摆动怎么现在变成越摆越低了，不应该要能量守恒才对吗」。
#   方法：无阻尼钟摆（fixed 锚 + 摆锤，杆连），30° 释放；每帧按产品真实顺序
#         stepPhysics→stepMatter→stepSprings→stepGravity→stepField 各跑一段，
#         **每段之后**都量一次机械能 E = ½mv² + ½Iω² + mg(y_eq−y)。
#         哪个阶段每帧稳定 ↓E，能量就漏在哪。
#   注意：速度用 mb.velocity×60（产品 vx/vy 是位姿差分、被 setPosition 污染——R130e 教训）。
#   g=2600px/s²（_probe_r131_g 实测）。y_eq = 摆锤最低点的质心 y（= 初始几何算出）。
# 用法：python _diag_r131e.py [html]
import os, sys
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE=cfg.mode;
  var g=placeDevice('ground',700,1400);
  var R=55, L=cfg.len||160, th0=cfg.th0||0.5236;   // 30°
  var ap=[];for(var k=0;k<4;k++){var a=k/4*6.2832+0.7854;ap.push([600+Math.cos(a)*R*1.42,300+Math.sin(a)*R*1.42]);}
  var A=mkBoundary(ap,{shape:'poly',closed:true});
  A.fixed=true;if(A.mb)Matter.Body.setStatic(A.mb,true);
  var PX=600+L*Math.sin(th0), PY=300+R+L*Math.cos(th0);
  var pts=[],B;
  if(cfg.stroke){
    for(k=0;k<17;k++){var t=k/16;pts.push([PX-60+120*t+Math.sin(t*6.2832*2)*8,PY+12+Math.cos(t*6.2832*2)*3]);}
    B=mkBoundary(pts,{closed:false});
  }else{
    for(k=0;k<4;k++){a=k/4*6.2832+0.7854;pts.push([PX+Math.cos(a)*R*1.42,PY+R*Math.cos(th0)+Math.sin(a)*R*1.42]);}
    B=mkBoundary(pts,{shape:'poly',closed:true});
  }
  var rod=makeRod((600+PX)/2,(300+R+PY)/2);
  rodPlaceEnds(rod,600,300+R,PX,PY,true);
  rodTryAnchor(rod);
  Matter.Sleeping.set(B.mb,false);
  Matter.Sleeping.set(A.mb,false);
  window.__A=A;window.__B=B;window.__rod=rod;window.__P={x:600,y:300+R};
  // 摆锤质心到锚点的距离（能量口径用）
  var d=Math.hypot(B.x-window.__P.x,B.y-window.__P.y);
  return {ok:1,a0:!!(rod.anc[0]&&rod.anc[0].B===A),a1:!!(rod.anc[1]&&rod.anc[1].B===B),
          m:+B.mb.mass.toFixed(3),I:+B.mb.inertia.toFixed(1),Lc:+d.toFixed(1),
          yEq:+(window.__P.y+d).toFixed(1),y0:+B.y.toFixed(1),
          parts:B.mb.parts.length};
}"""

ENERGY = r"""(p)=>{
  var B=window.__B;
  var vx=B.mb.velocity.x*60, vy=B.mb.velocity.y*60, om=B.mb.angularVelocity*60;
  var ke=0.5*B.mb.mass*(vx*vx+vy*vy)+0.5*B.mb.inertia*om*om;
  var pe=B.mb.mass*2600*(p.yEq-B.y);
  return +(ke+pe).toFixed(3);
}"""

STEP_AUDIT = r"""(n)=>{
  var B=window.__B,p=window.__p;
  var acc={phys:0,matt:0,spr:0,grav:0,field:0};
  var first=null,last=null;
  for(var f=0;f<n;f++){
    var e;
    e=window.__E(); if(first==null)first=e; last=e;
    stepPhysics(1/60); e=window.__E(); acc.phys+=e-window.__Eprev; window.__Eprev=e;
    stepMatter(1/60);  e=window.__E(); acc.matt+=e-window.__Eprev; window.__Eprev=e;
    stepSprings(1/60); e=window.__E(); acc.spr +=e-window.__Eprev; window.__Eprev=e;
    stepGravity(1/60); e=window.__E(); acc.grav+=e-window.__Eprev; window.__Eprev=e;
    stepField(1/60);   e=window.__E(); acc.field+=e-window.__Eprev; window.__Eprev=e;
  }
  // 归一：每帧平均 ΔE
  return {first:+first.toFixed(2),last:+last.toFixed(2),
          per:{phys:+(acc.phys/n).toFixed(4),matt:+(acc.matt/n).toFixed(4),
               spr:+(acc.spr/n).toFixed(4),grav:+(acc.grav/n).toFixed(4),
               field:+(acc.field/n).toFixed(4)}};
}"""

WATCH = r"""()=>{
  var B=window.__B,p=window.__p;
  return {y:+B.y.toFixed(1),v:+(Math.hypot(B.mb.velocity.x,B.mb.velocity.y)*60).toFixed(0),
          om:+(B.mb.angularVelocity*60).toFixed(2),E:+window.__E().toFixed(1),
          sleep:!!B.mb.isSleeping};
}"""

def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1400, "height": 1000})
        pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
        pg.wait_for_timeout(700)
        for mode in ("uni", "high"):
            for stroke in (False, True):
                cfg = {"mode": mode, "stroke": stroke, "len": 160, "th0": 0.5236}
                r = pg.evaluate(SETUP, cfg)
                tag = "%s/%s" % (mode, ("墨迹" if stroke else "方块"))
                if not (r.get("a0") and r.get("a1")):
                    print("%-12s 锚定失败 %s" % (tag, r)); continue
                # 注入能量函数与状态
                pg.evaluate("""(p)=>{window.__p=p;
                  window.__E=function(){var B=window.__B;
                    var vx=B.mb.velocity.x*60,vy=B.mb.velocity.y*60,om=B.mb.angularVelocity*60;
                    return 0.5*B.mb.mass*(vx*vx+vy*vy)+0.5*B.mb.inertia*om*om
                           +B.mb.mass*2600*(p.yEq-B.y);};
                  window.__Eprev=window.__E();}""", {"yEq": r["yEq"]})
                print("== %s  m=%s I=%s Lc=%s yEq=%s y0=%s" %
                      (tag, r["m"], r["I"], r["Lc"], r["yEq"], r["y0"]))
                # 每秒量一次振幅（ymin）与能量，共 8s；最后跑 300 帧审计
                for sec in range(8):
                    pg.evaluate("""()=>{window.__ymin=1e9;window.__cb=function(){
                      var y=window.__B.y;if(y<window.__ymin)window.__ymin=y;} }""", {})
                    # 逐帧步进并在每帧末记录 ymin（用 evaluate 循环，60 帧/秒）
                    ymin = pg.evaluate("""(frames)=>{var ymin=1e9;
                      for(var f=0;f<frames;f++){
                        stepPhysics(1/60);stepMatter(1/60);stepSprings(1/60);stepGravity(1/60);stepField(1/60);
                        var y=window.__B.y;if(y<ymin)ymin=y;}
                      window.__Eprev=window.__E();
                      return +ymin.toFixed(1);}""", 60)
                    w = pg.evaluate(WATCH, {})
                    print("   t+%ds  ymin=%6.1f  v=%5s  ω=%6s  E=%9s  sleep=%s"
                          % (sec + 1, ymin, w["v"], w["om"], w["E"], w["sleep"]))
                audit = pg.evaluate(STEP_AUDIT, 300)
                print("   能量审计（300 帧平均每帧 ΔE）：", audit)
        br.close()
    print("DONE")

main()
