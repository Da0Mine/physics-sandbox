# -*- coding: utf-8 -*-
"""_tmp_r379_fieldq.py —— 验证假设：**拖动「场源体 q」的字形**放到物体上，赋予不发生。

依据 `rec_2026-10-03-05-57-33.json` 的事件序列：
  DOWN(面板 q) → UP(1106,376)      ← 空处 ⇒ 应生成 q 场源体（录屏里看不见：录制器跳过无 mb 的体）
  DOWN(1096,415) 右键              ← 对着那个场源体的字形
  DOWN(1108,390) → UP(775.5,544.5) ← 抓着**场源体的字形**拖到矩形内部（距中心 0.5/9.2px）⇒ 无反应
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center  # noqa: E402
from _rig import Rig  # noqa: E402

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var T=mkBoundary([[696,509],[856,509],[856,599],[696,599]],{shape:'rect',closed:true});
  if(T.mb)Matter.Sleeping.set(T.mb,false);
  window.__T=T;
  return {ok:true,cx:+T.x.toFixed(1),cy:+T.y.toFixed(1)};}"""

STATE = r"""()=>{
  var qf=null,ql=null;
  for(var i=0;i<bodies.length;i++){var b=bodies[i];
    if(b.kind==='q'){qf=b; if(b.glyphs&&b.glyphs[0])ql=b.glyphs[0];}}
  var gEl=document.elementFromPoint(window.__DX||0,window.__DY||0);
  return {charge:(window.__T.charge!==undefined)?window.__T.charge:'undef',
          fieldQ:!!qf, fieldHasMb:!!(qf&&qf.mb), fieldInBodies:!!qf,
          glyph:{state:ql?ql.state:null, hasBody:!!(ql&&ql.body), inBody:!!(ql&&ql.inBody),
                 wx:ql?+ql.wx.toFixed(0):null, wy:ql?+ql.wy.toFixed(0):null},
          nBodies:bodies.length, nFree:freeL.length,
          atPoint:gEl?(gEl.tagName+(gEl.id?'#'+gEl.id:'')+(gEl.className?'.'+String(gEl.className).split(' ')[0]:'')):'null'};}"""

def drag_from_to(pg, r, x0, y0, x1, y1):
    pg.mouse.move(x0, y0); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(60)
    pg.mouse.move((x0+x1)/2, (y0+y1)/2, steps=12)
    pg.mouse.move(x1, y1, steps=12); pg.wait_for_timeout(90)
    pg.mouse.up(); pg.wait_for_timeout(240); r.tick(12)

with Rig(html=sys.argv[1] if len(sys.argv)>1 else "index.html", viewport=(1432,751)) as r:
    pg = r.page
    print("="*98); print("_tmp_r379_fieldq —— 场源体 q 的字形能不能被拖去赋予"); print("="*98)
    info = r.build(FIX)
    print("目标矩形：", info)
    # ① 面板 q 拖到空处 ⇒ 生成场源体
    c = dock_center(pg, "q")
    drag_from_to(pg, r, c[0], c[1], 1106, 376)
    print("① 面板 q 拖到空处(1106,376)：")
    print("   ", pg.evaluate(STATE))
    # ② 抓那个场源体的字形，拖到矩形中心
    pg.evaluate("()=>{window.__DX=776;window.__DY=554;return 1;}")
    print("② 矩形中心 (776,554) 上面的元素 =",
          pg.evaluate("()=>{var e=document.elementFromPoint(776,554);return e?(e.tagName+(e.className?'.'+String(e.className).split(' ')[0]:'')):'null';}"))
    print("   (1106,376) 上面的元素 =",
          pg.evaluate("()=>{var e=document.elementFromPoint(1106,376);return e?(e.tagName+(e.id?'#'+e.id:'')+(e.className?'.'+String(e.className).split(' ')[0]:'')):'null';}"))
    pg.mouse.move(1106,376); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(80)
    print("   按下后 grab =", pg.evaluate("()=>({kind:(window.grab||{}).kind,obj:(window.grab&&window.grab.obj)?(window.grab.obj.kind||'?'):null})"))
    pg.mouse.move((1106+776)/2,(376+554)/2,steps=12); pg.mouse.move(776,554,steps=12)
    pg.wait_for_timeout(90)
    print("   拖动中 grab =", pg.evaluate("()=>({kind:(window.grab||{}).kind,obj:(window.grab&&window.grab.obj)?(window.grab.obj.kind||'?'):null,x:(window.grab&&window.grab.obj)?Math.round(window.grab.obj.x):null})"))
    pg.mouse.up(); pg.wait_for_timeout(240); r.tick(12)
    print("② 把场源体的字形拖到矩形中心：")
    print("   ", pg.evaluate(STATE))
    # ③ 对照：面板 q 直接拖到矩形中心（应该成功）
    r.build(FIX)
    c = dock_center(pg, "q")
    drag_from_to(pg, r, c[0], c[1], 776, 554)
    print("③ 对照：面板 q 直接拖到矩形中心：")
    print("   ", pg.evaluate(STATE))
    print("TMP_R379_DONE")
