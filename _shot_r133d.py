# -*- coding: utf-8 -*-
"""R133d 截图自测（UI 改动必须截图；只出图，不改产品）。
出 5 张：① 符号物体面板（含轨迹行）② 固定体面板（**无**轨迹行）③ 历史记录（3 条，桌面）
        ④ 历史记录（390 宽窄屏）⑤ 符号物体「开了轨迹」的整屏（看轨迹真的画出来）
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")
OUT = lambda n: os.path.join(HERE, n)

with sync_playwright() as pw:
    b = pw.chromium.launch()

    # ---------- 桌面 1440x900 ----------
    pg = b.new_page(viewport={"width": 1440, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
    pg.wait_for_timeout(700)

    # ① 符号物体（公式示例 mg）的面板
    pg.evaluate("""()=>{
      if(typeof clearAll==='function')clearAll();
      var S=spawnWhole(WHOLE_PRESETS[0], 320, groundY-150);
      window.__S=S; window.__SG=S.massG||S.glyphs[0];
      openParams(S, window.__SG); return true;}""")
    pg.wait_for_timeout(1200)
    pg.locator("#ptrail .tsw").click(timeout=8000)
    pg.wait_for_timeout(300)
    pg.locator("#pbox").screenshot(path=OUT("_shot_r133d_1_symobj.png"))
    pg.evaluate("()=>{window.__S.y=groundY-210;window.__S.vy=0;window.__S.vx=0;return true;}")
    pg.wait_for_timeout(1500)
    pg.screenshot(path=OUT("_shot_r133d_5_trailon.png"))

    # ② 固定体的面板（应当**没有**运动轨迹那一行）
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      if(typeof clearAll==='function')clearAll();
      var o=shapeOutline('rect',300,200,420,60);
      var F=mkBoundary(o.pts,{shape:o.shape});
      F.fixed=true; window.__F=F; openParams(F); return true;}""")
    pg.wait_for_timeout(400)
    pg.locator("#pbox").screenshot(path=OUT("_shot_r133d_2_frozen.png"))

    # ③ 历史记录（桌面）
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      document.getElementById('smenu').classList.add('on');return true;}""")
    pg.wait_for_timeout(300)
    pg.locator("#histbtn").click(timeout=8000)
    pg.wait_for_timeout(400)
    pg.locator("#histbox").screenshot(path=OUT("_shot_r133d_3_hist.png"))
    n = pg.evaluate("()=>document.querySelectorAll('#histlist .histit').length")
    print("历史记录条目 =", n)
    ovf = pg.evaluate("()=>({sw:document.documentElement.scrollWidth,iw:innerWidth})")
    print("桌面横向溢出检查:", ovf)
    print("PAGEERRORS:", errs if errs else "无")
    pg.close()

    # ---------- 窄屏 390x844 ----------
    pg2 = b.new_page(viewport={"width": 390, "height": 844})
    e2 = []
    pg2.on("pageerror", lambda e: e2.append(str(e)))
    pg2.goto(URL)
    pg2.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
    pg2.wait_for_timeout(700)
    pg2.evaluate("()=>{document.getElementById('smenu').classList.add('on');return true;}")
    pg2.wait_for_timeout(300)
    pg2.locator("#histbtn").click(timeout=8000)
    pg2.wait_for_timeout(400)
    pg2.locator("#histbox").screenshot(path=OUT("_shot_r133d_4_narrow_hist.png"))
    ovf2 = pg2.evaluate("()=>({sw:document.documentElement.scrollWidth,iw:innerWidth})")
    print("窄屏横向溢出检查:", ovf2, "(sw<=iw 即可)")
    print("PAGEERRORS(narrow):", e2 if e2 else "无")
    b.close()
print("SHOT_DONE")
