# -*- coding: utf-8 -*-
"""探针：量「打开尺寸编辑 → 改半径 → 右键不命中」的真因。

假设：`wCirclePts` 生成的 32 点以 (0,0) 为心，但 `buildMatterBody` 里的
「原点重定位补偿」会按 `B.pts` 的质心做平移 —— 若它认为中心不在原点，就会把 pts 搬走
⇒ 反复重建后 `B.pts` 的质心漂离原点 ⇒ `nearInk()` 判不到 ⇒ 右键弹不出菜单。

量：B.pts 质心 / B.x,B.y / nearInk 在圆右缘、圆心、圆上方的返回值。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

JS_SETUP = r"""
()=>{
  clearAll(); GRAV=2600;
  var o=shapeOutline('circle',600,300,800,500);
  var B=mkBoundary(o.pts,{shape:'circle',rad:o.rad});
  window.__B=B;
  openParams(B,null);
  return {ok:!!B.mb,rad:B.rad};
}
"""

JS_MEAS = r"""
()=>{
  var B=__B;
  var cx=0,cy=0,i;
  for(i=0;i<B.pts.length;i++){cx+=B.pts[i][0];cy+=B.pts[i][1];}
  cx/=B.pts.length;cy/=B.pts.length;
  // pts 的实际半径（相对质心）
  var mx=0;
  for(i=0;i<B.pts.length;i++){
    var d=Math.hypot(B.pts[i][0]-cx,B.pts[i][1]-cy);if(d>mx)mx=d;
  }
  var wx=B.x,wy=B.y;
  return {
    rad:B.rad, cent:[cx,cy], ptsR:mx, npts:B.pts.length,
    bx:wx, by:wy, wedit:!!B.wedit, isStatic:!!(B.mb&&B.mb.isStatic),
    hitRight:  nearInk(B, wx+B.rad, wy),
    hitRight2: nearInk(B, wx+B.rad-2, wy),
    hitCenter: nearInk(B, wx, wy),
    hitTop:    nearInk(B, wx, wy-B.rad),
    mbPos: B.mb?[B.mb.position.x,B.mb.position.y]:null,
    mbR: (function(){var m=B.mb,c=m.position,v=m.vertices||[],q=0,k;
           for(k=0;k<v.length;k++){var d=Math.hypot(v[k].x-c.x,v[k].y-c.y);if(d>q)q=d;}return q;})()
  };
}
"""

JS_DRAG = r"""(arg)=>{
  var B=__B;
  wSetRadius(B,arg);
  return true;
}"""

with Suite(viewport=(1400, 1200), html="index.html") as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_function("typeof openParams === 'function'", timeout=30000)
    pg.wait_for_timeout(600)
    pg.evaluate(JS_SETUP)
    pg.wait_for_timeout(300)
    print("① 初始      :", pg.evaluate(JS_MEAS))

    pg.locator("#psize [data-sizesw]").click(timeout=8000)
    pg.wait_for_timeout(300)
    print("② 开编辑    :", pg.evaluate(JS_MEAS))

    for v in (150, 250, 180, 300):
        pg.evaluate(JS_DRAG, float(v))
        pg.wait_for_timeout(120)
    pg.wait_for_timeout(300)
    m = pg.evaluate(JS_MEAS)
    print("③ 改半径×4 :", m)
    print()
    print("★ 质心（应≈[0,0]）:", m["cent"])
    print("★ nearInk 右缘:", m["hitRight"], " 内 2px:", m["hitRight2"], " 圆心:", m["hitCenter"], " 上缘:", m["hitTop"])
