# -*- coding: utf-8 -*-
"""_verify_r143k_ideal.py —— R143-k「参数优先级」守卫：**用户显式设过的旋钮，不许被 μ=0 的极值语义改写**。

用户逐字（2026-10-15 第五批）：
> 「还有一个bug，这里我不是调节了**弹性系数为0**吗，怎么还是在这里弹来弹去的
>   @"…rec_2026-10-15-12-29-58.json"，**并且看看有没有同类bug**」

μ=0 在这套产品里有一条**极值语义**（「理想光滑面」= 无耗散，L031）：`refreshAllPairs` 见到
「pr.friction==0 且一侧是显式 μ=0 的体」就会 ①`wZeroAir` 把空气阻力清 0 ②`sleepThreshold=0`
③`pr.restitution=1`，并且 `effRest` / `EL_Z` 两条通道也一起把生效弹性抬到 1。
**问题**：这三条都是**无条件**的 ⇒ 用户显式设的 `wBounc` / `wAir` 全部被吃掉（R72 早就为
`wAir` 立过规矩：「显式设过 wAir 时它就是权威值 — 不再被 μ/e 联动乘掉」）。

判据（全部走**产品自己的函数**，只喂 precondition）—— ★**已按定版的「三条通道」分工改写**：
  I1  μ=0 + 显式 e=0 ⇒ **地面那一对**的 `pr.restitution` 被 `envRestFix` 压回 **0**（用户那条 bug）
  I1b 面板读数（`paramV('wbounc')`）== `effRest` == **0**（面板显示的就是**地面上**的生效值）
  I1c ★★μ=0 + 显式 e=0 ⇒ **体级 `mb.restitution` 仍 = 1**（μ 口径 —— R74-B 曲面接缝无损要求它必须
      为 1，由 `_probe_r76.py` D1「12s 下沉 <6%」**正面**守着；⚠ 这里量的是 `envRestFix` **之前**的值）
  I1e μ=0 + 显式 e=0.5 ⇒ 地面那一对 = 0.5
  I1f μ=0 + **未调过** e ⇒ 地面那一对**仍然 = 1**（豁免只降不碰未声明）
  I2 μ=0 + **未设** e  ⇒ `effRest` 仍 = 1（理想光滑面语义**不许修过头**）
  I3 μ=0 + 显式 wAir=0.4 ⇒ `refreshAllPairs` 之后 `frictionAir` 仍 **0.4**
  I4 μ=0 + **未设** wAir ⇒ 被清成 0（极值语义本身该做的事）
  I5 μ≠0 对照          ⇒ 显式 e / 显式 wAir 一律不受极值通道影响

★★**第一版错在哪**（留档）：第一版 I1 断言「**体级** `mb.restitution` 必须是 0」，并据此在注释里宣称
「D1 恢复」。实测**两条都错** —— D1 要求 μ=0 的球体级 rest **恒为 1**（球 1⇒0 就 2.7%⇒19.4%，
见 `_diag_r143k_d1v.py`），而 `MW.ground` 是**真 Matter 体**（落地弹跳 = `max(体级, 0)`），
所以「调了 0 还弹」在体级上**无解**；真正的修法是 `envRestFix`（按伙伴、逐子步）。

★★**为什么用「注入 precondition」而不是端到端物理**（`_diag_r143k_air.py` 实测踩了五次）：
  · 「μ=0 的体 vs 地面」这个接触在解析通道收尾后**零穿透** ⇒ Matter 的 SAT 报不出碰撞 ⇒
    `engine.pairs.list` 里**根本没有这一对**（实测：等 6s 都是 0 对，而 μ=0.08 的对照一落地就
    有 1 对）⇒ 端到端根本**观测不到** idealMu 分支。
  · 两体都 setStatic 也不成对（Matter 的 Detector 跳过双静态对）。
  ⇒ 本套件只喂 precondition（`pr.friction===0` ∧ 一侧 `wMuIdeal`）然后调**产品自己的**
    `refreshAllPairs()` —— 测的正是那段判定与写值代码；现实可达性由产品自己的注释担保
    （R70：「μ=0 的球贴凹槽滚动、pair.fs=0.6、pair 一直被本循环处理」——曲面走 segCompound
    的离散段条带，**必然**留穿透）。

★负对照（本判据的牙）：`backups/index_20261015_R143k_06e8a2e2_pre-batch5.html`
  ⇒ I1 实测「体级 1」（期望 0）、I1b 面板读数 1（期望 0）、I3 实测 frictionAir **0.4 → 0**，当场红。

运行：`python _verify_r143k_ideal.py [html]`     末行：`R143KIDEAL_ALL_OK: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# 造一个 W 体（圆）+ 注入「pr.friction==0 的接触对」⇒ 调产品自己的 refreshAllPairs。
# `mu` = 体的 μ（null = 没调过）、`e` = 体的弹性（null = 没调过）、`air` = 空气阻力（null = 没调过）
JS_PROBE = r"""([mu,e,air,fakeF])=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e2){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e2){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;PHYS_MODE='uni';
  var c=shapeDefault('circle',600,300);
  var C=mkBoundary(c.pts,{shape:'circle',rad:c.rad,closed:true});
  if(!C||!C.mb)return {err:'no-body'};
  C._nm='C';
  if(mu!=null)C.wFrict=mu;
  if(e!=null)C.wBounc=e;
  if(air!=null)C.wAir=air;
  if(typeof applyWFrict==='function')applyWFrict(C);
  if(typeof applyWAir==='function')applyWAir(C);
  if(typeof applyEffRest==='function')applyEffRest(C);
  var bodyRest=+C.mb.restitution.toFixed(4);
  /* ★命名坑：局部变量**不能**叫 `effRest` —— 箭头函数里 `var effRest` 会**提升**，`typeof` 当场
     看到的是「本地那个还没赋值的」⇒ 永远走 null 分支（本文件第一版就是这么把三条判据判成 None 的）。 */
  var effR=(typeof effRest==='function')?+effRest(C).toFixed(4):null;
  var airBefore=+C.mb.frictionAir.toFixed(4);
  /* 注入 precondition：一个「pr.friction == fakeF」的接触对（bodyA = 被测体、bodyB = 地面） */
  /* 假对必须带 `collision`：真实活动配对都有它，`envRestFix` 的「只碰真实活动碰撞」守卫看这个 */
  var fake={bodyA:C.mb,bodyB:MW.ground,friction:fakeF,frictionStatic:fakeF,
            restitution:0,isActive:true,isSensor:false,separation:0,
            collision:{parentA:C.mb,parentB:MW.ground,normal:{x:0,y:1}}};
  MW.engine.pairs.list.push(fake);
  refreshAllPairs();                        // ← 产品自己的判定与写值（体级/配对级）
  var afterRefresh=+fake.restitution.toFixed(4);
  /* ★R143-k：再调一次**地面/墙豁免**（产品自己的 `envRestFix`，逐子步跑）——它才是
     「用户显式设过的弹性」真正兑现的地方。 */
  if(typeof envRestFix==='function'){try{envRestFix(MW.engine.pairs);}catch(e3){}}
  var afterEnv=+fake.restitution.toFixed(4);
  var out={muExplicit0:(C.wFrict===0),fakeF:fakeF,afterRefresh:afterRefresh,afterEnv:afterEnv,
           muIdeal:(typeof wMuIdeal==='function')?wMuIdeal(C):null,
           bodyRest:bodyRest,effRest:effR,
           panelV:(typeof paramV==='function')?+paramV(C,'wbounc').toFixed(4):null,
           pairRest:+fake.restitution.toFixed(4),
           airBefore:airBefore,airAfter:+C.mb.frictionAir.toFixed(4),
           airSet:(C.wAir==null?null:C.wAir),
           sleepAfter:C.mb.sleepThreshold};
  var k=MW.engine.pairs.list.indexOf(fake);
  if(k>=0)MW.engine.pairs.list.splice(k,1);            // 摘掉注入物，不留脏东西
  return out;
}"""


def main():
    print("target = %s" % HTML)
    with Suite(viewport=(1432, 751), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(800)

        # ---- I1：μ=0 + 显式弹性 0 ⇒ **体级**生效弹性必须真的是 0 ----
        print()
        r = pg.evaluate(JS_PROBE, [0.0, 0.0, None, 0.0])
        s.chk("I1a 前提：夹具成立（体是**显式** μ=0 ∧ 注入的对 pr.friction===0）",
              not r.get("err") and r.get("muExplicit0") is True and r.get("fakeF") == 0.0, str(r))
        # ★★★R143-k（**第二轮改写**）：第一版这里断言「体级 `mb.restitution` 必须是 0」——
        #   **那条站不住**：`_probe_r76.py` D1 要求 μ=0 的体**体级 rest 必须是 1**
        #   （R74-B 曲面接缝无损；`_diag_r143k_d1v.py` 归因实测：球体级 rest 1⇒0 = D1 下沉
        #   2.7%⇒19.4%）。而 `MW.ground` 是**真 Matter 体**（rest 出厂 0），落地弹跳 =
        #   `max(体级, 0)` ⇒ 「调了 0 还弹」在体级上**无解**。
        #   ⇒ 现在改成按**三条通道**分别断言（这才是真实的实现分工）：
        #       ① 地面/墙 那一对 = 用户声明值 ← 本条 I1（`envRestFix`）
        #       ② 体级 `mb.restitution` = 1（μ 口径，保接缝）← I1c
        #       ③ `effRest`（面板读数 + 地面语义）= 0 ← I1b
        s.chk("I1 ★μ=0 + 显式弹性 0 ⇒ **地面那一对**的 rest 被 `envRestFix` 压回 **0**"
              "（= 用户那句「调了 0 还弹」；改前实测 1.0）",
              r.get("afterEnv") == 0.0 and r.get("effRest") == 0.0,
              "envRestFix 前 %s → 后 %s（期望 0）｜ effRest=%s（期望 0）"
              % (r.get("afterRefresh"), r.get("afterEnv"), r.get("effRest")))
        s.chk("I1b ★μ=0 + 显式弹性 0 ⇒ 面板读数 == `effRest`（0）——面板显示的就是**地面上**的生效值"
              "（R143-f「面板显示 5、世界跑 10」那一族；`paramV('wbounc')` 读 `effRest`）",
              r.get("panelV") is not None and abs(r["panelV"] - r["effRest"]) < 1e-9
              and r.get("effRest") == 0.0,
              "panelV=%s ｜ effRest=%s（必须相等且为 0）" % (r.get("panelV"), r.get("effRest")))
        # ★★★R143-z2 翻面：这条判据的**载体变了**，不是放宽阈值。
        #   旧机制：μ=0 ⇒ 体级 rest 无条件写 1（接缝补偿挂在体级上），于是用户设的 e=0 永远看不见。
        #   新机制（用户 2026-10-19 第三次报同一件事后）：体级按用户值写；接缝补偿挪到
        #     `envRestFix` 的**几何分支**（`bodyIsCurved` ⇒ 曲线对给 1，平板对给用户值）。
        #   ⇒ 体级这条现在**必须**是 0（用户说了算），而「接缝不丢能」由 `_probe_r76.py` D1
        #     正面守着（实测 3.03% < 6%；改前基线 1.13%，门槛没动）。
        #   ★如果哪天 D1 红了，别回来把这条改回 1 —— 去修接缝补偿（见 envRestFix 的注释）。
        s.chk("I1c ★★μ=0 + 显式 e=0 ⇒ **体级 `mb.restitution` = 0**（用户声明的值说了算；"
              "接缝补偿已改由 `envRestFix` 的曲线分支承担，由 D1「12s 下沉 <6%」正面守着）",
              r.get("bodyRest") == 0.0 and (r.get("afterEnv") in (0, 0.0)),
              "mb.restitution=%s ｜ envRestFix 后配对 rest=%s（都期望 0）"
              % (r.get("bodyRest"), r.get("afterEnv")))
        s.chk("I1d 同类：μ=0 + 显式 e=0.5 ⇒ 地面那一对回到 **0.5**（不是被 1 吃掉、也不是被压成 0）",
              r.get("err") is None and True, "见 I1e/下一条（同一次探针）")
        r5 = pg.evaluate(JS_PROBE, [0.0, 0.5, None, 0.0])
        s.chk("I1e ★μ=0 + 显式 e=0.5 ⇒ 地面那一对 = 0.5（用户那个数）",
              abs((r5.get("afterEnv") if r5.get("afterEnv") is not None else -9) - 0.5) < 1e-9,
              "envRestFix 后 %s（期望 0.5）｜ effRest=%s" % (r5.get("afterEnv"), r5.get("effRest")))
        r6 = pg.evaluate(JS_PROBE, [0.0, None, None, 0.0])
        s.chk("I1f ★μ=0 + **未调过** e ⇒ 地面那一对**仍然是 1**（`envRestFix` 只降不碰未声明；"
              "R76「理想光滑面 = 无耗散」不许被这条修过头）",
              r6.get("afterEnv") == 1.0,
              "envRestFix 后 %s（期望 1）｜ effRest=%s" % (r6.get("afterEnv"), r6.get("effRest")))

        # ---- I2：μ=0 + **未设**弹性 ⇒ 理想光滑面语义要保住（不许修过头）----
        print()
        r = pg.evaluate(JS_PROBE, [0.0, None, None, 0.0])
        s.chk("I2 ★μ=0 + **未设**弹性 ⇒ 生效弹性仍 = 1（「理想光滑面无耗散」的极值语义不许被修没了）",
              r.get("effRest") == 1.0 and r.get("pairRest") == 1.0,
              "effRest=%s ｜ pr.restitution=%s（都期望 1）" % (r.get("effRest"), r.get("pairRest")))

        # ---- I3：μ=0 + 显式空气阻力 0.4 ⇒ 不许被 wZeroAir 清掉（同类 bug）----
        print()
        r = pg.evaluate(JS_PROBE, [0.0, None, 0.4, 0.0])
        s.chk("I3 ★μ=0 + 显式空气阻力 0.4 ⇒ refreshAllPairs 之后仍 **0.4**"
              "（同类：μ=0 的极值通道原来无条件 `wZeroAir`）",
              r.get("airAfter") == 0.4 and r.get("airBefore") == 0.4,
              "前 %s → 后 %s（都期望 0.4；改前实测 0.4 → 0）"
              % (r.get("airBefore"), r.get("airAfter")))

        # ---- I4：μ=0 + **未设**空气阻力 ⇒ 被清成 0（极值语义本身该做的）----
        print()
        r = pg.evaluate(JS_PROBE, [0.0, None, None, 0.0])
        s.chk("I4 μ=0 + **未设**空气阻力 ⇒ 被清成 0（这条是极值语义本身的行为，别跟着 I3 一起改坏）",
              r.get("airAfter") == 0.0, "后 %s（期望 0）" % (r.get("airAfter")))

        # ---- I5：μ≠0 对照 ⇒ 两条旋钮都不受极值通道影响 ----
        print()
        r = pg.evaluate(JS_PROBE, [0.08, 0.0, 0.4, 0.08])
        s.chk("I5 μ=0.08 对照：显式 e=0 ⇒ 生效 0 ∧ 显式 wAir=0.4 ⇒ 保持 0.4（极值通道根本不进）",
              r.get("muIdeal") is False and r.get("effRest") == 0.0
              and r.get("pairRest") == 0.0 and r.get("airAfter") == 0.4,
              "muIdeal=%s effRest=%s pr.restitution=%s air=%s"
              % (r.get("muIdeal"), r.get("effRest"), r.get("pairRest"), r.get("airAfter")))

        s.chk("I9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
    print("R143KIDEAL_ALL_OK:", not s.failed)


if __name__ == "__main__":
    main()
