# -*- coding: utf-8 -*-
"""_tmp_r381_whowrites.py —— 抓「谁在每帧改写场源体的 x/y」：defineProperty 陷阱 + 调用栈。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center
from _rig import Rig

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  return {ok:1};}"""

TRAP = r"""()=>{
  window.__log=[];
  var B=null;
  for(var i=0;i<bodies.length;i++)if(bodies[i].kind==='q'){B=bodies[i];break;}
  if(!B)return {err:'no field q'};
  window.__B=B;
  ['x','y'].forEach(function(k){
    var v=B[k];
    Object.defineProperty(B,k,{configurable:true,get:function(){return v;},
      set:function(nv){
        if(Math.abs(nv-v)>0.01){
          var st=(new Error()).stack.split('\n').slice(1,4).map(function(s){return s.trim();}).join(' | ');
          window.__log.push({k:k,from:+v.toFixed(1),to:+nv.toFixed(1),at:st});
        }
        v=nv;
      }});
  });
  return {ok:1,x:B.x,y:B.y};
}"""

READ = r"""()=>({x:+window.__B.x.toFixed(1),y:+window.__B.y.toFixed(1),
  glyph:(window.__B.glyphs&&window.__B.glyphs[0])?
        [+(window.__B.glyphs[0].wx).toFixed(1),+(window.__B.glyphs[0].wy).toFixed(1),
         window.__B.glyphs[0].gx,window.__B.glyphs[0].gy]:null,
  log:window.__log.slice(0,8)})"""

with Rig(html=sys.argv[1] if len(sys.argv)>1 else "index.html", viewport=(1432,751)) as r:
    pg = r.page
    print(r.build(FIX))
    c = dock_center(pg, "q")
    pg.mouse.move(c[0],c[1]); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(60)
    pg.mouse.move((c[0]+1106)/2,(c[1]+376)/2,steps=12); pg.mouse.move(1106,376,steps=12)
    pg.wait_for_timeout(90); pg.mouse.up(); pg.wait_for_timeout(250)
    print("刚松手：", pg.evaluate(TRAP))
    for k in range(4):
        r.tick(1); pg.wait_for_timeout(60)
        st = pg.evaluate(READ)
        print("tick%d → x=%s y=%s glyph=%s" % (k+1, st["x"], st["y"], st["glyph"]))
    st = pg.evaluate(READ)
    print("\n改写记录（最多 8 条）：")
    for e in st["log"]:
        print("  %s: %.1f → %.1f   @ %s" % (e["k"], e["from"], e["to"], e["at"]))
    print("TMP_R381_DONE")
