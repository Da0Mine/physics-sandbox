# -*- coding: utf-8 -*-
"""单块自由落体 → 看 collisionStart 里的 pair 到底给了什么速度。"""
from playwright.sync_api import sync_playwright
URL=("file:///D:/Workbuddy%20%E5%B7%A5%E4%BD%9C%E6%96%87%E4%BB%B6/"
     "2026-09-03-15-20-58/game_mode/index.html")
with sync_playwright() as p:
    br=p.chromium.launch(); ctx=br.new_context(viewport={"width":1400,"height":900})
    ctx.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop');}catch(e){}")
    pg=ctx.new_page()
    pg.on("pageerror", lambda e: print("PAGEERROR:",e))
    pg.goto(URL,wait_until="load",timeout=60000); pg.wait_for_timeout(1200)
    print(pg.evaluate("""()=>{
      const g=window.__game; g.clearTower();
      const n=g.buildTower({cols:1,rows:1,gap:2,cx:1150});
      window.__log=[];
      window.__pre={};
      const H=380;
      window.__drop=function(){
        const B=bodies.filter(b=>b._fragile).pop();
        if(!B||!B.mb)return 'noMb';
        Matter.Body.setPosition(B.mb,{x:1150,y:groundY-H});
        Matter.Body.setVelocity(B.mb,{x:0,y:0});
        if(Matter.Sleeping)Matter.Sleeping.set(B.mb,false);
        window.__B=B; return Math.round(B.mb.position.y);
      };
      return {n:n};
    }"""))
    pg.wait_for_timeout(400)
    print(pg.evaluate("""()=>{
      Matter.Events.on(MW.engine,'collisionStart',function(ev){
        const pr=(ev&&ev.pairs)||[];
        for(const P of pr){
          const a=P.bodyA, b=P.bodyB;
          const va=a.velocity||{x:0,y:0}, vb=b.velocity||{x:0,y:0};
          window.__log.push({
            A:{s:!!a.isStatic, gm:!!a._gmB, vy:+(a.velocity.y*60).toFixed(1), vx:+(a.velocity.x*60).toFixed(1)},
            B:{s:!!b.isStatic, gm:!!b._gmB, vy:+(b.velocity.y*60).toFixed(1), vx:+(b.velocity.x*60).toFixed(1)},
            rel60:Math.round(Math.hypot((va.x-vb.x)*60,(va.y-vb.y)*60)),
            n:(P.collision&&P.collision.normal)?{x:+P.collision.normal.x.toFixed(2),y:+P.collision.normal.y.toFixed(2)}:null,
            norm:Math.hypot((va.x-vb.x)*60,(va.y-vb.y)*60),
            y:Math.round(a._gmB?a.position.y:b.position.y),
            hookOk:window.__game.hookInfo().ok
          });
        }
      });
      return 'hooked';
    }"""))
    pg.evaluate("()=>{window.__pre.t0=performance.now();}")
    print("drop at y =", pg.evaluate("()=>window.__drop()"))
    pg.wait_for_timeout(1200)
    print("events =", pg.evaluate("()=>window.__log"))
    print("state =", pg.evaluate("""()=>{const B=window.__B;
      return {alive:!!(B&&B.mb&&!B.dead), dead:!!B.dead,
              nFrag:bodies.filter(b=>b._fragile&&!b.dead).length,
              stats:window.__game.stats, hook:window.__game.hookInfo()};}"""))
    br.close()
