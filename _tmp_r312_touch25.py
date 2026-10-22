# -*- coding: utf-8 -*-
"""_tmp_r312_touch25.py —— 量 #25 四项触摸交互的**现状**（先量后改）。

用户原话（2026-10-01）：
  ① 「那些物体画出来的时候应该是选中物体（比如方形），然后用户手按下，滑动，松开，就是开始画了」
  ② 「物体的拖动也是，应该像拖动符号一样，直接拖动就可以」
  ③ 「那个垃圾桶图标，触摸版也拖不动」
  ④ 「设置面板没有适应手机的屏幕比，在手机横屏时…上面和下面都被屏幕截断看不见」

本脚本只**测量**，不改产品：先拿到「现在到底哪里不work」的读数，再针对性下刀。
合成触摸用 PointerEvent(pointerType:'touch') 派发到 elementFromPoint 命中的真实元素上
（与 _diag_r164 同法 —— 这是本仓库已验证能在 Chromium 里走通触摸分支的写法）。

用法： /d/python3.12.1/python.exe -u _tmp_r312_touch25.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

TOUCH_JS = r"""
window.__touch=function(seq){
  /* seq: [[type,x,y],...] —— 依次派发到各点 elementFromPoint 命中的元素 */
  var pid=77001;
  for(var i=0;i<seq.length;i++){
    var t=seq[i][0],x=seq[i][1],y=seq[i][2];
    var el=document.elementFromPoint(x,y)||DD.body;
    el.dispatchEvent(new PointerEvent(t,{clientX:x,clientY:y,pointerType:'touch',
      bubbles:true,cancelable:true,button:0,buttons:(t==='pointerup')?0:1,
      isPrimary:true,pointerId:pid}));
  }
  return 1;};
window.__clean=function(){
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
  for(var fi=freeL.length-1;fi>=0;fi--)killLetter(freeL[fi]);
  ensureMatter();TIME_SCALE=1;PHYS_MODE='uni';
  if(typeof grab!=='undefined'&&grab){grab.kind=null;grab.obj=null;}
  window.__ptrDown=false;};
window.__box=function(cx,cy,hw,hh){
  var K=mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                   {shape:'poly',closed:true});
  Matter.Sleeping.set(K.mb,false);return K;};
