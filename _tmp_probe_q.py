# -*- coding: utf-8 -*-
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig

BUILD = """(o)=>{
  var ix=null;for(var i=0;i<WHOLE_PRESETS.length;i++)if(WHOLE_PRESETS[i].name===o.preset)ix=i;
  var B=spawnWhole(WHOLE_PRESETS[ix], W*0.5, H*0.35); window.__B=B;
  var res=[];
  for(var k=0;k<o.chars.length;k++){
    var g=GD(o.chars[k]);
    if(!g){res.push({ch:o.chars[k],err:'no glyph'});continue;}
    g.pop=0;
    freeLetter(g, B.x+240, B.y, 0,0,true);
    window.__G=g;
    attach(B, g);
    res.push({ch:o.chars[k], inMem:(B.mem||[]).indexOf(g)>=0,
              inFree:freeL.indexOf(g)>=0, body:(g.body===B),
              state:g.state, disp:g.el?g.el.style.display:'noel',
              gtype:g.type, kind:g.kind||null});
  }
  return {ok:1, mem:(B.mem||[]).map(function(x){return x.type;}),
          glyphs:(B.glyphs||[]).map(function(x){return x.type;}), res:res,
          nbody:bodies.length};}"""

for preset, chars in [("mv",["q"]),("mv",["E"]),("mv",["B"]),("mv",["I"])]:
    with Rig(html="index.html", viewport=(1400,900)) as r:
        r.page.wait_for_function("typeof spawnWhole==='function'", timeout=30000)
        r.page.wait_for_timeout(250)
        b=r.build(BUILD, {"preset":preset,"chars":chars})
        r.tick(20)
        after=r.probe("()=>{var B=window.__B;var g=window.__G;return {gdisp:g&&g.el?g.el.style.display:'noel',"
                      "gstate:g&&g.state, ginFree:g?freeL.indexOf(g)>=0:null, gbody:g?(g.body===B):null,"
                      "gInGlyphs:g?(B.glyphs||[]).indexOf(g)>=0:null, mem:(B.mem||[]).map(function(x){return x.type;}),"
                      "nbody:bodies.length, kind:B.kind||null};}")
        print(preset, chars, "->", json.dumps(b, ensure_ascii=False))
        print("   after20:", json.dumps(after, ensure_ascii=False))
print("TMP_Q_DONE")
