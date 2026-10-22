# -*- coding: utf-8 -*-
"""只量不改：`buildTower()` **同步**建造后立刻读位置 —— 把「建造口径」与「物理漂移」分开。

背景：`_gm_diag_tower.py` 显示各窗口宽度下塔的 x 都不一样（1400 → 两列在 1364/2035，
1024 → 1668/1745），而期望恒为 1637/1703。400ms 内不可能漂那么远，怀疑是**建造时就偏了**。
本脚本同步调 `rebuild({})` 并**在同一个 evaluate 里**读回位置 ⇒ 物理一步都没走。
"""
import pathlib
import json
from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

JS = """()=>{
  const g=window.__game;
  g.clearTower();
  const n=g.buildTower({});                       // 默认布局：2 列 × 5 层
  const fr=bodies.filter(b=>b._fragile&&!b.dead);
  const gb=(MW&&MW.ground&&MW.ground.bounds)?MW.ground.bounds:null;
  return {
    made:n, slX:Math.round(g.sl.x), gap:g.TOWER_GAP, SQ:g.SQ,
    wantCx:Math.round(g.sl.x+g.TOWER_GAP),
    fx:fr.map(b=>Math.round(b.x)), fy:fr.map(b=>Math.round(b.y)),
    /* 塔心（产品自己算的）——用于对账 */
    towerCx:Math.round(g.towerCenterX()),
    gLo:gb?Math.round(gb.min.x):null, gHi:gb?Math.round(gb.max.x):null,
    gTop:gb?Math.round(gb.min.y):null,
    grav:MW.engine.gravity?JSON.parse(JSON.stringify(MW.engine.gravity)):null,
    W:Math.round(W), groundY:Math.round(groundY)
  };
}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    for vw in (1024, 1400, 1600, 1920):
        ctx = br.new_context(viewport={"width": vw, "height": 900})
        ctx.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop');}catch(e){}")
        pg = ctx.new_page()
        pg.goto(URL)
        pg.wait_for_timeout(1000)
        r = pg.evaluate(JS)
        print("vw=%-5d 造出 %s 块  期望两列 x=[%d,%d]  y=[688,622,556,490,424]"
              % (vw, r["made"], r["wantCx"] - 33, r["wantCx"] + 33))
        print("       实测 fx=%s" % r["fx"])
        print("       实测 fy=%s" % r["fy"])
        print("       towerCx=%s ground=[%s,%s] top=%s  W=%s groundY=%s grav=%s"
              % (r["towerCx"], r["gLo"], r["gHi"], r["gTop"], r["W"], r["groundY"],
                 json.dumps(r["grav"])))
        ctx.close()
    br.close()
print("DONE")
