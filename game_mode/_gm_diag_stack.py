# -*- coding: utf-8 -*-
"""看建筑方块的真实几何/睡眠态：bounds 有没有互相压住、什么时候睡。"""
from playwright.sync_api import sync_playwright
URL=("file:///D:/Workbuddy%20%E5%B7%A5%E4%BD%9C%E6%96%87%E4%BB%B6/"
     "2026-09-03-15-20-58/game_mode/index.html")
with sync_playwright() as p:
    br=p.chromium.launch(); ctx=br.new_context(viewport={"width":1400,"height":900})
    ctx.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop');}catch(e){}")
    pg=ctx.new_page()
    pg.on("pageerror", lambda e: print("PAGEERROR:",e))
    pg.goto(URL,wait_until="load",timeout=60000); pg.wait_for_timeout(1200)
    print("rebuilt:", pg.evaluate("()=>window.__game.rebuild({cols:1,rows:5,gap:2,cx:1150})"))
    snap = """()=>{
      const fr=bodies.filter(b=>b._fragile&&!b.dead).sort((a,b)=>b.y-a.y);
      return fr.map(b=>{
        if(!b.mb)return {noMb:1};
        const bd=b.mb.bounds;
        return {y:Math.round(b.mb.position.y),
                top:Math.round(bd.min.y*10)/10, bot:Math.round(bd.max.y*10)/10,
                h:Math.round((bd.max.y-bd.min.y)*10)/10,
                w:Math.round((bd.max.x-bd.min.x)*10)/10,
                sleep:b.mb.isSleeping?1:0, vy:+(b.mb.velocity.y*60).toFixed(1)};
      });
    }"""
    for t in (300, 600, 1200, 2000, 3200):
        pg.wait_for_timeout(t if t==300 else 0)
        if t>300: pg.wait_for_timeout(0)
        print("---")
    # 逐时刻采样
    import time
    marks=[0.3,0.9,1.8,3.0]
    prev=0.0
    for m in marks:
        pg.wait_for_timeout(int((m-prev)*1000)); prev=m
        print("t=%.1fs" % m, pg.evaluate(snap))
    print("groundY =", pg.evaluate("()=>groundY"))
    br.close()
