# -*- coding: utf-8 -*-
"""_tmp_r378_vq2.py —— v/q 对照（**公式体**目标）：验证「q 被 spawnField 分支截断」这条假设。

代码事实（`pointerup` 顺序）：
  if(L.ch==='q'){ _qb=findSolidBodyAt(...); if(_qb){attach;return;} }      ← q 专用
  if(L.ch==='B'||'q'||'I'||'E'){ spawnField(...); killLetter; return; }   ← ★q 命中失败就在这里**被截断**
  ...
  if((L.ch==='v'||'q'||'a')){ _sb=findSolidBodyAt(...); if(_sb){attach;return;} }
  var B2=findMergeTarget(L);   // ★v 命中失败还能走到这里 ⇒ 可以并入公式体；q 永远到不了
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center  # noqa: E402
from _rig import Rig  # noqa: E402

FIX = r"""(kind)=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var B;
  if(kind==='formula'){
    var ps=null;
    for(var k=0;k<WHOLE_PRESETS.length;k++){var q=WHOLE_PRESETS[k];
      if(q.name==='mv²'){ps=q;break;}}
    B=spawnWhole(ps,600,400);
  }else{
    B=mkBoundary([[500,300],[560,430],[620,300]],{shape:'poly',closed:false});
  }
  if(B.mb)Matter.Sleeping.set(B.mb,false);
  window.__T0=B;
  return {ok:true,kind:kind,ch:B.ch,massG:(B.massG&&B.massG.ch)||null,
          mem:(B.mem||[]).join(''),x:+B.x.toFixed(1),y:+B.y.toFixed(1)};}"""

def drop(pg, r, ch, pt):
    c = dock_center(pg, ch)
    if not c: return {"err":"no %s"%ch}
    pg.mouse.move(c[0],c[1]); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(60)
    pg.mouse.move((c[0]+pt[0])/2,(c[1]+pt[1])/2,steps=12)
    pg.mouse.move(pt[0],pt[1],steps=12); pg.wait_for_timeout(90)
    pg.mouse.up(); pg.wait_for_timeout(240); r.tick(12)
    return pg.evaluate("""()=>{var T=window.__T0;
      var mem=(T&&T.mem)?T.mem.map(function(x){return (x&&x.ch)||String(x);}).join(''):'undef';
      var gl=(T&&T.glyphs)?T.glyphs.length:-1;
      return {charge:(T&&T.charge!==undefined)?T.charge:'undef',
              vx:(T&&T.vx!==undefined)?+T.vx.toFixed(1):'undef',
              mem:mem,glyphs:gl,
              kinds:bodies.map(function(b){return b.kind;}).join(','),
              nBodies:bodies.length,nFree:freeL.length,
              free:[freeL.length?freeL[freeL.length-1].ch:'-']};}""")

with Rig(html=sys.argv[1] if len(sys.argv)>1 else "index.html", viewport=(1400,900)) as r:
    pg = r.page
    print("="*98); print("_tmp_r378_vq2 —— v/q 对照：目标 = 公式体 mv²"); print("="*98)
    for ch in ("v","q"):
        info = r.build(FIX, "formula")
        pt = [info["x"], info["y"]]
        st = drop(pg, r, ch, pt)
        grew = (st["glyphs"]>3) or ("v" in str(st["mem"])) or ("q" in str(st["mem"]))
        print("  %s ⇒ mem=%-6s 字形数=%-3s charge=%-6s 物体列表=[%s] 共%d个  最后一个自由字符=%s  ⇒ %s"
              % (ch, st["mem"], st["glyphs"], st["charge"], st["kinds"], st["nBodies"],
                 st["free"], "✔ 并进去了" if grew else "✘ 没并进去"))
    print("TMP_R378_DONE")
