# -*- coding: utf-8 -*-
"""诊断（不入册）：`_diag_r341_closed.py` C1 的 **2.10539px 整体平移** 是哪一步产生的。

差异项 = `{x:-2.10539, y:+2.10539, Rcx/Rcy/Pcx/Pcy/mpx/mpy 同}`（纯平移，无缩放）。
本探针把夹具拆成「出生 → 一次 rebuildWBody」两步，逐步报 (B.x,B.y) 与 pts 质心。
"""
import os, sys, json
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
JS = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
    if(B.kind==='W'){if(B.mb&&MW)Matter.Composite.remove(MW.wLayer,B.mb);B.dead=true;}}
  var r=shapeOutline('tri',480,360,600,480);
  var B=mkBoundary(r.pts,{shape:'tri',closed:true});
  if(!B)return {err:'no-body'};
  function cen(){var s=0,x=0,y=0;for(var i=0;i<B.pts.length;i++){x+=B.pts[i][0];y+=B.pts[i][1];s++;}
    return [ +(x/s).toFixed(5), +(y/s).toFixed(5) ];}
  var out={};
  out.born=[+B.x.toFixed(5),+B.y.toFixed(5)];out.cenBorn=cen();
  out.ptsBornN=B.pts.length;out.hullN=B.hull?B.hull.length:null;
  out.groundY=groundY;out.W=W;out.H=H;
  rebuildWBody(B,B.th||0);
  out.afterRebuild=[+B.x.toFixed(5),+B.y.toFixed(5)];out.cenAfter=cen();
  out.mbPos=B.mb?[+B.mb.position.x.toFixed(5),+B.mb.position.y.toFixed(5)]:null;
  return out;
}"""
with Suite(html=HTML) as s:
    s.page.goto(s.url); s.page.wait_for_timeout(900)
    r = s.page.evaluate(JS)
    print(json.dumps(r, ensure_ascii=False, indent=1))
