# -*- coding: utf-8 -*-
"""_tmp_r377_vq.py —— **v 与 q 的 A/B 对照**：同一个手绘笔画、同一个落点，两个字符各来一次。

用户：「你对比一下字符 q 和字符 v，为什么 v 可以，而 q 不行」
每个字符测两个落点：① 笔画**质心**（离墨迹 >22px）② 笔画**墨迹上**（离墨迹 ≈0）
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center  # noqa: E402
from _rig import Rig  # noqa: E402

STROKE = [[500,300],[560,430],[620,300]]          # V 形，质心 (560,366) 离墨迹 26.8px
INK    = [560,430]                                # 顶点（正好在墨迹上）

FIX = r"""(pts)=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var B=mkBoundary(pts,{shape:'poly',closed:false});
  Matter.Sleeping.set(B.mb,false);
  window.__T0=B; window.__probe={};
  return {ok:true,cx:+B.x.toFixed(1),cy:+B.y.toFixed(1)};}"""

# 在 pointerup 分流**之前**打点：看这次松手到底走进了哪个分支
def arm_drop(pg, r, ch, pt, label):
    pg.evaluate("()=>{window.__probe={};return 1;}")
    c = dock_center(pg, ch)
    if not c:
        return {"err": "no %s" % ch}
    pg.mouse.move(c[0], c[1]); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(60)
    pg.mouse.move((c[0]+pt[0])/2, (c[1]+pt[1])/2, steps=12)
    pg.mouse.move(pt[0], pt[1], steps=12); pg.wait_for_timeout(90)
    pg.mouse.up(); pg.wait_for_timeout(240)
    r.tick(12)
    st = pg.evaluate("""()=>{var T=window.__T0;
      var d=T&&T.bodies?T.bodies.filter(function(b){return b.i!==T.i;}).map(function(b){return b.kind;}):[];
      return {charge:(T&&T.charge!==undefined)?T.charge:'undef',
              vx:(T&&T.vx!==undefined)?+T.vx.toFixed(1):'undef',
              bodyKinds:bodies.map(function(b){return b.kind;}).join(','),
              nBodies:bodies.length,
              freeL:freeL.map(function(l){return l.ch;}).join(','),
              nFree:freeL.length};}""")
    hit = pg.evaluate("([x,y])=>{var b=findSolidBodyAt(x,y);return b?('kind='+b.kind+' ch='+(b.ch||'-')):'null';}", [pt[0],pt[1]])
    st["findSolidBodyAt@落点"] = hit
    return st

with Rig(html=sys.argv[1] if len(sys.argv)>1 else "index.html", viewport=(1400,900)) as r:
    pg = r.page
    print("="*100); print("_tmp_r377_vq —— v / q 对照（V 形手绘笔画）"); print("="*100)
    for pt, tag in (([560,366], "质心(离墨迹26.8px)"), ([560,430], "顶点(在墨迹上)")):
        print("\n--- 落点：%s ---" % tag)
        for ch in ("v", "q"):
            info = r.build(FIX, STROKE)
            st = arm_drop(pg, r, ch, pt, tag)
            print("  %s ⇒ charge=%-6s vx=%-8s 物体列表=%-8s 自由字符=[%s]  %s"
                  % (ch, st["charge"], st["vx"], st["bodyKinds"], st["freeL"],
                     st["findSolidBodyAt@落点"]))
    print("TMP_R377_DONE")
