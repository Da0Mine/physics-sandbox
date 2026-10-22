# -*- coding: utf-8 -*-
from playwright.sync_api import sync_playwright
import os
with sync_playwright() as p:
    br=p.chromium.launch()
    pg=br.new_page(viewport={"width":1100,"height":900})
    pg.goto("file:///"+os.path.abspath("index.html").replace("\\","/"))
    pg.wait_for_timeout(900)
    pg.evaluate("()=>{if(typeof openSettings==='function')openSettings();}")
    pg.wait_for_timeout(400)
    pg.screenshot(path="_shot_settings.png",clip={"x":150,"y":100,"width":800,"height":700})
    pg.evaluate("()=>{if(typeof setUIMode==='function')setUIMode('desktop');}")
    pg.wait_for_timeout(300)
    pg.screenshot(path="_shot_panel.png",clip={"x":830,"y":0,"width":270,"height":420})   # 面板布局（第4格留空）
    pg.evaluate("()=>{if(typeof setUIMode==='function')setUIMode('touch');if(typeof closeSettings==='function')closeSettings();}")
    pg.wait_for_timeout(400)
    pg.wait_for_timeout(200)
    pg.screenshot(path="_shot_toggle.png",clip={"x":880,"y":0,"width":220,"height":160})
    br.close()
print("shots ok")
