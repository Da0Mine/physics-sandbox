# -*- coding: utf-8 -*-
# _probe_r131_g.py —— 实测重力加速度（px/s²），用来判断「摆锤爬过顶」在物理上是否可能。
#   若 g≈1000 px/s²：L=200 摆锤要过顶需 v≈894px/s ⇒ kick400/600 过顶=非物理（泵）；
#   若 g≈200 px/s²：过顶只需 v≈400px/s ⇒ kick400 过顶=物理正常。
# 用法：python _probe_r131_g.py [html]
import os, sys
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

JS = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  var pts=[];for(var k=0;k<4;k++){var a=k/4*6.2832+0.7854;pts.push([600+Math.cos(a)*40,200+Math.sin(a)*40]);}
  var B=mkBoundary(pts,{shape:'poly',closed:true});
  Matter.Sleeping.set(B.mb,false);
  var out=[];
  for(var f=0;f<60;f++){stepMatter(1/60);
    if((f+1)%20===0)out.push(+(B.mb.velocity.y*60).toFixed(1));}
  return {v:out, air:B.mb.frictionAir,
          g:(MW&&MW.engine&&MW.engine.gravity)?{x:MW.engine.gravity.x,y:MW.engine.gravity.y,s:MW.engine.gravity.scale}:null};
}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1400, "height": 1000})
    pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
    pg.wait_for_timeout(600)
    r = pg.evaluate(JS, {})
    print("落体速度(px/s) 每 20 帧:", r["v"])
    if len(r["v"]) >= 2:
        print("⇒ 由 20→40 帧推算 g ≈ %.0f px/s²" % ((r["v"][1] - r["v"][0]) / (20 / 60.0)))
    print("frictionAir =", r["air"], " gravity =", r["g"])
    br.close()
print("DONE")
