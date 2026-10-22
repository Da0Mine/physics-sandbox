# -*- coding: utf-8 -*-
"""探针：读档后 `springKBook` 的账本到底记了什么（为什么 share 变成 0.205）。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

JS_BUILD = r"""
()=>{
  clearAll(); GRAV=2600;
  var GY=groundY,dy=GY-601;
  var pb=mkBoundary([[496-130,529-9+dy],[496+130,529-9+dy],
                     [496+130,529+9+dy],[496-130,529+9+dy]],{shape:'poly',closed:true});
  Matter.Body.setAngle(pb.mb,Math.PI/2);pb.th=Math.PI/2;
  pb.fixed=true;Matter.Body.setStatic(pb.mb,true);Matter.Sleeping.set(pb.mb,false);
  var cy=GY-22.25-2.325;
  var rb=mkBoundary([[649.5-34.5,cy-22.25],[649.5+34.5,cy-22.25],
                     [649.5+34.5,cy+22.25],[649.5-34.5,cy+22.25]],{shape:'rect',closed:true});
  rb.wFrict=0;if(typeof applyWFrict==='function')applyWFrict(rb);
  var sp=makeSpring(505,575.5+dy,615,575.5+dy);
  sp.anc[0]={B:pb};springAnchorOffset(sp,0);
  sp.anc[1]={B:rb};springAnchorOffset(sp,1);
  refreshSpringGeom(sp);
  window.__S=sp;
  return {ok:true};
}
"""
JS_DUMP = r"""
()=>{
  var ss=[],i;
  for(i=0;i<bodies.length;i++){var B=bodies[i];
    if(!B||B.dead||B.kind!=='S')continue;
    ss.push({i:i,ks:B.ks,keff:springKEff(B.ks),
             a0:B.anc[0]&&B.anc[0].B?bodies.indexOf(B.anc[0].B):-1,
             a1:B.anc[1]&&B.anc[1].B?bodies.indexOf(B.anc[1].B):-1,
             same:(B===window.__S)});}
  /* 手动跑一遍账本 */
  springKBook();
  var hosts=[],k;
  /* 取两个宿主 */
  var plate=bodies[0], block=null;
  for(k=0;k<bodies.length;k++)if(bodies[k]&&bodies[k].kind==='W'&&bodies[k].wshape==='rect'){block=bodies[k];break;}
  return {nbodies:bodies.length, nspring:new Set(ss.map(function(x){return x.i;})).size,
          springs:ss.length, list:ss.slice(0,6),
          nSPR_KHOST:SPR_KHOST.length, KMAX:SPR_K_MAX,
          plate_kS:(plate&&plate._kS!=null)?plate._kS:null,
          block_kS:(block&&block._kS!=null)?block._kS:null,
          share_plate:springKShare(plate), share_block:springKShare(block)};
}
"""
with Suite(viewport=(1500,1000), html=HTML) as s:
    pg=s.page
    pg.goto(s.url)
    pg.wait_for_function("typeof springKBook === 'function'", timeout=30000)
    pg.wait_for_timeout(600)
    for arm in ("A","B"):
        pg.evaluate(JS_BUILD); pg.wait_for_timeout(400)
        if arm=="B":
            pg.evaluate("()=>{var sv=scnSave('__kb');scnLoadScene(sv.id);}")
            pg.wait_for_timeout(700)
        d=pg.evaluate(JS_DUMP)
        print("=== 臂 %s ===" % arm)
        for k in ("nbodies","springs","nSPR_KHOST","KMAX","block_kS","share_plate","share_block"):
            print("   %-12s %s" % (k, d.get(k)))
        print("   list:", d.get("list"))
