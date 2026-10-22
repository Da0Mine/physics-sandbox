# -*- coding: utf-8 -*-
"""_diag_r320_touch.py —— R132-9 **触摸交互**守卫（#25 四项）。

## 存在理由（用户 2026-10-01 原话）
  ① 「那些物体画出来的时候应该是选中物体（比如方形），然后用户手按下，滑动，松开，就是开始画了」
  ② 「物体的拖动也是，应该像拖动符号一样，直接拖动就可以」
  ③ 「那个垃圾桶图标，触摸版也拖不动」
  ④ 「设置面板没有适应手机的屏幕比，在手机横屏时没有自动调整，导致上面和下面都被屏幕截断看不见」

## 真根因（★★必须用**真实触摸**才量得到）
浏览器在 `touch-action:auto` 的元素上要判断「这次手势是不是滚动/缩放」；一旦判成手势就发
`pointercancel` **掐断整条 pointer 流** ⇒ 后续 pointermove/pointerup 一个都收不到。
`_tmp_r314` 用 CDP `Input.dispatchTouchEvent`（走浏览器手势管线）实测：修改前每次触摸都是
`pointerdown=1、pointermove=1、pointercancel=1`；`.cv` / `.trash` 加上 `touch-action:none` 后
`pointercancel=0`、物体跟手 286.8px、垃圾桶可拖 305px、形状画得出来。
★**合成 PointerEvent 测不到这个病**（那是"直接喂给产品监听器"，绕过了手势识别器）——
`_tmp_r312` 就是这么量出"能画"的假绿的。所以本守卫只用 CDP 真实触摸。

## 判据
  T0 解析量：`.cv` 与 `#trash` 上 touch-action == none（单一真源）
  T1 真实触摸拖 W 体：跟手位移 ≥150px、grab='body'、pointercancel == 0
  T2 真实触摸拖垃圾桶：拖动中位移 ≥60px、pointercancel == 0
  T3 真实触摸画形状：新增恰 1 个 W 体、pointercancel == 0
  T4 设置面板：7 种手机尺寸（含横屏）都不越界
  T5 ★负对照（尺子有牙）：**当场**把 `.cv` 的 touch-action 改回 auto ⇒ 同一手势必须
     `pointercancel ≥ 1` 且不跟手 —— 证明 T1 量的就是这件事，不是别的东西。

用法： /d/python3.12.1/python.exe -u _diag_r320_touch.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import file_url  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
SHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_shot_r320")
if not os.path.isdir(SHOT):
    os.makedirs(SHOT)

OK, SK, F = [], [], []


def chk(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  " + info) if info else ""))
    (OK if cond else F).append(name)


def skp(name, info=""):
    print("  SKIP " + name + (("  " + info) if info else ""))
    SK.append(name)


SETUP = r"""
window.__pc=0;window.__pm=0;window.__pd=0;
DD.addEventListener('pointercancel',function(e){
  window.__pc++;window.__ptrDown=false;
  if(typeof trashDrag!=='undefined'&&trashDrag&&trashDrag.active){
    trashDrag.active=false;var t=DD.getElementById('trash');
    if(t){t.style.left='';t.style.top='';t.style.right='24px';t.style.bottom='24px';
          t.classList.remove('on');}}
  if(typeof grab!=='undefined'&&grab){grab.kind=null;grab.obj=null;}
},true);
DD.addEventListener('pointermove',function(e){if(e.pointerType==='touch')window.__pm++;},true);
DD.addEventListener('pointerdown',function(e){if(e.pointerType==='touch')window.__pd++;},true);
window.__clean=function(){
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
  for(var fi=freeL.length-1;fi>=0;fi--)killLetter(freeL[fi]);
  if(typeof bossAbort==='function')try{bossAbort();}catch(e){}
  ensureMatter();TIME_SCALE=1;PHYS_MODE='uni';
  if(typeof grab!=='undefined'&&grab){grab.kind=null;grab.obj=null;}
  window.__ptrDown=false;window.__pc=0;window.__pm=0;window.__pd=0;};
window.__box=function(cx,cy,hw,hh){
  var K=mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                   {shape:'poly',closed:true});
  Matter.Sleeping.set(K.mb,false);K.vx=0;K.vy=0;return K;};
