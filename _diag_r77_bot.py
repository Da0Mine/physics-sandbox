# -*- coding: utf-8 -*-
"""R77 触底块内部留痕读数：跑 _dbg_r77/index.html（注入了 __glog 的副本），把每次触底时
块内看到的量原样打出来，用来定位「速度被反转且放大 1.21 倍」到底来自哪个变量。

只打印数据，不改任何产品文件。
"""
import json
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "_dbg_r77", "index.html").replace("\\", "/")
D = open(os.path.join(HERE, "_diag_r77_sprmin.py"), encoding="utf-8").read()
SETUP = D.split('SETUP = r"""', 1)[1].split('"""', 1)[0]
PREP = r"""()=>{window.__glog=[];return true;}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(800)
    pg.evaluate("()=>{window.__glog=null;}")
    st = pg.evaluate(SETUP)
    pg.evaluate("()=>{window.__glog=[];}")
    print("夹具:", {k: st[k] for k in ("anchored", "len", "cur", "minLen", "damp", "grp")})
    for _ in range(30):
        pg.wait_for_timeout(300)
        if pg.evaluate("()=>!!(window.__d77&&window.__d77.done)"):
            break
    log = pg.evaluate("()=>window.__glog||[]")
    print("\n触底块命中 %d 次。逐次留痕（速度口径：vAm/vBm = Matter 本体 px/步；vAjs/vBjs = JS 派生 px/s）\n" % len(log))
    print("  n |     d    |  projG  |cross|  penG  |  vrel   |  vAjs   vBjs  |   vAm     vBm   | vrelMatter*60 | vAmPost vBmPost | dPost")
    for g in log[:20]:
        vm = None
        if g["vAm"] is not None and g["vBm"] is not None:
            vm = (g["vBm"] - g["vAm"]) * 60.0
        print("  %2d | %8.2f | %7.2f |  %s  | %6.2f | %8.1f | %7.1f %7.1f | %7.4f %7.4f | %13s | %7.4f %7.4f | %s"
              % (g["n"], g["d"], g["projG"], "Y" if g["crossed"] else "-", g["penG"], g["vrel"],
                 g["vAjs"] if g["vAjs"] is not None else 0, g["vBjs"] if g["vBjs"] is not None else 0,
                 g["vAm"] if g["vAm"] is not None else 0, g["vBm"] if g["vBm"] is not None else 0,
                 ("%.1f" % vm) if vm is not None else "-",
                 g.get("vAmPost") if g.get("vAmPost") is not None else 0,
                 g.get("vBmPost") if g.get("vBmPost") is not None else 0, g.get("dPost")))
    print("\nPAGEERRORS:", errs)
    br.close()
