# -*- coding: utf-8 -*-
"""量「Matter body.velocity → px/s」的真实换算：单块自由落体，比对 v=g·t / v=sqrt(2gh)。"""
from playwright.sync_api import sync_playwright
URL=("file:///D:/Workbuddy%20%E5%B7%A5%E4%BD%9C%E6%96%87%E4%BB%B6/"
     "2026-09-03-15-20-58/game_mode/index.html")
with sync_playwright() as p:
    br=p.chromium.launch(); ctx=br.new_context(viewport={"width":1400,"height":900})
    ctx.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop');}catch(e){}")
    pg=ctx.new_page()
    pg.on("pageerror", lambda e: print("PAGEERROR:",e))
    pg.goto(URL,wait_until="load",timeout=60000); pg.wait_for_timeout(1200)
    print("build:", pg.evaluate("""()=>{
      const g=window.__game; g.clearTower();
      return g.buildTower({cols:1,rows:1,gap:2,cx:1150});
    }"""))
    pg.wait_for_timeout(600)
    print("prep:", pg.evaluate("""()=>{
      const B=bodies.filter(b=>b._fragile).pop();
      if(!B) return {none:true};
      if(!B.mb) return {noMb:true};
      B.mb.frictionAir=0;
      Matter.Body.setPosition(B.mb,{x:1150,y:groundY-400});
      Matter.Body.setVelocity(B.mb,{x:0,y:0});
      if(Matter.Sleeping)Matter.Sleeping.set(B.mb,false);
      window.__pb=B; window.__y0=B.mb.position.y;
      return {y0:Math.round(B.mb.position.y), groundY:groundY, dt:B.mb.deltaTime,
              gravityY:MW.engine.gravity.y, scale:MW.engine.gravity.scale};
    }"""))
    pg.evaluate("()=>{window.__t0=performance.now();}")
    for i in range(9):
        pg.wait_for_timeout(50)
        print(pg.evaluate("""()=>{
          const B=window.__pb; if(!B||!B.mb)return 'gone';
          const mb=B.mb, t=(performance.now()-window.__t0)/1000;
          const dy=mb.position.y-window.__y0;
          return {t:+t.toFixed(3), y:Math.round(mb.position.y), dy:Math.round(dy),
                  raw:+mb.velocity.y.toFixed(4),
                  x60:Math.round(mb.velocity.y*60), x240:Math.round(mb.velocity.y*240),
                  gv60:Math.round(Matter.Body.getVelocity(mb).y*60),
                  v_ana:Math.round(2600*t),
                  v_dy:Math.round(Math.sqrt(2*2600*Math.max(0,dy)))};
        }"""))
    br.close()
