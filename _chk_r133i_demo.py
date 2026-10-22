# -*- coding: utf-8 -*-
"""_chk_r133i_demo.py —— 渲染核验生成的演示页（图片有没有坏、有没有 JS 异常）。"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "R133i_回放演示.html").replace(os.sep, "/")

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1180, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(1500)
    print("title      :", pg.title())
    print("imgs total :", pg.evaluate("()=>document.images.length"))
    print("imgs broken:", pg.evaluate(
        "()=>{var n=0;for(var i=0;i<document.images.length;i++)"
        "{if(!document.images[i].naturalWidth)n++;}return n;}"))
    print("scrollH    :", pg.evaluate("()=>document.body.scrollHeight"))
    print("video      :", pg.evaluate(
        "()=>{var v=document.querySelector('video');if(!v)return 'none';"
        "return v.readyState+'/'+(v.duration||0);}"))
    print("videosrc   :", pg.evaluate(
        "()=>{var s=document.querySelector('video source');return s?s.getAttribute('src'):'none';}"))
    print("errs       :", errs)
    pg.screenshot(path="_shot_r133i_demo_page_top.png")
    pg.evaluate("()=>window.scrollTo(0,1500)"); pg.wait_for_timeout(400)
    pg.screenshot(path="_shot_r133i_demo_page_mid.png")
    b.close()
print("DONE")
