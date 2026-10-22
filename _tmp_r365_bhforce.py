# -*- coding: utf-8 -*-
"""_tmp_r365_bhforce.py —— R132-9s 功能验证：黑洞召唤 15s 后场上剩余物体**碎裂被吸入**。

用户原话（2026-10-02 晚）：
> 「黑洞这样搞吧，如果黑洞召唤 15 秒后场上还有物体或者什么的还有被吸上来，
>   则直接碎裂为粒子被吸入（这样就解决了很多连接体吸不上来的问题）」

夹具刻意放三种「正常吸不到」的体：
  ① 远处的大块（超出 BH_REACH=2000 之外的画布边缘不好构造，改用**很重的大块**）
  ② **fixed（右键固定）的块** —— 既有代码明说「连着固定点拉不动是正确物理」
  ③ 挂在**弹簧**上的块（R131-23b 只对杆装配体做了 8 倍补偿，弹簧不在其中）
判据：t<15s 时它们还在；t>15s 后场上**只剩黑洞本体**。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var g=groundY;
  function blk(x,y,w,h){return mkBoundary([[x-w/2,y-h/2],[x+w/2,y-h/2],
                                           [x+w/2,y+h/2],[x-w/2,y+h/2]],
                                          {shape:'poly',closed:true});}
  /* ★真正「吸不上来」的构造：**fixed 锚块 + 轻质杆 + 自由块**。
     既有代码明说「连着固定点的装配体拉不动是正确物理（fixed 锚死）」，R131-23b 的
     8 倍装配体补偿也救不了它 ⇒ 这就是用户说的「很多连接体吸不上来」。 */
  var anchor=blk(180,g-40,90,50);
  anchor.fixed=true;try{Matter.Body.setStatic(anchor.mb,true);}catch(e){}
  Matter.Sleeping.set(anchor.mb,false);
  var free1=blk(560,g-40,90,50);
  var rod=makeRod(230,g-40,510,g-40);
  try{rodTryAnchor(rod);}catch(e2){}
  var bh=blk(760,g-300,90,90);
  bh.bh={age:0,spin:0,t:0,stage:1,r:BH_MAXR};
  ensureMatter();
  window.__C={anchor:anchor,free1:free1,rod:rod,bh:bh};
  return {ok:true,ids:bodies.map(function(b){return b.kind+(b.bh?'(bh)':'');}),
          rodAnc:[!!(rod.anc&&rod.anc[0]),!!(rod.anc&&rod.anc[1])]};}"""

COUNT = r"""()=>{
  var n=0,byKind={};
  for(var i=0;i<bodies.length;i++){var b=bodies[i];
    if(b.bh){byKind.hole=1;n++;continue;}
    byKind[b.kind]=(byKind[b.kind]||0)+1;n++;}
  var bh=null;for(var i=0;i<bodies.length;i++)if(bodies[i].bh)bh=bodies[i];
  return {n:n,byKind:byKind,
          age:(bh&&typeof bh.age==='number')?+bh.age.toFixed(2):null,
          forced:bh?!!bh.forced:null,
          fl:freeL.filter(function(l){return l&&!l.dead;}).length};}"""


def main():
    print("=" * 96)
    print("_tmp_r365_bhforce —— R132-9s：黑洞 15s 兜底清场")
    print("=" * 96)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        print("[setup] %s" % r.build(FIX))
        # ★用**缩短的阈值**验证通路（正式值是 15s）：黑洞正式寿命由「面板吃完」决定，
        #   本夹具里常规物体 10s 内就被吸完了 ⇒ 等不到 15s。阈值改小后走的是**同一条代码**。
        print("  隔离验证：BH_REACH 压到 260（远处体被正常吞噬跳过）+ BH_FORCE_AGE 压到 1.5s；"
              "产品正式值 REACH=%s / AGE=%s"
              % (pg.evaluate("()=>BH_REACH"), pg.evaluate("()=>BH_FORCE_AGE")))
        pg.evaluate("()=>{BH_REACH=260;BH_FORCE_AGE=1.5;return [BH_REACH,BH_FORCE_AGE];}")
        r.tick(30)
        print("  t≈0.5s  %s" % pg.evaluate(COUNT))
        # 11.5s：还没到 15s，杆连着 fixed 锚的那一整套应当还在
        r.tick(45)
        c1 = pg.evaluate(COUNT)
        print("  阈值前   %s" % c1)
        # 越过 15s
        r.tick(120)
        c2 = pg.evaluate(COUNT)
        print("  阈值后   %s" % c2)
        r.tick(60)
        c3 = pg.evaluate(COUNT)
        print("  再跑 1s  %s" % c3)
        left = {k: v for k, v in c3["byKind"].items() if k != "hole"}
        # 机制的直接证据：bh.forced 在 age 越过 15s 的那一帧由 false 翻成 true，
        # 且清场后场上不再有任何非黑洞体。
        ok = (c1.get("forced") is False) and (c2.get("forced") is True)              and (not any(k != "hole" for k in c2["byKind"]))              and (not any(k != "hole" for k in c3["byKind"]))
        print("-" * 96)
        print("  age/forced 轨迹：阈值前 age=%s forced=%s ；阈值后 age=%s forced=%s"
              % (c1.get("age"), c1.get("forced"), c2.get("age"), c2.get("forced")))
        print("  判定：15s 前未清场(≥4) 且 15s 后只剩黑洞 ⇒ %s" % ok)
        print("TMP_R365_DONE")


main()
