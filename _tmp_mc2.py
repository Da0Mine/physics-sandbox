# -*- coding: utf-8 -*-
"""逐帧钉住 mc² 体消失的那一帧，并看它留下了什么（碎片 / 粒子 / 公式 / 自由字母 / 洞）。"""
import json, sys
sys.path.insert(0, r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
from _rig import Rig

SNAP = r"""()=>{
  function r2(x){ return (typeof x==='number'&&isFinite(x))?Math.round(x*10)/10:null; }
  var B=window.__B;
  var kinds={};
  bodies.forEach(function(b){ kinds[b.kind||'?']=(kinds[b.kind||'?']||0)+1; });
  return {nb:bodies.length, nf:freeL.length, nParts:parts.length, nAll:ALL.length,
          nForm:formulas.length, nParticles:(typeof particles!=='undefined')?particles.length:null,
          inBodies:bodies.indexOf(B)>=0, dead:!!B.dead,
          bh:!!(B&&B.bh), grid:(B&&B.grid)?1:0,
          kinds:kinds,
          Bx:r2(B&&B.x), By:r2(B&&B.y), Bsc:B&&B.sc, Bhw:B&&B.hw,
          alive:bodies.map(function(b){return (b.kind||'?')+'@'+r2(b.x)+','+r2(b.y);})};
}"""

with Rig(html="index.html", viewport=(1400,900)) as r:
    r.page.evaluate("()=>{try{setUIMode('desktop');applyUIModeClasses();}catch(e){}}")
    print("setup:", r.probe("""()=>{
      clearAll(); GRAV=0;
      var B=spawnWhole(WHOLE_PRESETS[8], 700, 420);
      B.vx=0;B.vy=0; window.__B=B;
      return {name:WHOLE_PRESETS[8].name, n:B.glyphs.length};}"""))
    for f in range(1, 75):
        r.tick(1)
        if f % 5 == 0 or (48 <= f <= 62):
            s = r.probe(SNAP)
            print("f%-3d nb=%s nf=%s nParts=%s nAll=%s nForm=%s nPtc=%s inB=%s dead=%s bh=%s kinds=%s pos=(%s,%s)"
                  % (f, s["nb"], s["nf"], s["nParts"], s["nAll"], s["nForm"], s["nParticles"],
                     s["inBodies"], s["dead"], s["bh"], json.dumps(s["kinds"]), s["Bx"], s["By"]))
    print("pageerrors =", [e for e in r.pageerrors if "ResizeObserver" not in e][:4])
print("MC2_PROBE_DONE")
