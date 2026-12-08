# -*- coding: utf-8 -*-
"""_gm_q_orbitball.py —— 量「飞出去的是**轨道中心**（抛体），表达式绕着它转」（用户 2026-10-09 新需求）。

用户原话（2026-10-09，附录屏 `rec_2026-10-09-08-08-27.json`）：
    「还有一个问题，就是把那个发射体发射出去后，**由于过大**，松手的时候可能这个**有一部分在
      地面以下**，所以新建一个需求，在发射体**发射蓄力时和发射中**，发射体**不受弹弓左边的
      地面边界的影响**，指的时间段只是蓄力时到发射后。
      当然，我只是猜是这个原因……你找找原因。
      我慢放了后好像发现原因了，这个好像**没有按照我之前的需求发射**的，我的意思是，
      **运动飞出去是这个轨道的中心按照被弹弓发射出去的抛体运动**，然后那个**表达式围绕着
      这个轨道的中心沿轨道运动**，但是我松手后好像变成了**轨道的中心和这个表达式一起
      围绕着一个新的中心运动，这个新的中心在做抛体运动**。」

## 真因（**源码事实**，不是推理）

  `stepBodyShot` 的推进量是 `P.gx/P.gy`；而 v7h 的 `tryLaunch` 把它初始化成
  `WP.gx=_inkx; WP.gy=_inky`（**墨迹点**），并且每个子步 `mv2rInkToBody(B,P.gx,P.gy)`
  把它**反解**成绘制体位：

        B.x = ix − Rk·cos s          B.y = iy + R − Rk·sin s
        → 轨道中心 (B.x, B.y−R) = 墨迹点 − Rk·(cos s, sin s)

  ⇒ **做抛体运动的是墨迹点（表达式）**；轨道中心 = 抛体位置 − 旋转矢量 ⇒ 它绕表达式公转。
  这正是用户看到的那句「轨道的中心和这个表达式一起围绕着一个新的中心运动」——
  「新的中心」就是墨迹点。

## 判据挂哪个**产品级语义**（四条，全部只谈**飞行段**）

  ★★**统一量尺**：一切判据都用「**模型残差**」—— 产品 `stepBodyShot` 是**半隐式欧拉**
     （先更新速度、再更新位置），对它做**精确一步预测**（`a` 由源码常量给定，无拟合自由度）：
         y: Δ²y = g·h_k² + v_{k−1}·(h_k − h_{k−1}) ｜ x: Δ²x = vx_{k−1}·(h_k − h_{k−1})
     残差 = 实测二次差分 − 预测，单位 **px**（≙「位移量子 `g·h²`=0.325px 的超出量」）。
     干净抛体 ⇒ 残差 ≈ **0.01px**（实测）；被地面钳制 / 被旋转矢量拖着 ⇒ 放大 1~3 个量级。
     换算：`残差 / h²` = 等效加速度误差 px/s²。
     ★时间基准 `h_k` 由**产品自己的速度量子**反推（`h_k = Δ(P.gvy)_k / g_eff`），不用采样器的
       rAF 间隔 —— 后者是另一个量，见下面铁律④。

  F1a「飞出去的是轨道中心」 → 自由飞行段里，**只有重力**作用在轨道中心上 ⇒
     中心残差 `rc` 的**中位数** ≤ `--res-tol · g·h²`（默认 0.5 ⇒ 0.163 px）。
     ★这是**绝对量判据**（不拿两代读数互推）；改前恰好反过来（抛体是墨迹点）。
  F1b「表达式绕中心公转」 → 墨迹点是被**拖着**走的 ⇒ 它的残差 ≫ 中心的。
     `ri / rc ≥ --ratio-min`（改前 ≪1）。
  F2 「推进量 ≡ 轨道中心」 → `Δ = P.g − 绘制轨道中心` 相对它是**常矢量**（偏移的散布 ≈ 0）
     —— **字面判据**（用户那句"轨道中心做抛体运动"）。`P.g` 取自产品的 `shot`，
     绘制中心从 `B` 反推，两个量来源独立。
     ★★这条**改过两版**：① 最早的「|墨迹−中心| = Rk」是**重言式**（墨迹点就是我用这个
     中心算的）；② 第二版「|Δ| ≈ 0」**把 v7g 判红**了（v7g 的 `P.g` 是体位 `B`，
     中心 = `B − (0,R)`，恒差常矢量 `(0,R)`）⇒ 最终口径 = **判 Δ 是否时不变**：
     v7g/改后 ≈ 0；v7h 的 Δ = `Rk·(cos s,sin s)` 在转 ⇒ 散布 ≈ `2·Rk`。
  F3b「不受地面边界影响」（需求⑫）→ **地面响应必须只认轨道中心**。可测后果：
     ★窗口 = **严格早于产品地面规则的首触帧**（`i_ < i_land`），**且晚于蓄能段**
       （`i_ >= i_charge_end`，见下）。`i_land` 用**两条并列判据**抓：
       ① `gy ≥ RLINE − 0.5`（`RLINE = groundY − wholeRad`，产品 `groundContact` 的触发线）；
       ② **`P.gvy` 出现减小** —— 重力只让它单调增（+g·h≈19.5 px/s），一旦减小必是地面
          （触地帧实测 +1174.57 → −499.48）。
       ★为什么不能只判 ①：产品触地当帧把 `gy` **钳到线上**（实测 684.75），而探针算的
         RLINE=684.80 ⇒ **差 0.05px 就漏判**。
       ★★为什么窗口不能写成"当前帧 `gy` 还高于线"：**反弹后体又飞上去**，`gy` 重新低于线
         ⇒ 那些帧被重新算成机会帧（实测：首触帧 115，机会帧却报 **181/195**，自相矛盾），
         于是把**正常的地面反弹**当成违规（残差 11~19px 全是它）。
     窗口内，绘制中心的模型残差必须 ≤ `--opp-tol · g·h²`。改前（v7h）：地面钳的是**墨迹点**，
     而中心 = 墨迹 − `Rk·(cos,sin)` 一直被拖着 ⇒ **首帧起就违规**（跟地面无关，但落在这个窗口里）。

## 载荷（对齐用户那次手势）

  录屏 `rec_2026-10-09-08-08-27.json` 实测：`down (258.5,446) → up (149,558)`，
  `groundY=601`（视口 1432×751）⇒ **拉点比地面线高 43px**，而墨迹点 = 拉点 + Rk·sin s
  （Rk=120）⇒ 后半圈必然探到地面以下。本支默认 `--dx -110 --pull-above 43`
  （= 用户那个手势；`--dy` 不给就按"拉点落在地面线之上 43px"自适应）。

## 四条量尺铁律（写判据前必读，全部踩过，③④最贵）

  ① **两个点（轨道中心 / 墨迹点）一律从「绘制口径」反推**，`P.gx/gy` 只当诊断读数：
        中心 = (B.x, B.y − R)   ｜   墨迹 = 中心 + Rk·(cos spin, sin spin)
     `P.gx/gy` 的**语义跨版本会变**（改前 = 墨迹点、改后 = 轨道中心）⇒ 拿它当"中心"或
     "墨迹点"的判据都会在某一版当场假红。绘制口径两版一致。
  ② **同一帧、同一个 `B` 一次性取全**，不许把 `B.x` 与 `B.orb.gx` 混着读
     （`tickOrbs()` 在帧中刷 `orb.gx`、rAF 采样在帧末 ⇒ 跨帧混读让 Rk 差出 `Rk·ω·dt`）。
  ③ ★★★**"二阶差分"本身没问题 —— 有病的是"除以实测 dt"**（最贵的坑之一，两轮才收敛）：
     · 上一轮结论是「位置二阶差分作废」，理由是噪声 ±3000px/s² ≫ 信号 1170px/s²。
     · 本轮量到两条铁证（v7g，正对照）：① 产品自己的 `P.gvy` 逐帧增量恒为
       **19.48~19.54 px/s**（= `g·h`，几乎不动）；② 绘制中心的原始二次差分恒为
       +0.22~+0.45 px、均值 **+0.32 = g_eff·h²**。
     ⇒ **真因不是二阶差分，而是它除掉了 dt**：除一次 dt 得速度（±65px/s），再除一次
       ⇒ 纯量测噪声把 1170px/s² 整个淹掉（旧 `accel()` 报 |a_center|=3278，真值 1170）。
     ⇒ 把 `accel()`（除以实测 dt）留在输出里只作**对照**，用来证明这条结论。
  ④ ★★★**采样回调的 rAF 间隔 ≠ 游戏步进的 dt**（正对照**第二次**被抓红才刨出来）：
     · 采样器用 `performance.now()` 量自己的间隔 ⇒ **15.4~18.3ms 乱跳**；
     · 游戏用 **rAF 时间戳**步进 ⇒ 实测只取**两个值** `h = 16.598 / 16.701 ms`（交替）。
     · 拿 rAF 间隔当 dt ⇒ 凭空造出假噪声 `v·Δh`（v≈1300、Δh=0.1ms ⇒ **±0.13px**）
       ⇒ 老 F3b 在正对照里误报 0.33px（阈值 0.322）**全是这一项**（`rc0` 会把它量出来）。
     ⇒ 两条修正：ⓐ **时间基准改由产品自己的速度量子反推** `h_k = Δ(P.gvy)_k / g_eff`
        （逐帧精确、只取两个值）；ⓑ 残差改成**模型残差**（见上"统一量尺"）
        ⇒ 正对照残差从 0.135px 降到 **~0.01px**，阈值 0.163px 留出 1 个量级余量。
     ⚠ h_k 只在 `P.gvy` 是干净抛体时可信 ⇒ 加护栏 `3ms < h < 40ms`，越界置 None
       （触地帧 Δ(P.gvy) = −1674px/s 天然被挡掉）。
     ★判「松手瞬间」的状态要用**同步快照**（`pg.mouse.up()` 返回后立刻读），
       逐帧采样器只能看到帧末，那时已经飞了 1~5 帧（旧读数 107.96px / 367.84px 都是这么来的）。

## 两臂怎么用（L071 双版本标定）

  ★★**正对照 = v7g 备份**（老版本里的**正确**实现：`stepBodyShot` 帧末 `B.x=P.gx; B.y=P.gy`
    ⇒ 中心走干净抛物线）⇒ 必须报 `VERDICT: ORBITBALL_OK`。
    ★它的作用是**证明这把尺子会说 OK**（不是一把恒红的废尺）—— L071 的核心要求。
  负对照 ：`--tag PRE  --url <v7h 改前备份>`  → `VERDICT: ORBITBALL_BAD`
  现产品 ：`--tag ORBITBALL`                → 修好前 `_BAD`、修好后 `_OK`
           ★本条真因是 v7h 引入的（v7h 把 `P.gx/gy` 定义成墨迹点）⇒ v7h 与 v7h+ 都红。
  ★★**发射起点（"松手瞬间 中心 == 拉点"）不计入判据**：两代的起点语义不同
    （v7g：挂载期中心 = 弹弓锚点；v7h：中心 = 拉点跟手），而用户本轮诉求只约束**飞行段**
    ⇒ 拿它当判据会把"用户要的行为"判红。只当读数打印。

用法：
  D:/python3.12.1/python.exe _gm_q_orbitball.py --tag ORBITBALL
  D:/python3.12.1/python.exe _gm_q_orbitball.py --tag PRE --url file:///.../index_20261009_v7h_a8ecea81_pre-shotguard.html
  D:/python3.12.1/python.exe _gm_q_orbitball.py --tag CALV7G --url file:///.../_backups/index_20261009_v7g_0083727e_pre-v7h.html
  D:/python3.12.1/python.exe _gm_q_orbitball.py --tag CALV7G --url <同上> --dump 30    # 审量尺用
"""
import argparse
import pathlib
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="ORBITBALL")
ap.add_argument("--url", default=None, help="可指向改前备份做负对照（必须报 ORBITBALL_BAD）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--dx", type=float, default=-110.0, help="拉伸向量 x（屏幕系；<0 = 往左拉）")
ap.add_argument("--dy", type=float, default=None,
                help="拉伸向量 y（+y 向下）。不给 ⇒ 按 `--pull-above` 自适应（对齐用户那次手势）")
