# -*- coding: utf-8 -*-
# _diag_r171.py —— 统一吸附候选与"渐进拉"：杆(中点/角/质心) 与 铰链(只角)
import os, sys
from playwright.sync_api import sync_playwright
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
with sync_playwright() as p:
    br=p.chromium.launch();pg=br.new_page(viewport={"width":1100,"height":800})
    pg.on("pageerror", lambda ex: print("  [PAGEERROR]", str(ex)[:130]))
    pg.goto("file:///"+os.path.abspath(HTML).replace("\\","/"))
    pg.wait_for_timeout(900)
    r=pg.evaluate("""()=>{
      for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
      for(var fi=freeL.length-1;fi>=0;fi--)killLetter(freeL[fi]);
      if(!grab||grab==null)grab={kind:null};PHYS_MODE='uni';
      placeDevice('ground',600,1400);
      var B=mkBoundary([[400,400],[520,400],[520,480],[400,480]],{shape:'poly',closed:true}); // 中心(460,440)
      B.fixed=true;if(B.mb)Matter.Body.setStatic(B.mb,true);
      var rod={kind:'T'}, hg={kind:'S',hinge:true};
      function pick(o,x,y){var c=snapPickCandidate(x,y,null,o);return c?[Math.round(c.q.x),Math.round(c.q.y)]:null;}
      return {
        rod_mid: pick(rod,460,403),      // 靠近下边中点(460,400)
        rod_corner: pick(rod,517,403),   // 靠近右下角(520,400)
        rod_center: pick(rod,462,438),   // 靠近质心(460,440)
        hg_corner: pick(hg,517,403),     // 铰链：角 ✓
        hg_mid: pick(hg,460,403),        // 铰链：边中点 ⇒ 应 null
        hg_center: pick(hg,462,438)      // 铰链：质心 ⇒ 应 null
      };}""")
    print("杆:   中点=%s  角=%s  质心=%s" % (r["rod_mid"],r["rod_corner"],r["rod_center"]))
    print("铰链: 角=%s（应=角）  中点=%s（应 None）  质心=%s（应 None）" % (r["hg_corner"],r["hg_mid"],r["hg_center"]))
    ok = r["rod_mid"] and r["rod_corner"] and r["rod_center"] and r["hg_corner"] and (r["hg_mid"] is None) and (r["hg_center"] is None)
    print("⇒ %s" % ("统一吸附候选正确 ✓（杆三路齐、铰链只角）" if ok else "有偏差 ✗"))
    br.close()
print("DONE")
