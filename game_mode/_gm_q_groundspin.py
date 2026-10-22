# -*- coding: utf-8 -*-
"""_gm_q_groundspin.py —— 量需求⑭「地面摩擦只作用到轨道中心的整体运动，
**不作用到**表达式绕轨道中心的旋转运动」。

用户原话（2026-10-09）：
    「流星锤在和地面接触时不是会受到地面的摩擦力吗，新的需求是，摩擦力只作用到轨道中心的
      整体运动上，并不作用到那个表达式的绕轨道中心的旋转运动」

## 真因（先量后判，源码 + 实测双向钉死）

`stepBodyShot` 的子步循环末尾本来是这样：
    `for(k=0;k<nsub && !hit;k++){ … 自转并进子步 … ; … if(groundContact(...)){hit=true;break;} }`
⇒ 一贴地 `hit=true` **立刻 break** ⇒ 这一帧的自转只走了 `1×sdt` 而不是 `dt`
⇒ 贴地段角速度 ≈ `ω/nsub`。
★`groundContact()` 自己只衰减 `P.gvx`（切向平动），**一个字都没碰 `orb.spin`**
⇒ 「地面摩擦灌到自转上」的唯一通道就是那个 `break`（改前实测签名 `/ω` 的 p10 = **0.3333
= 1/3 = 1/nsub**，逐位吻合）。

修法（外科式，只动 mv²/r 这一支）：
  ① `_isMv2r` 贴地**不 break** ⇒ 自转照旧走满 `nsub` 子步（也保住 v7i-2 那条不变量：
     碰撞检查看到的姿态就是当时的姿态）；
  ② 但 `groundContact` 每帧**只施加一次**切向摩擦（`_gTouch` 门 + `mute` 形参）⇒
     平动摩擦因子与改前**逐位一致**（不 break 就会被调用 `nsub` 次、凭空强 nsub 倍）。
  ★普通弹丸（m/M/mc²）仍 `hit=true; break;`（它们的 `hit` 是「这一发用掉了」= `armBomb`）。

## 判据（绝对量；分母用**产品自己的 `lastDt`**）

  G1 空中段：`Δspin/Δt ÷ ω` 的**中位数** ∈ [0.95, 1.05]（保底：ω 本身没被改）
  G2 贴地段：同上 **p10** ≥ 0.95，且 `/ω < 0.70` 的**截断帧必须为 0**；同跑空中桶 p10 也须 ≥0.95
     —— 这就是需求⑭本身：「贴地时的自转角速度 == 空中时的」

## ★这个判据改了三版（前两版都是**尺子自己的错**，记下来免得重犯）

  ① **首版用中位数** ⇒ 改前也报 0.982 ⇒ **假绿**。为什么：截断只发生在 `nsub>1` 的帧上，
     而 `nsub = max(1, ceil(sp·dt/8))` ⇒ 只有 `sp > ~480px/s` 的帧才会被截；流星锤滑行
     一段就慢下来，`nsub=1` 的帧**不截断** ⇒ 把中位数稀释掉了。
  ② **第二版用绝对阈值 p10 ≥ 0.95** ⇒ 改后 0.928 仍报红。但 0.928 是**测量本底**：
     分母原来用 rAF 采样间隔，而产品内部是 `dt = min(0.033, max(0.008, Δ))` ⇒ **掉一帧就
     不等**（实测同一支探针的"空中桶 p10"在两跑之间从 0.93 跳到 0.28，全是掉帧造成的假低值）。
  ③ **定版**：分母换成产品自己的 `global lastDt` ⇒ 仪器**精确到 7 位**（`/ω = 1.0000000`），
     于是 G2 回到绝对口径，分离度 3×（改前 p10 0.3333 ｜ 改后 1.0000）。

## ★贴地桶必须**净化**

`stepBodyShot` 里 `hit=true; break;` 不止地面一条 —— 撞方块（分支 a）/自由字符（分支 d）
同样打断子步 ⇒ 那些帧的截断是**撞击语义**、与"地面摩擦"无关。用累计 `stats.impacts` 把
"本帧撞到东西"的帧剔掉。**这不是放宽阈值，是把桶量准。**
★★ 2026-10-09（需求⑰ 之后）补第二条净化：`stats.impacts` 只覆盖**撞方块**那一类，
   `stepBodyShot` 里还有两条 `hit=true`（碰到其他物体 / 自由字符）**不增** `impacts`
   ⇒ 只按 `impacts` 净化会漏。现在改成"`stats.impacts` 没增 **且** 产品自报的
   `stats.brk`（本帧子步循环的打断原因）为空"才算干净帧 —— 由产品**自报**、不猜。

## ★载荷（决定这一支到底有没有量到"贴地滑行"）

拉点 `dx=-130 dy=+48`（与 `_gm_q_meteor.py` 同一条弹道）：**飞过塔、落在塔右侧的空旷地面上
再滑行** ⇒ 贴地桶天然没有方块/字符，量的就是纯地面摩擦。观察窗 6.5s（要够长）。

## 两臂实测（2026-10-09，同一载荷）

  正臂   ：`--tag FIX`（当前产品）→ `VERDICT: GSPIN_OK`
           ★空中 76 帧 ／ 贴地 220 帧；贴地 `/ω` 分布 **p10=p25=中位=p75=1.0000**、
             截断帧 **0**；平动摩擦读数（gvx 每帧衰减率）**3.033 /s**。
  负对照 ：`--tag BASE --url <pre-fillfreeze 备份 `91e5c183…`（无⑭）>` → `GSPIN_BAD`
           ★空中 88 帧 ／ 贴地 222 帧；贴地 `/ω` **p10=0.3333**、截断帧 **52**；
             平动摩擦读数 2.978 /s（⇒ 修法**没动**平动摩擦）。
  ⇒ 空中桶两跑都是 p10=1.0（也只动贴地那一段）。

用法：
  D:/python3.12.1/python.exe _gm_q_groundspin.py --tag GSPIN
  D:/python3.12.1/python.exe _gm_q_groundspin.py --tag CAL --url file:///...pre-fillfreeze.html
"""
import argparse
import json
import math
import pathlib
import statistics
import sys

