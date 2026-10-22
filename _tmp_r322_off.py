# -*- coding: utf-8 -*-
"""_tmp_r322_off.py —— 量 shake→build 转换时的 BOSS.off（验证 A31 的相位补偿是否成立）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  var ps=null;
  for(var k=0;k<WHOLE_PRESETS.length;k++){
    var q=WHOLE_PRESETS[k];
    if(q.mem&&q.mem.length===3&&!/frac/.test(String(q.tex))&&q.mem[0]===HALF
       &&q.mem[1]==='v'&&q.mem[2]==='v'){ps=q;break;}
  }
  var Ek=spawnWhole(ps,700,420);window.__Ek=Ek;
  BOSS={n:3,ek:Ek,ph:'rise',t:0,live:600};
  BOSS.x0=Ek.x;BOSS.y0=Ek.y;BOSS.x1=Math.round(W/2);BOSS.y1=Math.max(150,Math.round(H*0.22));
  Ek._bossFrozen=true;
  return {W:W};}"""

with Rig(html=HTML, viewport=(1400, 900)) as r:
    pg = r.page
    print(r.build(FIX))
    log = []
    ph_prev = None
    for _ in range(400):
        s = pg.evaluate("()=>BOSS?{ph:BOSS.ph,off:(BOSS.off==null?null:+BOSS.off.toFixed(2)),"
                        "t:+BOSS.t.toFixed(3),reveal:BOSS.reveal}:null")
        if s is None:
            break
        if s["ph"] != ph_prev:
            log.append((s["ph"], s["off"], s["t"], s["reveal"]))
            ph_prev = s["ph"]
        r.tick(1)
    for q in log:
        print("  相位切换 → ph=%-9s off=%-8s t=%-6s reveal=%s" % q)
    print("TMP_R322_DONE")
