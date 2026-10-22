# -*- coding: utf-8 -*-
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig

SPAWN = """(a)=>{var ix=null;for(var i=0;i<WHOLE_PRESETS.length;i++)if(WHOLE_PRESETS[i].name===a)ix=i;
 var B=spawnWhole(WHOLE_PRESETS[ix], W/2, H/2); window.__B=B; return {ok:1};}"""
DUMP = """()=>{var B=window.__B;
 var o={kind:B.kind, glyphs:(B.glyphs||[]).length, mem:(B.mem||[]).length,
   family:B.family, hasG:B.hasG, hasGrav:B.hasGrav, frac:!!B.frac,
   tok:(typeof tokenSeq==='function')?tokenSeq(B).map(function(g){return g&&(g.type||g.ch);}):null,
   els:[]};
 for(var i=0;i<(B.glyphs||[]).length;i++){var g=B.glyphs[i];
   o.els.push({t:g.type, disp:g.el?g.el.style.display:'noel', sx:Math.round((g.sx||0)), sy:Math.round((g.sy||0)),
     rect:g.el?(function(){var r=g.el.getBoundingClientRect();return [Math.round(r.left+r.width/2),Math.round(r.top+r.height/2)];})():null});}
 o.bodyRect=[Math.round(B.x),Math.round(B.y)];
 return o;}"""

with Rig(html="index.html", viewport=(1400,900)) as r:
    for nm in ["mg","m(g+gμ)","ma"]:
        r.reload()
        r.page.wait_for_function("typeof spawnWhole==='function'", timeout=30000)
        r.page.wait_for_timeout(250)
        r.build(SPAWN, nm)
        r.tick(30)
        print(nm, json.dumps(r.probe(DUMP), ensure_ascii=False))
    print("pageerrors", r.pageerrors[:3])
print("TMP_PROBE_DONE")
