# -*- coding: utf-8 -*-
"""间隔扫描：两次放置史瓦西公式相隔多久，门控才会生效？
输出「间隔 → 最终黑洞数」，用来判定用户 2.66s 的节奏到底能不能造出两个。"""
import json
from playwright.sync_api import sync_playwright

URL = "file:///D:/Workbuddy 工作文件/2026-09-03-15-20-58/index.html"
GAPS = [0, 100, 300, 500, 800, 1000, 1500, 2000, 2660, 4000]

FIND_IX = ("() => { for (var i=0;i<WHOLE_PRESETS.length;i++){var p=WHOLE_PRESETS[i];"
           "if(/史瓦西/.test((p.name||'')+(p.note||'')+(p.tex||'')))return i;} return -1; }")
COUNT = ("() => { var h=[]; for(var i=0;i<bodies.length;i++){var b=bodies[i];"
         "if(b&&b.bh)h.push(b.bh.stage);} return h; }")

rows = []
with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1400, "height": 900})
    ERR = []
    pg.on("pageerror", lambda e: ERR.append(str(e)))

    for gap in GAPS:
        pg.goto(URL)
        pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
        pg.wait_for_timeout(500)
        ix = pg.evaluate(FIND_IX)
        r1 = pg.evaluate("(a) => { var B=spawnWhole(WHOLE_PRESETS[a], W/2, H/2); return B?{bh:!!B.bh}:null; }", ix)
        if gap:
            pg.wait_for_timeout(gap)
        mid = pg.evaluate(COUNT)                       # 放第二个之前的状态
        r2 = pg.evaluate("(a) => { var B=spawnWhole(WHOLE_PRESETS[a], W/2+260, H/2); return B?{bh:!!B.bh}:null; }", ix)
        pg.wait_for_timeout(2500)
        fin = pg.evaluate(COUNT)
        rows.append((gap, r1, mid, r2, fin))
        print("间隔 %-5dms  公式1=%s  放2前洞=%-10s  公式2=%s  最终洞=%s" % (
            gap, r1, mid, r2, fin))

    print("\n报错:", ERR[:3])
    b.close()

print("\n=== 汇总 ===")
for gap, r1, mid, r2, fin in rows:
    print("  %5dms -> %d 个黑洞  %s" % (gap, len(fin), "★绕过成功" if len(fin) > 1 else "被拦住"))
