# -*- coding: utf-8 -*-
"""_tmp_r375_cover.py —— 确认「右键弹出的菜单盖住了刚被右键的那个字符」。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center  # noqa: E402
from _rig import Rig  # noqa: E402

with Rig(html=sys.argv[1] if len(sys.argv) > 1 else "index.html",
         viewport=(1400, 900)) as r:
    pg = r.page
    pg.evaluate("()=>1")
    for ch in ("q", "m", "v", "E"):
        c = dock_center(pg, ch)
        if not c:
            continue
        pg.mouse.click(c[0], c[1], button="right")
        pg.wait_for_timeout(260)
        d = pg.evaluate("""(ch)=>{var e=document.querySelector('#panel .char[textContent="'+ch+'"]')
            ||Array.prototype.filter.call(document.querySelectorAll('#panel .char'),
                 function(x){return (x.textContent||'').trim()===ch;})[0];
            var m=document.getElementById('menu');
            if(!e||!m)return {err:'miss'};
            var a=e.getBoundingClientRect(),b=m.getBoundingClientRect();
            return {cell:[+a.left.toFixed(0),+a.top.toFixed(0),+a.width.toFixed(0),+a.height.toFixed(0)],
                    menu:[+b.left.toFixed(0),+b.top.toFixed(0),+b.width.toFixed(0),+b.height.toFixed(0)],
                    covers:(b.left<=a.left&&b.top<=a.top&&
                            b.right>=a.right&&b.bottom>=a.bottom),
                    overlapPx:(function(){
                       var w=Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left));
                       var h=Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top));
                       return Math.round(w*h);})(),
                    onTop:(function(){var el=document.elementFromPoint(a.left+a.width/2,a.top+a.height/2);
                       return el?(el.id||el.className||el.tagName):'null';})()};}""", ch)
        print("  右键 %s ⇒ %s" % (ch, d))
        pg.keyboard.press("Escape"); pg.wait_for_timeout(120)
        pg.mouse.click(1000, 800); pg.wait_for_timeout(180)
    print("TMP_R375_DONE")
