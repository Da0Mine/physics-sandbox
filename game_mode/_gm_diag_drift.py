# -*- coding: utf-8 -*-
"""只量不改：塔建好后**头 600ms** 的逐帧演化（位置 + 速度 + 与地面的接触）。

A/B 对照（同一份产品、同一窗口）：
  · cx=700  → 塔完整落在草地上（地面 [-200, W+200]）
  · cx=1670 → 塔在草地之外（TOWER_GAP=1500 的默认位）
若 A 稳、B 飞 ⇒ 根因就是「地面没铺到塔下面」。
"""
import pathlib
import json
from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

BUILD = """(cx)=>{
  const g=window.__game;
  g.clearTower();
  const n=g.buildTower(cx==null?{}:{cx:cx});
  const fr=bodies.filter(b=>b._fragile&&!b.dead);
  return {made:n, fx:fr.map(b=>Math.round(b.x)), fy:fr.map(b=>Math.round(b.y))};
}"""

SNAP = """()=>{
  const fr=bodies.filter(b=>b._fragile&&!b.dead);
  const g=window.__game;
  const gb=(MW&&MW.ground&&MW.ground.bounds)?MW.ground.bounds:null;
  return {
    fx:fr.map(b=>Math.round(b.x)),
    vx:fr.map(b=>Math.round((b._pvvx||0))),
    vy:fr.map(b=>Math.round((b._pvvy||0))),
    mvx:fr.map(b=>Math.round(((b.mb&&b.mb.velocity.x)||0)*60)),
    mvy:fr.map(b=>Math.round(((b.mb&&b.mb.velocity.y)||0)*60)),
    fric:fr.map(b=>(b.mb&&b.mb.friction!=null)?+b.mb.friction.toFixed(2):null),
    gHi:gb?Math.round(gb.max.x):null
  };
}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    for cx in (700, None):
        for vw in (1400,):
            ctx = br.new_context(viewport={"width": vw, "height": 900})
            ctx.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop');}catch(e){}")
            pg = ctx.new_page()
            pg.goto(URL)
            pg.wait_for_timeout(800)
            b = pg.evaluate(BUILD, cx)
            print("=== cx=%s vw=%d  造出 %s 块  fx=%s  fy=%s"
                  % (cx, vw, b["made"], b["fx"][:5], b["fy"][:5]))
            t = 0
            for _ in range(12):
                pg.wait_for_timeout(50)
                t += 50
                s = pg.evaluate(SNAP)
                print("   t=%-4d fx=%s" % (t, s["fx"]))
                print("          mb.v(px/s) x=%s  y=%s  μ=%s  groundHi=%s"
                      % (s["mvx"], s["mvy"], s["fric"][0], s["gHi"]))
            ctx.close()
    br.close()
print("DONE")
