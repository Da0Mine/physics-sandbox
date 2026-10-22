# -*- coding: utf-8 -*-
"""_diag_r133e_paneltoggle.py —— 「右上角托盘的下拉框按钮」(#panelToggle) 去哪了？

只报数、不判红、不写产品文件。用途：把「历代构建 × 三种交互模式」下的
`#panelToggle` / `#panel` 的**可见性与几何**一次拉平，用来回答两件事：
  ① 这个把手是**只在触屏版出现**（R131-27b 的设计），还是历轮真的把它弄丢了；
  ② 若它在触屏版也不见了，是 `touch-ui` 类没挂上，还是挂了但被 display/transform 藏掉。

读法：
  · `ui=auto/touch/desktop` 是 `UI_MODE`；`touch=uiTouch()` 是**实际生效**判定；
  · `tg_disp` = `#panelToggle` 的 computed display（`flex` 才可见）；
  · `pan_tf` = `#panel` 的 transform（触屏折叠态应为 `matrix(...)` 上移 -110%）；
  · `errs` = 载入期 pageerror（非空说明脚本早段就抛了，`applyUIModeClasses()` 可能没跑到）。
★一律 try/except 兜住，绝不抛异常；线上地址不通就跳过。
"""
import os, json
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))

LOCAL = [
    ("current",   "index.html"),
    ("R133dDraft", "backups/index_20261007_R133d_pre-frozenfix.html"),
    ("R133c",     "backups/index_20261007_R133c_pre-trailowner.html"),
    ("R133b",     "backups/index_20261007_R133b_pre-pr8.html"),
    ("R133",      "backups/index_20261007_R133_pre-trailui.html"),
    ("10v末态",   "backups/index_20261006_post-pend6554.html"),
]
ONLINE = ("线上R132-10v", "https://physics-sandbox-881.pages.dev/")

PROBE = """()=>{
  var t=document.getElementById('panelToggle'),p=document.getElementById('panel');
  function box(e){if(!e)return null;var r=e.getBoundingClientRect();
    return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)];}
  return {
    body:(document.body.className||''),
    ui:(typeof UI_MODE==='undefined'?null:UI_MODE),
    touch:(typeof uiTouch==='function'?!!uiTouch():null),
    maxTP:(navigator.maxTouchPoints||0),
    hasTG:!!t,
    tg_disp:(t?getComputedStyle(t).display:null),
    tg_rect:box(t), tg_title:(t?t.title:null),
    pan_rect:box(p), pan_disp:(p?getComputedStyle(p).display:null),
    pan_op:(p?getComputedStyle(p).opacity:null),
    pan_tf:(p?getComputedStyle(p).transform:null),
    pan_kids:(p?p.children.length:null)
  };}"""


def url_of(rel):
    return "file:///" + os.path.join(HERE, rel).replace("\\", "/")


def run(pw, tag, url, shots=False):
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    out = {"tag": tag, "url": url}
    try:
        pg.goto(url, wait_until="load", timeout=20000)
        pg.wait_for_timeout(1300)
        out["pristine"] = pg.evaluate(PROBE)
        if shots:
            try:
                pg.screenshot(path=os.path.join(HERE, "_diag_r133e_%s_topright.png" % tag),
                              clip={"x": 1280 - 300, "y": 0, "width": 300, "height": 150})
            except Exception as ex:
                out["shot_err"] = str(ex)[:120]
        # 强制触屏版
        pg.evaluate("()=>{if(typeof setUIMode==='function'){setUIMode('touch');applyUIModeClasses();}return true;}")
        pg.wait_for_timeout(420)
        out["touch"] = pg.evaluate(PROBE)
        # 强制电脑版
        pg.evaluate("()=>{if(typeof setUIMode==='function'){setUIMode('desktop');applyUIModeClasses();}return true;}")
        pg.wait_for_timeout(420)
        out["desktop"] = pg.evaluate(PROBE)
        # 回到自动
        pg.evaluate("()=>{if(typeof setUIMode==='function'){setUIMode('auto');applyUIModeClasses();}return true;}")
        pg.wait_for_timeout(420)
        out["auto"] = pg.evaluate(PROBE)
    except Exception as ex:
        out["fatal"] = str(ex)[:200]
    out["errs"] = errs
    try:
        b.close()
    except Exception:
        pass
    return out


with sync_playwright() as pw:
    results = []
    for tag, rel in LOCAL:
        p = os.path.join(HERE, rel)
        if not os.path.exists(p):
            results.append({"tag": tag, "missing": rel})
            continue
        results.append(run(pw, tag, url_of(rel), shots=(tag in ("current", "R133"))))
    # 线上（可能不通 / 可能被 CF 拦）
    try:
        results.append(run(pw, ONLINE[0], ONLINE[1], shots=True))
    except Exception as ex:
        results.append({"tag": ONLINE[0], "fatal": str(ex)[:200]})

    for r in results:
        print("=" * 78)
        print("## %s" % r.get("tag"))
        if "missing" in r:
            print("   文件不存在：%s" % r["missing"]); continue
        if "fatal" in r:
            print("   载入失败（跳过）：%s" % r["fatal"])
        if r.get("errs"):
            print("   ⚠ PAGEERRORS: %s" % json.dumps(r["errs"], ensure_ascii=False))
        else:
            print("   PAGEERRORS: 无")
        for st in ("pristine", "touch", "desktop", "auto"):
            m = r.get(st)
            if not m:
                continue
            print("   [%-8s] body=%-34s ui=%-7s touch=%-5s maxTP=%s"
                  % (st, m["body"], m["ui"], m["touch"], m["maxTP"]))
            print("              把手 has=%s display=%-6s rect=%s title=%r"
                  % (m["hasTG"], m["tg_disp"], m["tg_rect"], m["tg_title"]))
            print("              面板 kids=%s display=%-6s opacity=%-4s rect=%s"
                  % (m["pan_kids"], m["pan_disp"], m["pan_op"], m["pan_rect"]))
            print("              面板 transform=%s" % m["pan_tf"])
    print("=" * 78)
    print("DONE")
