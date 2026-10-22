# -*- coding: utf-8 -*-
"""R133e 截图自测（只出图，不改产品）。

R133e 是**纯行为改动**（解散复位），**没有新控件、没有排版变化** ⇒ 唯一需要补图的是
`UPDATE_LOG` 多了一条内容：历史记录面板现在应有 **4 条**、最新在最上是 **R133e（2026-10-07 12:13）**
（`R133bc_人工验证清单.md` §七 6-4 / 6-5 的期望值就按这张图）。

出 2 张：① `_shot_r133e_hist.png`（桌面 1440）② `_shot_r133e_hist_390.png`（窄屏 390，验不撑破）
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")
OUT = lambda n: os.path.join(HERE, n)

READ_LOG = """()=>{
  var items = document.querySelectorAll('#histlist .histit');
  var first = items[0] || null;
  return {
    n: items.length,
    firstV: first ? (first.getAttribute('data-v') || first.textContent.slice(0,12)) : null,
    /* 产品数据源真值（不进判据，只打印） */
    log0v: (typeof UPDATE_LOG!=='undefined' && UPDATE_LOG[0]) ? UPDATE_LOG[0].v : null,
    log0t: (typeof UPDATE_LOG!=='undefined' && UPDATE_LOG[0]) ? UPDATE_LOG[0].t : null,
    sample: Array.prototype.slice.call(items,0,5).map(function(e){
      return (e.textContent||'').replace(/\\s+/g,' ').trim().slice(0,60);})
  };}"""

try:
    with sync_playwright() as pw:
        b = pw.chromium.launch()

        # ---------- ① 桌面 1440x900 ----------
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_function("typeof UPDATE_LOG !== 'undefined'", timeout=30000)
        pg.wait_for_timeout(700)
        pg.evaluate("()=>{document.getElementById('smenu').classList.add('on');return true;}")
        pg.wait_for_timeout(300)
        pg.locator("#histbtn").click(timeout=8000)
        pg.wait_for_timeout(400)
        pg.locator("#histbox").screenshot(path=OUT("_shot_r133e_hist.png"))
        r = pg.evaluate(READ_LOG)
        print("桌面 历史记录条目 =", r["n"])
        print("  最新一条 version =", r["firstV"], "| UPDATE_LOG[0] =", r["log0v"], r["log0t"])
        print("  前 5 条预览:")
        for s in r["sample"]:
            print("    -", s)
        ovf = pg.evaluate("()=>({sw:document.documentElement.scrollWidth,iw:innerWidth})")
        print("  桌面横向溢出:", ovf, "(sw<=iw 即可)")
        print("  PAGEERRORS:", errs if errs else "无")
        pg.close()

        # ---------- ② 窄屏 390x844 ----------
        pg2 = b.new_page(viewport={"width": 390, "height": 844})
        e2 = []
        pg2.on("pageerror", lambda e: e2.append(str(e)))
        pg2.goto(URL)
        pg2.wait_for_function("typeof UPDATE_LOG !== 'undefined'", timeout=30000)
        pg2.wait_for_timeout(700)
        pg2.evaluate("()=>{document.getElementById('smenu').classList.add('on');return true;}")
        pg2.wait_for_timeout(300)
        pg2.locator("#histbtn").click(timeout=8000)
        pg2.wait_for_timeout(400)
        pg2.locator("#histbox").screenshot(path=OUT("_shot_r133e_hist_390.png"))
        r2 = pg2.evaluate(READ_LOG)
        ovf2 = pg2.evaluate("()=>({sw:document.documentElement.scrollWidth,iw:innerWidth})")
        print("窄屏 历史记录条目 =", r2["n"], "| 横向溢出:", ovf2, "(sw<=iw 即可)")
        print("  PAGEERRORS(narrow):", e2 if e2 else "无")
        b.close()
    print("SHOT_R133E_DONE")
except Exception as ex:      # 截图脚本也不许把异常甩给调用方
    print("SHOT_R133E_ERROR:", type(ex).__name__, ex)
