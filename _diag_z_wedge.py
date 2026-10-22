# -*- coding: utf-8 -*-
"""_diag_z_wedge.py —— Z-bounce2：球卡在两根斜杆的 V 形夹角里，挤压量 vs 抖动幅度。

背景（`rec_2026-10-19-04-52-45.json`）：球 `e=0`，在两杆夹角处 vy 在 ±200px/s 之间
**逐位重复**地循环（t=18.9 与 t=1029 两行数据小数点后两位完全相同）⇒ 这是一个**极限环**，
不是弹跳。按录屏重建同样的帧却会停住并睡着 ⇒ 差别在「挤压深度」。
本脚本把其中一根杆**逐步往里推**，量每种挤压深度下球的 vy 峰峰值。
"""
import json
import os
import sys

from _harness import Suite

HERE = os.path.dirname(os.path.abspath(__file__))
REC = "D:/111临时文件/rec_2026-10-19-04-52-45.json"
rec = json.load(open(REC, encoding="utf-8"))
frame = rec["frames"][0]

SETUP = r"""([rec, frame, push])=>{
  var SB=window.__repro;
  SB.buildFrame({meta:rec.meta,build:frame,t0:frame}, frame);
  TIME_SCALE=1;
  var B=null,W=[];
  for(var i=0;i<bodies.length;i++){
    var b=bodies[i];
    if(b&&b.wshape==='circle')B=b;
    else if(b&&b.kind==='W'&&b.mb&&b.wshape!=='circle')W.push(b);   /* 杆是静态的，别滤掉 */
  }
  /* 找出离球最近的那根杆，沿「球→杆心」方向把它推进去 push 像素 */
  var best=null,bd=1e9;
  for(var j=0;j<W.length;j++){
    var d=Math.hypot(W[j].x-B.x,W[j].y-B.y);
    if(d<bd){bd=d;best=W[j];}
  }
  if(push&&best&&best.mb){
    var ux=(best.x-B.x)/bd, uy=(best.y-B.y)/bd;
    Matter.Body.setPosition(best.mb,{x:best.mb.position.x-ux*push,y:best.mb.position.y-uy*push});
    best.x=best.mb.position.x;best.y=best.mb.position.y;
    Matter.Body.setStatic(best.mb,true);
  }
  window.__WG={B:B,rod:best};
  return {ball:[+B.x.toFixed(1),+B.y.toFixed(1)],rod:[+best.x.toFixed(1),+best.y.toFixed(1)],
          rodStatic:!!(best.mb&&best.mb.isStatic), dist:+bd.toFixed(1)};
}"""

READ = r"""()=>{
  var G=window.__WG,B=G.B;
  var out={y:+B.mb.position.y.toFixed(2),vy:+(B.mb.velocity.y*60).toFixed(1),
           x:+B.mb.position.x.toFixed(2),vx:+(B.mb.velocity.x*60).toFixed(1),
           sleep:!!B.mb.isSleeping,pen:[]};
  var pl=(MW&&MW.engine&&MW.engine.pairs)?MW.engine.pairs.list:[];
  for(var i=0;i<pl.length;i++){
    var p=pl[i];
    if(p.bodyA!==B.mb&&p.bodyB!==B.mb)continue;
    var c=p.collision||{};
    out.pen.push(c.penetration?+Math.hypot(c.penetration.x,c.penetration.y).toFixed(2):null);
  }
  return out;
}"""

s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    for push in (0, 2, 4, 6, 8):
        pg.goto(s.url)
        pg.wait_for_timeout(400)
        pg.add_script_tag(path=os.path.join(HERE, "_repro_loader.js"))
        st = pg.evaluate(SETUP, [rec, frame, push])
        rows = []
        for k in range(60):
            rows.append(pg.evaluate(READ))
            pg.wait_for_timeout(20)
        tail = rows[20:]
        ys = [r["y"] for r in tail]
        vys = [r["vy"] for r in tail]
        pens = [p for r in tail for p in r["pen"] if p is not None]
        print("推入 %2dpx  %s  ⇒ 末 0.8s：y 幅 %.2fpx  vy 峰峰 %.1f  pen 中位 %.2f  睡=%s"
              % (push, st, max(ys) - min(ys), max(vys) - min(vys),
                 sorted(pens)[len(pens)//2] if pens else -1, rows[-1]["sleep"]))
    print("PAGEERRORS:", s.pageerrors[:3])
