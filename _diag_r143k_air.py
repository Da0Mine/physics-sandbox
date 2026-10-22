# -*- coding: utf-8 -*-
"""诊断（不入册）：同一类扫描 —— μ=0 的「理想光滑面」语义还压过了哪些**用户显式设的**旋钮？

用户逐字（2026-10-15 第五批）：
> 「这里我不是调节了弹性系数为0吗，怎么还是在这里弹来弹去的 … **并且看看有没有同类bug**」

弹性那一支已在 `wMuIdeal` / `refreshAllPairs` 修掉。本脚本查**同一条极值通道**上剩下的旋钮：
`refreshAllPairs` 的 `idealMu` 分支除了 `pr.restitution=1` 还做了：
  ① `wZeroAir(a); wZeroAir(b)` —— 把**空气阻力**清成 0   ← 本脚本查的是这条
  ② `a.sleepThreshold=0`      —— 禁用睡眠（不是用户旋钮，只记录）
判据口径 = R72 为 `wAir` 立过的规矩：「显式设过 wAir 时它就是权威值 —— 不再被 μ/e 联动乘掉」。

★夹具要点（踩了五次才对，逐条记下来）：
  · 地面接触**不一定**产生 Matter pair —— 两体「恰好相切、零穿透」时 Matter 的 SAT 报不出碰撞
    （实测把方块精确摆到贴地：`pairs.list` 恒 0）；**有穿透**才有 pair。
  · 圆落在地面上**有** pair（解析通道收尾后仍留微小穿透，实测 2.5s 后 `np=1`）。
  · 两体都 `setStatic` ⇒ Matter 的 Detector 跳过 ⇒ 没有 pair（别拿这条做陪压体）。
  ⇒ 用「**圆落到地面**」这一构型：跑到 `pairs.list` 非空再读数（最多等 6s）。

三组：
  A μ=0    + 空气阻力显式 0.4  —— 期望 frictionAir 读到 **0.4**（用户显式旋钮）
  B μ=0.08 + 空气阻力显式 0.4  —— 对照（不进极值通道）
  C μ=0    + 空气阻力**未设**  —— 期望被清成 0（极值语义本身该做的事）

末行：`R143K_AIR_MEASURED: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

JS = r"""([mu,air])=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=1;PHYS_MODE='uni';
  var c=shapeDefault('circle',600,200);
  var C=mkBoundary(c.pts,{shape:'circle',rad:c.rad,closed:true});
  C._nm='C';
  C.wFrict=mu;
  if(air!=null)C.wAir=air;
  if(typeof applyWFrict==='function')applyWFrict(C);
  if(typeof applyWAir==='function')applyWAir(C);
  window.__C=C;
  return {ok:!!C.mb,mu:C.wFrict,air:(C.wAir==null?null:C.wAir),placeY:+C.y.toFixed(1)};
}"""

JS_READ = r"""()=>{
  var C=window.__C,list=(MW&&MW.engine&&MW.engine.pairs&&MW.engine.pairs.list)||[];
  var mine=[],i;
  for(i=0;i<list.length;i++){
    var p=list[i],a=p.bodyA.parent||p.bodyA,b=p.bodyB.parent||p.bodyB;
    if(a===C.mb||b===C.mb){
      var o=(a===C.mb)?b:a;
      mine.push({other:(o===MW.ground?'地面':(o.label||o.id)),
                 act:!!p.isActive,f:+p.friction.toFixed(4),r:+p.restitution.toFixed(4)});
    }
  }
  return {airNow:C.mb?+C.mb.frictionAir.toFixed(4):null,
          airSet:(C.wAir==null?null:C.wAir),
          muIdeal:(typeof wMuIdeal==='function')?wMuIdeal(C):null,
          sleepThr:C.mb?C.mb.sleepThreshold:null,
          y:+C.mb.position.y.toFixed(2),
          npairs:list.length,pairs:mine};
}"""

# ★★D/E 用：**注入前置条件**再调产品自己的 `refreshAllPairs()`。
#   为什么必须注入：「μ=0 的体与地面」这个接触在解析通道收尾后**零穿透** ⇒ Matter 的 SAT 报不出
#   碰撞 ⇒ `pairs.list` 里根本没有这一对（实测 A 组等 6s 都是 0 对，而 B 组一落地就有 1 对）。
#   于是「μ=0 的极值通道到底对用户旋钮做了什么」在端到端场景里**观测不到**。
#   ⇒ 只喂 precondition（`pr.friction===0` ∧ 一侧 `wMuIdeal`），让**产品自己的代码**去判定与写值。
#   ★precondition 的现实可达性：`wMuIdeal(B)= wFrict===0 && wBounc==null` **完全不看 wAir** ⇒
#     「μ=0 + 显式空气阻力」天然命中；且产品自己的注释（R70）就记着「μ=0 的球贴凹槽滚动时
#     `pair.fs=0.6`、pair 一直在被本循环处理」——曲面段条带是离散的，必然留穿透。
JS_INJECT = r"""([mu,fakeF])=>{
  var C=window.__C,list=MW.engine.pairs.list;
  var fake={bodyA:C.mb,bodyB:MW.ground,friction:fakeF,frictionStatic:fakeF,
            restitution:0,isActive:true,isSensor:false,separation:0};
  list.push(fake);
  var before=C.mb.frictionAir;
  refreshAllPairs();                       // ← 产品自己的判定与写值
  var out={mu:C.wFrict,airSet:(C.wAir==null?null:C.wAir),before:+before.toFixed(4),
           airAfter:+C.mb.frictionAir.toFixed(4),
           sleepAfter:C.mb.sleepThreshold,repAfter:fake.restitution};
  var k=list.indexOf(fake);if(k>=0)list.splice(k,1);   // 立刻摘掉注入物，不留脏东西
  return out;
}"""


def main():
    tgt = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("target = %s" % tgt)
    with Suite(html=tgt, viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        for mu, air, label, want in ((0.0, 0.4, "A μ=0    + 空气阻力显式 0.4", 0.4),
                                     (0.08, 0.4, "B μ=0.08 + 空气阻力显式 0.4", 0.4),
                                     (0.0, None, "C μ=0    + 空气阻力未设", 0.0)):
            st = pg.evaluate(JS, [mu, air])
            if not st.get("ok"):
                print("%s 建体失败" % label)
                continue
            rd = None
            for _ in range(12):                    # 等到真的产生接触对（最多 6s）
                pg.wait_for_timeout(500)
                rd = pg.evaluate(JS_READ)
                if rd["npairs"] > 0:
                    break
            print("-" * 100)
            print("%s：wFrict=%s wAir=%s ｜ 落点 y=%s（贴地 ≈528.68）｜ 接触对 %d：%s"
                  % (label, st["mu"], st["air"], rd["y"], rd["npairs"], rd["pairs"]))
            print("    mb.frictionAir=%s（用户设 %s；期望 %s）｜ wMuIdeal=%s ｜ sleepThreshold=%s ｜ 其中 μ=0 的对：%s"
                  % (rd["airNow"], rd["airSet"], want, rd["muIdeal"], rd["sleepThr"],
                     any(p["f"] == 0.0 for p in rd["pairs"])))
            print("    ⇒ %s" % ("OK：显式旋钮守住了"
                                if (rd["airNow"] is not None and abs(rd["airNow"] - want) < 1e-6)
                                else "★被极值语义改写（读到 %s，用户设 %s）"
                                     % (rd["airNow"], rd["airSet"])))
        # ---- D/E：注入前置条件（见 JS_INJECT 的长注），让产品自己的 refreshAllPairs 去判定 ----
        for mu, fakeF, label, want in ((0.0, 0.0, "D μ=0    + 空气阻力显式 0.4，注入**μ=0 的接触对**", 0.4),
                                       (0.08, 0.08, "E μ=0.08 + 空气阻力显式 0.4，注入 μ=0.08 的对（对照）", 0.4)):
            st = pg.evaluate(JS, [mu, 0.4])
            if not st.get("ok"):
                print("%s 建体失败" % label)
                continue
            pg.wait_for_timeout(250)
            rd = pg.evaluate(JS_INJECT, [mu, fakeF])
            print("-" * 100)
            print("%s" % label)
            print("    wMuIdeal=%s（μ=%s，空气阻力显式 %s）"
                  % (pg.evaluate("()=>wMuIdeal(window.__C)"), rd["mu"], rd["airSet"]))
            print("    refreshAllPairs 前 frictionAir=%s → 后 %s（期望 %s）｜ fake.restitution 被写成 %s"
                  % (rd["before"], rd["airAfter"], want, rd["repAfter"]))
            print("    ⇒ %s" % ("OK：显式空气阻力守住了" if abs(rd["airAfter"] - want) < 1e-6
                                else "★被 μ=0 的极值语义改写成 %s（用户设 %s）"
                                     % (rd["airAfter"], rd["airSet"])))
        print("-" * 100)
        print("R143K_AIR_MEASURED:", True)

if __name__ == "__main__":
    main()
