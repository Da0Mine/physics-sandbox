# -*- coding: utf-8 -*-
"""诊断（只报 DONE，不入册）：R133d-5 —— 「符号物体」场景下 R133d 是否真的修好。

★用法：python _diag_r133d5_symobj.py [html路径]   （默认 index.html）
  对**旧版备份**跑同一支脚本应当看到 `trailOn` 落在**字母**上、点数恒 0 ⇒ 证明尺子有效。

场景：公式示例 `mg`（`spawnWhole(WHOLE_PRESETS[0])`）—— 体 B 带 massG 字母 g，
      `g.inBody=true, g.body===B`。真实产品路径是 `openMenu(x,y,B,g)` → 「参数」→
      `openParams(B,g)` ⇒ `trailTarget()` 返回**字母**。
R133d 的规格：面板上的胶囊写的是**宿主体 B**，不是字母；且 B 是公式体（无 mb）⇒ 不冻结 ⇒ 这一行应当出现。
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

    # ---- 夹具：公式示例 mg ----
    #   ★落点必须**贴近地面**：从 H/2=430 那种高度砸下来会「撞墙分裂」——
    #     实测 y=180 落地后 `nGlyph:0 / inBodies:-1`（整块解体成自由字母，句柄成陈旧引用），
    #     而 y=groundY-160 / -70 / -30 三种落点 1.6s 后仍 `nGlyph:2 / gBodyIsB:True`。
    ini = pg.evaluate("""()=>{
      if(typeof clearAll==='function')clearAll();
      var B=spawnWhole(WHOLE_PRESETS[0],360,groundY-150);
      var g=B.massG||B.glyphs[0];
      window.__B=B; window.__G=g;
      return {name:WHOLE_PRESETS[0].name,
              nGlyph:B.glyphs.length,
              gType:g.type, gInBody:!!g.inBody, gBodyIsB:g.body===B,
              bHasMb:!!B.mb, bFixed:!!B.fixed, bDead:!!B.dead,
              frozen:trailFrozen(B),
              ownerIsB:trailOwner(g)===B};}""")
    say("  夹具:", ini)

    # ---- 稳定性：公式体 1.5s 内会不会解体 ----
    pg.wait_for_timeout(1500)
    stab = pg.evaluate("""()=>({dead:!!window.__B.dead, nGlyph:window.__B.glyphs.length,
      gBodyIsB:window.__G.body===window.__B, gInBody:!!window.__G.inBody,
      x:Math.round(window.__B.x), y:Math.round(window.__B.y),
      inBodies:bodies.indexOf(window.__B)})""")
    say("  1.5s 后稳定性:", stab)

    # ---- 走真实产品路径：openParams(B, 字母) ----
    #   ★本探针要能跑**旧版备份**（旧版没有 `trailOwner`，直接引用会 ReferenceError）⇒
    #     归一公式在这里**内联**写一遍，两版都能读。
    pg.evaluate("()=>{openParams(window.__B, window.__G);"
                "window.__O=(window.__G.inBody&&window.__G.body)?window.__G.body:window.__G;"
                "return true;}")
    pg.wait_for_timeout(300)
    row = pg.evaluate("""()=>({has:!!document.getElementById('ptrail'),
      label:document.getElementById('ptrail')?(document.querySelector('#ptrail .plab')||{}).textContent:null,
      tgt:trailTarget()===window.__G,
      ownerIsB:window.__O===window.__B,
      gOn:(typeof window.__G.trailOn==='undefined'?'undefined':String(window.__G.trailOn)),
      bOn:(typeof window.__B.trailOn==='undefined'?'undefined':String(window.__B.trailOn))})""")
    say("  面板(w/字母):", row)

    # ---- 真实点击胶囊 ----
    e = None
    try:
        pg.locator("#ptrail .tsw").click(timeout=8000)
    except Exception as ex:
        e = str(ex)[:140]
    # 让它一直滑动（公式体 `vx` 就是真实速度状态；落地后靠地面摩擦 0.01 会慢慢停）
    pg.evaluate("()=>{window.__B.vx=6;window.__B.vy=0;return true;}")
    pg.wait_for_timeout(1400)
    after = pg.evaluate("""()=>({gOn:(typeof window.__G.trailOn==='undefined'?'undefined':String(window.__G.trailOn)),
      bOn:(typeof window.__B.trailOn==='undefined'?'undefined':String(window.__B.trailOn)),
      bEn:!!trailEnabled(window.__B), gEn:!!trailEnabled(window.__G),
      bPts:(window.__B.trail?window.__B.trail.length:-1),
      gPts:(window.__G.trail?window.__G.trail.length:-1)})""")
    say("  点击后:", after, ("  点击异常=%s" % e) if e else "")

    # ---- 再点一下：关掉要连已采的点一起清（且仍清的是本体）----
    try:
        pg.locator("#ptrail .tsw").click(timeout=8000)
    except Exception as ex:
        pass
    pg.wait_for_timeout(300)
    off = pg.evaluate("""()=>({gOn:(typeof window.__G.trailOn==='undefined'?'undefined':String(window.__G.trailOn)),
      bOn:(typeof window.__B.trailOn==='undefined'?'undefined':String(window.__B.trailOn)),
      bPts:(window.__B.trail?window.__B.trail.length:-1)})""")
    say("  再点(关)后:", off)

    verdict = (after["bOn"] == "1" and after["gOn"] == "undefined"
               and after["bPts"] > 1 and off["bOn"] == "2" and off["bPts"] == 0)
    say("★★ 判定：开关落在**本体**、出点、关掉连点一起清 ⇒ %s"
        % ("修好 ✅" if verdict else "仍未修 ❌"))
    say("PAGEERRORS:", errs if errs else "无")
    say("DONE")
    b.close()