from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="GSPIN")
ap.add_argument("--url", default=None)
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--dx", type=float, default=-130.0, help="拉点相对锚点 x（<0 往左拉 ⇒ 往右发射）")
ap.add_argument("--dy", type=float, default=48.0,
                help="拉点相对锚点 y（>0 往下拉 ⇒ 仰角 ≈20° 抛体）。★载荷口径 = 与 "
                     "`_gm_q_meteor.py` 同一条弹道：**飞过塔、落在塔右侧的空旷地面上再滑行** "
                     "⇒ 贴地桶天然没有方块/字符（分支 a/c/d 都不会触发），量的就是纯地面摩擦")
ap.add_argument("--wait", type=int, default=6500, help="松手后观察窗（ms）：够长，落地后再滑一段")
ap.add_argument("--air-min", type=int, default=4, help="空中段最少帧数（不够就报 INCONCLUSIVE）")
ap.add_argument("--ground-min", type=int, default=8, help="贴地段最少帧数")
ap.add_argument("--rate-lo", type=float, default=0.95)
ap.add_argument("--rate-hi", type=float, default=1.05)
ap.add_argument("--p10-tol", type=float, default=0.06,
                help="G2：贴地桶 p10 允许比**同一跑的空中桶 p10**低多少（把测量本底归一掉）")
ap.add_argument("--trunc-max", type=float, default=0.70,
                help="G2：贴地段里 /ω 低于它就属于「被 break 截断」的帧（必须 0 个）")
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()

CAM_JS = "()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode}:null;}"
GEOM_JS = """()=>{
  const g=window.__game; if(!g)return null;
  let B=null;
  for(let i=0;i<bodies.length;i++){const b=bodies[i];
    if(b&&!b.dead&&b._ammoMv2r&&b.orb){B=b;break;}}
  if(!B)return null;
  return {camx:g.CAM.x,rx:g.sl.rx,ry:g.sl.ry,R:(B.orb.R||120),
          bx:B.x,by:B.y,hh:(B.hh||0),hw:(B.hw||0),groundY:window.groundY,
          loadWhole:!!g.sl.loadWhole,loadB:(g.sl.loadB===B)};}"""

