# -*- coding: utf-8 -*-
"""探针②：真右键复现「打开尺寸编辑后，再右键圆，参数面板不出来」。

三种前置态各试一次：
  A 未开编辑（对照）
  B 开了编辑、面板仍开着
  C 开了编辑、面板已关（点空白处关掉）
每次：真右键**圆边缘**（nearInk 命中点）⇒ 量 `.menu` 是否弹出、`#pbox` 是否打开。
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
  return {ok:!!B.mb};
}
"""

JS_ST = r"""
()=>({
  menu: document.getElementById('menu').classList.contains('on'),
  menuItems: (function(){var m=document.getElementById('menu');
     return m?m.querySelectorAll('.menu-item:not(.hide)').length:null;})(),
  pbox: pbox.classList.contains('on'),
  wedit: !!__B.wedit,
  isStatic: !!(__B.mb&&__B.mb.isStatic),
  grab: (typeof grab!=='undefined'&&grab)?grab.kind:null,
  bx: __B.x, by: __B.y, rad: __B.rad,
  inBodies: bodies.indexOf(__B),
  nbodies: bodies.length,
  inkAtEdge: nearInk(__B, __B.x+__B.rad, __B.y)
})
"""

with Suite(viewport=(1400, 1200), html="index.html") as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_function("typeof openParams === 'function'", timeout=30000)
    pg.wait_for_timeout(600)
    pg.evaluate(JS_SETUP)
    pg.wait_for_timeout(300)
    pg.evaluate("()=>{openParams(__B,null);}")
    pg.wait_for_timeout(300)

    def right_click_edge(tag):
        st = pg.evaluate(JS_ST)
        # 圆右缘（nearInk 命中点）
        ex, ey = st["bx"] + st["rad"], st["by"]
        pg.mouse.move(ex, ey)
        pg.wait_for_timeout(150)
        pg.mouse.click(ex, ey, button="right")
        pg.wait_for_timeout(350)
        r = pg.evaluate(JS_ST)
        print("%-28s 右键前[menu=%s pbox=%s]  ⇒  右键后[menu=%s 项=%s pbox=%s grab=%s]"
              % (tag, st["menu"], st["pbox"], r["menu"], r["menuItems"], r["pbox"], r["grab"]))
        print("     inBodies=%s/%s inkAtEdge=%s" % (r["inBodies"], r["nbodies"], r["inkAtEdge"]))
        return r

    print("== A 未开编辑 ==")
    right_click_edge("A1 右键圆边缘")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    pg.evaluate("()=>{closeMenu();openParams(__B,null);}")
    pg.wait_for_timeout(250)

    print("== B 开了编辑（面板仍开）==")
    pg.locator("#psize [data-sizesw]").click(timeout=8000)
    pg.wait_for_timeout(350)
    right_click_edge("B1 右键圆边缘")

    print("== C 开了编辑 + 面板已关 ==")
    pg.evaluate("()=>{closeMenu();pbox.classList.remove('on');}")
    pg.wait_for_timeout(250)
    right_click_edge("C1 右键圆边缘")

    print()
    print("== D 绕开右键事件：直调 openMenu（区分「事件没到」vs「openMenu 不工作」）==")
    st = pg.evaluate(JS_ST)
    pg.evaluate("()=>{openMenu(%f,%f,__B,null);}" % (st["bx"] + st["rad"] + 30, st["by"] + 30))
    pg.wait_for_timeout(300)
    r = pg.evaluate(JS_ST)
    print("D1 直调 openMenu ⇒ menu=%s 项=%s pbox=%s" % (r["menu"], r["menuItems"], r["pbox"]))
    if r["menu"]:
        # 点「参数」项（真鼠标）
        box = pg.evaluate("""()=>{var it=null,ns=document.querySelectorAll('#menu .menu-item');
            for(var i=0;i<ns.length;i++){if(ns[i].getAttribute('data-act')==='param')it=ns[i];}
            if(!it)return null;var q=it.getBoundingClientRect();
            return [q.left+q.width/2,q.top+q.height/2];}""")
        print("   参数项坐标 =", box)
        if box:
            pg.mouse.click(box[0], box[1])
            pg.wait_for_timeout(400)
            r2 = pg.evaluate(JS_ST)
            print("D2 点「参数」 ⇒ menu=%s pbox=%s" % (r2["menu"], r2["pbox"]))
