# -*- coding: utf-8 -*-
"""_tmp_r380_where.py —— 场源体到底「在哪儿」：体坐标 / 墨迹 / 字形 DOM 矩形。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center
from _rig import Rig

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  return {ok:1};}"""

PROBE = r"""()=>{
  var out=[];
  for(var i=0;i<bodies.length;i++){var B=bodies[i];
    if(B.kind!=='q')continue;
    var g=B.glyphs&&B.glyphs[0];
    var r=g&&g.el?g.el.getBoundingClientRect():null;
    out.push({kind:B.kind,x:+B.x.toFixed(1),y:+B.y.toFixed(1),
              hw:B.hw,hh:B.hh,th:B.th||0,npts:(B.pts||[]).length,
              glyphState:g?g.state:null,gx:g?+g.gx:null,gy:g?+g.gy:null,
              gWx:g?g.wx:null,gWy:g?g.wy:null,
              elRect:r?[Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]:null,
              elDisplay:g&&g.el?getComputedStyle(g.el).display:null,
              elVis:g&&g.el?getComputedStyle(g.el).visibility:null,
              elInBody:(g&&g.el)?(g.el.parentNode?g.el.parentNode.id||g.el.parentNode.tagName:'?'):null});
  }
  return out;}"""

with Rig(html=sys.argv[1] if len(sys.argv)>1 else "index.html", viewport=(1432,751)) as r:
    pg = r.page
    print(r.build(FIX))
    c = dock_center(pg, "q")
    pg.mouse.move(c[0],c[1]); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(60)
    pg.mouse.move((c[0]+1106)/2,(c[1]+376)/2,steps=12); pg.mouse.move(1106,376,steps=12)
    pg.wait_for_timeout(90); pg.mouse.up(); pg.wait_for_timeout(300); r.tick(10)
    print("场源体：", pg.evaluate(PROBE))
    print("elementFromPoint(1106,376) =",
          pg.evaluate("()=>{var e=document.elementFromPoint(1106,376);return e?(e.tagName+(e.id?'#'+e.id:'')+(e.className?'.'+String(e.className).split(' ')[0]:'')):'null';}"))
    pg.mouse.move(1106,376); pg.wait_for_timeout(50); pg.mouse.down(); pg.wait_for_timeout(80)
    print("按下后 grab =", pg.evaluate("()=>({kind:(window.grab||{}).kind,k:(window.grab&&window.grab.obj)?window.grab.obj.kind:null})"))
    pg.mouse.up(); pg.wait_for_timeout(120)
    print("TMP_R380_DONE")
