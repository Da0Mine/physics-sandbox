# -*- coding: utf-8 -*-
"""_diag_r267.py —— recSnap 补记普通弹簧/轻绳锚定字段（仪器缺口）验证。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
JS = r"""
  window.__clean=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
    ensureMatter();TIME_SCALE=1;PHYS_MODE='uni';GRAV=2600;};
  window.__box=function(cx,cy,hw,hh,fixed){
    var K=mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                     {shape:'poly',closed:true});
    if(K&&K.mb){Matter.Sleeping.set(K.mb,false);
      if(fixed){K.fixed=true;Matter.Body.setStatic(K.mb,true);}}
    return K;};
  window.__mk=function(){
    window.__clean();
    var WF=window.__box(460,120,140,14,true);
    var host=WF, S=makeSpring(460,134,460,300);
    S.anc[0]={B:host,ox:0,oy:14};springSyncEnds(S);
    var S2=makeSpring(700,200,700,340);            /* 完全自由弹簧（对照） */
    window.__S=S;window.__S2=S2;
    return 1;};
"""
with Rig(html=HTML) as r:
    pg = r.page
    pg.evaluate("()=>{%s}" % JS)
    pg.evaluate("()=>window.__mk()")
    pg.evaluate("()=>window.__tick(3)")
    snap = pg.evaluate("()=>recSnap()")
    print("f.sp = %s" % snap.get("sp"))
    sp = snap.get("sp") or []
    ok = False
    for s in sp:
        print("   i=%s anc=%s ancI=%s ox=%s oy=%s cur=%s cmp=%s" %
              (s.get("i"), s.get("anc"), s.get("ancI"), s.get("ox"), s.get("oy"),
               s.get("cur"), s.get("cmp")))
        if s.get("anc") == [1, 0] and s.get("ancI", [-1, -1])[0] >= 0:
            ok = True
    print("⇒ %s" % ("PASS（普通弹簧的 anc/ancI/ox/oy 已记录）" if ok else "FAIL"))
print("DIAG_R267_DONE")
