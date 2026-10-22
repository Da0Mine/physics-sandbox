# -*- coding: utf-8 -*-
"""诊断（只报 DONE，不入册）：R133d-6 —— 找一个**稳定的**符号物体夹具。
试：不同落点高度 / 落地静置 / 直接手搓「体 + 贴体字母」。逐项打印存活情况。
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")
say = lambda *a: print(*a, flush=True)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    gy = pg.evaluate("()=>groundY")
    say("groundY =", gy)

    # ---- 各落点各来一个，1.6s 后统一体检 ----
    pg.evaluate("""()=>{
      if(typeof clearAll==='function')clearAll();
      window.__T=[];
      var ys=[180, groundY-160, groundY-70, groundY-30];
      for(var i=0;i<ys.length;i++){
        var B=spawnWhole(WHOLE_PRESETS[0], 250+i*230, ys[i]);
        window.__T.push({tag:'y='+ys[i], B:B, g:B.massG});
      }
      return true;}""")
    pg.wait_for_timeout(1600)
    rep = pg.evaluate("""()=>window.__T.map(function(o){
      return {tag:o.tag, dead:!!o.B.dead, nGlyph:o.B.glyphs.length,
              gInBody:!!o.g.inBody, gBodyIsB:o.g.body===o.B,
              inBodies:bodies.indexOf(o.B),
              x:Math.round(o.B.x), y:Math.round(o.B.y)};})""")
    for r in rep:
        say("  ", r)

    # ---- 手搓：BODY + 贴体字母（产品里 spawnWhole/attach 就是这么写的）----
    diy = pg.evaluate("""()=>{
      try{
        if(typeof clearAll==='function')clearAll();
        var B=BODY(400, groundY-80);
        var g=GD('m'); g.pop=0;
        g.body=B; g.inBody=true; B.massG=g; B.mem=[g]; B.glyphs=[g];
        refresh(B); B.pop=1; B.vx=0; B.vy=0;
        window.__D=B; window.__DG=g;
        return {ok:true, nGlyph:B.glyphs.length, gInBody:!!g.inBody, gBodyIsB:g.body===B,
                inBodies:bodies.indexOf(B), frozen:trailFrozen(B)};
      }catch(err){return {ok:false, err:String(err)};}
    }""")
    say("  手搓体:", diy)
    pg.wait_for_timeout(1600)
    diy2 = pg.evaluate("""()=>{var B=window.__D,g=window.__DG;
      return {dead:!!B.dead, nGlyph:B.glyphs.length, gInBody:!!g.inBody, gBodyIsB:g.body===B,
              inBodies:bodies.indexOf(B), x:Math.round(B.x), y:Math.round(B.y),
              ownerIsB:trailOwner(g)===B};}""")
    say("  手搓体 1.6s 后:", diy2)

    say("PAGEERRORS:", errs if errs else "无")
    say("DONE")
    b.close()
