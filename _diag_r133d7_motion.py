# -*- coding: utf-8 -*-
"""诊断（只报 DONE，不入册）：R133d-7 —— 落地后的符号物体到底还动不动、点数怎么涨。
逐 200ms 打印 x / vx / trail 点数 / enabled。
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")
say = lambda *a: print(*a, flush=True)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    pg.evaluate("""()=>{
      if(typeof clearAll==='function')clearAll();
      var B=spawnWhole(WHOLE_PRESETS[0],360,groundY-150);
      window.__B=B; window.__G=B.massG;
      B.trailOn=1;                       // 直接开（绕过面板，只看**采样本身**）
      return true;}""")
    for i in range(9):
        pg.wait_for_timeout(200)
        r = pg.evaluate("""()=>({x:Math.round(window.__B.x*10)/10, y:Math.round(window.__B.y*10)/10,
          vx:Math.round(window.__B.vx*100)/100, vy:Math.round(window.__B.vy*100)/100,
          pts:(window.__B.trail?window.__B.trail.length:0),
          en:!!trailEnabled(window.__B), last:(window.__B.trailLast?1:0)})""")
        say("  T+%dms" % ((i+1)*200), r)

    say("  --- 现在给一个横向速度 vx=8 ---")
    pg.evaluate("()=>{window.__B.vx=8;window.__B.vy=0;return true;}")
    for i in range(7):
        pg.wait_for_timeout(200)
        r = pg.evaluate("""()=>({x:Math.round(window.__B.x*10)/10, vx:Math.round(window.__B.vx*100)/100,
          pts:(window.__B.trail?window.__B.trail.length:0)})""")
        say("  T+%dms" % ((i+1)*200), r)

    say("PAGEERRORS:", errs if errs else "无")
    say("DONE")
    b.close()
