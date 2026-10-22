# -*- coding: utf-8 -*-
"""R131-63 诊断：能否通过浏览器参数让 headless 的 maxTouchPoints=0（即面板不折叠）。"""
import os, sys
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = "file:///" + os.path.abspath(BASE).replace("\\", "/")

VARIANTS = [
  ("default launch()",            {}, {}),
  ("has_touch=False",             {"has_touch": False}, {}),
  ("args=--touch-events=disabled",{}, {"args":["--touch-events=disabled"]}),
  ("args=--disable-touch-events", {}, {"args":["--disable-touch-events"]}),
]
for name, kw, lkw in VARIANTS:
    with sync_playwright() as p:
        br = p.chromium.launch(**lkw)
        ctx = br.new_context(viewport={"width":1200,"height":860}, **kw)
        pg = ctx.new_page()
        pg.goto(URL); pg.wait_for_timeout(400)
        out = pg.evaluate("()=>({tp:navigator.maxTouchPoints, ts:('ontouchstart' in window), uiTouch:uiTouch(), cls:document.body.className})")
        print("%-32s %s" % (name, out))
        br.close()
