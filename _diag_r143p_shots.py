# -*- coding: utf-8 -*-
"""_diag_r143p_shots.py —— 本轮两张"给人看"的现场截图（不是判据，判据在 `_verify_r143p_ui.py`）。

  ① 设置面板里的问号气泡（含 `#recqbtn` 与「Bug 修复列表」的相对位置）
  ⑤ 说明书**滚到底**后的右下角「下载」按钮

用法：`python _diag_r143p_shots.py [html]`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))

with Suite(html=HTML, viewport=(1400, 900)) as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(900)

    # ── ① 问号气泡 ──────────────────────────────────────────────────
    pg.evaluate("()=>{if(typeof openSettings==='function')openSettings();}")
    pg.wait_for_timeout(450)
    box = pg.evaluate("""()=>{var r=document.getElementById('smenu').getBoundingClientRect();
        return {x:Math.round(r.left),y:Math.round(r.top),w:Math.round(r.width),h:Math.round(r.height)};}""")
    pg.hover("#recqbtn")
    pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(OUT, "_shot_r143p_qbtn.png"),
                  clip={"x": max(0, box["x"] - 20), "y": max(0, box["y"] - 20),
                        "width": min(1400 - max(0, box["x"] - 20), box["w"] + 460),
                        "height": min(900 - max(0, box["y"] - 20), 420)})
    print("  已存 _shot_r143p_qbtn.png（设置面板 + 问号气泡）")
    pg.mouse.move(4, 4)
    pg.wait_for_timeout(250)
    pg.evaluate("()=>{if(typeof closeSettings==='function')closeSettings();}")
    pg.wait_for_timeout(250)

    # ── ⑤ 说明书滚到底 ⇒ 右下角的「下载」────────────────────────────
    pg.evaluate("()=>{if(typeof openManual==='function')openManual();}")
    pg.wait_for_timeout(700)
    pg.evaluate("()=>{var m=document.getElementById('manbody');m.scrollTop=m.scrollHeight;}")
    pg.wait_for_timeout(500)
    d = pg.evaluate("""()=>{var b=document.getElementById('mandl');
        if(!b)return null;var r=b.getBoundingClientRect();
        return {x:Math.round(r.left),y:Math.round(r.top),w:Math.round(r.width),h:Math.round(r.height)};}""")
    print("  #mandl 位置 = %s（视口 1400x900）" % d)
    if d:
        pg.screenshot(path=os.path.join(OUT, "_shot_r143p_mandl.png"),
                      clip={"x": max(0, 1400 - 520), "y": max(0, 900 - 260),
                            "width": 520, "height": 260})
        print("  已存 _shot_r143p_mandl.png（说明书末尾右下角）")
    print("DIAG_DONE")
