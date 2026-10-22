# -*- coding: utf-8 -*-
"""探针③：右键落在**手柄元素**上时，`contextmenu` 会不会到达画布？

`.wres` 是 `cv` 的**兄弟节点**（不是子节点）⇒ 落在它上面的 `contextmenu` 不会冒泡到 `cv`
⇒ `cv` 的菜单 handler 不触发 ⇒ 菜单不弹。这只加 `pointerdown` 的左键守卫**修不掉**。

量：往 `#wres` / `#cv` 各派发一次 contextmenu，看 `#menu` 是否打开。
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
  return {ok:!!B.mb};
}
"""

JS_FIRE = r"""(sel)=>{
  var el=document.querySelector(sel);
  if(!el)return {err:'no-el'};
  var B=__B;
  var x=B.x+B.rad, y=B.y;                     // 圆右缘 = 手柄所在处
  var ev=new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:x,clientY:y,button:2});
  var reached=false;
  el.dispatchEvent(ev);
  return {fired:true, target:el.id||el.tagName, at:[x,y]};
}
"""

JS_ST = r"""
()=>({
  menu: document.getElementById('menu').classList.contains('on'),
  pbox: pbox.classList.contains('on'),
  wresOn: document.getElementById('wres').classList.contains('on'),
  wresPE: getComputedStyle(document.getElementById('wres')).pointerEvents,
  elAtEdge: (function(){var B=__B;var e=document.elementFromPoint(B.x+B.rad,B.y);
     return e?(e.id||e.tagName+'.'+e.className):null;})(),
  wedit: !!__B.wedit
})
"""

with Suite(viewport=(1400, 1200), html="index.html") as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_function("typeof openParams === 'function'", timeout=30000)
    pg.wait_for_timeout(600)
    pg.evaluate(JS_SETUP)
    pg.wait_for_timeout(300)
    pg.locator("#psize [data-sizesw]").click(timeout=8000)
    pg.wait_for_timeout(350)

    # 指针移到圆右缘（让手柄出现）
    c = pg.evaluate("()=>({x:__B.x,y:__B.y,rad:__B.rad})")
    pg.mouse.move(c["x"] + c["rad"], c["y"])
    pg.wait_for_timeout(250)
    print("① 悬停圆右缘:", pg.evaluate(JS_ST))

    print()
    print("② 往 #wres（手柄）派发 contextmenu:")
    pg.evaluate(JS_FIRE, "#wres")
    pg.wait_for_timeout(250)
    print("   ⇒", pg.evaluate(JS_ST))

    pg.evaluate("()=>{closeMenu();}")
    pg.wait_for_timeout(150)
    print("③ 往 #cv（画布）派发 contextmenu（对照）:")
    pg.evaluate(JS_FIRE, "#cv")
    pg.wait_for_timeout(250)
    print("   ⇒", pg.evaluate(JS_ST))

    print()
    print("④ 该点真正命中的元素（elementFromPoint）:", pg.evaluate(JS_ST)["elAtEdge"])