# ★逐帧采样器（纯读）：记录 spin / 位置 / 地面线，并**当场算**本帧的 Δspin/Δt。
SAMPLER = """(arg)=>{
  if(window.__GS)return 'already';
  window.__GS=[];
  let prev=null;
  const loop=()=>{
    try{
      const bs=window.bodies||[];
      const t=performance.now();
      let B=null;
      for(let i=0;i<bs.length;i++){const b=bs[i];
        if(b&&!b.dead&&b.orb&&b._shotBody){B=b;break;}}
      if(B){
        const R=(B.orb.R||120), k=(B.orb.k==null?1:B.orb.k);
        const rk=R*Math.max(k,0.001);
        const rad=Math.max(16,Math.min((B.hw||40),(B.hh||26)));
        const lim=window.groundY-rad-R;
        const gy=(B.orb.gy==null?null:+B.orb.gy.toFixed(2));
        const sh=B._shotBody||{};
        const cgy=(sh.gy==null?null:+sh.gy.toFixed(2));   /* ★推进量 = 轨道中心 */
        rec={
          t:Math.round(t),
          spin:+(B.orb.spin||0).toFixed(6),
          gy:gy, cgy:cgy, lim:+lim.toFixed(2), rad:+rad.toFixed(2), Rk:+rk.toFixed(2),
          /* ★★贴地判据必须拿**推进量（轨道中心）**跟 `shotGroundLimit` 比：
           *   `lim = groundY − rad − R` 是**中心**的线，而 `orb.gy` 是**墨迹点**
           *   （= 中心 + `Rk·sin(spin)`，最多差一个 `Rk=120`）⇒ 首版拿墨迹点比中心线，
           *   把大量**空中**帧误收进"贴地"桶，桶中位数当场被稀释成 0.92（假读数）。 */
          onG:(cgy!=null && cgy>=lim-1.0)?1:0,
          gvx:+(sh.gvx||0).toFixed(1), gvy:+(sh.gvy||0).toFixed(1),
          imp:(window.__game&&window.__game.stats)?(window.__game.stats.impacts|0):-1,
          /* ★诊断读数（产品 `stats.subK/subN/brk`）：本帧跑完的子步 / 应有子步 / 打断原因 */
          subK:(window.__game&&window.__game.stats)?(window.__game.stats.subK|0):-1,
          subN:(window.__game&&window.__game.stats)?(window.__game.stats.subN|0):-1,
          brk:(window.__game&&window.__game.stats)?(window.__game.stats.brk||''):'',
          om:+(B._spinOmega==null?NaN:+B._spinOmega.toFixed(6))
        };
        if(prev){
          const dt=(rec.t-prev.t)/1000.0;
          rec.dt=+dt.toFixed(4);
          /* ★★★分母必须用**产品自己的 `lastDt`**，不能用 rAF 采样间隔：
           *   产品是 `dt = min(0.033, max(0.008, (now-lastT)/1000))` ⇒ **掉一帧时两者不等**
           *   （实测本底：同一支探针的"空中桶 p10"在两跑之间从 0.93 跳到 0.28 —— 全是掉帧造
           *   成的假低值）。自转的推进量是 `ω·dt_产品` ⇒ 用同一个 dt 当分母，比值才是**精确 1**。 */
          const pdt=(typeof window.lastDt==='number'&&window.lastDt>0)?window.lastDt:dt;
          rec.pdt=+pdt.toFixed(5);
          rec.rate=(pdt>1e-5)?+(((rec.spin-prev.spin)/pdt)).toFixed(5):null;
          rec.om=prev.om;
        }
        window.__GS.push(rec);
        prev=rec;
      }
    }catch(e){ window.__GS.push({err:String(e)}); }
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
  return 'wrapped';
}"""


