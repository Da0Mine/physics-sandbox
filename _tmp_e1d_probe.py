# -*- coding: utf-8 -*-
"""_tmp_e1d_probe.py —— 一次性侦察（**只读，不改产品**）E① 第四轮：**真触屏上下文**。

前三轮的会话都是「无触摸能力」的桌面上下文（第二轮 C 组只切了 `UI_MODE='touch'` 这个
产品开关，浏览器本身仍不产生 touch 事件）。本轮用 `has_touch=True + is_mobile=True`
建上下文，黑洞在场时用 **`touchscreen.tap`** 真发 touch 事件点把手。
纪律：探针绝不抛异常。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import file_url, BOOT      # noqa: E402

from playwright.sync_api import sync_playwright   # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIND_IX = ("()=>{ for (var i=0;i<WHOLE_PRESETS.length;i++){var p=WHOLE_PRESETS[i];"
           "if(/史瓦西/.test((p.name||'')+(p.note||'')+(p.tex||'')))return i;} return -1; }")
SPAWN = ("(a)=>{ try{var B=spawnWhole(WHOLE_PRESETS[a], W/2, H/2); "
         "return B?{bh:!!B.bh,x:Math.round(B.x),y:Math.round(B.y)}:null;}catch(e){return String(e);} }")

TG = """()=>{
  var t=document.getElementById('panelToggle');
  var r=t.getBoundingClientRect();
  var cx=Math.round(r.left+r.width/2), cy=Math.round(r.top+r.height/2);
  var el=document.elementFromPoint(cx,cy);
  return {cx:cx,cy:cy,
    touch:('ontouchstart' in window), mtp:navigator.maxTouchPoints,
    uiTouch:(typeof uiTouch==='function')?uiTouch():null,
    bodyCls:document.body.className,
    folded:document.body.classList.contains('touch-panel-folded'),
    open:t.classList.contains('open'),
    hit:(el?(el.id||el.tagName):null)};}"""

BHS = ("()=>({live:(function(){var n=0;for(var i=0;i<bodies.length;i++){var b=bodies[i];"
       "if(b.bh&&!b.bh.dead)n++;}return n;})(),stage:(function(){for(var i=0;i<bodies.length;i++){"
       "var b=bodies[i];if(b.bh&&!b.bh.dead)return b.bh.stage;}return -1;})()})")

peers = []
try:
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        ctx = br.new_context(viewport={"width": 1400, "height": 900},
                             has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        pg.add_init_script(BOOT)
        pg.on("pageerror", lambda e: peers.append(str(e)))
        pg.goto(file_url(HTML))
        pg.wait_for_timeout(500)

        ix = pg.evaluate(FIND_IX)
        pg.evaluate("()=>{try{setUIMode('touch');}catch(e){}return 1;}")
        pg.wait_for_timeout(300)
        # 展开面板（产品自己的把手，元素级 click）
        pg.evaluate("()=>{var t=document.getElementById('panelToggle');"
                    "if(document.body.classList.contains('touch-panel-folded')&&t)t.click();}")
        pg.wait_for_timeout(400)
        print("[ctx] %s" % json.dumps(pg.evaluate(TG), ensure_ascii=False))

        print("\n===== T0 无黑洞 · tap 对照 =====")
        s = pg.evaluate(TG)
        pg.touchscreen.tap(s["cx"], s["cy"])
        pg.wait_for_timeout(300)
        a = pg.evaluate(TG)
        print("    tap -> folded %s -> %s" % (s["folded"], a["folded"]))
        s = pg.evaluate(TG)
        pg.touchscreen.tap(s["cx"], s["cy"])
        pg.wait_for_timeout(300)
        print("    tap 回 -> folded %s" % pg.evaluate(TG)["folded"])

        print("\n===== T1 黑洞在场 · tap =====")
        print("spawn ->", pg.evaluate(SPAWN, ix))
        pg.wait_for_timeout(1600)          # 真实等到 stage 1
        print("[bh] %s" % json.dumps(pg.evaluate(BHS), ensure_ascii=False))
        s = pg.evaluate(TG)
        pg.touchscreen.tap(s["cx"], s["cy"])
        pg.wait_for_timeout(300)
        a = pg.evaluate(TG)
        print("    tap -> folded %s -> %s  (hit=%s)" % (s["folded"], a["folded"], a["hit"]))

        print("\n===== T2 黑洞在场 · tap 连续 5 次 =====")
        flip = 0
        for k in range(5):
            s = pg.evaluate(TG)
            pg.touchscreen.tap(s["cx"], s["cy"])
            pg.wait_for_timeout(220)
            a = pg.evaluate(TG)
            if a["folded"] != s["folded"]:
                flip += 1
            else:
                print("    !! 第%d 次没翻转（停 %s，hit=%s）" % (k + 1, a["folded"], a["hit"]))
        print("    翻转次数 = %d/5" % flip)

        print("\npageerrors=%s" % peers[:3])
        ctx.close()
        br.close()
except Exception as e:
    print("PROBE_EXC: %r" % (e,))
print("E1D_PROBE_DONE: True")
