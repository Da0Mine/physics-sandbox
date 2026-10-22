# -*- coding: utf-8 -*-
"""_tmp_r382_eb.py —— ① E/B 落到物体上到底走了哪条分支 ② 带电体在电磁场里受不受力。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center
from _rig import Rig

FIX = r"""(shape)=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var T=mkBoundary([[520,330],[700,330],[700,450],[520,450]],{shape:'rect',closed:true});
  if(T.mb)Matter.Sleeping.set(T.mb,false);
  window.__T=T;
  return {ok:1,cx:+T.x.toFixed(1),cy:+T.y.toFixed(1)};}"""

ST = r"""()=>{var T=window.__T;
  return {charge:(T&&T.charge!==undefined)?T.charge:'undef',
          vx:T?+T.vx.toFixed(1):null, x:T?+T.x.toFixed(1):null,
          nBodies:bodies.length,
          kinds:bodies.map(function(b){return b.kind+(b.gn!==undefined?'':'(m'+String(b.massG&&b.massG.ch||'')+')');}).join(','),
          nFree:freeL.length};}"""

def drop(pg, r, ch, pt):
    c = dock_center(pg, ch)
    if not c: return {"err":"panel 无 "+ch}
    pg.mouse.move(c[0],c[1]); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(60)
    pg.mouse.move((c[0]+pt[0])/2,(c[1]+pt[1])/2,steps=12)
    pg.mouse.move(pt[0],pt[1],steps=12); pg.wait_for_timeout(90)
    pg.mouse.up(); pg.wait_for_timeout(260); r.tick(12)
    return pg.evaluate(ST)

with Rig(html=sys.argv[1] if len(sys.argv)>1 else "index.html", viewport=(1400,900)) as r:
    pg = r.page
    print("="*96); print("① E / B 落到矩形上"); print("="*96)
    for ch in ("E","B","q"):
        info = r.build(FIX,"rect")
        st = drop(pg, r, ch, [info["cx"], info["cy"]])
        print("  %s 丢到矩形中心 ⇒ %s" % (ch, st))
    print("\n  面板里都有哪些字符：", pg.evaluate(
        "()=>Array.prototype.map.call(document.querySelectorAll('#panel .char'),"
        "function(x){return x.textContent;}).join(' ')"))

    print("\n"+"="*96); print("② 带电体在 E 场 / B 场里受不受力"); print("="*96)
    # 给矩形电荷
    info = r.build(FIX,"rect")
    r.tick(20)
    pg.evaluate("()=>{window.__T.charge=3;window.__T.qsign=1;return window.__T.charge;}")
    print("  已给矩形 charge=3，静止：", pg.evaluate(ST))
    # 在它右边放一个 E 场源
    pg.evaluate("""()=>{var f=spawnField('E',window.__T.x+120,window.__T.y,0,0);
        window.__E=f; return {ex:f.x,ey:f.y,er:f.er,fieldR:f.fieldR};}""")
    print("  E 场：", pg.evaluate("()=>{var f=window.__E;return {ex:+f.x.toFixed(1),ey:+f.y.toFixed(1),er:f.er,fr:f.fieldR};}"))
    for k in range(3):
        r.tick(30)
        print("   +%2d 帧 → %s" % ((k+1)*30, pg.evaluate(ST)))
    # 换 B 场（磁场：对静止电荷也不该动，但要看是否报错）
    r.build(FIX,"rect"); r.tick(20)
    pg.evaluate("()=>{window.__T.charge=3;window.__T.qsign=1;return 1;}")
    pg.evaluate("()=>{var f=spawnField('B',window.__T.x+120,window.__T.y,0,0);window.__E=f;return f.kind;}")
    print("  B 场：", pg.evaluate("()=>window.__E.kind"))
    for k in range(2):
        r.tick(30)
        print("   +%2d 帧 → %s" % ((k+1)*30, pg.evaluate(ST)))
    # 负对照：**没电**的 W 体放进同样的 E 场里仍不应被推（原设计：边界是"锚"）
    r.build(FIX,"rect"); r.tick(20)
    print("  负对照：未充电的矩形 + 同样的 E 场")
    pg.evaluate("()=>{spawnField('E',window.__T.x+120,window.__T.y,0,0);return 1;}")
    x0 = pg.evaluate("()=>window.__T.x")
    r.tick(60)
    x1 = pg.evaluate("()=>window.__T.x")
    print("   60 帧后 x: %.1f → %.1f （位移 %.1fpx）⇒ %s"
          % (x0, x1, abs(x1-x0), "仍不被场推 ✔" if abs(x1-x0) < 3 else "被推了 ✘"))
    print("TMP_R382_DONE")
