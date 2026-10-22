# -*- coding: utf-8 -*-
# _diag_r131n.py —— 高中杆连球「飞」的逐帧审计：分离「物理位移」与「位置相位强搬量」。
#   每帧记录球的 position/velocity：
#     · vExpect = 上帧末速度（px/帧）⇒ 物理预期位移
#     · teleport = |Δpos − vExpect| = 位置相位/约束的**非物理瞬移量**（强搬）
#     · E = ½mv² + mgy（判断是否注能）
import os, sys
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(!grab||grab==null)grab={kind:null};
  PHYS_MODE=(window.__MODE||'uni');
  var g=placeDevice('ground',700,1400);
  var p0=[];for(var k=0;k<4;k++){var a=k/4*6.2832+0.7854;p0.push([610+Math.cos(a)*60,200+Math.sin(a)*40]);}
  var A=mkBoundary(p0,{shape:'poly',closed:true});A.fixed=true;if(A.mb)Matter.Body.setStatic(A.mb,true);
  var bp=[];for(k=0;k<32;k++){a=k/32*6.2832;bp.push([610+Math.cos(a)*28,500+Math.sin(a)*28]);}
  var ball=mkBoundary(bp,{shape:'circle',rad:28,closed:true});
  Matter.Sleeping.set(ball.mb,false);
  var rod=makeRod(610,350);
  rodPlaceEnds(rod,610,240,610,472,true);
  rodTryAnchor(rod);
  window.__ball=ball;window.__rod=rod;
  // 给球一个侧向初速，让它摆起来（观察振幅/能量演变）
  Matter.Body.setVelocity(ball.mb,{x:6,y:0});
  return {a0:!!(rod.anc[0]&&rod.anc[0].B===A),a1:!!(rod.anc[1]&&rod.anc[1].B===ball),
          len:+rod.len.toFixed(1)};
}"""

STEP = r"""()=>{
  var b=window.__ball,mb=b.mb;
  var p0={x:mb.position.x,y:mb.position.y},v0={x:mb.velocity.x,y:mb.velocity.y};
  stepPhysics(1/60);stepMatter(1/60);stepSprings(1/60);stepGravity(1/60);stepField(1/60);
  var p1={x:mb.position.x,y:mb.position.y},v1={x:mb.velocity.x,y:mb.velocity.y};
  var dx=p1.x-p0.x,dy=p1.y-p0.y;
  var tele=Math.hypot(dx-v0.x,dy-v0.y);            // 非物理瞬移量（px/帧）
  var m=mb.mass||1,G=GRAV||0;
  var E=0.5*m*(v1.x*v1.x+v1.y*v_y(v1))*3600;        // 占位（下面重算）
  E=0.5*m*((v1.x*60)*(v1.x*60)+(v1.y*60)*(v1.y*60))+m*G*(-p1.y);
  return {x:+p1.x.toFixed(1),y:+p1.y.toFixed(1),v:+(Math.hypot(v1.x,v1.y)*60).toFixed(0),
          tele:+tele.toFixed(2),E:+E.toFixed(0)};
}"""

def main():
    mode = sys.argv[2] if len(sys.argv) > 2 else "high"
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1400, "height": 1000})
        pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
        pg.wait_for_timeout(700)
        pg.evaluate("(m)=>{window.__MODE=m; window.v_y=function(v){return v.y;};}", mode)
        r = pg.evaluate(SETUP, {})
        print("=== %s setup: %s ===" % (mode, r))
        tmax = 0; emax = 0; rows = []
        for f in range(90):
            m = pg.evaluate(STEP, {})
            if m["tele"] > tmax: tmax = m["tele"]
            if m["E"] > emax: emax = m["E"]
            if f % 15 == 0:
                rows.append(m)
        for m in rows:
            print("   x=%7.1f y=%7.1f v=%5d tele=%6.2f E=%d" % (m["x"], m["y"], m["v"], m["tele"], m["E"]))
        print("   峰值瞬移量=%s px/帧   峰值能量=%s" % (tmax, emax))
        br.close()
    print("DONE")

main()
