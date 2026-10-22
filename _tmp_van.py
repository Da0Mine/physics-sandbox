# -*- coding: utf-8 -*-
"""_tmp_van.py —— 逐帧定位：「mc² 静置自行消失」「含 a 的体自行加速」的第一手证据。

★隔离台：GRAV=0、初速 0、无操作。**没有东西本来就该一动不动。**
★位置口径：字形世界坐标 = B.x + g.sx（`g.wx/g.wy` 只在出生时写过一次，是死值，
  上一版探针拿它当"当前位置"⇒ 全部读数 0/远离数虚高——**先审量尺**）。
只打印，不下结论。用法： python _tmp_van.py
"""
import json
import sys

sys.path.insert(0, r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
from _rig import Rig  # noqa: E402

SETUP = r"""(ix)=>{
  clearAll();
  GRAV=0;
  var B=spawnWhole(WHOLE_PRESETS[ix], 700, 420);
  if(!B) return {err:'no body'};
  B.vx=0;B.vy=0;
  window.__B=B;
  window.__P0=B.glyphs.map(function(g){return {ch:g.ch, x:B.x+g.sx, y:B.y+g.sy};});
  return {name:WHOLE_PRESETS[ix].name, fam:B.family, n:B.glyphs.length,
          mass:B.mass, mem:(B.mem||[]).map(function(g){return g.type;}).join(''),
          aVal:(B.paramA!==undefined)?B.paramA:null};
}"""

STEP = r"""()=>{
  var B=window.__B;
  function r2(x){ return (typeof x==='number'&&isFinite(x))?Math.round(x*10)/10:null; }
  if(!B) return {err:'no body'};
  var P0=window.__P0||[];
  var g=(B.glyphs||[]).map(function(o,i){
    var p=P0[i]||{};
    var wx=B.x+o.sx, wy=B.y+o.sy;
    return {ch:o.ch, wx:r2(wx), wy:r2(wy),
            dx:(isFinite(p.x)&&isFinite(wx))?r2(wx-p.x):null,
            dy:(isFinite(p.y)&&isFinite(wy))?r2(wy-p.y):null};
  });
  var dmax=0; g.forEach(function(o){ if(o.dx!=null) dmax=Math.max(dmax,Math.hypot(o.dx,o.dy||0)); });
  return {nb:bodies.length, nf:freeL.length, ng:(B.glyphs||[]).length,
          inBodies:bodies.indexOf(B)>=0, dead:!!B.dead,
          x:r2(B.x), y:r2(B.y), vx:r2(B.vx), vy:r2(B.vy),
          ang:r2(B.ang), dmax:r2(dmax),
          d:(typeof B.d!=='undefined')?r2(B.d):null,
          g:g.map(function(o){return o.ch+'('+o.wx+','+o.wy+')';}).join(' ')};
}"""



def fine(r, label, ix, upto=70, every=1, marks=()):
    s = r.probe(SETUP, ix)
    print("[%s] %s" % (label, json.dumps(s, ensure_ascii=False)))
    prev = 0
    for f in range(1, upto + 1):
        r.tick(every); prev = f
        if f in marks or f <= 6 or f % 10 == 0:
            t = r.probe(STEP)
            print("   f%-3d nb=%s nf=%s ng=%s inBodies=%s dead=%s pos=(%s,%s) v=(%s,%s) ang=%s dmax=%s | %s"
                  % (f, t["nb"], t["nf"], t["ng"], t["inBodies"], t["dead"],
                     t["x"], t["y"], t["vx"], t["vy"], t["ang"], t["dmax"], t["g"]))
    print()


def main():
    with Rig(html="index.html", viewport=(1400, 900)) as r:
        r.page.evaluate("()=>{try{setUIMode('desktop');applyUIModeClasses();}catch(e){}}")
        r.page.wait_for_timeout(300)
        print("=" * 92)
        print("A  mc²（preset8）：静置 70 帧，找消失的那一帧")
        print("=" * 92)
        fine(r, "mc2", 8, upto=70, every=1, marks=(7, 8, 9, 11, 13, 15, 20))
        print("=" * 92)
        print("B  ma（preset1）：含 a 的体在 GRAV=0 下列速")
        print("=" * 92)
        fine(r, "ma", 1, upto=40, every=1)
        print("=" * 92)
        print("C  mg（preset0，不含 a）：对照臂")
        print("=" * 92)
        fine(r, "mg", 0, upto=30, every=1)
        print("=" * 92)
        print("D  2GM/c²（preset7）：坍缩成洞的过程")
        print("=" * 92)
        fine(r, "sw", 7, upto=70, every=5)
        print("pageerrors =", [e for e in r.pageerrors if "ResizeObserver" not in e][:4])
    print("VAN_PROBE_DONE")


if __name__ == "__main__":
    main()
