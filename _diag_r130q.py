# -*- coding: utf-8 -*-
# _diag_r130q.py —— R130e 速度继承探针：wrap Matter.Body.setVelocity/setPosition，
# 看 drag 期对被吊端 B 的真实写入（_inherit 是否执行、写了多大速度）。
# 用法：python _diag_r130q.py [html路径]
import os, sys
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var g=placeDevice('ground',700,900);
  var ap=[];for(var k=0;k<48;k++){var a=k/48*6.2832;ap.push([600+Math.cos(a)*45,250+Math.sin(a)*45]);}
  var A=mkBoundary(ap,{shape:'circle',rad:45,closed:true});
  var bp=[];for(k=0;k<48;k++){a=k/48*6.2832;bp.push([600+Math.cos(a)*45,450+Math.sin(a)*45]);}
  var B=mkBoundary(bp,{shape:'circle',rad:45,closed:true});
  var rod=makeRod(600,350);
  rodPlaceEnds(rod,600,295,600,405,true);
  rodTryAnchor(rod);
  Matter.Sleeping.set(A.mb,false);Matter.Sleeping.set(B.mb,false);
  window.__A=A;window.__B=B;window.__rod=rod;
  // wrap：按 mb 映射回产品体 id，计数
  window._svRaw=Matter.Body.setVelocity;window._spRaw=Matter.Body.setPosition;
  window.__SV={n:0,byB:0,byA:0,lastB:null};
  window.__SP={n:0,byB:0,byA:0};
  Matter.Body.setVelocity=function(bd,v){
    var n=window.__SV;n.n++;
    if(bd===window.__A.mb){n.byA++;n.lastA={vx:+(v.x*60).toFixed(0),vy:+(v.y*60).toFixed(0)};}
    if(bd===window.__B.mb){n.byB++;
      n.lastB={vx:+(v.x*60).toFixed(0),vy:+(v.y*60).toFixed(0)};
      // 轨迹环形记录：prev=调用前 mb 速度、wrote=写入总速度（wrote-prev=本次新增 ivx）
      n.trj=n.trj||[];
      if(n.trj.length<200)n.trj.push({prev:+(bd.velocity.x*60).toFixed(1),wrote:+(v.x*60).toFixed(1),
        px:+bd.position.x.toFixed(1),acc:(window.__rod&&window.__rod._rodL)?+(function(){var r=window.__rod,p0=springAnchoredWorld(r,0),p1=springAnchoredWorld(r,1);return (Math.hypot(p1.x-p0.x,p1.y-p0.y)-r._rodL).toFixed(2);})():0});}
    return window._svRaw(bd,v);};
  Matter.Body.setPosition=function(bd,p,uv){
    var n=window.__SP;n.n++;
    if(bd===window.__A.mb)n.byA++;
    if(bd===window.__B.mb)n.byB++;
    return window._spRaw(bd,p,uv);};
  return {ok:1,len:rod.len};
}"""

WATCH = r"""()=>{
  var A=window.__A,B=window.__B;
  return {off:+(B.x-A.x).toFixed(1),
    vmB:+(B.mb?Math.hypot(B.mb.velocity.x,B.mb.velocity.y)*60:0).toFixed(0),
    vmA:+(A.mb?Math.hypot(A.mb.velocity.x,A.mb.velocity.y)*60:0).toFixed(0),
    sv:window.__SV,sp:window.__SP};
}"""

def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1400, "height": 900})
        pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
        pg.wait_for_timeout(700)
        print("setup:", pg.evaluate(SETUP, {}))
        pg.wait_for_timeout(300)
        ax, ay = pg.evaluate("""()=>[window.__A.x, window.__A.y]""")
        gx, gy = ax, ay - 45
        pg.mouse.move(gx, gy); pg.wait_for_timeout(120)
        pg.mouse.down(); pg.wait_for_timeout(150)
        for i in range(8):
            pg.mouse.move(gx, gy - i*10); pg.wait_for_timeout(30)
        gy -= 70; pg.wait_for_timeout(400)
        print("hang     ", pg.evaluate(WATCH, {}))
        pg.evaluate("""()=>{window.__SV={n:0,byB:0,byA:0,lastB:null,lastA:null};window.__SP={n:0,byB:0,byA:0};}""")
        for i in range(1, 31):
            pg.mouse.move(gx - i*10, gy); pg.wait_for_timeout(20)
            if i % 10 == 0: print("drag+%3d  "%(i*10), pg.evaluate(WATCH, {}))
        trj = pg.evaluate("""()=>window.__SV.trj||[]""", {})
        print("B setVelocity 轨迹（prev=调用前 vx, wrote=写入 vx, px=B.x, acc=杆误差）:")
        for t in trj[::10]:
            print("  ", t)
        print("trj len=%d" % len(trj))
        pg.mouse.up()
        pg.wait_for_timeout(300)
        print("rel+300  ", pg.evaluate(WATCH, {}))
        br.close()
    print("DONE (%s)" % HTML)

main()
