# -*- coding: utf-8 -*-
"""_diag_z_spinup.py —— 「松手→落地弹一次→弹得更高」：空中的自旋为什么一路线性涨。

录屏 `rec_2026-10-19-10-19-36.json` 实测（t=5920 松手，球在 y=149.9 静止）：
  · 松手后球往下落，`om`（角速度×60）从 **0 → 13.35** 单调爬升，期间 **无任何接触**；
  · t=6503 撞地，vy +1034 → **−430**，之后冲到 y=135.7 —— **比松手点高 14px**。
⇒ 空中有一个**恒定力矩**在给球上旋。本脚本从同一帧重建，逐帧记录 om / 接触对 / 各通道是否在跑，
   并把可疑通道逐个关掉做二分（`__L.*` 开关）。
"""
import json
import os
import sys

from _harness import Suite

HERE = os.path.dirname(os.path.abspath(__file__))
REC = "D:/111临时文件/rec_2026-10-19-10-19-36.json"
rec = json.load(open(REC, encoding="utf-8"))
# 松手那一帧（t≈5920）
fi = min(range(len(rec["frames"])), key=lambda i: abs(rec["frames"][i]["t"] - 5920))
frame = rec["frames"][fi]
print("用帧 #%d t=%s" % (fi, frame["t"]))

SETUP = r"""([rec, frame, off])=>{
  window.__S={log:[],err:[]};
  try{
    window.__repro.buildFrame({meta:rec.meta,build:frame,t0:frame}, frame);
    TIME_SCALE=1;
    var B=null;
    for(var i=0;i<bodies.length;i++)if(bodies[i]&&bodies[i].wshape==='circle')B=bodies[i];
    if(!B)return {err:'no ball'};
    /* 关掉可疑通道（二分用） */
    window.__L=window.__L||{};
    if(off.indexOf('roll')>=0)window.__L.roll=false;
    window.__S.B=B;
    return {ball:[+B.x.toFixed(1),+B.y.toFixed(1)], om:+(B.mb.angularVelocity*0).toFixed(2),
            mbE:+B.mb.restitution.toFixed(2), sth:B.mb.sleepThreshold,
            n:bodies.length, off:off};
  }catch(e){return {err:String(e)};}
}"""

READ = r"""()=>{
  var B=window.__S.B;
  var o={y:+B.mb.position.y.toFixed(1),x:+B.mb.position.x.toFixed(1),
         om:+((B.mb.angularVelocity||0)*60).toFixed(3),
         vy:+(B.mb.velocity.y*60).toFixed(0),vx:+(B.mb.velocity.x*60).toFixed(0),
         pairs:0,pen:0};
  var pl=(MW&&MW.engine&&MW.engine.pairs)?MW.engine.pairs.list:[];
  for(var i=0;i<pl.length;i++){var p=pl[i];
    if(p.bodyA!==B.mb&&p.bodyB!==B.mb)continue;
    if(!p.isActive)continue; o.pairs++;
    var c=p.collision;
    if(c&&c.penetration)o.pen=Math.max(o.pen,+Math.hypot(c.penetration.x,c.penetration.y).toFixed(2));}
  return o;
}"""

s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    for tag, off in (("全通道", []), ("关滚动", ["roll"])):
        pg.goto(s.url)
        pg.wait_for_timeout(400)
        pg.add_script_tag(path=os.path.join(HERE, "_repro_loader.js"))
        st = pg.evaluate(SETUP, [rec, frame, off])
        print("\n== %s ==  %s" % (tag, json.dumps(st, ensure_ascii=False)))
        print("   t(ms)   x       y      om      vy     vx   接触数 pen")
        for k in range(50):
            d = pg.evaluate(READ)
            if k % 5 == 0:
                print("  %5d  %7.1f %7.1f %7.3f %7.0f %7.0f   %d   %s"
                      % (k * 20, d["x"], d["y"], d["om"], d["vy"], d["vx"], d["pairs"], d["pen"]))
            pg.wait_for_timeout(20)
    print("\nPAGEERRORS:", s.pageerrors[:3])
