# -*- coding: utf-8 -*-
"""_diag_r133f_fadebtn.py —— 诊断：「是否消失」那个按钮在画面上是不是空盒子。

背景：R133f 截图自测（`_shot_r133f_04_pane_zoom.png`）里「是否消失」一行右侧的按钮
**看起来没有文字**，而 `_verify_r133_trail_ui.py` U7 读 DOM 文本是通过的（`一直保持不消失`）。
⇒ 需要分清两种可能：
  ① **产品缺陷**（低对比度 / 文字被裁 / 真没写进去）；
  ② **我取景裁掉了**（截图框太小）。
量法一律取**可观测值**：DOM 文本、计算样式（color/background/font-size）、元素几何 + 特写图。

★ `_diag_*` 只报 DONE，不入册、不删。
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")
OUT = lambda n: os.path.join(HERE, n)


def contrast(fg, bgc):
    """粗略相对亮度对比（只判'能不能看见'，不做精确 WCAG）。"""
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    def L(rgb):
        r, g, b = rgb
        return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)
    l1, l2 = L(fg), L(bgc)
    if l1 < l2:
        l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)


try:
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
        pg.wait_for_timeout(700)
        pg.evaluate("""()=>{ if(typeof setUIMode==='function')setUIMode('desktop');
          if(typeof applyUIModeClasses==='function')applyUIModeClasses(); return true;}""")
        pg.wait_for_timeout(300)
        pg.evaluate("""()=>{
          if(typeof clearAll==='function')clearAll();
          var o=shapeOutline('rect',430,240,150,150);
          var A=mkBoundary(o.pts,{shape:o.shape});
          window.__A=A; openParams(A); return true;}""")
        pg.wait_for_timeout(1200)
        pg.locator("#ptrail [data-trailappear]").click(timeout=8000)
        pg.wait_for_timeout(500)

        r = pg.evaluate("""()=>{
          var f=document.getElementById('tfade');
          if(!f)return {found:false};
          var cs=getComputedStyle(f),rc=f.getBoundingClientRect();
          /* 按钮底下的真实底色：取父行中不与按钮重叠处的背景色作为近似（面板是深色的） */
          var pane=document.getElementById('tpane');
          var pcs=pane?getComputedStyle(pane):null;
          return {found:true,
            text:f.textContent,
            cls:f.className,
            color:cs.color, bg:cs.backgroundColor, fs:cs.fontSize, fst:cs.fontStyle,
            overflow:cs.overflow, ws:cs.whiteSpace,
            rect:{l:Math.round(rc.left),t:Math.round(rc.top),w:Math.round(rc.width),
                  h:Math.round(rc.height)},
            scrollW:f.scrollWidth, clientW:f.clientWidth,
            paneBg:pcs?pcs.backgroundColor:null,
            paneText:(pane?pane.textContent.replace(/\\s+/g,' ').trim():null)};}""")
        print("【是否消失 按钮】")
        if r.get("found"):
            print("  文本=%r  class=%r" % (r["text"], r["cls"]))
            print("  color=%s  background=%s  font=%s/%s" % (r["color"], r["bg"], r["fs"], r["fst"]))
            print("  几何=%s  scrollW=%s clientW=%s（scrollW>clientW 即被挤）"
                  % (r["rect"], r["scrollW"], r["clientW"]))
            print("  面板背景=%s" % r["paneBg"])
            print("  面板可见文本: %s" % r["paneText"])
            # 解析 rgb 做粗略对比（button bg 是半透明的 ⇒ 与面板底色做 alpha 合成后再比）
            try:
                import re as _re
                fg = [int(x) for x in _re.findall(r"\d+", r["color"])[:3]]
                bb = [float(x) for x in _re.findall(r"[\d.]+", r["bg"])]
                pb = [int(x) for x in _re.findall(r"\d+", r["paneBg"] or "rgb(0,0,0)")[:3]]
                a = bb[3] if len(bb) > 3 else 1.0
                comp = [round(bb[i] * a + pb[i] * (1 - a)) for i in range(3)]
                print("  合成后按钮底色=%s ⇒ 与文字对比度≈%.2f（>3 基本可辨）"
                      % (comp, contrast(fg, comp)))
            except Exception as _e:
                print("  对比度估算失败:", _e)
        else:
            print("  ✗ 找不到 #tfade（展开块没建出来？）")

        # 特写图：按钮 + 它的标签行
        try:
            row = pg.evaluate("""()=>{var f=document.getElementById('tfade');
              if(!f)return null;var r=f.parentElement.getBoundingClientRect();
              return {x:Math.max(0,Math.round(r.left)-4),y:Math.max(0,Math.round(r.top)-6),
                      width:Math.round(r.width)+8,height:Math.round(r.height)+12};}""")
            if row:
                pg.screenshot(path=OUT("_diag_r133f_fadebtn_zoom.png"), clip=row)
                print("  ✓ 特写已出：_diag_r133f_fadebtn_zoom.png  clip=%s" % row)
        except Exception as e:
            print("  特写失败:", str(e)[:120])

        print("PAGEERRORS:", errs if errs else "无")
        b.close()
    print("DIAG_R133F_FADEBTN_DONE")
except Exception as ex:
    print("DIAG_R133F_FADEBTN_ERROR:", type(ex).__name__, ex)
