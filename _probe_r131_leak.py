# -*- coding: utf-8 -*-
# _probe_r131_leak.py —— 漏能归因：stepMatter 内部到底谁在吃能量。
#   _diag_r131e 实证：摆锤机械能每帧 −392（方块）/−24.9（墨迹），全部记在 stepMatter 段，
#   其余阶段为 0。stepMatter 内部每帧有 4 个 240Hz 子步：Engine.update ×4 + 杆约束
#   rodSyncAnchors（经 rodIntegrate）。分别包装记 ΔE(摆锤) ⇒ 归因到具体调用。
# 用法：python _probe_r131_leak.py [html]
import os, sys
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var g=placeDevice('ground',700,1400);
  var R=55, L=160, th0=0.5236;
  var ap=[];for(var k=0;k<4;k++){var a=k/4*6.2832+0.7854;ap.push([600+Math.cos(a)*R*1.42,300+Math.sin(a)*R*1.42]);}
  var A=mkBoundary(ap,{shape:'poly',closed:true});
  A.fixed=true;if(A.mb)Matter.Body.setStatic(A.mb,true);
  var PX=600+L*Math.sin(th0), PY=300+R+L*Math.cos(th0);
  var pts=[];for(k=0;k<4;k++){a=k/4*6.2832+0.7854;pts.push([PX+Math.cos(a)*R*1.42,PY+R*Math.cos(th0)+Math.sin(a)*R*1.42]);}
  var B=mkBoundary(pts,{shape:'poly',closed:true});
  var rod=makeRod((600+PX)/2,(300+R+PY)/2);
  rodPlaceEnds(rod,600,300+R,PX,PY,true);
  rodTryAnchor(rod);
  Matter.Sleeping.set(B.mb,false);
  window.__A=A;window.__B=B;window.__rod=rod;
  var d=Math.hypot(B.x-600,B.y-(300+R));
  window.__yEq=(300+R)+d;
  window.__E=function(){var b=B;
    var vx=b.mb.velocity.x*60,vy=b.mb.velocity.y*60,om=b.mb.angularVelocity*60;
    return 0.5*b.mb.mass*(vx*vx+vy*vy)+0.5*b.mb.inertia*om*om
           +b.mb.mass*2600*(window.__yEq-b.y);};
  return {ok:1,m:+B.mb.mass.toFixed(2),yEq:+window.__yEq.toFixed(1)};
}"""

RUN = r"""(frames)=>{
  var B=window.__B,E=window.__E;
  var acc={engine:0,sync:0,nEngine:0,nSync:0};
  var origUpd=Matter.Engine.update;
  Matter.Engine.update=function(){
    var e0=E(); var r=origUpd.apply(this,arguments); var e1=E();
    acc.engine+=e1-e0; acc.nEngine++;
    return r;};
  var origSync=rodSyncAnchors;
  rodSyncAnchors=function(){
    var e0=E(); var r=origSync.apply(this,arguments); var e1=E();
    acc.sync+=e1-e0; acc.nSync++;
    return r;};
  for(var f=0;f<frames;f++){
    stepPhysics(1/60);stepMatter(1/60);stepSprings(1/60);stepGravity(1/60);stepField(1/60);
  }
  Matter.Engine.update=origUpd; rodSyncAnchors=origSync;
  return {engine:+acc.engine.toFixed(1),nEngine:acc.nEngine,
          sync:+acc.sync.toFixed(1),nSync:acc.nSync,
          Eend:+E().toFixed(1)};
}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1400, "height": 1000})
    pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
    pg.wait_for_timeout(700)
    r = pg.evaluate(SETUP, {})
    print("setup:", r)
    d = pg.evaluate(RUN, 300)
    print("300 帧：Engine.update 合计 ΔE=%s（调用 %d 次）" % (d["engine"], d["nEngine"]))
    print("        rodSyncAnchors 合计 ΔE=%s（调用 %d 次）" % (d["sync"], d["nSync"]))
    print("        末能量 E=%s" % d["Eend"])
    br.close()
print("DONE")
