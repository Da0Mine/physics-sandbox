# -*- coding: utf-8 -*-
"""探针：存档时若**正开着「编辑尺寸」**，读回来会不会「还在编辑中」？

起因：`scnState` 是**通用捕获 + 黑名单**（`SCN_BLK`）—— 新字段默认会被存。
而 `wedit` / `editLock` / `_wWasFixed` 是**瞬态交互态**，存进去再读回来会：
  · `wedit` ⇒ 参数面板显示成「还开着」；
  · `editLock` ⇒ `rebuildWBody` 按它决定重建后是否保持 static ⇒ 读档后的重建把物体钉死；
  · `_wWasFixed` ⇒ 纯临时量。
本探针量：加黑名单**前**会不会真的带回来（= 这个黑名单条目到底有没有必要）。
用法：`python _tmp_probe_scn_wedit.py [index.html]`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

JS = r"""
()=>{
  clearAll(); GRAV=2600;
  /* ① 圆 + 打开「编辑尺寸」（测瞬态态会不会被带回来） */
  var o=shapeOutline('circle',500,300,700,500);
  var B=mkBoundary(o.pts,{shape:'circle',rad:o.rad});
  /* ② 顺带放一个**被拉伸过的凹槽**（`arcs` 带 rx/ry）与一个**改过壁厚的圆环**（`bndInk`）——
        它们是**几何**，必须能存回来（= 黑名单只拦瞬态态，别拦多） */
  var rt=shapeDefault('tub',900,300);
  var BT=mkBoundary(rt.pts,{shape:'tub',rad:rt.rad,closed:true,notch:rt.notch,ell:rt.ell,arcs:rt.arcs});
  var csT=wTubCorners(BT);
  wSetTubCorner(BT,2,csT[2][0]+90,csT[2][1]+60);
  var rg=shapeDefault('ring',1200,300);
  var BR=mkBoundary(rg.pts,{shape:'ring',rad:rg.rad,closed:true});
  var rr0=wRingRadii(BR);
  wSetRing(BR,rr0.rIn+18,rr0.rOut);
  window.__B=B;
  openParams(B,null);
  wEnterEdit(B,true);
  var n=bodies.length;
  var sv=scnSave('__probe_wedit');
  if(!sv||!sv.ok)return {err:'save-failed:'+JSON.stringify(sv)};
  var want={tubRx:BT.arcs[0].rx,tubRy:BT.arcs[0].ry,ringInk:BR.bndInk};
  scnLoadScene(sv.id);
  var nb=null,nbt=null,nbr=null;
  for(var i=0;i<bodies.length;i++){
    var b2=bodies[i];
    if(b2.dead||b2.kind!=='W')continue;
    if(b2.wshape==='circle'&&!nb)nb=b2;
    else if(b2.wshape==='tub'&&!nbt)nbt=b2;
    else if(b2.wshape==='ring'&&!nbr)nbr=b2;
  }
  if(!nb||!nbt||!nbr)return {err:'missing-after-load',has:[!!nb,!!nbt,!!nbr]};
  return {saved:!!sv.id, n0:n, n1:bodies.length,
          wedit:!!nb.wedit, editLock:!!nb.editLock, wasFixed:!!nb._wWasFixed,
          fixed:!!nb.fixed, isStatic:!!(nb.mb&&nb.mb.isStatic),
          tubRx:nbt.arcs&&nbt.arcs[0]?nbt.arcs[0].rx:null,
          tubRy:nbt.arcs&&nbt.arcs[0]?nbt.arcs[0].ry:null,
          ringInk:(nbr.bndInk!=null)?nbr.bndInk:null,
          want:want};
}
"""

with Suite(viewport=(1400, 1200), html=HTML) as s:
    pg = s.page
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(s.url)
    pg.wait_for_function("typeof scnSave === 'function'", timeout=30000)
    pg.wait_for_timeout(600)
    r = pg.evaluate(JS)
    print("读档后：", r)
    if r.get("err"):
        print("!! ", r["err"])
    else:
        print("  wedit=%s（期望 False）｜editLock=%s（期望 False）｜_wWasFixed=%s（期望 False）"
              % (r["wedit"], r["editLock"], r["wasFixed"]))
        w = r["want"]
        print("  几何必须存回来：tub rx/ry = %.2f/%.2f（存盘时 %.2f/%.2f）｜ring bndInk = %s（存盘时 %s）"
              % (r["tubRx"] or -1, r["tubRy"] or -1, w["tubRx"], w["tubRy"],
                 r["ringInk"], w["ringInk"]))
    print("pageerrors:", errs[:3])
