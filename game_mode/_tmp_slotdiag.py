# -*- coding: utf-8 -*-
"""_tmp_slotdiag.py —— scratch：查物品栏槽位 ↔ 载荷类型，以及场上待发体的标记。"""
import pathlib
from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

JS = """()=>{
  const g=window.__game;
  const out={items:[],bodies:[]};
  try{
    const G=g.GM_ITEMS||[];
    for(let i=0;i<G.length;i++)out.items.push({i:i,id:G[i].id,
      ammoType:G[i].ammoType||null, whole:!!G[i].whole, ch:G[i].ch||null});
  }catch(e){ out.itemsErr=String(e); }
  for(const b of bodies){
    if(!b||b.dead)continue;
    out.bodies.push({x:Math.round(b.x),y:Math.round(b.y),
      ammoWhole:!!b._ammoWhole, ammoMv2r:!!b._ammoMv2r, ammoDX:b._ammoDX,
      orb:!!b.orb, R:(b.orb&&b.orb.R)||null, shotBody:!!b._shotBody,
      orbits:!!(b._orbitCx!=null)});
  }
  return out;}"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
    ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    t = 0
    while t < 25000:
        pg.wait_for_timeout(200); t += 200
        if pg.evaluate("()=>window.__game&&__game.CAM.mode") == "play":
            break
    pg.wait_for_timeout(600)
    r = pg.evaluate(JS)
    print("GM_ITEMS:")
    for it in r["items"]:
        print("   ", it)
    print("槽位 DOM 文本:", pg.evaluate(
        "()=>{const b=document.getElementById('gmitems');"
        "return b?Array.from(b.children).map(c=>c.textContent):null;}"))
    print("bodies（%d）:" % len(r["bodies"]))
    for b in r["bodies"]:
        print("   ", b)
    print("pageerrors:", errs[:3] if errs else "无")
    br.close()
