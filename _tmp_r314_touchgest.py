# -*- coding: utf-8 -*-
"""_tmp_r314_touchgest.py —— **真实触摸手势**量测（CDP Input.dispatchTouchEvent）。

## 为什么必须再换一把尺子
`_tmp_r312_touch25.py` 用**合成 PointerEvent** 派发到 `elementFromPoint` 命中的元素上 ——
那是「直接喂给产品监听器」的通道，**完全绕过了浏览器的触摸手势识别器**。
于是它测不到真正的触摸病根：浏览器在 `touch-action:auto` 的元素上要判断「这是不是滚动/缩放手势」，
一旦认定是手势 ⇒ 发 `pointercancel` **掐断整条 pointer 流**，后续 pointermove/pointerup 全部收不到。

⇒ 症状：真机上手按下物体拖动 = 纹丝不动（且探测不到任何 pointermove）。
本脚本用 CDP 注入**真实触摸事件**（走浏览器整条手势管线），只看两件事：
  ① 拖动中物体是否跟手位移；
  ② `pointercancel` 有没有被触发（= 指针流被浏览器掐断）。

用法： /d/python3.12.1/python.exe -u _tmp_r314_touchgest.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import file_url  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP_JS = r"""
window.__pc=0;   /* pointercancel 计数 */
DD.addEventListener('pointercancel',function(){window.__pc++;},true);
window.__pm=0;   /* 进入过 pointermove 的次数 */
DD.addEventListener('pointermove',function(e){if(e.pointerType==='touch')window.__pm++;},true);
window.__pd=0;
DD.addEventListener('pointerdown',function(e){if(e.pointerType==='touch')window.__pd++;},true);
window.__clean=function(){
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
  for(var fi=freeL.length-1;fi>=0;fi--)killLetter(freeL[fi]);
  ensureMatter();TIME_SCALE=1;PHYS_MODE='uni';
  if(typeof grab!=='undefined'&&grab){grab.kind=null;grab.obj=null;}
  window.__ptrDown=false;window.__pc=0;window.__pm=0;window.__pd=0;};
/* 造一个空心方框（W 体）。★注意：W 体是**空心**的，按下必须落在**墨线**上，
   按中心抓不到（nearInk 判定）—— _tmp_r312 第一次就是栽在这里（量成了 0px 假红）。 */
window.__box=function(cx,cy,hw,hh){
  var K=mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                   {shape:'poly',closed:true});
  Matter.Sleeping.set(K.mb,false);K.vx=0;K.vy=0;return K;};
