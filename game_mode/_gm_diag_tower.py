# -*- coding: utf-8 -*-
"""塔位 vs 地面覆盖 的只量不改诊断（第三批 TOWER_GAP 560→1500 之后必须补的一条）。

背景：`_gm_diag_width.py` 量出「只有 vw=1920 时塔心才刚好 1500」，其余宽度下塔都散开了。
头号嫌疑：主程序的地面 `MW.ground = Bodies.rectangle(W/2, groundY+400, W+400, 800, …)`
只覆盖 **x ∈ [−200, W+200]**，而塔心现在在 `sl.x+1500 = 1670` ——
W=1024/1280/1400 时塔落在草地之外 ⇒ 方块**没有支撑、直接掉下去**。

判据（本脚本只报数，不下结论）：
  · ground 的 bounds 与「塔两列 + 半宽」的区间是否相交；
  · fragX 随时间的演化（掉出去的两列会持续漂移/相撞，稳的塔则恒定 1637/1703）。
"""
import pathlib
import json
from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

JS = """()=>{
  const g=window.__game;
  const fr=bodies.filter(b=>b._fragile&&!b.dead);
  const gb=(typeof MW!=='undefined'&&MW&&MW.ground&&MW.ground.bounds)?MW.ground.bounds:null;
  var inW='n/a';
  try{
    const all=Matter.Composite.allBodies(MW.engine.world);
    inW={wl:MW.wl?all.indexOf(MW.wl)>=0:null, wr:MW.wr?all.indexOf(MW.wr)>=0:null,
         wt:MW.wt?all.indexOf(MW.wt)>=0:null, ground:all.indexOf(MW.ground)>=0};
  }catch(e){ inW='ERR:'+e; }
  return {
    W:Math.round(W), groundY:Math.round(groundY),
    gap:g.TOWER_GAP, wantCx:Math.round(g.sl.x+g.TOWER_GAP),
    gLo:gb?Math.round(gb.min.x):null, gHi:gb?Math.round(gb.max.x):null,
    gTop:gb?Math.round(gb.min.y):null,
    needLo:Math.round(g.sl.x+g.TOWER_GAP)-33-32, needHi:Math.round(g.sl.x+g.TOWER_GAP)+33+32,
    nFrag:fr.length,
    fx:fr.map(b=>Math.round(b.x)), fy:fr.map(b=>Math.round(b.y)),
    pk:Math.round(Math.max.apply(null,[0].concat(fr.map(b=>Math.round(b._pk||0))))),
    inWorld:inW, cam:g.CAM?{m:g.CAM.mode,x:Math.round(g.CAM.x)}:null
  };
}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    for vw in (1024, 1280, 1400, 1600, 1920):
        ctx = br.new_context(viewport={"width": vw, "height": 900})
        ctx.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop');}catch(e){}")
        pg = ctx.new_page()
        pg.goto(URL)
        print("--- vw=%d ---" % vw)
        t = 0
        for step in (0, 300, 500, 1200, 2500):
            if step:
                pg.wait_for_timeout(step)
                t += step
            r = pg.evaluate(JS)
            cover = "√" if (r["gLo"] is not None and r["gHi"] is not None
                            and r["gLo"] <= r["needLo"] and r["gHi"] >= r["needHi"]) else "✗"
            print("   t=%-5d ground=[%s,%s] top=%s | 塔需 [%s,%s] 覆盖%s | nFrag=%s"
                  % (t, r["gLo"], r["gHi"], r["gTop"],
                     r["needLo"], r["needHi"], cover, r["nFrag"]))
            print("            fx=%s" % r["fx"])
            print("            fy=%s  pk=%s  cam=%s" % (r["fy"], r["pk"], json.dumps(r["cam"])))
        r = pg.evaluate(JS)
        print("   inWorld=%s" % json.dumps(r["inWorld"]))
        ctx.close()
    br.close()
print("DONE")