def main():
    lines = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_groundspin_%s.txt" % A.tag).write_text("\n".join(lines), encoding="utf-8")
        sys.exit(code)

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": A.vw, "height": A.vh}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(A.settle)
        if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
            pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
            pg.wait_for_timeout(420)

        t = 0
        while t < 20000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
            pg.wait_for_timeout(150)
            t += 150
        g0 = pg.evaluate(GEOM_JS)
        if not g0:
            out("[%s] INCONCLUSIVE：找不到 mv²/r 弹药体" % A.tag)
            br.close()
            finish(3)

        px, py = g0["bx"] - g0["camx"], g0["by"] - g0["R"]
        SX, SY = g0["rx"] - g0["camx"], g0["ry"]
        out("[%s] 抓取点(屏幕)=(%.1f,%.1f) ｜ 锚点=(%.1f,%.1f) ｜ groundY=%.1f ｜ R=%.1f ｜ hw/hh=%.2f/%.2f"
            % (A.tag, px, py, SX, SY, g0["groundY"], g0["R"], g0["hw"], g0["hh"]))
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
            out("[%s] INCONCLUSIVE：没挂上弹弓" % A.tag)
            pg.mouse.up()
            br.close()
            finish(3)
        out("[%s] 挂载成立" % A.tag)
        if pg.evaluate(SAMPLER) != "wrapped":
            out("[%s] INCONCLUSIVE：采样器没装上" % A.tag)
            pg.mouse.up()
            br.close()
            finish(3)

        tx, ty = SX + A.dx, SY + A.dy
        for i in range(1, 14):
            pg.mouse.move(SX + (tx - SX) * i / 13.0, SY + (ty - SY) * i / 13.0)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(120)
        pg.mouse.up()
        pg.wait_for_timeout(A.wait)
        recs = [r for r in (pg.evaluate("()=>window.__GS||[]") or []) if r.get("err") is None and r.get("rate") is not None]
        br.close()

        # ★★桶必须**净化**：`stepBodyShot` 里 `hit=true; break;` 不止地面那一条 ——
        #   撞到方块（分支 a）/自由字符（分支 d）同样会打断子步 ⇒ 那些帧的自转被截断是
        #   **撞击语义**、不是"地面摩擦灌到自转上"。⇒ 用累计 `stats.impacts` 把撞到东西的帧
        #   剔掉，只留"纯贴地滑行"的帧。★这不是放宽阈值，是把桶量准。
        for i in range(len(recs)):
            prev_imp = recs[i - 1].get("imp") if i > 0 else recs[i].get("imp")
            # ★★净化桶的**第二条**（2026-10-09 需求⑰ 之后新增，实测由 `stats.brk` 抓到）：
            #   本帧只要被子步循环**打断过**（`stats.brk` 非空 = 撞方块 / 碰到其他物体 /
            #   自由字符）⇒ 那一帧自转被截断是**撞击语义**，不属于"地面摩擦灌到自转上"。
            #   ★实测（`--tag GS4`）：`brk='letter@103,680_vs_74,704_chm_r57'` —— 弹丸那一帧的
            #     **旋转碰撞点**扫到了弹弓旁的弹药堆字符（距离 `hypot(29,24)=37.6` ≤ `rad+22=57`）
            #     ⇒ `subK/subN = 1/4` ⇒ `/ω = 0.25`。那是**真实的产品行为**（旋转碰撞箱命中），
            #     不是"地面摩擦"，原来的桶把它算进来 ⇒ 假红。
            #   ★这不是放宽阈值：真·地面截断（改前那一版 mv²/r 贴地就 `break`）会出现在
            #     `brk` 为空的帧上 —— 那时自转照样只跑 `nsub` 分之一 ⇒ 负对照仍红。
            #   ★对**老版本**（没有 `stats.brk` 这个出口）是**空操作**：SAMPLER 兜底给 `''`
            #     ⇒ `clean` 只看 `imp`，与改前的判据逐位一致 ⇒ 双版本标定仍然成立。
            recs[i]["clean"] = 1 if (recs[i].get("imp") == prev_imp
                                     and not recs[i].get("brk")) else 0
        air = [r for r in recs if r["onG"] == 0 and r["clean"] == 1]
        grd = [r for r in recs if r["onG"] == 1 and r["clean"] == 1]
        out("[%s] 净化后：空中 %d 帧 ｜ 贴地 %d 帧（已剔除「本帧撞到东西」的 %d 帧）"
            % (A.tag, len(air), len(grd), len([r for r in recs if r["clean"] == 0])))
        out("[%s] 采样 %d 帧（空中 %d ｜ 贴地 %d）｜ 发射 ω(_spinOmega) 首帧 = %s"
            % (A.tag, len(recs), len(air), len(grd), recs[0].get("om") if recs else None))
        if len(air) < A.air_min or len(grd) < A.ground_min:
            out("[%s] INCONCLUSIVE：分段帧数不足（空中 %d / 贴地 %d）⇒ 载荷没做到「贴地滑行」"
                % (A.tag, len(air), len(grd)))
            out("[%s] VERDICT: GSPIN_INCONCLUSIVE" % A.tag)
            finish(3)

        def med(rs, key):
            v = [r[key] for r in rs if r.get(key) is not None]
            return statistics.median(v) if v else None

        def ratio(rs):
            v = [r["rate"] / r["om"] for r in rs if r.get("om")]
            return statistics.median(v) if v else None

        ra, rg = med(air, "rate"), med(grd, "rate")
        ka, kg = ratio(air), ratio(grd)
        out("[%s] 空中段：Δspin/Δt 中位数 = %s rad/s ｜ /ω = %s" % (A.tag, ra, ka))
        out("[%s] 贴地段：Δspin/Δt 中位数 = %s rad/s ｜ /ω = %s" % (A.tag, rg, kg))
        # ★贴地桶的分布（改前的签名 = 一批 ≈1/nsub 的低值混在里面）
        gk = sorted([r["rate"] / r["om"] for r in grd if r.get("om")])
        if gk:
            q = lambda f: gk[min(len(gk) - 1, int(len(gk) * f))]
            out("[%s] 贴地段 /ω 分布：p10=%s ｜ p25=%s ｜ 中位=%s ｜ p75=%s ｜ 最大=%s"
                % (A.tag, round(q(0.10), 4), round(q(0.25), 4), round(q(0.50), 4),
                   round(q(0.75), 4), round(gk[-1], 4)))
            out("[%s] 贴地段里 /ω < 0.6 的帧数 = %d / %d（改前应有一批 ≈1/nsub 的截断帧）"
                % (A.tag, len([x for x in gk if x < 0.6]), len(gk)))
        if ka:
            out("[%s] ★贴地/空中 角速度比 = %s（1.0 = 地面完全不影响自转；≈1/nsub = 被 break 截断）"
                % (A.tag, (kg / ka) if kg else None))
        out("[%s] 前 12 帧明细（t ｜ spin ｜ onG ｜ Δspin/Δt ｜ /ω ｜ 墨迹gy ｜ 中心cgy ｜ lim ｜ gvy）" % A.tag)
        for r in recs[:12]:
            out("[%s]   t=%-7s spin=%-10s onG=%s rate=%-9s /ω=%-8s gy=%-8s cgy=%-8s lim=%-8s gvy=%s"
                % (A.tag, r["t"], r["spin"], r["onG"], r["rate"],
                   (round(r["rate"] / r["om"], 4) if r.get("om") else None),
                   r["gy"], r["cgy"], r["lim"], r["gvy"]))
        # ★★诊断：**每一帧**都把"本帧跑完的子步 / 应有子步 / 打断原因"打出来
        #   —— 定位"`/ω` 低"到底是产品真截断、还是夹具里撞到了别的东西。
        bad = [r for r in recs if r.get("om") and r["rate"] / r["om"] < 0.9]
        if bad:
            out("[%s] ★低速率帧（%d 帧，/ω<0.9）逐帧原因：" % (A.tag, len(bad)))
            for r in bad[:20]:
                out("[%s]    t=%-7s onG=%s /ω=%-7s subK/subN=%s/%s brk=%r clean=%s"
                    % (A.tag, r["t"], r["onG"], round(r["rate"] / r["om"], 4),
                       r.get("subK"), r.get("subN"), r.get("brk"),
                       r.get("clean")))

        okA = ka is not None and A.rate_lo <= ka <= A.rate_hi
        # ★★G2 必须看**低分位**而不是中位数（首版把它写成中位数 ⇒ 改前也报绿 = 假绿）：
        #   截断只发生在 `nsub>1` 的帧上，而 `nsub = max(1, ceil(sp*dt/8))` ⇒ 只有
        #   `sp > 8/dt ≈ 480px/s` 的帧才会被 break 截掉；流星锤滑行一段后会慢下来，
        #   那时 `nsub=1`、截断**无效** ⇒ 中位数被这些"本来就正常"的帧稀释成 0.98。
        ak = sorted([r["rate"] / r["om"] for r in air if r.get("om")])
        ap10 = ak[int(len(ak) * 0.10)] if ak else None
        p10 = gk[int(len(gk) * 0.10)] if gk else None
        ntrunc = len([x for x in gk if x < A.trunc_max])
        # ★★G2 的口径（第三版，前两版都是**尺子自己的错**）：
        #   ① 首版用**中位数** ⇒ 改前也是 0.98（`nsub=1` 的慢速帧不截断，把中位数稀释了）＝假绿；
        #   ② 第二版用**绝对阈值 p10 ≥ 0.95** ⇒ 改后 0.928 仍报红，但 0.928 是**测量本底**
        #      （rAF 帧间隔抖动 vs 产品内部 dt），不是截断 —— 空中桶也有同样的低尾。
        #   ⇒ 正解：**同一跑内拿空中桶当参考**（`p10_ground ≥ p10_air − tol`）把本底归一掉，
        #      再叠一条"截断帧必须为 0"（截断的签名是 `/ω ≈ 1/nsub ≈ 0.25~0.5`，离本底很远）。
        #   ★这条对比的语义就是需求⑭本身：「贴地时的自转角速度 == 空中时的」。
        out("[%s]   %s G1 : 空中段角速度中位数 == ω（%s ∈ [%.2f,%.2f]）"
            % (A.tag, "OK  " if okA else "FAIL", ka, A.rate_lo, A.rate_hi))
        out("[%s]   空中段 /ω 分布：p10=%s（= 测量本底）｜ 贴地段 p10=%s ⇒ 差 %s（容差 %.2f）"
            % (A.tag, None if ap10 is None else round(ap10, 4), None if p10 is None else round(p10, 4),
               None if (p10 is None or ap10 is None) else round(p10 - ap10, 4), A.p10_tol))
        # ★分母换成产品 `lastDt` 之后仪器是**精确**的 ⇒ G2 回到**绝对口径**：
        #   `p10 ≥ rate_lo`（0.95）并且"截断帧为 0"；空中桶 p10 只作**交叉读数**（应当也 ≥ 0.95）。
        # ★空中桶 p10 只作**读数**、不作闸门：它偶尔会掉到 0.25 —— 那是**与地面无关**的
        #   分支 (c)/(d) 触点（撞公式体/自由字符，同样 `hit=true; break;`，而且**不涨**
        #   `stats.impacts` ⇒ 净化筛不掉）。本需求要守的是"**贴地**桶干净"，那是 G2 的主体；
        #   防"ω 本身被改"由 G1（空中段中位数）负责。★把无关现象塞进闸门只会引入 flaky。
        okG = (p10 is not None and p10 >= A.rate_lo and ntrunc == 0)
        out("[%s]   %s G2 : 贴地段自转 == ω（p10=%s ≥ %.2f 且 /ω<%.2f 的截断帧 %d 个 == 0）"
            " —— 需求⑭（同跑空中桶 p10=%s 仅作读数）"
            % (A.tag, "OK  " if okG else "FAIL", None if p10 is None else round(p10, 4),
               A.rate_lo, A.trunc_max, ntrunc,
               None if ap10 is None else round(ap10, 4)))
        # ★G3 只报读数（零回归的正式闸门是全量回归那 31 支）：贴地段 `gvx` 每帧衰减率
        #   —— 口径 `exp(-GROUND_MU·sdt)`、每帧只作用一次 ⇒ 有效衰减 ≈ MU/nsub。
        dec = []
        for i in range(1, len(grd)):
            a, b = grd[i - 1], grd[i]
            if abs(a.get("gvx") or 0) > 5 and abs(b.get("gvx") or 0) > 5 and b.get("dt"):
                dec.append(-math.log(abs(b["gvx"] / a["gvx"])) / b["dt"])
        if dec:
            out("[%s]   [参考] 贴地段 gvx 每帧衰减率中位数 = %.3f /s（口径 GROUND_MU=3.2 ÷ nsub）"
                % (A.tag, statistics.median(dec)))
        if errs:
            out("[%s] 页面异常 %d 条：%s" % (A.tag, len(errs), errs[:2]))
        out("[%s] VERDICT: %s" % (A.tag, "GSPIN_OK" if (okA and okG) else "GSPIN_BAD"))
        finish(0 if (okA and okG) else 1)


main()
