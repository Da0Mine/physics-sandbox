# -*- coding: utf-8 -*-
"""_dbg_r115_ball.py —— 诊断：为什么 `_probe_r91.py` 组 A 的 draw_circle 抓不到球。

不猜，取三条事实：
  ① (400,150) 这点到底是 canvas 还是浮层？（`elementFromPoint`）
  ② SETUP 之后 `bodies` 里剩下什么、MW 的 ground/walls 还在不在；
  ③ drag 之后到底有没有 W/circle 体，若没有，TOOL / grab 状态是什么。
"""
import sys

from _harness import Suite

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  window.__SG=(window.__SG||0)+1;
  return {mode:PHYS_MODE,n:bodies.length};
}"""
ARM = r"""(sh)=>{TOOL.mode='shape';TOOL.shape=sh;return TOOL.shape;}"""
PROBE = r"""()=>{
  var el=document.elementFromPoint(400,150);
  var cv=document.getElementById('cv')||document.querySelector('canvas');
  var circles=[],i;
  for(i=0;i<bodies.length;i++){var b=bodies[i];
    if(b.kind==='W'&&b.wshape==='circle')circles.push({i:i,x:+b.x.toFixed(1),y:+b.y.toFixed(1)});}
  return {elTag:el?el.tagName:null, elId:el?el.id:null,
          sameAsCanvas:!!(cv&&el===cv),
          canvasRect:cv?(function(){var r=cv.getBoundingClientRect();
            return {x:r.x,y:r.y,w:r.width,h:r.height};})():null,
          nBodies:bodies.length, nCircles:circles.length, circles:circles,
          toolMode:(typeof TOOL!=='undefined')?TOOL.mode:null,
          toolShape:(typeof TOOL!=='undefined')?TOOL.shape:null,
          phys:PHYS_MODE, grabKind:(typeof grab!=='undefined'&&grab)?grab.kind:null,
          ground:!!(MW&&MW.ground), wl:!!(MW&&MW.wl)};
}"""


def main():
    with Suite(viewport=(1400, 900)) as s:
        pg = s.page
        pg.goto(s.url); pg.wait_for_timeout(700)
        print("— ① 页面刚加载 —")
        print(pg.evaluate(PROBE))

        print("\n— ② SETUP 之后（未画）—")
        print(pg.evaluate(SETUP))
        print(pg.evaluate(PROBE))

        print("\n— ③ ARM circle + 真鼠标拖（400,150 → 400,320）—")
        pg.evaluate(ARM, "circle")
        pg.mouse.move(400, 150); pg.mouse.down()
        pg.mouse.move(400, 320)
        pg.mouse.up()
        pg.wait_for_timeout(2600)
        print(pg.evaluate(PROBE))

        print("\n— ④ 再点一次画布（600,200 → 600,340，在 B 组用过的位置）—")
        pg.evaluate(SETUP)
        pg.evaluate(ARM, "circle")
        pg.mouse.move(600, 200); pg.mouse.down()
        pg.mouse.move(600, 340)
        pg.mouse.up()
        pg.wait_for_timeout(2600)
        print(pg.evaluate(PROBE))

        print("\n— ⑤ 先 ensureMatter() 再重画 —")
        pg.evaluate(SETUP)
        pg.evaluate("()=>{ensureMatter();return 1;}")
        pg.evaluate(ARM, "circle")
        pg.mouse.move(600, 200); pg.mouse.down()
        pg.mouse.move(600, 340)
        pg.mouse.up()
        pg.wait_for_timeout(2600)
        print(pg.evaluate(PROBE))

        print("\npageerrors=%s" % (s.pageerrors[:3] if s.pageerrors else "无"))


if __name__ == "__main__":
    main()
