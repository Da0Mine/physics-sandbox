# -*- coding: utf-8 -*-
"""看图自检：凹槽/半凹槽 被轴向拉伸后，弧是否仍渲染成光滑**椭圆弧**（不是折线、不是错位的圆）。
★纪律「改 UI 必须自己先看画面」—— 判据全绿挡不住「画出来的东西不对」。
同时量四个角手柄的**可悬停性**（半凹槽的右上角是弧心、不在墨线上，必须靠 `hoverW` 补的那条判定）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

JS_MAKE = r"""(shape)=>{
  clearAll(); GRAV=2600;
  var r=shapeDefault(shape,600,300);
  var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:true,notch:r.notch,ell:r.ell,arcs:r.arcs});
  window.__B=B; openParams(B,null);
  return {shape:shape};
}"""

JS_CORNERS = r"""
()=>{
  var B=__B,q=wBoxOf(B),cs=wTubCorners(B),c=Math.cos(B.th||0),s=Math.sin(B.th||0),out=[];
  for(var i=0;i<4;i++)out.push([B.x+cs[i][0]*c-cs[i][1]*s, B.y+cs[i][0]*s+cs[i][1]*c]);
  return {wc:out,w:q.w,h:q.h};
}"""

JS_HOV = r"""
()=>({on:document.getElementById('wres').classList.contains('on'),
      edge:document.getElementById('wres').getAttribute('data-edge'),
      hov:(hoverW&&hoverW===__B)})"""

with Suite(viewport=(1400, 1200), html="index.html") as s:
    pg = s.page
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(s.url)
    pg.wait_for_function("typeof wSetTubCorner === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    for shape in ("tub", "trough"):
        pg.evaluate(JS_MAKE, shape)
        pg.wait_for_timeout(250)
        pg.locator("#psize [data-sizesw]").click(timeout=8000)
        pg.wait_for_timeout(250)
        pg.evaluate("()=>{var p=document.getElementById('pbox');p.style.left='20px';p.style.top='20px';}")
        pg.wait_for_timeout(200)
        # 用产品函数直接拉成 280x170（免去真鼠标拖的抖动）
        pg.evaluate("""()=>{
          var B=__B,q=wBoxOf(B),c=wTubCorners(B),i;
          for(i=0;i<B.pts.length;i++){
            B.pts[i][0]=c[0][0]+(B.pts[i][0]-c[0][0])*280/q.w;
            B.pts[i][1]=c[0][1]+(B.pts[i][1]-c[0][1])*170/q.h;}
          if(B.arcs)for(i=0;i<B.arcs.length;i++){var A=B.arcs[i];
            A.lcx=c[0][0]+(A.lcx-c[0][0])*280/q.w;A.lcy=c[0][1]+(A.lcy-c[0][1])*170/q.h;
            A.lmx=c[0][0]+(A.lmx-c[0][0])*280/q.w;A.lmy=c[0][1]+(A.lmy-c[0][1])*170/q.h;
            A.rx=(A.rx!=null?A.rx:A.r)*280/q.w;A.ry=(A.ry!=null?A.ry:A.r)*170/q.h;}
          wRefitBox(B); rebuildWBody(B,B.th);
        }""")
        pg.wait_for_timeout(300)
        cc = pg.evaluate(JS_CORNERS)
        print("%s 角=%s" % (shape, ["(%.1f,%.1f)" % (p[0], p[1]) for p in cc["wc"]]))
        for i in range(4):
            pg.mouse.move(round(cc["wc"][i][0]), round(cc["wc"][i][1]))
            pg.wait_for_timeout(180)
            print("   角%d ⇒ %s" % (i, pg.evaluate(JS_HOV)))
        pg.screenshot(path="_shot_tub_%s.png" % shape)
        pg.evaluate("()=>{wEnterEdit(__B,false);}")
        pg.wait_for_timeout(150)

    print("pageerrors:", errs[:3])
