# -*- coding: utf-8 -*-
"""诊断（只报 DONE，不入册）：R133d-9 —— 弹簧为什么被判 frozen？逐条读它的字段。"""
import os
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")
say = lambda *a: print(*a, flush=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = b.new_page(viewport={"width":1280,"height":860})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
    pg.wait_for_timeout(700)
    r = pg.evaluate("""()=>{
      if(typeof clearAll==='function')clearAll();
      var S=makeSpring(400,300,620,300);
      window.__S=S;
      var info={kind:S.kind, hasMb:!!S.mb,
                mbStatic:(S.mb?!!S.mb.isStatic:null),
                fixed:!!S.fixed, dead:!!S.dead,
                inBodies:bodies.indexOf(S),
                xs:(typeof S.x==='number')?S.x:null, ys:(typeof S.y==='number')?S.y:null,
                frozen:trailFrozen(S)};
      return info;}""")
    say("  弹簧字段:", r)
    # 让它动：拉长一端
    pg.evaluate("()=>{window.__S.e1.x+=80;window.__S.e1.y+=40;springSyncEnds(window.__S);return true;}")
    pg.wait_for_timeout(1200)
    r2 = pg.evaluate("""()=>({frozen:trailFrozen(window.__S),
      center:[Math.round((window.__S.e0.x+window.__S.e1.x)/2),Math.round((window.__S.e0.y+window.__S.e1.y)/2)],
      pts:(window.__S.trail?window.__S.trail.length:0)})""")
    say("  动过之后:", r2)
    # 强制开一下看会不会采到点
    pg.evaluate("()=>{window.__S.trailOn=1;return true;}")
    pg.wait_for_timeout(900)
    r3 = pg.evaluate("()=>({pts:(window.__S.trail?window.__S.trail.length:0),en:!!trailEnabled(window.__S)})")
    say("  强开 trailOn=1 后:", r3)
    say("PAGEERRORS:", errs if errs else "无"); say("DONE"); b.close()
