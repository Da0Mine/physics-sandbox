# -*- coding: utf-8 -*-
"""R131-63 诊断：headless 里面板为什么在视口上方 —— uiTouch() 判定链 + body 类 + 面板 rect。"""
import os, sys
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = "file:///" + os.path.abspath(BASE).replace("\\", "/")
with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width":1200,"height":860})
    pg.goto(URL); pg.wait_for_timeout(500)
    print(pg.evaluate("""()=>{
      var pan=document.getElementById('panel');
      var r=pan.getBoundingClientRect();
      return {
        UI_MODE:UI_MODE,
        uiTouch:uiTouch(),
        hasTouchStart:('ontouchstart' in window),
        maxTouchPoints:navigator.maxTouchPoints,
        msMaxTouchPoints:navigator.msMaxTouchPoints,
        bodyClass:document.body.className,
        panelRect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],
        panelTransform:getComputedStyle(pan).transform,
        innerH:window.innerHeight
      };}"""))
    br.close()
