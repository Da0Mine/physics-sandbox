# -*- coding: utf-8 -*-
"""探针：凹槽/半凹槽的「角手柄 + 对角锚定缩放」到底对不对。

分四段量：
  A 打开编辑后**没有**尺寸框（用户口径：「这两个没有参数调节框」）
  B 手柄出现在包围盒的角上（`data-edge` = c0..c3）
  C 真鼠标拖角 ⇒ 被拖的角跟到指针、**对角世界坐标不动**、物理体同步
  D 弧元数据变成椭圆（`rx/ry`）且渲染不抛异常
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

JS_MAKE = r"""(shape)=>{
  clearAll(); GRAV=2600;
  var r=shapeDefault(shape,600,300);
  var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:true,notch:r.notch,ell:r.ell,arcs:r.arcs});
  if(!B||!B.mb)return {err:'no-body'};
  window.__B=B; openParams(B,null);
  return {shape:shape,npts:B.pts.length,arcs:(B.arcs||[]).length};
}"""

JS_ST = r"""
()=>{
  var B=__B,q=wBoxOf(B),cs=wTubCorners(B),c=Math.cos(B.th||0),s=Math.sin(B.th||0),i;
  var wc=[];
  for(i=0;i<4;i++)wc.push([B.x+cs[i][0]*c-cs[i][1]*s, B.y+cs[i][0]*s+cs[i][1]*c]);
  var A=(B.arcs&&B.arcs[0])||null;
  var parts=(B.mb&&B.mb.parts)||[],mnx=1e18,mxx=-1e18,mny=1e18,mxy=-1e18;
  for(i=0;i<parts.length;i++){var vv=parts[i].vertices||[];
    for(var k=0;k<vv.length;k++){var v=vv[k];
      if(v.x<mnx)mnx=v.x;if(v.x>mxx)mxx=v.x;if(v.y<mny)mny=v.y;if(v.y>mxy)mxy=v.y;}}
  return {w:q.w,h:q.h,x:B.x,y:B.y,th:B.th,wc:wc,world:[wc[0],wc[1],wc[2],wc[3]],
          rx:A?A.rx:null,ry:A?A.ry:null,r:A?A.r:null,
          mbW:mxx-mnx,mbH:mxy-mny,nparts:parts.length,
          resOn:document.getElementById('wres').classList.contains('on'),
          edge:document.getElementById('wres').getAttribute('data-edge'),
          nbox:document.querySelectorAll('#psize [data-sizein]').length};
}"""

with Suite(viewport=(1400, 1200), html="index.html") as s:
    pg = s.page
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(s.url)
    pg.wait_for_function("typeof wSetTubCorner === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    for shape in ("tub", "trough"):
        print("=" * 70)
        print("建:", pg.evaluate(JS_MAKE, shape))
        pg.wait_for_timeout(250)
        pg.locator("#psize [data-sizesw]").click(timeout=8000)
        pg.wait_for_timeout(300)
        pg.evaluate("()=>{var p=document.getElementById('pbox');p.style.left='20px';p.style.top='20px';}")
        pg.wait_for_timeout(200)
        a = pg.evaluate(JS_ST)
        print("A 框数=%s（期望 0）" % a["nbox"])
        print("   bbox %.1f x %.1f  角=%s" % (a["w"], a["h"],
              ["(%.1f,%.1f)" % (p[0], p[1]) for p in a["wc"]]))
        print("   物理体 %.1f x %.1f  parts=%s" % (a["mbW"], a["mbH"], a["nparts"]))
        print("   arcs: r=%s rx=%s ry=%s" % (a["r"], a["rx"], a["ry"]))

        # B/C：拖 2 号角（右下）往右下 +120/+80
        ci = 2
        gx, gy = a["wc"][ci]
        pg.mouse.move(round(gx), round(gy))
        pg.wait_for_timeout(200)
        h = pg.evaluate(JS_ST)
        print("B 悬停角%d ⇒ 手柄 on=%s edge=%s（期望 c%d）" % (ci, h["resOn"], h["edge"], ci))
        pg.mouse.down()
        pg.wait_for_timeout(80)
        for i in range(1, 9):
            pg.mouse.move(round(gx + 120 * i / 8.0), round(gy + 80 * i / 8.0))
            pg.wait_for_timeout(30)
        pg.mouse.up()
        pg.wait_for_timeout(300)
        b = pg.evaluate(JS_ST)
        print("C 拖后 bbox %.1f x %.1f（期望 %.1f x %.1f）" % (b["w"], b["h"], a["w"] + 120, a["h"] + 80))
        print("   物理体 %.1f x %.1f（期望 %.1f x %.1f，含两侧墨厚）"
              % (b["mbW"], b["mbH"], b["w"] + 4.65, b["h"] + 4.65))
        for i in range(4):
            dx = b["wc"][i][0] - a["wc"][i][0]
            dy = b["wc"][i][1] - a["wc"][i][1]
            tag = "★定点(应≈0)" if i == (ci + 2) % 4 else "被拖的角(应≈+120/+80)" if i == ci else "旁角"
            print("   角%d 位移 (%+.2f,%+.2f)  %s" % (i, dx, dy, tag))
        print("   arcs: r=%s rx=%.2f ry=%.2f" % (b["r"], b["rx"] or -1, b["ry"] or -1))
        pg.evaluate("()=>{wEnterEdit(__B,false);}")
        pg.wait_for_timeout(200)

    print("=" * 70)
    print("pageerrors:", errs[:3])
