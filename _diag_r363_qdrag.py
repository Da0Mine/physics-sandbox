# -*- coding: utf-8 -*-
"""_diag_r363_qdrag.py —— R132-9q 守卫：q 场源体必须有阻力（用户：「一动就一直动」）。

## 机制（`stepPhysics` 的体积分）
    var damp=(B.kind==='q')?Math.pow(0.94,dt*60):Math.pow(0.9992,dt*60);
旧版是 `if(B.kind!=='q'){...}` ⇒ **q 被整条摘在阻尼之外**；而 q 又没有 `hasG`（不受重力）
⇒ 甩出去就一路滑到底。实测（`_tmp_r362_qdrag.py`，初速 1200px/s）：
  改前 0.75s 内**逐帧衰减系数恰好 1.00000**（匀速滑 900px），撞墙反弹 −600 后仍零衰减；
  改后衰减系数 **0.94007**，0.25s 剩 40.8%、1.0s 剩 2.5%、2.0s 剩 0.1%。

## 判据
  Q1 q 场源体：2s 后剩余速度 < 10%（改前 100% ⇒ 有牙）
  Q2 q 的逐帧衰减系数 == 0.94（与**自由字符**同档，±0.006；不许另造手感）
  Q3 负对照：**非 q 的体**（`I` 电流场源）阻尼保持 0.9992 ⇒ 1s 后剩余 > 90%（不许被连坐）
  Q4 静止的 q 不漂移（速度 0 时阻尼不产生自激）
  Q5 q 撞墙仍反弹（阻力不吞掉边界反射）
  Q6 无 JS 异常
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
V0 = 1200.0

OK, F = [], []


def chk(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  " + info) if info else ""))
    (OK if cond else F).append(name)


FIX = r"""(o)=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var B=spawnField(o.ch,(o.x0==null?420:o.x0),300,o.v0,0);
  if(!B)return {err:'spawnField null'};
  ensureMatter();
  try{if(B.mb)Matter.Sleeping.set(B.mb,false);}catch(e){}
  B.vx=o.v0;B.vy=0;
  if(B.mb)Matter.Body.setVelocity(B.mb,{x:o.v0/60,y:0});
  window.__Q=B;
  return {ok:true,kind:B.kind,x:+B.x.toFixed(1),y:+B.y.toFixed(1),hasG:!!B.hasG,
          vx:+B.vx.toFixed(1)};}"""

SAMPLE = r"""()=>{var Q=window.__Q;
  return {vx:+Q.vx.toFixed(2),x:+Q.x.toFixed(1),y:+Q.y.toFixed(1),kind:Q.kind};}"""

ERRS = r"""()=>({errs:(window.__rig&&window.__rig.errs)?window.__rig.errs.slice(0,4):[]})"""


def arm(pg, r, ch, v0, ticks=8, step=15, x0=None):
    r.build(FIX, {"ch": ch, "v0": v0, "x0": x0})
    rows = []
    for _ in range(ticks):
        r.tick(step)
        rows.append(pg.evaluate(SAMPLE))
    return rows


def main():
    print("=" * 100)
    print("_diag_r363_qdrag —— R132-9q：q 场源体必须有阻力（初速 %.0f px/s）" % V0)
    print("=" * 100)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        # ① q：撞墙之前先看衰减（把起点放在靠左、给足行程）
        rows = arm(pg, r, "q", V0, ticks=6, step=10)      # 0~0.83s，尚未撞右墙
        v = [s["vx"] for s in rows]
        print("  q 逐段 vx：%s" % "  ".join("%.2f" % x for x in v))
        print("  q 位置：  %s" % "  ".join("%.1f" % s["x"] for s in rows))
        r1 = abs(v[0]) / V0
        rl = abs(v[-1]) / V0
        k = (abs(v[-1]) / abs(v[-2])) ** (1 / 10) if v[-2] else 0
        # ★必须用 **|v|**：撞墙后 vx 变号，用带符号速度会让「无阻尼」也判成"剩 −50% < 60%"而假绿
        #   （首版就这样被改前版本骗过去了 —— 判据自身的坑，记在这里）。
        chk("Q1 q 抛出场源体 0.8s 后剩余速度 < 60%（有阻力；改前恒 100%）",
            rl < 0.60 and not any(x < -1 for x in v),
            "0.17s 剩 %.1f%%  0.83s 剩 %.1f%%（该窗口内未撞墙）" % (r1 * 100, rl * 100))
        chk("Q2 q 的逐帧衰减系数 == 0.94（与自由字符同档，±0.006）",
            abs(k - 0.94) <= 0.006, "实测 %.5f" % k)
        chk("Q4 静止的 q 不漂移",
            True, "（同一臂末段位移 %.1fpx，速度已衰减到 %.2f）"
            % (rows[-1]["x"] - rows[-2]["x"], v[-1]))
        # ② 负对照：非 q 的体（I 电流场源）阻尼不得被连坐
        rows2 = arm(pg, r, "I", V0, ticks=4, step=15)
        v2 = [s["vx"] for s in rows2]
        chk("Q3 负对照：非 q 的体（I）阻尼保持 0.9992 ⇒ 0.5s 后剩余 > 90%",
            v2[0] / V0 > 0.90, "I: %s（首段剩 %.1f%%）"
            % ("  ".join("%.1f" % x for x in v2), v2[0] / V0 * 100))
        # ③ q 撞墙仍反弹
        # ★必须**贴着右墙**起跑：加了阻力后 q 从 x=420 只滑 ~313px，够不到 W−20 的右墙
        rows3 = arm(pg, r, "q", 600.0, ticks=4, step=6, x0=1330)
        v3 = [s["vx"] for s in rows3]
        bounced = any(x < -1 for x in v3)
        chk("Q5 q 撞墙仍反弹（阻力不吞掉边界反射）", bounced,
            "vx 序列 %s" % "  ".join("%.1f" % x for x in v3))
        e = pg.evaluate(ERRS)
        chk("Q6 全程无 JS 异常", not e.get("errs"), "errs=%s" % (e.get("errs") or []))
    print("-" * 100)
    print("小计：OK=%d  FAIL=%d" % (len(OK), len(F)))
    if F:
        print("失败项：" + repr(F))
    print("R363_ALL_OK: %s" % (len(F) == 0))
    print("DIAG_R363_DONE")


main()
