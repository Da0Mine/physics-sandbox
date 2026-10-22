# -*- coding: utf-8 -*-
"""_tmp_r328_hinge.py —— 铰链跷跷板最小复现：被铰接的板该不该绕支点转？

用户（rec_2026-10-01-15-02-20.json）：
  「怎么铰链连接这两个，这不应该是跷跷板吗，怎么这个板子长的那一端不往下落？
    这个的力矩和边界是不是判定有问题」
录制实测：被铰接那块板 5s 内角度只从 0.0274 → 0.0359 rad（≈0.5°）——**几乎完全没转**。

复现：静态板 A + 动态板 B，铰链把 B 上离质心 260px 的一点钉在 A 上。
物理上 B 必须绕该点转到「质心在支点正下方」⇒ 期望 Δθ 很大（>1 rad）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;
  /* ★用贴图公式体当"板"（mkBoundary 的体没有字形，refresh 会炸）——
   *   质量分布与画出来的板不同，但本试验只问"被铰接的体绕支点转不转"，与形状无关。 */
  var psA=null,psB=null;
  for(var kk=0;kk<WHOLE_PRESETS.length;kk++){
    if(WHOLE_PRESETS[kk].name==='mg')psA=WHOLE_PRESETS[kk];
    if(WHOLE_PRESETS[kk].name==='ma')psB=WHOLE_PRESETS[kk];
  }
  var A=spawnWhole(psA,450,560);
  var B=spawnWhole(psB,860,545);
  ensureMatter();
  try{if(!A.mb)buildMatterBody(A);}catch(e){}
  try{if(!B.mb)buildMatterBody(B);}catch(e){}
  if(!A||!A.mb||!B||!B.mb)return {err:'no mb',AM:!!(A&&A.mb),BM:!!(B&&B.mb),psA:!!psA,psB:!!psB,names:WHOLE_PRESETS.map(function(q){return q.name;}),bodies:bodies.length};
  Matter.Sleeping.set(A.mb,false);A.vx=0;A.vy=0;
  Matter.Sleeping.set(B.mb,false);B.vx=0;B.vy=0;
  try{Matter.Body.setStatic(A.mb,true);}catch(e){}
  A.static=true;A.fx=true;
  refresh(A);refresh(B);
  /* 铰链：两端都落在同一个世界点 (600,560) */
  var H=makeHinge(600,560);
  H.anc[0]={B:A,ox:600-A.x,oy:560-A.y};
  H.anc[1]={B:B,ox:600-B.x,oy:560-B.y};
  H._skip=true;
  refreshSpringGeom(H);
  Matter.Sleeping.set(H.mb,false);
  window.__A=A;window.__B=B;window.__H=H;
  return {Bx:+B.x.toFixed(1),By:+B.y.toFixed(1),Astatic:!!A.static,
          ancOK:!!(H.anc[0]&&H.anc[1])};}"""


def main():
    print("=" * 100)
    print("_tmp_r328_hinge —— 铰链跷跷板：被铰接的板绕支点转不转")
    print("=" * 100)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        print("[setup] %s" % r.build(FIX))
        th0 = pg.evaluate("()=>+window.__B.th.toFixed(4)")
        tr = []
        for k in range(10):
            r.tick(30)
            tr.append(pg.evaluate("()=>({th:+window.__B.th.toFixed(4),"
                                  "x:+window.__B.x.toFixed(1),y:+window.__B.y.toFixed(1),"
                                  "w:+(window.__B.mb.angularVelocity||0).toFixed(4),"
                                  "con:!!window.__H._hcon})"))
        print("起始 th=%s" % th0)
        for i, s in enumerate(tr):
            print("   t=%2ds  th=%+.4f  pos=(%s,%s)  ω=%+.4f  约束已挂=%s"
                  % ((i + 1) * 0.5, s["th"], s["x"], s["y"], s["w"], s["con"]))
        d = abs(tr[-1]["th"] - th0)
        print("-" * 100)
        print("角度总变化 Δθ = %.4f rad（%.1f°）" % (d, d * 57.2958))
        print("判定：期望 Δθ > 1.0 rad（板必须绕支点转到质心朝下）；"
              "实测 %s ⇒ %s" % (round(d, 4), "PASS" if d > 1.0 else "FAIL（转不动）"))
        print("R328_ALL_OK: %s" % (d > 1.0))
        print("TMP_R328_DONE")


main()
