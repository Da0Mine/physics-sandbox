# -*- coding: utf-8 -*-
"""诊断（只报 DONE，不入册）：R133d-8 —— 把 U13 的**最终夹具**跑通（先开开关、再让它动）。

★时间线（每一步都实测过）：
  ① 公式示例 `mg` 从 `groundY-150` 出生 ⇒ 落地后**稳定不解体**（`nGlyph:2 / gBodyIsB:True`）。
  ② 面板走真实产品路径 `openParams(B, 字母)`（= `openMenu` → 「参数」）。
  ③ **真实点击**胶囊 ⇒ R133d 应把 `trailOn=1` 写在**本体 B** 上。
  ④ 再让它动：把 B 抬到 `groundY-200`（`vy=0`）⇒ 落 200px 留点。
     ★为什么不靠出生那一次下落：`trailPush` 有门控 `if(!trailEnabled(ent))return;`
       ⇒ **开关打开之前走过的位移一个点都不记**（实测：落地后才开关 ⇒ 点数 1）。
"""
import os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REL = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = "file:///" + os.path.join(HERE, REL).replace("\\", "/")
say = lambda *a: print(*a, flush=True)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    say("== 目标文件:", REL)

    ini = pg.evaluate("""()=>{
      if(typeof clearAll==='function')clearAll();
      var B=spawnWhole(WHOLE_PRESETS[0],300,groundY-150);
      var g=B.massG||B.glyphs[0];
      window.__B=B; window.__G=g;
      return {nGlyph:B.glyphs.length,gInBody:!!g.inBody,gBodyIsB:g.body===B,
              bHasMb:!!B.mb,inBodies:bodies.indexOf(B)};}""")
    pg.wait_for_timeout(1200)                      # 等它落地、稳定
    st = pg.evaluate("""()=>({dead:!!window.__B.dead,nGlyph:window.__B.glyphs.length,
      gBodyIsB:window.__G.body===window.__B,inBodies:bodies.indexOf(window.__B),
      y:Math.round(window.__B.y),gy:groundY})""")
    say("  夹具:", ini, "→ 稳定后:", st)

    # ②③ 面板挂字母 → 真实点击胶囊
    pg.evaluate("()=>{openParams(window.__B, window.__G);return true;}")
    pg.wait_for_timeout(220)
    e = None
    try:
        pg.locator("#ptrail .tsw").click(timeout=8000)
    except Exception as ex:
        e = str(ex)[:140]
    pg.wait_for_timeout(220)
    after_on = pg.evaluate("""()=>({gOn:(typeof window.__G.trailOn==='undefined'?'undefined':String(window.__G.trailOn)),
      bOn:(typeof window.__B.trailOn==='undefined'?'undefined':String(window.__B.trailOn)),
      bEn:!!trailEnabled(window.__B),
      ptsNow:(window.__B.trail?window.__B.trail.length:0)})""")
    say("  点开开关:", after_on, ("  异常=%s" % e) if e else "")

    # ④ 先开开关、再让它动
    pg.evaluate("()=>{window.__B.y=groundY-200;window.__B.vy=0;window.__B.vx=0;return true;}")
    pg.wait_for_timeout(1300)
    moved = pg.evaluate("""()=>({pts:(window.__B.trail?window.__B.trail.length:0),
      y:Math.round(window.__B.y),gPts:(window.__G.trail?window.__G.trail.length:-1),
      nGlyph:window.__B.glyphs.length,gBodyIsB:window.__G.body===window.__B,
      inBodies:bodies.indexOf(window.__B)})""")
    say("  先开后动 → 点数:", moved)

    # 关掉：连点一起清、仍清本体
    try:
        pg.locator("#ptrail .tsw").click(timeout=8000)
    except Exception:
        pass
    pg.wait_for_timeout(300)
    off = pg.evaluate("""()=>({gOn:(typeof window.__G.trailOn==='undefined'?'undefined':String(window.__G.trailOn)),
      bOn:(typeof window.__B.trailOn==='undefined'?'undefined':String(window.__B.trailOn)),
      pts:(window.__B.trail?window.__B.trail.length:0),
      en:!!trailEnabled(window.__B)})""")
    say("  再点(关):", off)

    verdict = (after_on["bOn"] == "1" and after_on["gOn"] == "undefined"
               and moved["pts"] >= 20 and moved["gPts"] == -1
               and off["bOn"] == "2" and off["pts"] == 0 and off["en"] is False)
    say("★★ 判定：开关→本体、本体出点、关掉连点一起清 ⇒ %s"
        % ("✅ 规格成立" if verdict else "❌ 规格不成立"))
    say("PAGEERRORS:", errs if errs else "无")
    say("DONE")
    b.close()
