# -*- coding: utf-8 -*-
"""_tmp_r387_sign_shot.py —— Bz 正负（点/叉）与 eacc 正负（箭头反向）的截图验证。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var b1=spawnField('B',260,240,0,0); b1.fieldR=150; b1.Bz=1;     /* 正：点 */
  var b2=spawnField('B',680,240,0,0); b2.fieldR=150; b2.Bz=-1;    /* 负：叉 */
  var e1=spawnField('E',260,540,0,0); e1.fieldR=200; e1.er={l:120,r:120,t:100,b:100};
  e1.th=0; e1.eacc=1;                                             /* 正：箭头向右 */
  var e2=spawnField('E',680,540,0,0); e2.fieldR=200; e2.er={l:120,r:120,t:100,b:100};
  e2.th=0; e2.eacc=-1;                                            /* 负：箭头应反向 */
  return {ok:1,bz:[b1.Bz,b2.Bz],eacc:[e1.eacc,e2.eacc]};}"""

with Rig(html=sys.argv[1] if len(sys.argv)>1 else "index.html", viewport=(1000,760)) as r:
    pg = r.page
    print("fixture:", r.build(FIX))
    r.tick(6)
    pg.wait_for_timeout(200)
    pg.screenshot(path="_r387_sign.png")
    print("shot -> _r387_sign.png")
    print("读数:", pg.evaluate("""()=>{var o=[];for(var i=0;i<bodies.length;i++){var b=bodies[i];
      if(b.kind==='B')o.push('B Bz='+b.Bz);if(b.kind==='E')o.push('E eacc='+b.eacc+' th='+b.th);}
      return o.join(' | ');}"""))
    print("TMP_R387_DONE")
