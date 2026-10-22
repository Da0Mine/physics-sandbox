# -*- coding: utf-8 -*-
"""只量不改：`widenGround()` 为什么没生效 —— 探 Matter API 与 bounds 前后值。"""
import pathlib, json
from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

JS = """()=>{
  const out={};
  out.hasBodyScale = !!(typeof Matter!=='undefined' && Matter.Body && Matter.Body.scale);
  out.hasVertScale = !!(typeof Matter!=='undefined' && Matter.Vertices && Matter.Vertices.scale);
  out.hasSetVertices = !!(typeof Matter!=='undefined' && Matter.Body && Matter.Body.setVertices);
  out.matterVer = (typeof Matter!=='undefined' && Matter.version) || null;
  out.before = MW.ground.bounds ? [Math.round(MW.ground.bounds.min.x), Math.round(MW.ground.bounds.max.x)] : null;
  out.nv_before = MW.ground.vertices ? MW.ground.vertices.length : null;
  out.vx = MW.ground.vertices ? MW.ground.vertices.map(v=>Math.round(v.x)) : null;
  out.gNeed = (function(){ try{ return window.__game.widenGround(); }catch(e){ return 'THROW:'+e; } })();
  out.after = MW.ground.bounds ? [Math.round(MW.ground.bounds.min.x), Math.round(MW.ground.bounds.max.x)] : null;
  out.vx_after = MW.ground.vertices ? MW.ground.vertices.map(v=>Math.round(v.x)) : null;
  out.w = (MW.ground.bounds)?Math.round(MW.ground.bounds.max.x-MW.ground.bounds.min.x):null;
  out.W = Math.round(W);
  return out;
}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    for vw in (1400,):
        ctx = br.new_context(viewport={"width": vw, "height": 900})
        ctx.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop');}catch(e){}")
        pg = ctx.new_page()
        msgs = []
        pg.on("console", lambda m: msgs.append(m.type + ":" + m.text))
        pg.on("pageerror", lambda e: msgs.append("pageerror:" + str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(900)
        r = pg.evaluate(JS)
        print("vw=%d" % vw)
        for k in ("hasBodyScale", "hasVertScale", "hasSetVertices", "matterVer",
                  "nv_before", "before", "vx", "gNeed", "after", "vx_after", "w", "W"):
            print("   %-14s = %s" % (k, json.dumps(r[k])))
        print("   console/err = %s" % msgs[:5])
        ctx.close()
    br.close()
print("DONE")
