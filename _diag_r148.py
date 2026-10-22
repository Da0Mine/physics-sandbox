# -*- coding: utf-8 -*-
# _diag_r148.py —— ①杠杆传力矩（砸一端 ⇒ 另一端有角速度/被抬起）②恢复力矩后不抽搐
import os, sys, math
from playwright.sync_api import sync_playwright
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
with sync_playwright() as p:
    br=p.chromium.launch();pg=br.new_page(viewport={"width":1200,"height":900})
    pg.on("pageerror", lambda ex: print("  [PAGEERROR]", str(ex)[:120]))
    pg.goto("file:///"+os.path.abspath(HTML)+"" if False else "file:///"+os.path.abspath(HTML).replace("\\","/"))
    pg.wait_for_timeout(900)
    r=pg.evaluate("""()=>{
      for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
      for(var fi=freeL.length-1;fi>=0;fi--)killLetter(freeL[fi]);
      if(!grab||grab==null)grab={kind:null};PHYS_MODE='uni';
      var g=placeDevice('ground',600,1400);
      var mk=function(pts){var B=mkBoundary(pts,{shape:'poly',closed:true});Matter.Sleeping.set(B.mb,false);return B;};
      // 支点：一个固定的小方块，放在 (600,300)（杠杆中心的铰链锚在它上面）
      var pivot=mk([[580,320],[620,320],[620,340],[580,340]]);
      pivot.fixed=true;if(pivot.mb)Matter.Body.setStatic(pivot.mb,true);
      // 杠杆：长条 200×16，中心 (600,300)
      var beam=mk([[500,292],[700,292],[700,308],[500,308]]);
      window.__beam=beam;
      // 铰链：把杠杆中心锚到支点上（杠杆绕支点转）
      var hg=placeDevice('hinge',600,300);
      hg.anc=[{B:pivot},{B:beam}];springAnchorOffset(hg,0);springAnchorOffset(hg,1);
      // 重物：50 倍质量的小方块，从上方砸杠杆右端
      var w=mk([[680,80],[716,80],[716,116],[680,116]]);
      Matter.Body.setMass(w.mb,50*Math.max(0.001,beam.mb.mass));
      Matter.Body.setVelocity(w.mb,{x:0,y:900/60});
      window.__w=w;window.__hg=hg;
      return {anc:[!!hg.anc[0],!!hg.anc[1]],mBeam:+beam.mb.mass.toFixed(2),mW:+w.mb.mass.toFixed(2)};}""")
    print("跷跷板夹具:",r)
    ws=[]
    for t in range(12):
        pg.wait_for_timeout(150)
        m=pg.evaluate("""()=>{var B=window.__beam;
          var a=B.mb.angle;
          return {w:+(B.mb.angularVelocity*57.3).toFixed(1), ang:+(a*57.3).toFixed(1),
            yL:+(B.mb.position.y+Math.sin(a)*(-100)).toFixed(0),   // 左端 y
            yR:+(B.mb.position.y+Math.sin(a)*(100)).toFixed(0)};}""")
        ws.append(m)
    for i,m in enumerate(ws):
        print("  t=%.2fs  杠杆角=%s°  角速度=%s°/s  左端y=%s 右端y=%s" % (
            i*0.15,m["ang"],m["w"],m["yL"],m["yR"]))
    amin=min(x["yL"] for x in ws); amax=max(x["yL"] for x in ws)
    print("⇒ 左端 y 变化 %d→%d（幅度 %d px）⇒ %s" % (
        ws[0]["yL"],ws[-1]["yL"],abs(amax-amin),
        ("杠杆被撬动 ✓" if abs(amax-amin)>15 else "杠杆没动 ✗")))
    br.close()
print("DONE")