ap.add_argument("--pull-above", type=float, default=43.0,
                help="自适应拉距时：拉点要落在地面线之上多少 px（录屏实测用户那次 = 43）")
ap.add_argument("--wait", type=int, default=2600, help="松手后观察窗口（ms）")
ap.add_argument("--g-eff", type=float, default=1170.0, help="重力有效加速度（= GRV*TUNE.gravity = 2600*0.45）")
ap.add_argument("--res-tol", type=float, default=0.5,
                help="F1a 容差：中心**模型残差中位数** ≤ res_tol · g·dt²（默认0.5 ⇒ 0.163px；"
                     "干净抛体的残差实测 ~0.01px）")
ap.add_argument("--ratio-min", type=float, default=4.0,
                help="F1b：墨迹残差中位数 / 中心残差中位数（修后应 ≥ 此值）")
ap.add_argument("--min-fly", type=int, default=25, help="最少飞行帧数（否则 INCONCLUSIVE）")
ap.add_argument("--opp-tol", type=float, default=1.0,
                help="F3b：机会帧里中心模型残差上限，单位 = g·dt²（1.0 = 每帧恰好多一个 g·dt²）")
ap.add_argument("--opp-min", type=int, default=15, help="F3b 最少机会帧数（否则 INCONCLUSIVE）")
ap.add_argument("--cleartower", type=int, default=1, help="1 = 先清掉塔（拿干净的自由飞行段）")
ap.add_argument("--dump", type=int, default=0, help="打印飞行段前 N 帧的原始读数（审量尺用）")
ap.add_argument("--shot", default=None, help="存末态截图到 <路径>.png")
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()

CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode}:null;}"""

GEOM_JS = """()=>{
  const g=window.__game; if(!g) return null;
  let B=null;
  for(let i=0;i<bodies.length;i++){const b=bodies[i];
    if(b&&!b.dead&&b._ammoMv2r&&b.orb){B=b;break;}}
  if(!B) return null;
  return {camx:g.CAM.x, rx:g.sl.rx, ry:g.sl.ry, R:(B.orb.R||120),
          bx:B.x, by:B.y, hw:(B.hw||40), hh:(B.hh||26),
          Rk:B.orb.R*Math.max(B.orb.k,0.001),
          loadWhole:!!g.sl.loadWhole, loadB:(g.sl.loadB===B),
          groundY:(typeof groundY!=='undefined'?groundY:null),
          grv:(typeof GRV!=='undefined'?GRV:null),
          nW:bodies.filter(function(x){return x&&!x.dead&&x.kind==='W';}).length};}"""

# 松手**那一刻**的同步快照（`pg.mouse.up()` 返回后立刻读，早于下一帧 rAF）
#   ★为什么单独要它：逐帧采样器只能看到"某个 rAF 帧末"，而 `tryLaunch` 是**在
#     pointerup 处理里同步**把体摆到发射起点、并且**同一帧的 `stepBodyShot` 还没跑**
#     ⇒ 只有在这里读，才是真正的"发射起点"。采样器读到的那一帧已经飞了 1~5 帧。
LAUNCH_JS = """()=>{
  const g=window.__game; if(!g) return null;
  let B=null;
  for(let i=0;i<bodies.length;i++){const b=bodies[i];
    if(b&&!b.dead&&b._ammoMv2r&&b.orb){B=b;break;}}
  if(!B) return null;
  const R=(B.orb.R||120), Rk=R*Math.max(B.orb.k,0.001), s=(B.orb.spin||0);
  let P=null;
  for(let i=0;i<(g.shots||[]).length;i++){const q=g.shots[i];
    if(q&&q.mv2r&&q._wbody===B){P=q;break;}}
  return {cx:+B.x.toFixed(2), cy:+(B.y-R).toFixed(2),
          ikx:+(B.x+Rk*Math.cos(s)).toFixed(2), iky:+(B.y-R+Rk*Math.sin(s)).toFixed(2),
          R:R, Rk:Rk, spin:s, shot:!!B._shotBody,
          gx:(P?+P.gx.toFixed(2):null), gy:(P?+P.gy.toFixed(2):null),
          gvx:(P?+P.gvx.toFixed(2):null), gvy:(P?+P.gvy.toFixed(2):null),
          /* ★★需求⑰（2026-10-09）：蓄能段标记（老版本没有这个字段 ⇒ 恒 false ⇒ 判据不变） */
          chg:P?!!P._charge:false};}"""

# ★★逐帧采样器（**纯读**：只记录，绝不写产品任何字段）。
#
# ★★★两条口径铁律（本支最容易踩的坑，改前先读）：
#   ① **两个点一律从「绘制口径」反推**，绝不去读 `P.gx/gy` 当墨迹点：
#        轨道中心 = (B.x, B.y − R)
#        墨迹点   = 中心 + Rk·(cos spin, sin spin)   ← 与 `tickOrbs` 逐字同式
#      为什么 MUST：`P.gx/gy` 的语义**跨版本会变**（改前 = 墨迹点，改后 = 轨道中心）。
#      拿它当"墨迹点"的判据在改后当场假红（F2 会从 1.000 变成 0.000）。
#      而 `B.x/B.y/R/k/spin` 四个量在两个版本里语义**完全一致**（绘制口径从未变过）。
#   ② **同一个 JS 表达式里一次性取全**（同一个 `B`、同一帧），不许把 `B.x` 与
#      `B.orb.gx` 混着读 —— `tickOrbs()` 在本帧某个时刻刷 `orb.gx`，rAF 采样在帧末
#      ⇒ 跨帧混读会让 `|墨迹−中心|` 差出 `Rk·ω·dt`（ω=60 时 ≈ 5.5px），F2 的
#      1.000±0.02 直接破。所以墨迹点在这里**现算**，不读 `orb.gx`。
#   ★`gx/gy` 仍记一份（= `P.gx/P.gy`），但**只当版本指纹的诊断读数**，不做判据。
SAMPLER = """()=>{
  if(window.__OB)return 'already';
  window.__OB=[];
  let prevT=0;
  const sample=()=>{
    try{
      const g=window.__game;
      if(g){
        let B=null;
        for(let i=0;i<bodies.length;i++){const b=bodies[i];
          if(b&&!b.dead&&b._ammoMv2r&&b.orb){B=b;break;}}
        const t=(window.performance&&performance.now)?performance.now():Date.now();
        let sh=null;
        for(let i=0;i<(g.shots||[]).length;i++){
          const P=g.shots[i];
          if(P&&P.mv2r&&P._wbody===B){
            sh={gx:P.gx,gy:P.gy,gvx:P.gvx,gvy:P.gvy,
                landed:(P._landed||0),
                /* ★★需求⑰（2026-10-09）：蓄能段标记（老版本没有 ⇒ 恒 false ⇒ 判据不变） */
                chg:!!P._charge};break;}
        }
        let R=null,Rk=null,ctx=null,cty=null,ikx=null,iky=null;
        if(B&&B.orb){
          R=(B.orb.R||120);
          Rk=R*Math.max(B.orb.k,0.001);
          const s=(B.orb.spin||0);
          ctx=+B.x.toFixed(2);            cty=+(B.y-R).toFixed(2);
          ikx=+(B.x+Rk*Math.cos(s)).toFixed(2);
          iky=+(B.y-R+Rk*Math.sin(s)).toFixed(2);
        }
        window.__OB.push({t:t, dt:prevT?+(t-prevT).toFixed(2):0,
          bx:B?+B.x.toFixed(2):null, by:B?+B.y.toFixed(2):null,
          ctx:ctx, cty:cty, ikx:ikx, iky:iky,
          R:R, Rk:Rk, spin:(B&&B.orb)?+(B.orb.spin||0).toFixed(5):null,
          gx:sh?+sh.gx.toFixed(2):null, gy:sh?+sh.gy.toFixed(2):null,
          gvx:sh?+sh.gvx.toFixed(2):null, gvy:sh?+sh.gvy.toFixed(2):null,
          landed:sh?sh.landed:0,
          chg:sh?!!sh.chg:null,
          shot:!!(B&&B._shotBody), inBodies:!!B,
          nShots:(g.shots||[]).length});
        prevT=t;
      }
    }catch(e){ window.__OB.push({err:String(e)}); }
    requestAnimationFrame(sample);
  };
  requestAnimationFrame(sample);
  window.__OBW=1; return 'wrapped';
}"""


def main():
    lines = []
    FAIL = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_orbitball_%s.txt" % A.tag).write_text(
            "\n".join(lines), encoding="utf-8")
        sys.exit(code)

    def check(tag, ok, msg):
        out("[%s]   %s %s : %s" % (A.tag, "OK  " if ok else "FAIL", tag, msg))
        if not ok:
            FAIL.append(tag)

    def bad(why):
        out("[%s] INCONCLUSIVE：%s" % (A.tag, why))
        out("[%s] VERDICT: ORBITBALL_BAD" % A.tag)

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": A.vw, "height": A.vh},
                             device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        pg.goto(URL)
        pg.wait_for_timeout(A.settle)
        if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
            pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
            pg.wait_for_timeout(420)
        t = 0
        while t < 15000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
            pg.wait_for_timeout(150)
            t += 150
        if (pg.evaluate(CAM_JS) or {}).get("m") != "play":
            bad("开场视角没回到 play")
            br.close()
            finish(0)

        g0 = pg.evaluate(GEOM_JS)
        if not g0:
            bad("找不到 mv²/r 弹药体")
            br.close()
            finish(0)

        GY = g0.get("groundY")
        out("[%s] 环境：groundY=%s ｜ 体 hw=%s hh=%s ｜ 塔块 = %s 块 ｜ R=%s ｜ "
            "g_eff 假定 %s px/s²（= GRV 2600 × TUNE.gravity 0.45，源码常量）"
            % (A.tag, GY, g0["hw"], g0["hh"], g0["nW"], g0["R"], A.g_eff))
        # 碰撞半径口径与产品 `wholeRad(B)=max(16,min(hw||40,hh||26))` 同源
        RAD = max(16.0, min(g0["hw"] or 40, g0["hh"] or 26))
        out("[%s] 碰撞半径 rad=wholeRad 口径 = %.1f px ｜ Rk=orb.R·k = %.1f px"
            % (A.tag, RAD, g0["Rk"]))

        if A.cleartower:
            pg.evaluate("()=>{const g=window.__game; if(g&&g.clearTower)g.clearTower();}")
            pg.wait_for_timeout(260)
            out("[%s] clearTower 后塔块 = %s 块（0 = 拿到干净的自由飞行段）"
                % (A.tag, (pg.evaluate(GEOM_JS) or {}).get("nW")))

        # ---- 挂上弹弓：抓可见圆心（= 轨道中心）→ 拖到锚点 ----
        px, py = g0["bx"] - g0["camx"], g0["by"] - g0["R"]
        SX, SY = g0["rx"] - g0["camx"], g0["ry"]
        out("[%s] 抓取点(屏幕)=(%.1f,%.1f) ｜ 弹弓锚点(屏幕)=(%.1f,%.1f) ｜ 锚点离地 %.1f px"
            % (A.tag, px, py, SX, SY, GY - SY))
        if pg.evaluate(SAMPLER) != "wrapped":
            bad("采样器没装上")
            br.close()
            finish(0)
        pg.mouse.move(px, py)
        pg.wait_for_timeout(60)
        pg.mouse.down()
        pg.wait_for_timeout(80)
        for i in range(1, 21):
            pg.mouse.move(px + (SX - px) * i / 20.0, py + (SY - py) * i / 20.0)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(300)
        st = pg.evaluate(GEOM_JS)
        if not (st["loadWhole"] and st["loadB"]):
            pg.mouse.move(SX, SY + 6)
            pg.wait_for_timeout(300)
            st = pg.evaluate(GEOM_JS)
        if not (st["loadWhole"] and st["loadB"]):
            bad("弹药没被弹弓挂上（loadWhole=%s loadB=%s）" % (st["loadWhole"], st["loadB"]))
            pg.mouse.up()
            br.close()
            finish(0)
        out("[%s] 挂载成立（loadWhole=%s loadB=%s）" % (A.tag, st["loadWhole"], st["loadB"]))

        # ---- 拉开 → 松手 ----
        pg.evaluate("()=>{if(window.__OB)window.__OB.length=0;}")
        tx = SX + A.dx
        # ★`--dy` 不给 ⇒ 按「拉点落在地面线之上 `--pull-above` px」自适应
        #   （唯一目的是复刻用户那次手势：拉点离地 43px 而 Rk=120 ⇒ 表达式必探到地下）。
        ty = (SY + A.dy) if (A.dy is not None) else (GY - A.pull_above)
        out("[%s] 拉点(屏幕)=(%.1f,%.1f) ⇒ 比地面线高 %.1f px（< Rk 时表达式会探到地下）"
            % (A.tag, tx, ty, GY - ty))
        for i in range(1, 14):
            pg.mouse.move(SX + (tx - SX) * i / 13.0, SY + (ty - SY) * i / 13.0)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(120)
        # ★★松手前把**产品认的拉点**读下来（真源 = `sl.pdx/sl.pdy`，世界系：
        #   `sl.rx` 是世界 x、`sl.ry` 是屏幕 y（而世界 y ≡ 屏幕 y），
        #   `sl.pdx/pdy` 是"指针 − 弹弓"的位移 ⇒ 拉点(世界) = (sl.rx+sl.pdx, sl.ry+sl.pdy)。
        #   ★为什么不直接用鼠标目标 `(tx,ty)`：那量的是"探针想要的拉点"，不是"产品认的拉点"；
        #     主程序拖动路径/吸附/夹紧任何一处有出入，F3a 就会把产品的对判成错。
        pull = pg.evaluate("""()=>{const g=window.__game,s=g.sl;
            return {pdx:s.pdx,pdy:s.pdy,rx:s.rx,ry:s.ry,camx:g.CAM.x,
                    pullW:[s.rx+s.pdx, s.ry+s.pdy]};}""")
        out("[%s] 产品拉点(世界)=(%.1f,%.1f) ｜ sl.pdx/pdy=(%.1f,%.1f) ｜ CAM.x=%.1f"
            % (A.tag, pull["pullW"][0], pull["pullW"][1], pull["pdx"], pull["pdy"], pull["camx"]))
        pg.mouse.up()
        snap = pg.evaluate(LAUNCH_JS)     # ★松手那一刻的同步快照（早于下一帧 rAF）

        t = 0
        while t < A.wait:
            pg.wait_for_timeout(50)
            t += 50

        rec = [r for r in (pg.evaluate("()=>window.__OB||[]") or [])]
        stat = pg.evaluate("""()=>{const g=window.__game;
            return {impacts:g.stats.impacts,smashed:g.stats.smashed,
                    maxPen:+(g.stats.maxPen||0).toFixed(2),
                    shotMaxX:Math.round(g.stats.shotMaxX),
                    launch:g.stats.lastLaunch||null,
                    camMode:g.CAM&&g.CAM.mode,
                    spinMax:g.MV2R_SPIN_MAX, pullOmega:g.MV2R_PULL_OMEGA};}""")

        # ---------- 切片 ----------
        ok = [r for r in rec if "err" not in r and r.get("cty") is not None]
        # 「在飞」= 体上有 `_shotBody`（`stepBodyShot` 的入口条件）
        fly = [r for r in ok if r.get("shot")]
        # 孤儿帧：有代（nShots>0）但体已不在 bodies
        orphan = [r for r in ok if (r.get("nShots") or 0) > 0 and not r.get("inBodies")]
        out("[%s] 采样 %d 帧 ｜ 飞行帧 %d ｜ 孤儿帧 %d ｜ 命中 %s ｜ maxPen=%s"
            % (A.tag, len(rec), len(fly), len(orphan), stat["impacts"], stat["maxPen"]))
        if len(fly) < A.min_fly:
            bad("飞行帧只有 %d < %d" % (len(fly), A.min_fly))
            br.close()
            finish(0)

        # ---------- ★★★量尺核心：**模型残差**（px）----------
        # ★★★本支**最贵的坑**，"先审量尺"抓到的；**跨三轮**才收敛，结论必须写清楚：
        #   第一轮：判「位置二阶差分作废」，理由是噪声 ±3000px/s² ≫ 信号 1170。
        #     真因**不是二阶差分本身，而是它除掉了实测 dt**：
        #       · 除一次 dt 得速度，`v≈1300px/s` 时 5% 抖动 = ±65px/s；
        #       · 再除一次 `1/dt` ⇒ **±3000px/s² 的纯量测噪声**，把信号整个淹掉。
        #   第二轮：改成「**不除 dt 的原始二次差分**」，残差 vs `g·dt²`。正对照过了 F1a/F2，
        #     但 F3b 仍误报 3/181 帧 ⇒ 再刨 ⇒ 噪声 = `v·Δh`（`h` 是**游戏步长**）：
        #       · **采样回调的 rAF 间隔 ≠ 游戏步进的 dt**（详见下面 `hser` 那段）；
        #       · 干净抛体的原始二次差分 = `g·h_k² + v·(h_k − h_{k−1})`，第二项 **±0.13px**。
        #   第三轮（当前）：**模型残差** —— 对半隐式欧拉做**精确一步预测**（见 `d2_model`），
        #     残差单位 px；正对照实测降到 **~0.01px**（阈值 0.163px，留 1 个量级余量）。
        #   帧表两条铁证（v7g，正对照）：
        #     ① 产品 `P.gvy` 逐帧增量恒为 **19.42 / 19.54 px/s**（= g·h，只取两个值）；
        #     ② 绘制中心 y 的**原始二次差分恒 +0.22~+0.45px**、均值 **0.325 = g·h²**。
        #   `accel()`（除以实测 dt）、`d2_raw()`（未做 dt 修正）、`velres()` 一律**只作对照**，不作判据。
        ser = [r for r in fly if r.get("ikx") is not None and r.get("iky") is not None]
        if len(ser) < 8:
            bad("可用的飞行帧太少（%d）" % len(ser))
            br.close()
            finish(0)
        dts = [r["dt"] for r in ser[1:] if r.get("dt")]
        dtm = sorted(dts)[len(dts) // 2] / 1000.0 if dts else 1 / 60.0
        dtg = dtm                          # 占位：真步长在下面由速度量子反推（见 hser）
        gq = A.g_eff * dtg
        exp_y = A.g_eff * dtg * dtg
        out("[%s] 【读数】rAF 帧间隔中位数=%.4fs（≈%.1f fps）★**不当 dt 用**：采样回调走的是"
            " `performance.now()`（受 CPU 抖动），与游戏步进用的 rAF 时间戳不是同一个量"
            % (A.tag, dtm, 1.0 / dtm))
        def median(v):
            if not v:
                return None
            s = sorted(v)
            return s[len(s) // 2]

        # ★★★物理步长序列 h_k（**本尺子的时间基准**）：由产品自己的**速度量子**反推
        #     h_k = Δ(P.gvy)_k / g_eff
        #   ★为什么**不拿 rAF 实测间隔当 dt**：采样回调走的是 `performance.now()`（受 CPU 抖动），
        #     而游戏步进走的是 **rAF 时间戳** —— 两者**不是同一个量**。实测（v7g 帧表）：
        #       · rAF 间隔在 **15.4~18.3ms** 之间乱跳；
        #       · 而 Δ(P.gvy) 只取**两个值** 19.42 / 19.54 px/s ⇒ h = **16.598 / 16.701 ms**（交替）。
        #     ⇒ 拿 rAF 间隔当 dt 会凭空造出 `v·Δh` 这项假噪声（v≈1300 时 = **±0.13px**）——
        #       这正是老 F3b 在正对照里误报 0.33px 的**唯一**来源（下面 `rc0` 会把它量出来）。
        #   ⚠ h_k 只在「`P.gvy` 是干净抛体」时才可信 ⇒ 加量纲护栏 [3ms, 40ms]，越界置 None
        #     （触地那一帧 Δ(P.gvy) 是 −1674 px/s，天然被护栏挡掉）。
        qs = []
        hser = [None] * len(ser)
        for i in range(1, len(ser)):
            a0, a1 = ser[i - 1], ser[i]
            if a0.get("gvy") is None or a1.get("gvy") is None:
                continue
            dq = a1["gvy"] - a0["gvy"]
            qs.append(dq)
            hv = dq / A.g_eff
            if 0.003 < hv < 0.040:
                hser[i] = hv
        if qs:
            out("[%s] 交叉验证：Δ(P.gvy) 中位数=%.3f px/s ⇒ 反推 dt=%.5fs"
                % (A.tag, median(qs), median(qs) / A.g_eff))
        hs = [h for h in hser if h]
        dtp = median(hs) if hs else dtg
        dvals = sorted(set(round(h, 6) for h in hs))
        out("[%s] ★物理步长（由速度量子反推）h 中位数=%.5fs ｜ 取值个数=%d：%s"
            "（个数很少/就两三个值 ⇒ 游戏确为**固定 dt**，本尺子前提成立；与上面的 rAF 读数不同是**正常的**）"
            % (A.tag, dtp, len(dvals), dvals[:6]))
        dtg = dtp                          # ★后面所有"每帧量子"都用这个
        gq = A.g_eff * dtg                 # 每帧速度量子 ≈19.5 px/s
        exp_y = A.g_eff * dtg * dtg        # ★每帧**位移**量子 ≈0.325 px（判据的标尺）
        out("[%s] 量尺标尺：g·h=%.2f px/s，g·h²=%.4f px（= 每帧**位移量子**；"
            "模型残差就是相对它的超出量）"
            % (A.tag, gq, exp_y))

        def d2_raw(ka, kb):
            """原始二次差分 `p_k − 2p_{k−1} + p_{k−2}`（px）。★**只当参考读数**。
            干净抛体时它 = `g·h_k² + v·(h_k − h_{k−1})`，第二项就是 **±0.13px 的假噪声**
            （h 只抖 0.1ms，v≈1300 时即 0.13px）—— 老 F3b 误报 0.33px 的真身。"""
            vals = []
            for i in range(2, len(ser)):
                a0, a1, a2 = ser[i - 2], ser[i - 1], ser[i]
                if None in (a0[ka], a0[kb], a1[ka], a1[kb], a2[ka], a2[kb]):
                    continue
                vals.append((i, (a2[ka] - 2 * a1[ka] + a0[ka],
                                 a2[kb] - 2 * a1[kb] + a0[kb])))
            return vals

        def d2_model(ka, kb):
            """★**模型残差（px）—— 本支真正的判据载体**。
            产品 `stepBodyShot` 是**半隐式欧拉**（先更新速度、再更新位置）：
                `v_k = v_{k−1} + a·h_k`；`p_k = p_{k−1} + v_k·h_k`
            对它做**精确一步预测**（不含任何拟合自由度；`a` 由源码常量给定）：
                y: Δ²y = g·h_k² + v_{k−1}·(h_k − h_{k−1}),   v_{k−1} = (y_{k−1} − y_{k−2})/h_{k−1}
                x: Δ²x =           vx_{k−1}·(h_k − h_{k−1})   （水平无加速度）
            干净抛体 ⇒ 残差 ≈ 0（实测 ~0.01px，比 `d2_raw` 再降一个量级）。
            ★它**不是**"除以实测 dt"（那是被禁的写法）：
              · h 只进一个**差分修正项**（不再对噪声做 `1/dt` 放大）；
              · h 由产品自己的速度量子反推（见 `hser`），干净且**逐帧精确**。
            物理含义：残差 = 「这一帧的位移量子相对于 `g·h²` 的**超出量**」——
              多一个 `g·h²` ⇒ 加速度多一个 g；被旋转矢量拖着 ⇒ 出现 `Rk·Δ²(cos,sin)`。"""
            vals = []
            for i in range(2, len(ser)):
                a0, a1, a2 = ser[i - 2], ser[i - 1], ser[i]
                h1, h2 = hser[i - 1], hser[i]
                if None in (a0[ka], a0[kb], a1[ka], a1[kb], a2[ka], a2[kb], h1, h2):
                    continue
                vx = (a1[ka] - a0[ka]) / h1
                vy = (a1[kb] - a0[kb]) / h1
                dh = h2 - h1
                rx = (a2[ka] - 2 * a1[ka] + a0[ka]) - vx * dh
                ry = (a2[kb] - 2 * a1[kb] + a0[kb]) - (A.g_eff * h2 * h2 + vy * dh)
                vals.append((i, (rx, ry)))
            return vals

        def d2_series(ka, kb):
            """`res = |模型残差|`（px）—— ★本支的**判断载体**。
            干净抛体 ⇒ ≈0.01px；被地面钳制 / 被旋转矢量拖着 ⇒ 放大 1~3 个量级。"""
            return [(i, (rx * rx + ry * ry) ** 0.5) for i, (rx, ry) in d2_model(ka, kb)]

        def accel(key_a, key_b):
            """★**参考量，不作判据**：位置的非均匀二阶差分（旧 F1a 的写法，**除以实测 dt**）。
            留着只为与旧读数对照 —— 它的噪声比信号大（见上方那段的两条铁证）。"""
            vals = []
            for i in range(1, len(ser) - 1):
                a0, a1, a2 = ser[i - 1], ser[i], ser[i + 1]
                if None in (a0[key_a], a0[key_b], a1[key_a], a1[key_b],
                            a2[key_a], a2[key_b]):
                    continue
                dt1 = (a1.get("dt") or 0) / 1000.0
                dt2 = (a2.get("dt") or 0) / 1000.0
                if not (dt1 > 1e-4 and dt2 > 1e-4):
                    continue
                v1a = (a1[key_a] - a0[key_a]) / dt1
                v1b = (a1[key_b] - a0[key_b]) / dt1
                v2a = (a2[key_a] - a1[key_a]) / dt2
                v2b = (a2[key_b] - a1[key_b]) / dt2
                ax = 2 * (v2a - v1a) / (dt1 + dt2)
                ay = 2 * (v2b - v1b) / (dt1 + dt2)
                vals.append((ax * ax + ay * ay) ** 0.5)
            return vals

        def velres(key_vx, key_vy):
            """★**参考量，不作判据**：产品自己的推进量速度 `P.gvx/gvy` 的一阶残差（用 `dtg`）。
            ★它的**语义跨版本会变**（改前 = 墨迹点、改后 = 轨道中心）⇒ 只当诊断读数。"""
            vals = []
            for i in range(1, len(ser)):
                a0, a1 = ser[i - 1], ser[i]
                if None in (a0[key_vx], a0[key_vy], a1[key_vx], a1[key_vy]):
                    continue
                dvx = a1[key_vx] - a0[key_vx]
                dvy = a1[key_vy] - a0[key_vy]
                vals.append((dvx * dvx + (dvy - gq) ** 2) ** 0.5)
            return vals

        if A.dump:
            out("[%s] --- 原始帧表（飞行段前 %d 帧）：h / 原始二次差分 / 模型残差 ---"
                % (A.tag, A.dump))
            _d2c = dict(d2_raw("ctx", "cty"))
            _d2i = dict(d2_raw("ikx", "iky"))
            _rsc = dict(d2_series("ctx", "cty"))
            _rsi = dict(d2_series("ikx", "iky"))
            _r0 = dict(rc0)
            for i, r in enumerate(ser[:A.dump]):
                dc = _d2c.get(i)
                di = _d2i.get(i)
                out("  #%02d dt=%.1f h=%s | P.gy=%s P.gvy=%s | 中心y=%s 墨迹y=%s"
                    " | d2c=(%s,%s) | rc0=%s rc=%s ri=%s"
                    % (i, r["dt"] or 0,
                       ("%.4f" % hser[i]) if hser[i] else "-",
                       r["gy"] if r["gy"] is not None else "-",
                       r["gvy"] if r["gvy"] is not None else "-",
                       r["cty"] if r["cty"] is not None else "-",
                       r["iky"] if r["iky"] is not None else "-",
                       round(dc[0], 3) if dc else "-", round(dc[1], 3) if dc else "-",
                       round(_r0[i], 4) if _r0.get(i) is not None else "-",
                       round(_rsc[i], 4) if _rsc.get(i) is not None else "-",
                       round(_rsi[i], 3) if _rsi.get(i) is not None else "-"))
            ws = []
            for i in range(1, len(ser)):
                a0, a1 = ser[i - 1], ser[i]
                if a0.get("spin") is None or a1.get("spin") is None:
                    continue
                dtt = (a1.get("dt") or 0) / 1000.0
                if dtt > 1e-4:
                    ws.append(abs(a1["spin"] - a0["spin"]) / dtt)
            if ws and ser[0].get("Rk"):
                out("[%s] 实测 ω 中位数=%.2f rad/s ｜ 若墨迹绕中心公转 ⇒ 向心 a=Rk·ω²=%.0f px/s²"
                    "（g_eff=%.0f）" % (A.tag, median(ws), ser[0]["Rk"] * median(ws) ** 2, A.g_eff))

        # ---------- 汇总（★载体 = `d2_series`，见上方那段"不除 dt"的说明）----------
        rc = d2_series("ctx", "cty")      # 轨道中心（★判据载体：模型残差）
        ri = d2_series("ikx", "iky")      # 墨迹点（表达式绘制位）
        rc0 = [(i, (dx * dx + (dy - exp_y) ** 2) ** 0.5)
               for i, (dx, dy) in d2_raw("ctx", "cty")]   # ★老载体（未做 dt 修正）
        ac = accel("ctx", "cty")          # ★只作对照（除以实测 dt 的旧写法）
        ai = accel("ikx", "iky")
        rs = velres("gvx", "gvy")         # ★只作对照（语义跨版本会变）
        med_c, med_i = median([v for _, v in rc]), median([v for _, v in ri])
        K = 1.0 / (dtg * dtg)             # 残差 px → 等效加速度误差 px/s²

        def p90(vs):
            if not vs:
                return None
            s = sorted(vs)
            return s[min(len(s) - 1, int(0.9 * (len(s) - 1)))]

        vc_, vi_ = [v for _, v in rc], [v for _, v in ri]
        vold_ = [v for _, v in rc0]
        out("[%s] 对照·老载体 rc0（**未做 dt 修正**的原始二次差分）：中位数=%s p90=%s 最大=%s px"
            "  ⇒ 这正是 `v·Δh` 假噪声（±0.13px）；新载体 rc 把它消掉 ⇒ 尺子不再误报"
            % (A.tag, round(median(vold_), 3) if vold_ else None,
               round(p90(vold_), 3) if vold_ else None,
               round(max(vold_), 3) if vold_ else None))
        out("[%s] ★中心模型残差 rc（|Δ²p − 精确一步预测|，px）：中位数=%s p90=%s 最大=%s"
            " ｜ 标尺（每帧位移量子）g·dt²=%.4f（≙ %.0f px/s²）"
            % (A.tag, round(med_c, 3) if med_c is not None else None,
               round(p90(vc_), 3) if vc_ else None,
               round(max(vc_), 3) if vc_ else None, exp_y, A.g_eff))
        out("[%s] ★墨迹模型残差 ri：中位数=%s p90=%s 最大=%s"
            "（v7h 改前：ri≈0 而 rc 大 ⇒ 抛体是墨迹点；修后：ri 大而 rc≈0）"
            % (A.tag, round(med_i, 3) if med_i is not None else None,
               round(p90(vi_), 3) if vi_ else None,
               round(max(vi_), 3) if vi_ else None))
        out("[%s] 对照（**除以实测 dt** 的旧写法，单位 px/s²）：|a_center| 中位数=%s ｜ "
            "|a_ink|=%s ⇒ 噪声已把 g_eff=%.0f 淹没（这就是「上一轮误判二阶差分作废」的真因）"
            % (A.tag, round(median(ac), 0) if ac else None,
               round(median(ai), 0) if ai else None, A.g_eff))
        out("[%s] 对照：推进量速度残差 rs（px/s）中位数=%s 最大=%s"
            % (A.tag, round(median(rs), 2) if rs else None,
               round(max(rs), 2) if rs else None))
        if med_c is None or med_i is None:
            bad("二次差分残差样本为空")
            br.close()
            finish(0)
        ratio = (med_i / med_c) if (med_c is not None and med_c > 1e-9) else float("inf")
        out("[%s]   ri / rc = %s（改前应 ≪1；修后应 ≫1）｜ rc 中位数 ≙ %s px/s²"
            % (A.tag, ("inf（rc 中位数 ≈ 0）" if ratio == float("inf") else round(ratio, 3)),
               round(med_c * K, 1) if med_c is not None else None))

        # 版本指纹（**只读数不判**）：`P.gx/gy` 与"绘制墨迹点"的偏差。
        #   改前 `P.gx/gy` ≡ 墨迹点 ⇒ ≈0；改后 `P.gx/gy` ≡ 轨道中心 ⇒ ≈Rk。
        dd = []
        for r in ser:
            if r.get("gx") is not None and r.get("ikx") is not None:
                dd.append(((r["gx"] - r["ikx"]) ** 2 + (r["gy"] - r["iky"]) ** 2) ** 0.5)
        if dd:
            out("[%s] 版本指纹：|P.g − 绘制墨迹点| 中位数 = %.1f px（v7h 改前≈0、改后≈Rk=%.1f）"
                % (A.tag, median(dd), g0["Rk"]))

        # ---------- F2：推进量 ≡ 绘制轨道中心（用户那句"轨道中心做抛体运动"的**字面判据**）----------
        # ★★★这条**改过两版**，两版都差点写成废判据（量尺自审的价值就在这）：
        #   ① 最早写成「|墨迹 − 中心| = Rk」—— 那个"墨迹点"是我从**这个中心**用
        #      `Rk·(cos,sin)` 算出来的 ⇒ 恒等于 Rk、零信息（**重言式**）；
        #   ② 改成「|P.g − 绘制中心| ≈ 0」—— **v7g 也过不了**：v7g 的 `P.g` 是**体位**
        #      `B`，而绘制中心 = `B − (0,R)` ⇒ 恒差一个常矢量 `(0,R)`（=120px）。
        #      正对照当场被判红 ⇒ 又是一把废尺子。
        #   ③ **最终口径**：判「**该偏移是不是时不变的**」。物理含义 = 「产品推进的那个点，
        #      相对绘制轨道中心只差一个**常矢量**」⇒ 两者的运动学**完全相同**（加速度一致）
        #      ⇒ 等价于"推进的就是轨道中心"。改前（v7h）偏移 = `Rk·(cos s, sin s)` 在**转**
        #      ⇒ 偏移的散布 ≈ `2·Rk`；改后/v7g 偏移恒定 ⇒ 散布 ≈ 0。
        #   ★为什么不干脆只留 F1a：F2 咬的是**产品内部口径**（推进量 vs 绘制），F1a 咬的是
        #     绘制中心的轨迹；两者一起才能把"中心走抛物线但产品其实是靠墨迹点驱动"这种
        #     中间态夹住。（当前实现里它们同源，但判据语义不同，留着成本极低。）
        offs = [(r["gx"] - r["ctx"], r["gy"] - r["cty"]) for r in ser
                if r.get("gx") is not None and r.get("ctx") is not None]
        off_spread = None
        off_med = None
        if offs:
            oxm = median([o[0] for o in offs])
            oym = median([o[1] for o in offs])
            off_med = (oxm, oym)
            off_spread = max(((o[0] - oxm) ** 2 + (o[1] - oym) ** 2) ** 0.5 for o in offs)
        med_g = off_spread
        out("[%s] ★推进量偏移 Δ = P.g − 绘制轨道中心：中位数=(%s,%s) ｜ "
            "**最大偏离中位数** = %s px（v7h 改前 ≈2·Rk=%.1f；v7g/改后 ≈0）"
            % (A.tag,
               round(off_med[0], 2) if off_med else None,
               round(off_med[1], 2) if off_med else None,
               round(off_spread, 2) if off_spread is not None else None, 2 * g0["Rk"]))

        # ---------- 绘制自洽读数（**只读不判**）：|墨迹 − 中心| = Rk ----------
        rr = []
        for r in ser:
            if r.get("Rk"):
                rr.append(((r["ikx"] - r["ctx"]) ** 2 + (r["iky"] - r["cty"]) ** 2) ** 0.5 / r["Rk"])
        out("[%s] 读数 |墨迹−中心|/Rk：min=%s max=%s（1.000 = 绘制两套口径严丝合缝）"
            % (A.tag, round(min(rr), 4) if rr else None, round(max(rr), 4) if rr else None))

        # ---------- F3b：产品的地面规则还没触发时，不得有"重力以外"的响应 ----------
        # ★★★需求⑫（"发射体不受地面边界影响"）的载体。**四次翻车 + 两次量尺换核**才定下来：
        #   ① 判「墨迹点真到地面**线**以下」⇒ 机会 = 0（产品判的是 `gy ≥ groundY − wholeRad`）；
        #   ② 判「墨迹点进接地带」⇒ 探针**反推**的墨迹点与产品实际用的差 `Rk·ω·dt`；
        #   ③ 窗口只取"落地**前**"⇒ 把真正的事故现场（落地**后**被钳制拽着走）排除了；
        #   ④ ★载体一度用 `P.gvx/gvy` —— 它的**语义跨版本会变**（改前 = 墨迹点、改后 =
        #      轨道中心）⇒ 拿它当"中心"会放过改前那一版。**改用绘制口径的模型残差**
        #      （`rc`，与 F1a **同一把尺子**），跨版本语义恒定。
        #   ⑥ ★★★正对照**第二次**被抓红（这回是 3/181 帧）⇒ 又刨出**两个**尺子缺陷：
        #      (a) 窗口写成了"当前帧 `gy` 还高于线"⇒ **反弹后体又飞上去**，`gy` 重新低于线
        #          ⇒ 那些帧被重新算成机会帧（首触帧 115，机会帧却报 181/195 = 自相矛盾），
        #          把**正常的地面反弹**当成违规（残差 11~19px 全是它）⇒ 改「严格早于首触」；
        #      (b) 首触帧还不能只判 `gy ≥ RLINE`（产品把 `gy` 钳到 684.75，探针算 684.80，
        #          差 0.05px 漏判）⇒ 并列一条**速度反转**判据（`P.gvy` 减小）。
        #   ⑤ ★★★窗口口径也错过一次（正对照 v7g 第一次跑就抓到）：一开始拿"**绘制中心**
        #      高于地面线"当窗口 ⇒ v7g 在帧 117 报了 25.68 px。真因是 v7g 的
        #      `groundContact` 判的是 **`P.g`（体位）**，而绘制中心 = `P.g − (0,R)` 比它高
        #      整整 `R`=120px ⇒ **中心看起来还高着，产品的地面规则早就触发了**。
        #      ⇒ 窗口必须按**产品自己的地面规则**定义（跨版本成立：两版的 `groundContact` 都是这条）。
        #   ⇒ 最终口径：**严格早于首触帧**（`i_ < i_land`）的帧，绘制中心的**模型残差** ≤ `opp_tol·g·h²`。
        #      v7g：前半段全干净（残差 ~0.01px）、触地那一帧起被排除 ⇒ 0 违规；
        #      v7h：地面钳的是**墨迹点**，而中心 = 墨迹 − `Rk·(cos,sin)` 一直在被拖着 ⇒
        #           窗口内**首帧起**就违规（这正是需求⑫要治的病）。
        TMP_PAD = 2
        RLINE = GY - RAD                  # 产品 `groundContact()` 的触发线（作用在 `P.g` 上）
        ri_map = dict(ri)
        # ★首触帧 `i_land` = 产品自己的地面规则**第一次生效**的那一帧。
        #   ⚠不能只判 `gy >= RLINE`：产品触地当帧会把 `gy` **钳到线上**（实测 684.75），
        #     而探针算的 RLINE=684.80 ⇒ **差 0.05px 就漏判**（首触帧 115 因此被抓成 None）。
        #   ⇒ 再加一路**速度反转**判据：重力只会让 `P.gvy` 单调增（+g·h≈19.5 px/s），
        #     一旦**减小**，必是地面干的（触地帧实测 +1174.57 → −499.48）。
        i_land = None
        # ★★需求⑰（2026-10-09）：**蓄能段必须先排除**。用户新规格下松手后有 ≈0.11s 的
        #   "皮筋加速段"（`P._charge`），那一段 `P.gvy` 从 **0 变负**（沿皮筋向上弹出）
        #   ⇒ 下面那条老判据②（"`gvy` 减小就是地面"）在**第 1 帧**就命中 ⇒ `i_land=1`
        #   ⇒ 机会帧 0 ⇒ **假红**（实测 `--tag OB2`：`机会帧只有 0 < 15`）。
        #   ★口径：蓄能段是"弹弓管内"，**没有地面规则** ⇒ 只在 `_charge` 为空之后才谈触地。
        #   ★对老版本（无 `_charge`）是**空操作**：`chg` 恒 false ⇒ `i_charge_end=0`，
        #     与改前的判据逐位一致 ⇒ L071 双版本标定仍然成立。
        i_charge_end = 0
        for _ic in range(len(ser)):
            if not ser[_ic].get("chg"):
                i_charge_end = _ic
                break
        i_land_why = None
        for _il in range(max(1, i_charge_end), len(ser)):
            g1_ = ser[_il].get("gy")
            vv0, vv1 = ser[_il - 1].get("gvy"), ser[_il].get("gvy")
            touch = (g1_ is not None and g1_ >= RLINE - 0.5)
            flip = (vv0 is not None and vv1 is not None and vv1 < vv0 - 1.0)
            if touch or flip:
                i_land = _il
                i_land_why = ("touch" if touch else "flip")
                out("[%s] 诊断·i_land 命中路=%s ｜ 帧%d: gy=%s gvy=%s ｜ 帧%d: gy=%s gvy=%s "
                    "｜ chg(0..2)=%s ｜ i_charge_end=%d"
                    % (A.tag, i_land_why, _il - 1, ser[_il - 1].get("gy"),
                       ser[_il - 1].get("gvy"), _il, g1_, vv1,
                       [ser[_k].get("chg") for _k in range(min(3, len(ser)))],
                       i_charge_end))
                break
        # ★★窗口 = **严格早于首触**（`i_ < i_land`）。
        #   ❌别再写成"当前帧 `gy` 还高于线"：地面反弹后体又飞上去，`gy` 会**重新低于线**
        #     ⇒ 那些帧又被算成"机会帧"（实测老写法：首触帧 115，机会帧却报 **181/195**，
        #       自相矛盾），于是把**正常的地面反弹**当成违规（帧 115/116 残差 11~19px 全是它）。
        # ★★需求⑰：**窗口必须从"蓄能段彻底离开"之后两帧起**。
        #   模型残差是**二阶差分**（要用到 `i-2, i-1, i` 三帧）。蓄能段里速度是**被皮筋加速**的
        #   （不是只有重力）⇒ 只要窗口里还有一帧引用到蓄能段的帧，那条判据就会把
        #   "皮筋最后一次加速"当成违规。实测：`i_charge_end=7` 时，帧 8 的残差 **12.575px**
        #   （阈值 0.326）—— 那是 `x(t)=x₀cos(ωt)` 走到平衡位置时最后一次提速，**完全正常**。
        #   ★对老版本（无 `_charge`）是**空操作**：`i_charge_end=0` ⇒ `max(2+TMP_PAD, 2)`
        #     与改前逐位一致。
        opp = [(i_, v) for i_, v in rc
               if i_ >= max(2 + TMP_PAD, i_charge_end + 2)
               and (i_land is None or i_ < i_land)]
        viol = [(i_, v) for i_, v in opp if v > A.opp_tol * exp_y]
        out("[%s] ★F3b 机会帧（**严格早于**产品地面规则首触帧 %s；落地线 %.1f）= %d / %d ｜ "
            "其中出现**重力以外响应**（残差 > %.2f·g·dt² = %.3f px）的 = %d 帧%s"
            % (A.tag, i_land, RLINE, len(opp), len(ser),
               A.opp_tol, A.opp_tol * exp_y, len(viol),
               ("（最坏 %.3f px @帧 %d）"
                % (max(v for _, v in viol), max(viol, key=lambda tt: tt[1])[0]))
               if viol else ""))
        if opp:
            ov = [v for _, v in opp]
            oi = [ri_map[i_] for i_, _ in opp if i_ in ri_map]
            out("[%s]   机会帧：中心残差 中位数=%.3f p90=%.3f 最大=%.3f px ｜ "
                "同帧墨迹残差中位数=%s（墨迹本来就在公转，大是**正常**的）"
                % (A.tag, median(ov), p90(ov), max(ov),
                   round(median(oi), 3) if oi else None))
        if viol:
            top = sorted(viol, key=lambda tt: -tt[1])[:3]
            out("[%s]   最坏三段：帧号 / 中心残差 px = %s"
                % (A.tag, [(i_, round(v, 3)) for i_, v in top]))
        # ★★尺子自审修（v7i 本批）：这一行**原本取的是 `min()`**，标签却写「最低 y」
        #   ⇒ 印出来的是**最高点**，于是"墨迹探到地面线以下"那一栏报出 **756.6px**
        #     （真身 = 墨迹最高点在落地线**之上** 756.6px）。判据不受影响（整行只是 `[参考]`），
        #     但**读数必须对**：需求⑪ 要看的正是「表达式会不会扫到地面线以下」= `max()`。
        #   ★判据线仍用 `RLINE`（产品 `groundContact()` 作用在**碰撞箱**上的那条线）。
        gmax = max(r["gy"] for r in ser if r.get("gy") is not None)
        cmax = max(r["cty"] for r in ser if r.get("cty") is not None)
        imax = max(r["iky"] for r in ser if r.get("iky") is not None)
        out("[%s]   参考：产品的 P.g 最低点 y=%.1f ｜ 绘制中心最低点 y=%.1f ｜ "
            "墨迹最低点 y=%.1f（碰撞落地线 %.1f，地面线 %.1f）"
            % (A.tag, gmax, cmax, imax, RLINE, GY))
        out("[%s]   参考：墨迹最低点相对碰撞落地线 = %+.1f px（正 = 扫到线下多少；"
            "Rk 大 + 中心离地近 ⇒ 表达式扫到地下，这就是需求⑪ 说的「有一部分在地面以下」）"
            % (A.tag, imax - RLINE))
        out("[%s]   参考：产品的 P.g 首触落地线在帧 %s / 共 %d 飞行帧"
            % (A.tag, i_land, len(ser)))

        # ---------- 参考读数：松手瞬间（**不计入判据**）----------
        # ★★★为什么不判：两代的**发射起点语义不同**，而用户本轮的诉求只约束**飞行段**
        #   （"运动飞出去是这个轨道的中心按照被弹弓发射出去的抛体运动"）：
        #     v7g（L18399-18400）：挂载期轨道中心 = **弹弓锚点**（`_orbitCx=sl.rx`），发射时
        #          把体摆在「锚点 + Rk·(cos,sin)」⇒ 中心 = 体 − (0,R) ⇒ **不等于拉点**；
        #     v7h（L18512）：挂载期轨道中心 = **拉点（跟手）**（另一条用户需求，见那段注释），
        #          发射时把体摆在「拉点 + Rk·(cos,sin)」⇒ 中心 = 拉点 ⇒ **等于拉点**。
        #   ⇒ 拿"松手瞬间 中心 == 拉点"当判据会把**用户要的那一版（v7g）判红**。只能当读数。
        #   ★读数取**两个来源**：① `pg.mouse.up()` 返回后的**同步快照**（真正的发射起点，
        #     早于下一帧 rAF —— 逐帧采样器只能看到帧末，早飞了 1~5 帧）；
        #     ② 采样器里 `shot` 由假变真那一帧（含采样滞后，仅参照）。
        pwx, pwy = pull["pullW"]             # ★产品真源拉点（世界系），不是鼠标目标
        if snap:
            out("[%s] 读数·发射起点（同步快照，早于 rAF）：中心=(%s,%s) 墨迹=(%s,%s) "
                "spin=%.3f ｜ 拉点=(%.1f,%.1f) ｜ |中心−拉点|=%.2f px ｜ |P.g−中心|=%s px "
                "｜ shot=%s"
                % (A.tag, snap["cx"], snap["cy"], snap["ikx"], snap["iky"], snap["spin"],
                   pwx, pwy, ((snap["cx"] - pwx) ** 2 + (snap["cy"] - pwy) ** 2) ** 0.5,
                   (round(((snap["gx"] - snap["cx"]) ** 2 +
                           (snap["gy"] - snap["cy"]) ** 2) ** 0.5, 2)
                    if snap.get("gx") is not None else None), snap["shot"]))
        else:
            out("[%s] 读数·发射起点：同步快照取不到（体已不在 bodies）" % A.tag)
        rel = None
        rel_i = None
        for _i in range(1, len(ok)):
            if ok[_i].get("shot") and not ok[_i - 1].get("shot"):
                rel = ok[_i]
                rel_i = _i
                break
        if rel is not None:
            out("[%s] 读数·采样器看到的首个飞行帧（帧 %d，已飞过一段）：中心=(%s,%s) ｜ "
                "|中心−拉点|=%.2f px（★含采样滞后，**不当判据**）"
                % (A.tag, rel_i, rel["ctx"], rel["cty"],
                   ((rel["ctx"] - pwx) ** 2 + (rel["cty"] - pwy) ** 2) ** 0.5))

        # ---------- 判据 ----------
        # ★F1a 是**绝对量判据**：中心的**模型残差**中位数 ≈ 0 ⇒ 只有重力作用在轨道中心上。
        #   ★★不拿两代读数互推；残差单位 = px，阈值挂在「每帧位移量子 g·h² = 0.325px」上。
        f1a = (med_c is not None) and (med_c <= A.res_tol * exp_y)
        check("F1a", f1a,
              "自由飞行段**只有重力作用在轨道中心**（中心模型残差中位数 %s px ≤ "
              "%.2f·g·dt² = %.3f px）"
              % (round(med_c, 3) if med_c is not None else None,
                 A.res_tol, A.res_tol * exp_y))
        f1b = (ratio is not None) and (ratio >= A.ratio_min)
        check("F1b", f1b,
              "表达式是被**拖着**绕中心公转的（墨迹残差/中心残差 = %s ≥ %.1f；改前 ≪1）"
              % ((("inf" if ratio == float("inf") else round(ratio, 2)))
                 if ratio is not None else None, A.ratio_min))
        f2 = (med_g is not None) and (med_g <= 3.0)
        check("F2", f2,
              "推进量相对绘制轨道中心只差**常矢量**（偏移散布 %s px ≤ 3.0；"
              "v7h 改前 ≈2·Rk=%.1f）"
              % (round(med_g, 2) if med_g is not None else None, 2 * g0["Rk"]))
        if len(opp) < A.opp_min:
            out("[%s] F3b INCONCLUSIVE：机会帧只有 %d < %d —— 这一发没给出判据的机会窗口"
                % (A.tag, len(opp), A.opp_min))
            check("F3b", False, "样本不足，判据不成立（不许当通过）")
        else:
            check("F3b", len(viol) == 0,
                  "地面边界不碰公转的轨道（**首触前**的 %d 个机会帧里，"
                  "出现重力以外响应 = %d 帧；最大 %s px，阈值 %.2f·g·dt² = %.3f）"
                  % (len(opp), len(viol),
                     round(max(v for _, v in opp), 3) if opp else None,
                     A.opp_tol, A.opp_tol * exp_y))

        out("[%s] 参考：impacts=%s shotMaxX=%s launch.vx/vy=%s camMode=%s "
            "｜ MV2R_SPIN_MAX=%s MV2R_PULL_OMEGA=%s"
            % (A.tag, stat["impacts"], stat["shotMaxX"],
               (("%s/%s" % (round(stat["launch"]["vx"]), round(stat["launch"]["vy"])))
                if stat.get("launch") else None),
               stat["camMode"], stat["spinMax"], stat["pullOmega"]))
        out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        if FAIL:
            out("[%s] 未过项：%s" % (A.tag, FAIL))
        out("[%s] VERDICT: %s" % (A.tag, "ORBITBALL_OK" if not FAIL else "ORBITBALL_BAD"))
        if A.shot:
            pg.screenshot(path=A.shot)
            out("[%s] 末态截图 %s" % (A.tag, A.shot))
        br.close()
        finish(0)


main()