"""


def gesture(cdp, path, step_wait=35):
    cdp.send("Input.dispatchTouchEvent",
             {"type": "touchStart", "touchPoints": [{"x": path[0][0], "y": path[0][1], "id": 1}]})
    for p in path[1:]:
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchMove", "touchPoints": [{"x": p[0], "y": p[1], "id": 1}]})
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})


def main():
    print("=" * 112)
    print("_diag_r320_touch —— R132-9 触摸交互守卫（#25）")
    print("=" * 112)
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        ctx = br.new_context(viewport={"width": 1400, "height": 900}, has_touch=True)
        pg = ctx.new_page()
        pg.goto(file_url(HTML))
        pg.wait_for_timeout(600)
        try:
            pg.wait_for_function(
                "()=>typeof TOOL!=='undefined'&&typeof grab!=='undefined'"
                "&&typeof bodies!=='undefined'&&typeof freeL!=='undefined'"
                "&&!!document.getElementById('cv')", timeout=20000)
        except Exception:      # noqa: BLE001
            pass
        pg.wait_for_timeout(200)
        pg.evaluate("()=>{" + SETUP + "}")
        pg.evaluate("()=>{setUIMode('touch');}")
        cdp = ctx.new_cdp_session(pg)

        # ---- T0 解析量：touch-action 声明 ----
        ta = pg.evaluate("""()=>{
          var cv=document.getElementById('cv'),tr=document.getElementById('trash');
          return {cv:cv?getComputedStyle(cv).touchAction:null,
                  trash:tr?getComputedStyle(tr).touchAction:null};}""")
        chk("T0 解析量：`.cv` 与 `#trash` 的 touch-action == none（单一真源）",
            ta["cv"] == "none" and ta["trash"] == "none", str(ta))

        # ---- T1 真实触摸拖 W 体（按在**墨线**上）----
        pg.evaluate("""()=>{window.__clean();setToolMode(null);
          window.__K=window.__box(700,420,80,50);return 1;}""")
        pg.wait_for_timeout(150)
        p0 = pg.evaluate("()=>{var p=window.__K.mb.position;return [+p.x.toFixed(1),+p.y.toFixed(1)];}")
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart", "touchPoints": [{"x": 620, "y": 420, "id": 1}]})
        for p in [(680, 455), (760, 500), (830, 540), (900, 560)]:
            cdp.send("Input.dispatchTouchEvent",
                     {"type": "touchMove", "touchPoints": [{"x": p[0], "y": p[1], "id": 1}]})
            pg.wait_for_timeout(35)
        mid = pg.evaluate("""()=>{var p=window.__K.mb.position;
          return {x:+p.x.toFixed(1),y:+p.y.toFixed(1),grab:grab.kind,pc:window.__pc,pm:window.__pm};}""")
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.wait_for_timeout(150)
        pg.screenshot(path=os.path.join(SHOT, "t1_drag_body.png"))
        d = ((mid["x"] - p0[0]) ** 2 + (mid["y"] - p0[1]) ** 2) ** 0.5
        chk("T1 真实触摸拖 W 体：跟手位移 ≥150px、grab='body'、pointercancel == 0",
            d >= 150 and mid["grab"] == "body" and mid["pc"] == 0,
            "起始=(%s,%s) 拖动中=(%s,%s) 位移=%.1fpx grab=%s pointercancel=%d pointermove=%d"
            % (p0[0], p0[1], mid["x"], mid["y"], d, mid["grab"], mid["pc"], mid["pm"]))

        # ---- T2 真实触摸拖垃圾桶 ----
        pg.evaluate("()=>{window.__clean();}")
        t0 = pg.evaluate("""()=>{var b=document.getElementById('trash').getBoundingClientRect();
          return [b.left+17,b.top+17];}""")
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart", "touchPoints": [{"x": t0[0], "y": t0[1], "id": 1}]})
        for i in range(1, 5):
            cdp.send("Input.dispatchTouchEvent",
                     {"type": "touchMove",
                      "touchPoints": [{"x": t0[0] - i * 45, "y": t0[1] - i * 30, "id": 1}]})
            pg.wait_for_timeout(30)
        tmid = pg.evaluate("""()=>{var t=document.getElementById('trash').getBoundingClientRect();
          return {cx:+(t.left+17).toFixed(1),cy:+(t.top+17).toFixed(1),
                  active:trashDrag.active,pc:window.__pc,pm:window.__pm};}""")
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.wait_for_timeout(150)
        dt = abs(tmid["cx"] - t0[0]) + abs(tmid["cy"] - t0[1])
        pg.screenshot(path=os.path.join(SHOT, "t2_drag_trash.png"))
        chk("T2 真实触摸拖垃圾桶：拖动中位移 ≥60px、active=True、pointercancel == 0",
            dt >= 60 and tmid["active"] and tmid["pc"] == 0,
            "起点=(%.0f,%.0f) 拖动中=(%.1f,%.1f) 位移=%.1fpx active=%s pointercancel=%d"
            % (t0[0], t0[1], tmid["cx"], tmid["cy"], dt, tmid["active"], tmid["pc"]))

        # ---- T3 真实触摸画形状 ----
        pg.evaluate("()=>{window.__clean();setToolMode(null);}")
        pg.wait_for_timeout(120)
        n0 = pg.evaluate("()=>bodies.filter(function(b){return b.kind==='W'&&!b.dead;}).length")
        arm = pg.evaluate("""()=>{var b=document.querySelector('#tsub .tbtn[data-shape="rect"]');
          if(b)b.click();return TOOL.mode;}""")
        pg.wait_for_timeout(100)
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart", "touchPoints": [{"x": 420, "y": 500, "id": 1}]})
        for p in [(470, 545), (520, 585)]:
            cdp.send("Input.dispatchTouchEvent",
                     {"type": "touchMove", "touchPoints": [{"x": p[0], "y": p[1], "id": 1}]})
            pg.wait_for_timeout(35)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.wait_for_timeout(200)
        t3 = pg.evaluate("""()=>{var ws=bodies.filter(function(b){return b.kind==='W'&&!b.dead;});
          return {n:ws.length,pc:window.__pc,pm:window.__pm,pd:window.__pd,mode:TOOL.mode};}""")
        pg.screenshot(path=os.path.join(SHOT, "t3_draw_shape.png"))
        chk("T3 真实触摸画形状：点形状按钮武装 → 按下-滑动-松开 ⇒ 新增 1 个 W 体、pointercancel == 0",
            t3["n"] == n0 + 1 and t3["pc"] == 0 and arm == "shape",
            "武装=%s  W 体 %s → %s  pointercancel=%d pointerdown=%d pointermove=%d"
            % (arm, n0, t3["n"], t3["pc"], t3["pd"], t3["pm"]))

        # ---- T5 负对照：当场把 .cv 的 touch-action 退回 auto ----
        pg.evaluate("()=>{window.__clean();document.getElementById('cv').style.touchAction='auto';}")
        pg.evaluate("""()=>{window.__K=window.__box(700,420,80,50);return 1;}""")
        pg.wait_for_timeout(150)
        q0 = pg.evaluate("()=>{var p=window.__K.mb.position;return [+p.x.toFixed(1),+p.y.toFixed(1)];}")
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart", "touchPoints": [{"x": 620, "y": 420, "id": 1}]})
        for p in [(680, 455), (760, 500), (830, 540), (900, 560)]:
            cdp.send("Input.dispatchTouchEvent",
                     {"type": "touchMove", "touchPoints": [{"x": p[0], "y": p[1], "id": 1}]})
            pg.wait_for_timeout(35)
        qm = pg.evaluate("""()=>{var p=window.__K.mb.position;
          return {x:+p.x.toFixed(1),y:+p.y.toFixed(1),pc:window.__pc,pm:window.__pm};}""")
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.evaluate("()=>{document.getElementById('cv').style.touchAction='';}")
        dq = ((qm["x"] - q0[0]) ** 2 + (qm["y"] - q0[1]) ** 2) ** 0.5
        chk("T5 ★负对照（尺子有牙）：当场把 `.cv` 的 touch-action 退回 auto ⇒ "
            "同一手势 pointercancel ≥ 1（T1 量的就是这件事）",
            qm["pc"] >= 1,
            "位移=%.1fpx（auto 下允许小）pointercancel=%d pointermove=%d（对照 T1：0 / 4）"
            % (dq, qm["pc"], qm["pm"]))

        ctx.close()

        # ---- T4 设置面板：手机尺寸扫描（真实触摸上下文）----
        rows = []
        bad = []
        for (vw, vh) in [(844, 390), (740, 360), (667, 375), (568, 320), (640, 300),
                         (390, 844), (360, 740)]:
            c2 = br.new_context(viewport={"width": vw, "height": vh}, has_touch=True)
            p2 = c2.new_page()
            p2.goto(file_url(HTML))
            p2.wait_for_timeout(450)
            p2.evaluate("()=>{setUIMode('touch');openSettings();}")
            p2.wait_for_timeout(320)
            gg = p2.evaluate("""()=>{
              var s=document.getElementById('smenu'),b=s.getBoundingClientRect();
              return {top:+b.top.toFixed(1),bottom:+b.bottom.toFixed(1),
                      left:+b.left.toFixed(1),right:+b.right.toFixed(1),
                      vw:window.innerWidth,vh:window.innerHeight,
                      canScroll:s.scrollHeight>s.clientHeight+1};}""")
            oob = (gg["top"] < -0.5 or gg["bottom"] > gg["vh"] + 0.5
                   or gg["left"] < -0.5 or gg["right"] > gg["vw"] + 0.5)
            rows.append("%dx%d%s" % (vw, vh, "(越界!)" if oob else ""))
            if oob:
                bad.append((vw, vh, gg))
            if (vw, vh) == (568, 320):
                p2.screenshot(path=os.path.join(SHOT, "t4_settings_landscape.png"))
            c2.close()
        chk("T4 设置面板适配手机屏幕比：7 种尺寸（含横屏 640x300 / 568x320）都不越界",
            not bad, "扫描=%s" % rows)
        br.close()

    print("-" * 112)
    print("小计：OK=%d  FAIL=%d  SKIP=%d" % (len(OK), len(F), len(SK)))
    if F:
        print("失败项：" + repr(F))
    print("R320_ALL_OK: %s" % (len(F) == 0))
    print("DIAG_R320_DONE")


main()
