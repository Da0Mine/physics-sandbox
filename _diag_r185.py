# -*- coding: utf-8 -*-
"""R131-63 诊断：用 add_init_script 覆写 navigator.maxTouchPoints=0 ⇒ uiTouch 应为 false、面板回视口。"""
import os, sys
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = "file:///" + os.path.abspath(BASE).replace("\\", "/")
INIT = """
Object.defineProperty(navigator,'maxTouchPoints',{get:function(){return 0},configurable:true});
Object.defineProperty(navigator,'msMaxTouchPoints',{get:function(){return 0},configurable:true});
"""
with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width":1400,"height":900})
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    pg.goto(URL); pg.wait_for_timeout(500)
    print("A)", pg.evaluate("""()=>{
      var pan=document.getElementById('panel');var r=pan.getBoundingClientRect();
      return {UI_MODE:UI_MODE,uiTouch:uiTouch(),tp:navigator.maxTouchPoints,
              cls:document.body.className,
              rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],
              v:(function(){var e=[...pan.querySelectorAll('.char')].filter(function(q){return q.textContent==='v';})[0];
                 var q=e.getBoundingClientRect();return [Math.round(q.x),Math.round(q.y)];})()};}"""))
    p0 = pg.evaluate("""()=>{var e=[...document.querySelectorAll('#panel .char')]
      .filter(function(q){return q.textContent==='v';})[0];
      var r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}""")
    pg.mouse.move(p0[0],p0[1]);pg.mouse.down()
    pg.mouse.move((p0[0]+700)/2,(p0[1]+400)/2,steps=8)
    pg.mouse.move(700,400,steps=8);pg.wait_for_timeout(60);pg.mouse.up()
    pg.wait_for_timeout(1200)
    print("B) 拖出 v 之后:", pg.evaluate("()=>freeL.map(function(d){return d.ch;})"))
    # 再验 vt 拼接 / kx 拼接（产品侧）
    print("C) vt:", pg.evaluate("""()=>{
      var d=freeL.filter(function(q){return q.ch==='t';})[0];return d?[d.x,d.y]:null;}"""))
    br.close()
