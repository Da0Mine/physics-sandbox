# -*- coding: utf-8 -*-
"""#7 `1791107280730` / #8 `1791107000992`
「从字符面板往画布连拖 N 次，画布上始终没有落下任何自由字母」机验。

真鼠标（page.mouse）从侧栏 dock 拖字符到画布；每次拖完等一会儿再数 freeL / bodies / 场源。
#7 的说明是「q」、场景「电荷源2」；#8 是「一直叠加」（23 次拖到同一小片区域）。
只打印，不下结论。用法： python _tmp_dockdrag.py
"""
import sys

sys.path.insert(0, r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
from _harness import Suite, dock_center, drag_letter  # noqa: E402

COUNT = r"""()=>{
  function r2(x){return (typeof x==='number'&&isFinite(x))?Math.round(x):null;}
  return {nFree:freeL.length, nBodies:bodies.length,
          freeCh:(freeL||[]).map(function(g){return g.ch;}).join(''),
          fields:(typeof FIELDS!=='undefined'&&FIELDS)?FIELDS.length:null,
          bodyKinds:bodies.map(function(b){return (b.kind||'?')+'@'+r2(b.x)+','+r2(b.y);}).join(' '),
          dockHidden:(function(){var n=0,es=document.querySelectorAll('#panel .char');
            for(var i=0;i<es.length;i++){if(es[i].style.display==='none')n++;}return n;})()};
}"""

CHARS = ["m", "v", "g", "a", "t", "q", "E", "I", "k", "x", "B", "r", "c"]

with Suite(viewport=(1400, 900), html="index.html") as s:
    pg = s.page
    pg.goto(s.url)          # ★Suite 不自动导航（探针自己 goto）
    pg.wait_for_timeout(600)
    pg.evaluate("()=>{try{setUIMode('desktop');applyUIModeClasses();}catch(e){}}")
    pg.wait_for_timeout(200)

    print("--- A：单个字符各拖一次（看哪几个落不下）---")
    for ch in CHARS:
        pg.evaluate("()=>{clearAll();}")
        pg.wait_for_timeout(120)
        p = dock_center(pg, ch)
        drag_letter(pg, ch, 700, 380)
        st = pg.evaluate(COUNT)
        print("  ch=%-3s dockFound=%-5s 拖后: nFree=%s nBodies=%s fields=%s freeCh=%-6s bodies=%s"
              % (ch, p is not None, st["nFree"], st["nBodies"], st["fields"],
                 st["freeCh"], st["bodyKinds"][:70]))

    print("--- B：#8 复刻——同一点连拖 23 次（字符 v）---")
    pg.evaluate("()=>{clearAll();}")
    pg.wait_for_timeout(120)
    for i in range(23):
        p = dock_center(pg, "v")
        if p is None:
            print("   第 %d 次：dock 里找不到 v，停" % (i + 1)); break
        pg.mouse.move(p[0], p[1]); pg.mouse.down()
        pg.mouse.move((p[0] + 820) / 2, (p[1] + 290) / 2, steps=6)
        pg.mouse.move(820, 290, steps=6); pg.wait_for_timeout(30); pg.mouse.up()
        pg.wait_for_timeout(200)
    st = pg.evaluate(COUNT)
    print("  23 次拖完: nFree=%s nBodies=%s freeCh=%s" % (st["nFree"], st["nBodies"], st["freeCh"]))
    print("  dockHidden=%s" % st["dockHidden"])

    print("pageerrors =", [e for e in s.pageerrors if "ResizeObserver" not in e][:4])
print("DOCKDRAG_PROBE_DONE")