"""


def touch_seq(cdp, moves, hold_ms=40):
    """按下 → 逐点移动（每步之间让浏览器手势识别器有时间判断）→ 抬起。"""
    cdp.send("Input.dispatchTouchEvent",
             {"type": "touchStart", "touchPoints": [{"x": moves[0][0], "y": moves[0][1], "id": 1}]})
    for p in moves[1:]:
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchMove", "touchPoints": [{"x": p[0], "y": p[1], "id": 1}]})
        cdp.browser_type  # noqa  （占位，避免 lint 误删）
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})


def main():
    print("=" * 112)
    print("_tmp_r314_touchgest —— 真实触摸手势（CDP dispatchTouchEvent，走浏览器手势管线）")
    print("=" * 112)
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        ctx = br.new_context(viewport={"width": 1400, "height": 900}, has_touch=True)
        pg = ctx.new_page()
        pg.goto(file_url(HTML))
        pg.wait_for_timeout(500)
        pg.evaluate("()=>{" + SETUP_JS + "}")
        pg.evaluate("()=>{setUIMode('touch');}")
        cdp = ctx.new_cdp_session(pg)

        # ---------------- G1 触摸拖动物体（按在墨线上） ----------------
        pg.evaluate("""()=>{window.__clean();setToolMode(null);
          /* 方框：中心 (700,420)、半宽 80/半高 50 ⇒ **左边缘墨线**在 x=620 */
          window.__K=window.__box(700,420,80,50);return 1;}""")
        pg.wait_for_timeout(120)
        p0 = pg.evaluate("()=>{var p=window.__K.mb.position;return [+p.x.toFixed(1),+p.y.toFixed(1)];}")
        # 按在左边缘墨线 (620,420)，拖到 (900,560)
        start = (620, 420)
        path = [(620, 420), (680, 455), (760, 500), (830, 540), (900, 560)]
        # 手动逐步（要读拖动中的状态）
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart", "touchPoints": [{"x": start[0], "y": start[1], "id": 1}]})
        mid_reads = []
        for p in path[1:]:
            cdp.send("Input.dispatchTouchEvent",
                     {"type": "touchMove", "touchPoints": [{"x": p[0], "y": p[1], "id": 1}]})
            pg.wait_for_timeout(35)
            mid_reads.append(pg.evaluate(
                """()=>{var p=window.__K.mb.position;
                  return {x:+p.x.toFixed(1),y:+p.y.toFixed(1),grab:grab.kind,pc:window.__pc,pm:window.__pm};}"""))
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.wait_for_timeout(120)
        print("\n【G1 真实触摸拖动方框（按左边缘墨线 → 拖到 900,560）】")
        print("   起始=(%.1f,%.1f)" % (p0[0], p0[1]))
        for i, m in enumerate(mid_reads):
            print("   步%d 指针=%s ⇒ 体=(%.1f,%.1f) grab=%s pc=%d pm=%d"
                  % (i + 1, path[i + 1], m["x"], m["y"], m["grab"], m["pc"], m["pm"]))
        d = ((mid_reads[-1]["x"] - p0[0]) ** 2 + (mid_reads[-1]["y"] - p0[1]) ** 2) ** 0.5 if mid_reads else 0
        print("   ⇒ 拖动中跟手位移=%.1fpx（期望≈300·1.41≈296）⇒ %s"
              % (d, "跟手 ✓" if d > 150 else "不跟手 ✗"))

        # ---------------- G2 真实触摸拖垃圾桶 ----------------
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
        pg.wait_for_timeout(120)
        print("\n【G2 真实触摸拖垃圾桶】")
        print("   起点=(%.0f,%.0f)  拖动中=(%.1f,%.1f) active=%s pc=%d pm=%d"
              % (t0[0], t0[1], tmid["cx"], tmid["cy"], tmid["active"], tmid["pc"], tmid["pm"]))
        print("   ⇒ 拖动位移=%.1fpx ⇒ %s"
              % (abs(tmid["cx"] - t0[0]) + abs(tmid["cy"] - t0[1]),
                 "可拖 ✓" if abs(tmid["cx"] - t0[0]) > 60 else "拖不动 ✗"))

        # ---------------- G3 真实触摸画形状（选中方形 → 按下滑动松开） ----------------
        pg.evaluate("()=>{window.__clean();setToolMode(null);}")
        pg.wait_for_timeout(100)
        n0 = pg.evaluate("()=>bodies.filter(function(b){return b.kind==='W'&&!b.dead;}).length")
        pg.evaluate("""()=>{var b=document.querySelector('#tsub .tbtn[data-shape="rect"]');
          if(b)b.click();return TOOL.mode;}""")
        pg.wait_for_timeout(80)
        seq = [(420, 500), (470, 545), (520, 585)]
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart", "touchPoints": [{"x": seq[0][0], "y": seq[0][1], "id": 1}]})
        for p in seq[1:]:
            cdp.send("Input.dispatchTouchEvent",
                     {"type": "touchMove", "touchPoints": [{"x": p[0], "y": p[1], "id": 1}]})
            pg.wait_for_timeout(35)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.wait_for_timeout(150)
        g3 = pg.evaluate("""()=>{var ws=bodies.filter(function(b){return b.kind==='W'&&!b.dead;});
          var B=ws[ws.length-1];
          return {n:ws.length,pc:window.__pc,pm:window.__pm,pd:window.__pd,mode:TOOL.mode,
                  box:B?{w:+(B.mb.bounds.max.x-B.mb.bounds.min.x).toFixed(1),
                         h:+(B.mb.bounds.max.y-B.mb.bounds.min.y).toFixed(1)}:null};}""")
        print("\n【G3 真实触摸 选中方形→按下滑动松开 画矩形】")
        print("   W 体数 %s → %s  %s" % (n0, g3["n"], g3))
        print("   ⇒ 画出来了 = %s" % (g3["n"] > n0))

        # ---------------- G4 真实触摸设置面板：手机横屏尺寸扫描 ----------------
        print("\n【G4 真实触摸 设置面板 —— 手机尺寸扫描】")
        for (vw, vh) in [(844, 390), (740, 360), (667, 375), (568, 320), (640, 300),
                         (390, 844), (360, 740)]:
            ctx2 = br.new_context(viewport={"width": vw, "height": vh}, has_touch=True)
            pg2 = ctx2.new_page()
            pg2.goto(file_url(HTML))
            pg2.wait_for_timeout(420)
            pg2.evaluate("()=>{setUIMode('touch');openSettings();}")
            pg2.wait_for_timeout(300)
            g4 = pg2.evaluate("""()=>{
              var s=document.getElementById('smenu'),b=s.getBoundingClientRect();
              return {top:+b.top.toFixed(1),bottom:+b.bottom.toFixed(1),w:+b.width.toFixed(1),
                      h:+b.height.toFixed(1),vh:window.innerHeight,vw:window.innerWidth,
                      scrollH:s.scrollHeight,canScroll:s.scrollHeight>s.clientHeight+1,
                      overflowTop:b.top<-0.5,overflowBottom:b.bottom>window.innerHeight+0.5,
                      overflowRight:b.right>window.innerWidth+0.5,overflowLeft:b.left<-0.5};}""")
            ok = not (g4["overflowTop"] or g4["overflowBottom"] or g4["overflowRight"] or g4["overflowLeft"])
            print("   %4dx%-4d ⇒ top=%6.1f bottom=%6.1f h=%6.1f w=%5.1f  截断(上/下/左/右)=%s/%s/%s/%s  面板内滚=%s  ⇒ %s"
                  % (vw, vh, g4["top"], g4["bottom"], g4["h"], g4["w"],
                     g4["overflowTop"], g4["overflowBottom"], g4["overflowLeft"], g4["overflowRight"],
                     g4["canScroll"], "OK ✓" if ok else "越界 ✗"))
            ctx2.close()
        br.close()

    print("\nTMP_R314_DONE")


main()
