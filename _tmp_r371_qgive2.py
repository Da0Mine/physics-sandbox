# -*- coding: utf-8 -*-
"""_tmp_r371_qgive2.py —— q 赋予：换目标类型 + 「右键的是物体而不是 q」。

D 右键**物体**（菜单就开在物体上）→ 直接把 q 丢在物体上（菜单可能挡住落点）
E 目标是**圆**；G 目标是**空心圆**且丢在圆心（洞里）
★只量不改。
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center  # noqa: E402
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIX = r"""(o)=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var T;
  if(o.shape==='circle'){
    T=mkBoundary(shapeOutline('circle',560,350,660,450).pts,{shape:'circle',rad:50,closed:true});
  }else if(o.shape==='ring'){
    T=mkBoundary(shapeOutline('ring',560,350,660,450).pts,{shape:'ring',closed:true});
  }else{
    T=mkBoundary(shapeOutline('rect',520,330,700,470).pts,{shape:'rect',closed:true});
  }
  Matter.Sleeping.set(T.mb,false);
  window.__T=T;
  return {ok:true,shape:o.shape,Tx:+T.x.toFixed(1),Ty:+T.y.toFixed(1),
          pts:(T.pts||[]).length};}"""

TGT = r"""()=>{var T=window.__T;
  return {charge:(T&&T.charge!==undefined)?T.charge:('undef'),
          kinds:bodies.map(function(b){return b.kind;}).join(','),
          nBodies:bodies.length,
          elAtCenter:(function(){var e=document.elementFromPoint(window.__T.x,window.__T.y);
            return e?(e.tagName+(e.id?'#'+e.id:'')+(e.className?'.'+String(e.className).split(' ')[0]:'')):'null';})()};}"""


def drag_q_to(pg, r, pt, tag):
    c = dock_center(pg, "q")
    if not c: return {"err": "no q"}
    pg.mouse.move(c[0], c[1]); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(60)
    pg.mouse.move((c[0]+pt[0])/2, (c[1]+pt[1])/2, steps=14)
    pg.mouse.move(pt[0], pt[1], steps=14)
    pg.wait_for_timeout(90)
    pg.mouse.up(); pg.wait_for_timeout(220)
    r.tick(8)
    return pg.evaluate("()=>({freeQ:window.freeL.length,grab:(window.grab||{}).kind})")


with Rig(html=HTML, viewport=(1400, 900)) as r:
    pg = r.page
    print("=" * 96); print("_tmp_r371_qgive2 —— q 赋予：换目标 + 右键物体"); print("=" * 96)

    print("\n--- D1 对照：方块目标，不右键，直接丢 ---")
    print("  setup:", r.build(FIX, {"shape": "rect"}))
    t = pg.evaluate("()=>[window.__T.x,window.__T.y]")
    print("  落点元素:", pg.evaluate(TGT)["elAtCenter"])
    print("  drag:", drag_q_to(pg, r, t, "D1"), " 目标:", pg.evaluate(TGT))

    print("\n--- D2 右键【物体】（菜单开在物体上）→ 直接把 q 丢在物体上 ---")
    print("  setup:", r.build(FIX, {"shape": "rect"}))
    t = pg.evaluate("()=>[window.__T.x,window.__T.y]")
    pg.mouse.click(t[0], t[1], button="right"); pg.wait_for_timeout(300)
    st = pg.evaluate(TGT)
    print("  右键后菜单开=%s  落点元素=%s" % (
        pg.evaluate("()=>document.getElementById('menu').classList.contains('on')"),
        st["elAtCenter"]))
    print("  drag:", drag_q_to(pg, r, t, "D2"), " 目标:", pg.evaluate(TGT))

    print("\n--- D3 右键【物体】→ 用「取消固定/固定」关掉菜单 → 再丢 ---")
    print("  setup:", r.build(FIX, {"shape": "rect"}))
    t = pg.evaluate("()=>[window.__T.x,window.__T.y]")
    pg.mouse.click(t[0], t[1], button="right"); pg.wait_for_timeout(300)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
    pg.mouse.click(300, 780); pg.wait_for_timeout(220); r.tick(4)
    print("  菜单已关=%s" % (not pg.evaluate("()=>document.getElementById('menu').classList.contains('on')")))
    print("  drag:", drag_q_to(pg, r, t, "D3"), " 目标:", pg.evaluate(TGT))

    print("\n--- E 目标=圆，丢在圆心 ---")
    print("  setup:", r.build(FIX, {"shape": "circle"}))
    t = pg.evaluate("()=>[window.__T.x,window.__T.y]")
    print("  落点元素:", pg.evaluate(TGT)["elAtCenter"])
    print("  drag:", drag_q_to(pg, r, t, "E"), " 目标:", pg.evaluate(TGT))

    print("\n--- G 目标=空心圆，丢在圆心（洞里）---")
    print("  setup:", r.build(FIX, {"shape": "ring"}))
    t = pg.evaluate("()=>[window.__T.x,window.__T.y]")
    print("  drag:", drag_q_to(pg, r, t, "G"), " 目标:", pg.evaluate(TGT))
    print("TMP_R371_DONE")