"""


def main():
    print("=" * 116)
    print("_tmp_r312_touch25 —— #25 触摸交互现状量测（改前）")
    print("=" * 116)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        pg.evaluate("()=>{" + TOUCH_JS + "}")
        pg.evaluate("()=>{setUIMode('touch');}")

        # ---------- T1 触摸「按下-滑动-松开」画图形 ----------
        pg.evaluate("()=>{window.__clean();setToolMode(null);TOOL.shape='rect';}")
        pg.evaluate("()=>{setToolMode('shape');}")
        pg.wait_for_timeout(150)
        n0 = pg.evaluate("()=>bodies.filter(function(b){return b.kind==='W';}).length")
        pg.evaluate("()=>window.__touch([['pointerdown',420,500],['pointermove',470,540],"
                    "['pointermove',520,580],['pointerup',520,580]])")
        pg.wait_for_timeout(220)
        t1 = pg.evaluate("""()=>{
          var ws=bodies.filter(function(b){return b.kind==='W'&&!b.dead;});
          var B=ws[ws.length-1];
          return {n:ws.length,shape:B?B.wshape:null,
                  box:B?{x:+B.x.toFixed(1),y:+B.y.toFixed(1),
                         w:+(B.mb.bounds.max.x-B.mb.bounds.min.x).toFixed(1),
                         h:+(B.mb.bounds.max.y-B.mb.bounds.min.y).toFixed(1)}:null,
                  mode:TOOL.mode};}""")
        print("\n【T1 触摸按下-滑动-松开 画矩形】%s" % t1)
        print("   ⇒ 画出来了 = %s" % (t1["n"] > n0))

        # 顺带：单击面板形状按钮（触屏 toolTap）能否武装
        pg.evaluate("()=>{window.__clean();setToolMode(null);}")
        pg.wait_for_timeout(120)
        arm = pg.evaluate("""()=>{
          var b=document.querySelector('#tsub .tbtn[data-shape="rect"]');
          if(!b)return {found:false};
          b.click();
          return {found:true,mode:TOOL.mode,shape:TOOL.shape,cont:TOOL.cont};}""")
        print("   面板形状按钮 click ⇒ %s" % arm)

        # ---------- T2 触摸直接拖动物体 ----------
        pg.evaluate("""()=>{window.__clean();setToolMode(null);
          var K=window.__box(700,420,70,45);window.__K=K;
          K.vx=0;K.vy=0;return 1;}""")
        pg.wait_for_timeout(120)
        p0 = pg.evaluate("()=>[+window.__K.mb.position.x.toFixed(1),+window.__K.mb.position.y.toFixed(1)]")
        # 按下 → 拖到 (1000,560)（**在按下与松手之间**读数，才能看出是否跟手）
        pg.evaluate("()=>window.__touch([['pointerdown',700,420]])")
        for i in range(1, 5):
            x = 700 + i * 75
            y = 420 + i * 35
            pg.evaluate("([x,y])=>window.__touch([['pointermove',x,y]])", [x, y])
        mid = pg.evaluate("""()=>{var p=window.__K.mb.position;
          return {x:+p.x.toFixed(1),y:+p.y.toFixed(1),
                  grab:grab.kind,sel:!!TOUCH_SEL};}""")
        pg.evaluate("()=>window.__touch([['pointerup',1000,560]])")
        pg.wait_for_timeout(160)
        aft = pg.evaluate("""()=>{var p=window.__K.mb.position;
          return {x:+p.x.toFixed(1),y:+p.y.toFixed(1),sel:!!TOUCH_SEL};}""")
        print("\n【T2 触摸直接拖动物体】")
        print("   起始=(%s,%s)  拖动中=(%s,%s) grab=%s TOUCH_SEL=%s"
              % (p0[0], p0[1], mid["x"], mid["y"], mid["grab"], mid["sel"]))
        print("   松手后=(%s,%s) TOUCH_SEL=%s" % (aft["x"], aft["y"], aft["sel"]))
        d_mid = ((mid["x"] - p0[0]) ** 2 + (mid["y"] - p0[1]) ** 2) ** 0.5
        print("   ⇒ 拖动中跟手位移=%.1fpx（期望≈300）⇒ %s"
              % (d_mid, "跟手 ✓" if d_mid > 200 else "不跟手 ✗"))
        # 纯竖直拖（_moved 只看 X 的坑）
        pg.evaluate("""()=>{window.__clean();
          var K=window.__box(700,420,70,45);window.__K=K;K.vx=0;K.vy=0;return 1;}""")
        pg.wait_for_timeout(120)
        v0 = pg.evaluate("()=>+window.__K.mb.position.y.toFixed(1)")
        pg.evaluate("()=>window.__touch([['pointerdown',700,420]])")
        for i in range(1, 5):
            pg.evaluate("([x,y])=>window.__touch([['pointermove',x,y]])", [700, 420 + i * 40])
        vmid = pg.evaluate("()=>+window.__K.mb.position.y.toFixed(1)")
        print("   纯竖直拖：y %s → %s（位移 %.1f）" % (v0, vmid, abs(vmid - v0)))
        pg.evaluate("()=>window.__touch([['pointerup',700,580]])")

        # ---------- T3 触摸拖垃圾桶 ----------
        pg.evaluate("()=>{window.__clean();}")
        t0 = pg.evaluate("""()=>{var b=document.getElementById('trash').getBoundingClientRect();
          return [b.left+17,b.top+17];}""")
        pg.evaluate("([x,y])=>window.__touch([['pointerdown',x,y],['pointermove',x+180,y-120]])", t0)
        t1s = pg.evaluate("""()=>{var t=document.getElementById('trash');
          return {active:trashDrag.active,left:t.style.left,top:t.style.top};}""")
        pg.evaluate("([x,y])=>window.__touch([['pointermove',x+260,y-180],['pointerup',x+260,y-180]])",
                    t0)
        pg.wait_for_timeout(140)
        t2s = pg.evaluate("""()=>{var t=document.getElementById('trash');
          var b=t.getBoundingClientRect();
          return {cx:b.left+17,cy:b.top+17,active:trashDrag.active};}""")
        print("\n【T3 触摸拖垃圾桶】")
        print("   起点=(%.0f,%.0f)  拖动中 active=%s left=%s top=%s"
              % (t0[0], t0[1], t1s["active"], t1s["left"], t1s["top"]))
        print("   松手后中心=(%.0f,%.0f) active=%s" % (t2s["cx"], t2s["cy"], t2s["active"]))
        print("   ⇒ 拖动位移=%.0fpx ⇒ %s"
              % (((t1s["left"] or "0px") and 0) or abs(t2s["cx"] - t0[0]) + abs(t2s["cy"] - t0[1]),
                 "可拖 ✓" if t1s["active"] else "按下就没动 ✗"))

    # ---------- T4 设置面板在手机横屏 ----------
    with Rig(html=HTML, viewport=(640, 300)) as r2:
        pg2 = r2.page
        pg2.evaluate("()=>{setUIMode('touch');openSettings();}")
        pg2.wait_for_timeout(320)
        t4 = pg2.evaluate("""()=>{
          var s=document.getElementById('smenu'),b=s.getBoundingClientRect();
          return {top:+b.top.toFixed(1),bottom:+b.bottom.toFixed(1),h:+b.height.toFixed(1),
                  vh:window.innerHeight,scrollH:s.scrollHeight,
                  overflowTop:b.top<0,overflowBottom:b.bottom>window.innerHeight};}""")
        print("\n【T4 设置面板 @640x300 横屏】%s" % t4)
        print("   ⇒ 上下截断：上=%s 下=%s" % (t4["overflowTop"], t4["overflowBottom"]))

    print("\nTMP_R312_DONE")


main()
