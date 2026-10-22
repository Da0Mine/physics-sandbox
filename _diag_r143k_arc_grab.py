# -*- coding: utf-8 -*-
"""临时诊断（不入册）：复刻守卫 E26 的夹具，量「按下那一刻到底点到了谁」。

守卫里 E26a 亮了（`#wres.on=True`、edge=arcrad），但 E26c/E26e 说明 `grab.kind==='wres'`
**没被设上**（半径没变、手柄中途熄了）。本脚本把那一刻的 DOM 队列一次量出来：
  · `#wres` 的 rect（画在哪）
  · `document.elementFromPoint(mid)`（真的点到谁）
  · `hoverW._nm / hoverW.wedit / hoverW.mb.isStatic`
  · `grab.kind`（按下后）
末行：`R143K_ARCGRAB: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

SETUP = r"""()=>{
  clearAll(); GRAV=2600;
  var r=shapeDefault('arc',600,300);
  var B=mkBoundary(r.pts,{shape:'arc',closed:false,ell:r.ell});
  window.__B=B; openParams(B,null);
  return {ok:!!B.mb};
}"""

JS = r"""()=>{
  var B=__B,e=B.ell,wc=arcWorldCenter(B),s=wArcState(B);
  var c=Math.cos(B.th||0),sn=Math.sin(B.th||0);
  function ptW(a){var ex=e.lcx+Math.cos(a)*e.rx,ey=e.lcy+Math.sin(a)*e.ry;
    return [B.x+ex*c-ey*sn,B.y+ex*sn+ey*c];}
  var w=document.getElementById('wres'),rc=w.getBoundingClientRect();
  return {r:s.r,deg:s.deg,mid:ptW((e.a0+e.a1)/2),ctr:[wc.x,wc.y],
          wresOn:w.classList.contains('on'),edge:w.getAttribute('data-edge'),
          rect:[+rc.x.toFixed(1),+rc.y.toFixed(1),+rc.width.toFixed(1),+rc.height.toFixed(1)],
          hoverW:(typeof hoverW!=='undefined'&&hoverW)?(hoverW._nm||hoverW.wshape):null,
          wedit:(typeof hoverW!=='undefined'&&hoverW)?!!hoverW.wedit:null,
          static:(typeof hoverW!=='undefined'&&hoverW&&hoverW.mb)?!!hoverW.mb.isStatic:null,
          grabK:(typeof grab!=='undefined'&&grab)?grab.kind:null,
          at:(typeof pointer!=='undefined')?[pointer.x,pointer.y]:null};
}"""


def main():
    tgt = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=tgt, viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        pg.evaluate(SETUP)
        pg.wait_for_timeout(300)
        pg.locator("#psize [data-sizesw]").click(timeout=8000)
        pg.wait_for_timeout(300)
        a = pg.evaluate(JS)
        print("建弧后：r=%s deg=%s mid=%s ctr=%s" % (a["r"], a["deg"], a["mid"], a["ctr"]))
        mx, my = a["mid"]
        pg.mouse.move(round(mx), round(my))
        pg.wait_for_timeout(250)
        b = pg.evaluate(JS)
        print("悬停中点后：wresOn=%s edge=%s rect=%s hoverW=%s wedit=%s static=%s"
              % (b["wresOn"], b["edge"], b["rect"], b["hoverW"], b["wedit"], b["static"]))
        hit = pg.evaluate("()=>{var e=document.elementFromPoint(%d,%d);"
                          "return e?(e.id||e.className||e.tagName):null;}" % (round(mx), round(my)))
        print("elementFromPoint(%d,%d) = %s" % (round(mx), round(my), hit))
        # 面板几何（怀疑挡住）
        print("面板几何：", pg.evaluate("""()=>{
          var p=document.getElementById('pbox'),rc=p.getBoundingClientRect();
          return {rect:[+rc.x.toFixed(0),+rc.y.toFixed(0),+rc.width.toFixed(0),+rc.height.toFixed(0)],
                  z:getComputedStyle(p).zIndex, disp:getComputedStyle(p).display};}"""))
        pg.mouse.down()
        pg.wait_for_timeout(120)
        c = pg.evaluate(JS)
        print("按下后：grabK=%s wresOn=%s edge=%s" % (c["grabK"], c["wresOn"], c["edge"]))
        pg.mouse.move(round(mx + 40), round(my + 40))
        pg.wait_for_timeout(150)
        d = pg.evaluate(JS)
        print("拖 40,40 后：r=%s grabK=%s wresOn=%s pointer=%s" % (d["r"], d["grabK"], d["wresOn"], d["at"]))
        pg.mouse.up()
        pg.wait_for_timeout(200)
        print("R143K_ARCGRAB:", True)


if __name__ == "__main__":
    main()
