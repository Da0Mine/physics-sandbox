# -*- coding: utf-8 -*-
"""诊断：给一个 _fragile 方块注入速度，看它到底动不动。"""
from playwright.sync_api import sync_playwright
URL=("file:///D:/Workbuddy%20%E5%B7%A5%E4%BD%9C%E6%96%87%E4%BB%B6/"
     "2026-09-03-15-20-58/game_mode/index.html")
with sync_playwright() as p:
    br=p.chromium.launch(); ctx=br.new_context(viewport={"width":1400,"height":900})
    ctx.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop');}catch(e){}")
    pg=ctx.new_page()
    pg.on("pageerror", lambda e: print("PAGEERROR:",e))
    pg.goto(URL,wait_until="load",timeout=60000); pg.wait_for_timeout(1600)
    print(pg.evaluate("""()=>{
      const B=bodies.find(b=>b._fragile);
      const mb=B.mb;
      return {kind:B.kind, fixed:!!B.fixed, isStatic:mb.isStatic,
              parts:mb.parts.length, mass:mb.mass, inertia:mb.inertia,
              deltaTime:mb.deltaTime, sleepThreshold:mb.sleepThreshold,
              isSleeping:!!mb.isSleeping, vel:{x:mb.velocity.x,y:mb.velocity.y},
              frictionAir:mb.frictionAir, restitution:mb.restitution,
              hasSetVel:!!(Matter.Body&&Matter.Body.setVelocity),
              sleepingEnabled:!!(MW&&MW.engine&&MW.engine.enableSleeping),
              pos:{x:Math.round(mb.position.x),y:Math.round(mb.position.y)}};
    }"""))
    # 注入速度 (776,363) px/s
    print(pg.evaluate("""()=>{
      const B=bodies.find(b=>b._fragile);
      Matter.Body.setVelocity(B.mb,{x:776/60,y:363/60});
      if(Matter.Sleeping)Matter.Sleeping.set(B.mb,false);
      return {afterSet:{x:B.mb.velocity.x,y:B.mb.velocity.y},
              pp:{x:Math.round(B.mb.positionPrev.x),y:Math.round(B.mb.positionPrev.y)},
              p:{x:Math.round(B.mb.position.x),y:Math.round(B.mb.position.y)}};
    }"""))
    for i in range(6):
        pg.wait_for_timeout(120)
        print(i, pg.evaluate("""()=>{
          const B=bodies.find(b=>b._fragile);
          if(!B)return "gone";
          return {x:Math.round(B.mb.position.x),y:Math.round(B.mb.position.y),
                  vx:+(B.mb.velocity.x*60).toFixed(1),vy:+(B.mb.velocity.y*60).toFixed(1),
                  sleep:!!B.mb.isSleeping, Bvx:Math.round(B.vx||0)};
        }"""))
    br.close()
