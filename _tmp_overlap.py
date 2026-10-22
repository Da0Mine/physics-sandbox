# -*- coding: utf-8 -*-
"""量 10 预设的字形**重叠对**（`1791043488266`「Gc 是咋粘一块的啊」的机验）。

字形屏幕位 = (B.x + g.sx, B.y + g.sy)（★`g.wx/g.wy` 只在出生写过一次，是死值）。
重叠判据（保守）：|Δx| < (w_i+w_j)/2*0.8  且  |Δy| < (h_i+h_j)/2*0.8。
只打印，不下结论。
"""
import json, sys
sys.path.insert(0, r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
from _rig import Rig

ONE = r"""(ix)=>{
  clearAll(); GRAV=0;
  var B=spawnWhole(WHOLE_PRESETS[ix], 700, 420);
  if(!B) return {err:'no body'};
  var seq=[]; try{ seq=tokenSeq(B); }catch(e){}
  var isOut={};
  seq.forEach(function(g){ if(g) isOut[g.ch+'_'+B.glyphs.indexOf(g)]=1; });
  var G=B.glyphs.map(function(g,i){
    return {i:i, ch:g.ch, x:B.x+g.sx, y:B.y+g.sy, w:g.m.w, h:(g.m.bot-g.m.top),
            inSeq:seq.indexOf(g)>=0, hidden:(g.el&&g.el.style&&g.el.style.display==='none')};
  });
  var ov=[];
  for(var a=0;a<G.length;a++)for(var b=a+1;b<G.length;b++){
    var A=G[a],Bx=G[b];
    var dx=Math.abs(A.x-Bx.x), dy=Math.abs(A.y-Bx.y);
    if(dx<(A.w+Bx.w)/2*0.8 && dy<(A.h+Bx.h)/2*0.8)
      ov.push(A.ch+'#'+A.i+'~'+Bx.ch+'#'+Bx.i+'(dx'+Math.round(dx)+',dy'+Math.round(dy)+')');
  }
  return {name:WHOLE_PRESETS[ix].name, fam:B.family, sc:B.sc,
          seq:seq.map(function(g){return g?(g.ch||g.type):'·';}).join(''),
          glyphs:G.map(function(g){return g.ch+'#'+g.i+'@'+Math.round(g.x)+','+Math.round(g.y)
                                   +(g.inSeq?'':'(不在排版串)')+(g.hidden?'(hidden)':'');}).join('  '),
          overlaps:ov};
}"""

with Rig(html="index.html", viewport=(1400,900)) as r:
    r.page.evaluate("()=>{try{setUIMode('desktop');applyUIModeClasses();}catch(e){}}")
    for ix in range(10):
        d = r.probe(ONE, ix)
        print("[%d] %-9s fam=%s sc=%s seq=%-10s 重叠%s"
              % (ix, d.get("name"), d.get("fam"), d.get("sc"), d.get("seq"),
                 ("★"+str(len(d.get("overlaps")) )+"对 "+str(d.get("overlaps"))) if d.get("overlaps") else "0"))
        print("      ", d.get("glyphs"))
    print("pageerrors =", [e for e in r.pageerrors if "ResizeObserver" not in e][:4])
print("OVERLAP_PROBE_DONE")
