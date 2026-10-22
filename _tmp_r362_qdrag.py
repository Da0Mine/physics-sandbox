# -*- coding: utf-8 -*-
"""_tmp_r362_qdrag.py —— 量「q 字符（场源体）运动没有阻力」。

## 用户原话（R132-9n ②）
> 「q 字符运动没有阻力（一动就一直动）」

## 机制（已定位到代码行）
`stepPhysics(dt)` 的体积分里：
    var damp=Math.pow(0.9992,dt*60);
    if(B.kind!=='q'){B.vx*=damp;B.vy*=damp;}      ← ★q 被**整条排除**在阻尼之外
而 q 场源体**也没有重力**（`B.hasG` 不成立 ⇒ 不进 `B.vy+=g·dt` 那一行）
⇒ 既不下沉、也不减速 ⇒ 甩出去就一路滑到底（用户原话「一动就一直动」）。
自由字符（非体）那条路用的是 `0.94^(dt·60)`（≈5.4%/帧）⇒ **手感受阻**；
体这条路的全局值 `0.9992`（≈0.08%/帧）本来近乎无阻尼，q 被额外摘掉就彻底是 0。

## 本探针
用产品真入口 `spawnField('q',x,y,vx,vy)` 造一个 q 场源体，给它 1200px/s 的初速，
逐帧量 vx：现状（无阻尼）应几乎恒定；加了阻尼后应按 `damp^(帧数)` 衰减。
同时打印「1s / 2s 后剩余速度百分比」，用来选阻尼系数。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
V0 = float(sys.argv[2]) if len(sys.argv) > 2 else 1200.0

FIX = r"""(v0)=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var B=spawnField('q',420,300,v0,0);
  if(!B)return {err:'spawnField null'};
  ensureMatter();                       /* 建体在 ensureMatter 里补，先让它有 mb */
  try{if(B.mb)Matter.Sleeping.set(B.mb,false);}catch(e){}
  B.vx=v0;B.vy=0;
  if(B.mb)Matter.Body.setVelocity(B.mb,{x:v0/60,y:0});
  window.__Q=B;
  return {ok:true,kind:B.kind,x:+B.x.toFixed(1),y:+B.y.toFixed(1),
          hasG:!!B.hasG,vx:+B.vx.toFixed(1)};}"""

SAMPLE = r"""()=>{
  var Q=window.__Q;
  return {vx:+Q.vx.toFixed(2),vy:+Q.vy.toFixed(2),x:+Q.x.toFixed(1),y:+Q.y.toFixed(1),
          kind:Q.kind,sl:Q.mb&&Q.mb.isSleeping?1:0};}"""


def main():
    print("=" * 96)
    print("_tmp_r362_qdrag —— q 场源体的速度衰减（初速 %.0f px/s）" % V0)
    print("=" * 96)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        print("[setup] %s" % r.build(FIX, V0))
        rows = []
        for k in range(8):
            r.tick(15)                     # 每段 15 帧 = 0.25s
            s = pg.evaluate(SAMPLE)
            rows.append(((k + 1) * 0.25, s))
            print("  t=%4.2fs  vx=%9.2f  vy=%9.2f  pos=(%7.1f,%7.1f)  kind=%s sl=%d"
                  % (rows[-1][0], s["vx"], s["vy"], s["x"], s["y"], s["kind"], s["sl"]))
        v = [s["vx"] for _, s in rows]
        print("-" * 96)
        print("  0.25s 保留 %6.1f%%   1.0s 保留 %6.1f%%   2.0s 保留 %6.1f%%"
              % (v[0] / V0 * 100, v[3] / V0 * 100, v[7] / V0 * 100))
        print("  逐帧衰减系数（后 2s）≈ %.5f" % ((v[7] / v[6]) ** (1 / 15) if v[6] else 0))
        print("  判定：2s 后剩余 >50%% ⇒ 「一动就一直动」复现；<10%% ⇒ 阻力足够")
        print("TMP_R362_DONE")


main()
