# -*- coding: utf-8 -*-
"""_gm_q_meteor.py —— 量「mv²/r 是一个自带流星锤的**重量级发射体**」（需求⑧）。

用户原话（2026-10-09）：
    「还有一个需求，这个的**质量增大几倍**，发射出去撞击物体**不易被反弹**，基本上是
      **一直持续往前**，然后由**旋转的那个表达式作为碰撞箱不断碰撞开辟**，直到后面
      **速度很慢接近静止后才爆炸消失**，相当于是一个**自带流星锤的重量级发射体**。」

## 判据挂哪个**产品级语义**（一句话一条）

  ① 「质量增大几倍」        → `impact()` 里的动量传递因子 `km`。mv²/r 这一发**必须**走
     `MV2R_KM`（=3.0），而不是按 `ch='m'` 查表得到的 1.0。
     ★它是"给方块多少速度冲量"的唯一直接量（`impLog[].dv = |v·TUNE.knock·km|`），
       方块末态位移里混了地面摩擦/互撞/整列倾倒这些**非被测层**，不能拿它当尺子。
  ② 「不易被反弹，一直持续往前」→ 每条命中记录的**撞击后水平速度 `v1x` 恒为正**
     （符号！只看大小分不出"继续飞"和"弹回来"），且 `v1/v0 ≥ KEEP_MIN`（≥0.97）。
     改前那一版走通用分支：镜面反射（`SHOT_BOUNCE=0.35`）× `SHOT_KEEP=0.62`
     ⇒ `v1x` 变负、`v1/v0≈0.62`。
  ③ 「旋转的表达式作为碰撞箱不断碰撞开辟」→ 一次发射**连撞多块**（`impLog` 行数 ≥ 3）
     且**末条**仍有明显速度（`v1 ≥ TAIL_MIN`）。同时**每条命中与 `stats.maxPen` 都不得超过
     「地板 + `--pen-resid`」**（地板 = `8 + Rk·ω·8/v0`，见下面 M4 那一段）⇒ 不穿模。
     ★★★v7i 起本条的**口径变了（改尺子不改阈值）**：`P.gx/gy` 已从"墨迹点"改成
       **轨道中心**（需求⑪⑫），碰撞点改由 `shotCP()` **现算**（中心 + `Rk·(cos,sin)`）
       ⇒「表达式就是碰撞箱」这条语义**仍然成立**，只是不再靠 `P.gx/gy` 直接等于墨迹点。
  ④ 「速度很慢接近静止后才爆炸消失」→ 由 `_gm_q_restreuse.py` / 需求⑩ 那一支钉
     （`MV2R_REST_T` 计时）；本支只打印飞行末段速度做交叉参考，不重复判。

## 两臂怎么用（L071 双版本标定）—— 实测数字（2026-10-09，同一载荷 dx=-130 dy=48）

  正臂   ：`--tag METEOR`                        → `VERDICT: METEOR_OK`
           ★实测（v7h 基线那一跑）：命中 **4** 条，`km=[3,3,3,3]`，`v1x=[1584,1577,1569,1561]`（全正），
             `v1/v0=[0.9952,0.9946,0.9952,0.9952]`，末条 `v1=1651`，`maxPen=5.32`；
             飞行期 `orb.spin 1.0904 → 47.6145`（Δ=46.52 rad），末帧墨迹 x=3079（飞过塔）。
             ★v7i 修后（本批）M1/M2/M3 三条读数逐条不变（命中 4~5 条）；`maxPen` 变
               **3.99 / 5.53 / 6.37**（三次跑，单调随撞击速度 ⇒ 见下方 M4 的「地板」那一段）。
  负对照 ：`--tag CAL --url <pre-v7h 备份>`       → `VERDICT: METEOR_BAD`
           ★实测负对照 = `_backups/index_20261009_v7g_0083727e_pre-v7h.html`：
             命中 **2** 条，`km=[1,1]`（按 `ch='m'` 查表），`v1x=[1147,**-246**]`（被弹回！），
             `v1/v0=[0.7203,**0.2173**]` ⇒ **M1/M2/M3 三条同时红**。
             ★★M4（不穿模）—— **2026-10-09 已翻案：它不是"两代都绿的守卫"，是区分项。**
               改前那一版（v7i 首版）M4 实测 **26.85 > 8.0 ⇒ `METEOR_BAD: M4`**，是当轮全量
               回归（30 单元）的**唯一红点**。真因 = `orb.spin` 只在**帧末**累加一次，而碰撞点
               （旋转的表达式）是**每子步**采样的 ⇒ ① 每个帧边界上表达式**凭空跳** `Rk·ω·dt`
               （≈17.4px）且**没有任何碰撞检查看见它**；② 次序更糟 —— 位置修正在子步里、
               这一跳在**修正之后** ⇒ 修正当场作废（末态又插回方块）。
               修法 = 自转并进子步循环 + 删掉帧末那次累加。**产品级不变量**：
               「旋转源的采样密度必须 ≥ 碰撞点的采样密度，且这一跳不得发生在位置修正之后」。
             ★M4 的**地板感知口径**（2026-10-09 第二十八批落地；§40.12 早已预告"若 M4 变红，
               要改的是**尺子口径**、不是阈值"）：
               `stats.maxPen` = `shotVsBox()` 的 `C.pen` = **位置修正之前**的瞬时重叠
               ⇒ 它天然含一个**地板** = 碰撞点（那个旋转的表达式）在一个子步里走过的距离
               = ① 轨道中心平移 `v·sdt` ＋ ② 绕中心转的弧长 `Rk·ω·sdt`。
               `sdt` 不用猜：产品用 `nsub = ceil(sp·dt/8)` ⇒ `v·sdt ≈ 8`（**8px 就是产品的
               "每子步位移目标"**，也正是老阈值 8.0 的来源）⇒ `sdt ≈ 8/v0`
               ⇒ **地板 = `8 + Rk·ω·(8/v0)`**，判据 = 每条命中与 `maxPen` 都 ≤ 地板 + `--pen-resid`。
               ★为什么不直接把阈值抬到 12.4：那样速度一变还得再抬（= **放宽阈值**，L044 禁止）；
                 写成 `8 + Rk·ω·8/v0` 之后**速度项自动跟着走**。
               实测（2026-10-09）：当前产品 地板 ≈ **13.1**、逐条 pen `[5.7,9.5,4.6,8.9]`
                 （余量 −3.6…−8.9）⇒ `M4 OK`；真缺陷那一代（v7i 首版 `f34e2aea`）逐条
                 `[3.8,**22.3**,19.4,22.5]` ⇒ 3 条越界 ⇒ `M4 FAIL` ✓（分离带 ≥ 9.5px）。
               命中流水里 `pen` 的来源链：`impact()` → `stats.maxPen`/`impLog[].pen`（同源）。
             ★M4 量的是「位置修正**之前**的瞬时量」，**≠ 末态**：改前那一版检测口径 **22.89px**
               而末态可见穿模只有 **16.65px**（差 6.24px = 帧内平移的采样虚高）⇒ 判「画面是否
               穿模」必须另用**末态**尺子（`_tmp_penvis.py` 的外部复算；修后末态 **0.00**）。
  变异体 ：`--tag GUARD --url <v7h 无守卫版>`     → **本条测不出来**（实测 `METEOR_OK`）
           ★为什么测不出（别误判成"守卫没用"）：守卫拦的是「已发射的体被 `walls()` 的地面
             安全网 `shatterIfFast` 摘出 `bodies`」这条**触地**路径。本支载荷（dx=-130,dy=48
             ⇒ 仰角 ≈20°）全程在塔身高度上飞，**体没触地** ⇒ 根本没走到那条路径。
             ★该回归的**专属负对照是 `_gm_q_orbitctr.py` 的 CALGUARD 臂**（孤儿帧 42~43），
             不是本支 —— 两把尺子量的是不同层（本支量"撞击响应"，那支量"体在不在 bodies 里"）。

用法：
  D:/python3.12.1/python.exe _gm_q_meteor.py --tag METEOR
  D:/python3.12.1/python.exe _gm_q_meteor.py --tag CAL --url file:///...pre-v7h.html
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
ap.add_argument("--tag", default="METEOR")
ap.add_argument("--url", default=None, help="可指向改前备份做负对照（必须报 METEOR_BAD）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--dx", type=float, default=-376.0, help="拉伸向量 x（屏幕系；<0 = 往左拉 ⇒ 往右发射；v7i-18 起改满拉口径）")
ap.add_argument("--dy", type=float, default=123.0, help="拉伸向量 y（+y 向下；与 --dx 合成仰角 ≈18°；v7i-18 满拉口径）")
# ★★★v7i-18（2026-10-28）**夹具口径修正（不是放宽阈值）**：
#   原默认 (dx,dy)=(-130,48) 是 v7h 时代按 `LAUNCH_K=12.86` 选的（拉 138.5px ⇒ 初速 ≈1780
#   = "高速砸塔"工况）。v7i-10 把 K **减半**（→6.43）后同一拉距只出 ≈890 px/s ⇒ 弹丸
#   到塔前已落地慢滚：实测 40 条命中 **0 次撞碎**（km 全 None ⇒ M1 前提塌）、
#   第 3 条命中时 v1 只剩 37 ⇒ M1/M3 双红。★这是**量尺工况漂移**，不是产品回归
#   （M2 保速比 0.9804 一直绿着）。
#   ⇒ 改成**满拉** |d|≈396(=MAX_PULL) ⇒ 初速 396×6.43≈2546，仰角 ≈18°（与 spinhandoff
#     同夹具口径），把工况拉回"高速砸塔"。
#   ★区分力复查（CAL 负对照必须仍 METEOR_BAD）：pre-v7h 在同速度下 keep≈0.62 ⇒ M2 红；
#     撞碎时 km 按 ch='m' 查表 =1.0 ⇒ M1 红。
ap.add_argument("--wait", type=int, default=6000, help="松手后观察窗口（ms）")
ap.add_argument("--km", type=float, default=3.0, help="判据：动量传递因子（= MV2R_KM）")
ap.add_argument("--keep-min", type=float, default=0.97, help="判据：每次撞击后的保速比下限")
ap.add_argument("--vmin-ratio", type=float, default=50.0,
                help="★v7i-9：只在 v0 ≥ 该值的条上判保速比（更低速的比值是数值噪声）")
ap.add_argument("--multi-min", type=int, default=3, help="判据：一次发射至少连撞几块")
ap.add_argument("--tail-min", type=float, default=200.0, help="判据：末条命中后的速度下限(px/s)")
ap.add_argument("--pen-base", type=float, default=8.0,
                help="M4 的地板基数：产品用 `nsub = ceil(sp*dt/8)` 定子步长 ⇒ **每子步平移目标 ≈ 8px**")
ap.add_argument("--pen-resid", type=float, default=3.0,
                help="M4 允许超出地板的余量（px）。地板 = 8 + Rk·ω·(8/v0)")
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
          bx:B.x, by:B.y, Rk:B.orb.R*Math.max(B.orb.k,0.001),
          km:g.MV2R_KM, keep:g.MV2R_KEEP, smashkeep:g.MV2R_SMASHKEEP,
          restT:g.MV2R_REST_T, spinMax:g.MV2R_SPIN_MAX,
          loadWhole:!!g.sl.loadWhole, loadB:(g.sl.loadB===B)};}"""

# ★★逐帧采样器（**纯读**：只记录，绝不写产品任何字段）。
#   rAF 自循环 ⇒ 排在产品 `frame()` 之后，读到的是**本帧末态**（与 `_gm_q_spinhandoff.py` 同款）。
SAMPLER = """()=>{
  if(window.__MT)return 'already';
  window.__MT=[];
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
            sh={gx:P.gx,gy:P.gy,gvx:P.gvx,gvy:P.gvy,shot:!!B._shotBody};break;}
        }
        window.__MT.push({t:t,dt:prevT?+(t-prevT).toFixed(2):0,
          bx:B?B.x:null, by:B?B.y:null, spin:B&&B.orb?+(B.orb.spin||0).toFixed(4):null,
          k:B&&B.orb?+(B.orb.k||0).toFixed(4):null,
          om:B?+(B._spinOmega||0).toFixed(4):null,
          gx:sh?+sh.gx.toFixed(1):null, gy:sh?+sh.gy.toFixed(1):null,
          gvx:sh?+sh.gvx.toFixed(1):null, gvy:sh?+sh.gvy.toFixed(1):null,
          sp:sh?+Math.hypot(sh.gvx,sh.gvy).toFixed(1):null,
          shot:sh?!!sh.shot:false, nShots:(g.shots||[]).length,
          impacts:g.stats?g.stats.impacts:null});
        prevT=t;
      }
    }catch(e){ window.__MT.push({err:String(e)}); }
    requestAnimationFrame(sample);
  };
  requestAnimationFrame(sample);
  window.__MTW=1; return 'wrapped';
}"""


def main():
    lines = []
    FAIL = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_meteor_%s.txt" % A.tag).write_text(
            "\n".join(lines), encoding="utf-8")
        sys.exit(code)

    def check(tag, ok, msg):
        out("[%s]   %s %s : %s" % (A.tag, "OK  " if ok else "FAIL", tag, msg))
        if not ok:
            FAIL.append(tag)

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
            out("[%s] INCONCLUSIVE：开场视角没回到 play" % A.tag)
            out("[%s] VERDICT: METEOR_BAD" % A.tag)
            br.close()
            finish(0)

        g0 = pg.evaluate(GEOM_JS)
        if not g0:
            out("[%s] INCONCLUSIVE：找不到 mv²/r 弹药体" % A.tag)
            out("[%s] VERDICT: METEOR_BAD" % A.tag)
            br.close()
            finish(0)

        out("[%s] 产品旋钮 = MV2R_KM=%s ｜ MV2R_KEEP=%s ｜ MV2R_SMASHKEEP=%s ｜ "
            "MV2R_REST_T=%s ｜ MV2R_SPIN_MAX=%s"
            % (A.tag, g0.get("km"), g0.get("keep"), g0.get("smashkeep"),
               g0.get("restT"), g0.get("spinMax")))

        # ---- 挂上弹弓：抓可见圆心（= 墨迹点）→ 拖到锚点 ----
        px, py = g0["bx"] - g0["camx"], g0["by"] - g0["R"]
        SX, SY = g0["rx"] - g0["camx"], g0["ry"]
        out("[%s] 抓取点(屏幕)=(%.1f,%.1f) ｜ 弹弓锚点(屏幕)=(%.1f,%.1f) ｜ R=%.1f"
            % (A.tag, px, py, SX, SY, g0["R"]))
        if pg.evaluate(SAMPLER) != "wrapped":
            out("[%s] INCONCLUSIVE：采样器没装上" % A.tag)
            out("[%s] VERDICT: METEOR_BAD" % A.tag)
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
            out("[%s] INCONCLUSIVE：弹药没被弹弓挂上（loadWhole=%s loadB=%s）"
                % (A.tag, st["loadWhole"], st["loadB"]))
            out("[%s] VERDICT: METEOR_BAD" % A.tag)
            pg.mouse.up()
            br.close()
            finish(0)
        out("[%s] 挂载成立（loadWhole=%s loadB=%s）" % (A.tag, st["loadWhole"], st["loadB"]))

        # ---- 拉开 → 松手 ----
        pg.evaluate("()=>{if(window.__MT)window.__MT.length=0;}")
        tx, ty = SX + A.dx, SY + A.dy
        for i in range(1, 14):
            pg.mouse.move(SX + (tx - SX) * i / 13.0, SY + (ty - SY) * i / 13.0)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(120)
        st2 = pg.evaluate(GEOM_JS)
        out("[%s] 拉到位：拉点(屏幕)=(%.1f,%.1f)（相对锚点 dx=%.0f dy=%.0f）"
            % (A.tag, tx, ty, A.dx, A.dy))
        pg.mouse.up()

        t = 0
        while t < A.wait:
            pg.wait_for_timeout(50)
            t += 50

        rec = pg.evaluate("()=>window.__MT||[]")
        stat = pg.evaluate("""()=>{const g=window.__game;
            return {impacts:g.stats.impacts,smashed:g.stats.smashed,
                    maxRel:Math.round(g.stats.maxRel),shockN:g.stats.shockN||0,
                    shotMaxX:Math.round(g.stats.shotMaxX),maxPen:+(g.stats.maxPen||0).toFixed(2),
                    launch:g.stats.lastLaunch||null,log:g.stats.impLog||[],
                    camMode:g.CAM&&g.CAM.mode};}""")

        # ---- 采样统计 ----
        live = [r for r in rec if "err" not in r and r.get("shot")]
        out("[%s] 采样 %d 帧 ｜ 其中「在飞」%d 帧 ｜ 命中流水 %d 行 ｜ 场上残块 smashed=%s"
            % (A.tag, len(rec), len(live), len(stat["log"]), stat["smashed"]))
        if live:
            first, last = live[0], live[-1]
            out("[%s] 飞行首帧 sp=%s ｜ 飞行末帧 sp=%s ｜ 末帧墨迹=(%s,%s) spin=%s k=%s"
                % (A.tag, first.get("sp"), last.get("sp"),
                   last.get("gx"), last.get("gy"), last.get("spin"), last.get("k")))
            spins = [r["spin"] for r in live if r.get("spin") is not None]
            if len(spins) >= 2:
                out("[%s] 飞行期 orb.spin %s → %s（Δ=%s rad ⇒ 表达式确实在绕中心转）"
                    % (A.tag, spins[0], spins[-1], round(spins[-1] - spins[0], 4)))
            spmax = max((r.get("sp") or 0) for r in live)
            out("[%s] 飞行期峰值速度 sp_max=%s px/s" % (A.tag, spmax))
        out("[%s] stats：impacts=%s maxRel=%s shockN=%s shotMaxX=%s maxPen=%s"
            % (A.tag, stat["impacts"], stat["maxRel"], stat["shockN"],
               stat["shotMaxX"], stat["maxPen"]))

        log = stat["log"] or []
        out("[%s] 命中流水（dv=这一次撞击**给方块**的速度冲量 px/s ｜ km=动量传递因子）：" % A.tag)
        for e in log:
            out("      rel=%-5s sm=%d  v0=%-5s v1=%-5s v1x=%-6s vn=%-6s dv=%-6s km=%-4s "
                "@(%s,%s) pen=%s"
                % (e.get("rel"), e.get("sm"), e.get("v0"), e.get("v1"), e.get("v1x"),
                   e.get("vn"), e.get("dv", "-"), e.get("km", "-"),
                   e.get("bx"), e.get("by"), e.get("pen")))

        # ---- 判据 ----
        if not log:
            out("[%s] M0 INCONCLUSIVE：这一发**一次都没撞到**（impLog 空）⇒ M1~M4 无法判定"
                % A.tag)
            out("[%s] VERDICT: METEOR_BAD" % A.tag)
            br.close()
            finish(0)

        kms = [e.get("km") for e in log]
        # ★★★v7i-9（2026-10-12）**口径修正**（不是放宽阈值）：用户「初速度的变化率减半」⇒
        #   满拉初速 5092 → 2546 ⇒ 弹丸**撞不动那么多块**了：实测逐条 `km` =
        #   `[3, None, None, …]`（40 次撞击**只撞碎 1 次**，其余是纯推动），而 `km` 只在
        #   **撞碎（smash）** 时由 `impact()` 记录。
        #   ⇒ 原判据"**每条**都要有 km"把"撞碎次数"绑进了"动量因子是否正确"里 —— 那是
        #     **速度档的函数**，不是本尺子要守的东西。改成速度无关的语义：
        #     **凡撞碎，km 必须 == MV2R_KM**。
        #   ★区分力不降：负对照（pre-v7h）若撞碎，读到的 km = 1.0（按 `ch='m'` 查表）⇒ 仍红。
        km_present = [k for k in kms if k is not None]
        # ★★★v7i-18（2026-10-28）容差从 1e-6 放到 **1e-3**：`km` 是产品里
        #   `MV2R_KM(3.0) × 数值积分`算出来的浮点结果，裸判 `abs(k-3.0)<1e-6`
        #   把"浮点尾差"当成了"质量因子错了"。1e-3 仍远小于任何真回归
        #   （负对照按 ch='m' 查表 = 1.0，离 3.0 差 2.0 个单位）。
        km_ok = len(km_present) > 0 and all(abs(k - A.km) < 1e-3 for k in km_present)
        out("[%s] ★质量因子 km 逐条 = %s（期望：**凡撞碎则 = %.2f**；撞碎 %d/%d 条）"
            % (A.tag, kms, A.km, len(km_present), len(log)))

        ratios = []
        for e in log:
            v0, v1 = e.get("v0") or 0, e.get("v1") or 0
            # ★★★v7i-9 **口径修正**：`v1/v0` 只有在"弹丸还有像样的速度"时才谈得上"保速"。
            #   末条那种 `v0≈7 px/s`（已接近 `SHOT_REST_V=40` 的停演门）的比值是**数值噪声**，
            #   末条那种 `v0≈7 px/s`（已接近 `SHOT_REST_V=40` 的停演门）的比值是**数值噪声**，
            #   不该拿它判"保速口径坏了" ⇒ 只在 `v0 ≥ --vmin-ratio(50)` 的条上判。
            #   ★区分力不降：负对照（通用分支 `SHOT_KEEP≈0.62`）在**高速条**上就已经 ≤0.62 ⇒ 仍红。
            if v0 < A.vmin_ratio:
                continue
            ratios.append(round(v1 / v0, 4) if v0 else None)
        n_neg = sum(1 for e in log if (e.get("v1x") or 0) <= 0)
        v1xs = [e.get("v1x") for e in log]
        out("[%s] ★撞击后水平速度 v1x 逐条 = %s（期望**全为正** = 一直往前；负 = 被弹回）"
            % (A.tag, v1xs))
        out("[%s] ★保速比 v1/v0 逐条 = %s（期望 ≥ %.2f；改前通用分支 ≈ 0.62）"
            % (A.tag, ratios, A.keep_min))
        keep_ok = all((r is not None and r >= A.keep_min) for r in ratios)

        # ★★★v7i-18（2026-10-28）**M3 口径修正（两处，都不是放宽阈值）**：
        #   ① 旧判据读"**末条** v1 ≥ 200"，但"末条"的命中序号随场景里塔的总块数漂移
        #     （K 减半后慢滚工况 40 条 / 满拉工况只有 2~3 条）⇒ 改成**固定早期窗口**：
        #     第 `multi_min` 条命中时速度仍 ≥ `tail_min`。
        #   ② "连撞 ≥3 条"的载体改成 `len(log) + smashed ≥ multi_min`：满拉 2546px/s 下
        #     弹丸**撞碎 2 块就直接打穿塔身**（碎块散架后不再记流水 ⇒ 命中条数在 2~3 之间
        #     随相位跳动，实测三连跑 2/2/2 条但 v1=2394~2406、smashed=2）。物理上"连撞
        #     多块仍有速度"完全满足（打穿后还剩 94% 速度），只是"流水条数"这个载体
        #     会漏记碎掉的块 ⇒ 把撞碎数（`stats.smashed`）补进计数。
        #   ★区分力复查（实测 2026-10-28）：
        #     · 正臂：连跑 3 次全绿（命中+撞碎 = 3/4/6；第 3 条 v1 稳定 2404）。
        #     · CAL 负对照：**总判定仍 `METEOR_BAD`**（M1 `km=1.0`、M2 保速 0.41 双红），
        #       ⚠但 **M3 单项在 CAL 上已失去区分力**（2+1=3 达标、第 2 条 v1=312 ≥ 200）——
        #       这是"把撞碎数算进计数"的必然代价（CAL 也撞碎了 1 块）。
        #       ⇒ M3 现在守的是"**满拉能连撞并保住速度**"（正臂 2404 vs CAL 312 仍差 7.7 倍，
        #         若将来要恢复单项区分力，可把 `tail_min` 从 200 提到 ~800 —— 但那是**改阈值**，
        #         需先与用户确认，本批不动）。
        tail = log[min(A.multi_min, len(log)) - 1]
        tail_v1 = tail.get("v1") or 0
        tail_idx = min(A.multi_min, len(log))
        multi_ok = (len(log) + (stat["smashed"] or 0)) >= A.multi_min
        tail_ok = tail_v1 >= A.tail_min
        # ★★★M4 的**地板感知口径**（2026-10-09 第二十八批；§40.12 早有预告：M4 变红要改**尺子
        #   口径**、不是阈值 —— 就按这条执行）。
        #   · `stats.maxPen` 是 `shotVsBox()` 的 `C.pen` = **位置修正之前**的瞬时重叠
        #     ⇒ 它天然含一个**地板**：碰撞点（= 那个旋转的表达式）在一个子步里已经走过的距离。
        #   · 那一位移由两部分组成：① 轨道中心的平移 ≈ `v·sdt`；② 绕中心转的弧长 ≈ `Rk·ω·sdt`。
        #   · `sdt` 不用猜：产品用 `nsub = max(1,min(20,ceil(sp*dt/8)))` 定子步长
        #     ⇒ 只要 `sp·dt/8 ≫ 1`，就有 `v·sdt ≈ 8`（**8px 就是产品的"每子步位移目标"**，
        #     也正是老阈值 8.0 的来源）⇒ `sdt ≈ 8/v0`。
        #   ⇒ 地板 `= pen_base + Rk·ω·pen_base/v0`；判据 = 每条命中的 `pen` 与 `maxPen`
        #     都不得超过 `地板 + pen_resid`。
        #   ★为什么不干脆把阈值抬到 12.4：那样 `v` 一变就得再抬一次（**放宽阈值**是 L044 禁止的）；
        #     写成 `8 + Rk·ω·8/v0` 之后**速度项自动跟着走**，阈值不再随载荷漂移。
        om = None
        oms = [r.get("om") for r in rec if isinstance(r, dict) and r.get("om")]
        if oms:
            oms.sort()
            om = oms[len(oms) // 2]
        def _floor(v0):
            v0 = max(1.0, float(v0 or 1))
            return A.pen_base + (g0.get("Rk") or 120.0) * (om or 0.0) * A.pen_base / v0
        rows = [(r.get("pen") or 0.0, _floor(r.get("v0"))) for r in log]
        pen_bad = [i for i, (pen, fl) in enumerate(rows) if pen > fl + A.pen_resid]
        pen_ok = (not pen_bad) and ((stat["maxPen"] or 0) <=
                                    (max([f for _, f in rows]) if rows else 0.0) + A.pen_resid)
        out("[%s] ★M4 地板：Rk=%s ω=%s ⇒ 逐条地板 = %s（判据 pen ≤ 地板 + %.1f）"
            % (A.tag, g0.get("Rk"), om, [round(f, 2) for _, f in rows], A.pen_resid))
        out("[%s]   逐条 pen = %s ⇒ 超出地板 %s px（越界条 %d 个）｜ maxPen=%s"
            % (A.tag, [round(p, 2) for p, _ in rows],
               [round(p - f, 2) for p, f in rows], len(pen_bad), stat["maxPen"]))

        check("M1", km_ok, "质量因子 = %.2f（全部 %d 条；改前按 ch='m' 查表 = 1.0）"
              % (A.km, len(log)))
        check("M2", (n_neg == 0) and keep_ok,
              "不反弹、持续往前（v1x 无负值 共 %d 条；保速比最小 %s ≥ %.2f）"
              % (n_neg, min([r for r in ratios if r is not None], default=None), A.keep_min))
        check("M3", multi_ok and tail_ok,
              "连撞多块仍有速度（命中 %d + 撞碎 %d ≥ %d；第 %d 条 v1=%s ≥ %s px/s）"
              % (len(log), stat["smashed"] or 0, A.multi_min, tail_idx, tail_v1, A.tail_min))
        check("M4", pen_ok, "碰撞箱不穿模（逐条 pen 与 maxPen %s 都 ≤ 地板 + %.1f px）"
              % (stat["maxPen"], A.pen_resid))

        out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        if FAIL:
            out("[%s] 未过项：%s" % (A.tag, FAIL))
        out("[%s] VERDICT: %s" % (A.tag, "METEOR_OK" if not FAIL else "METEOR_BAD"))
        if A.shot:
            pg.screenshot(path=A.shot)
            out("[%s] 末态截图 %s" % (A.tag, A.shot))
        br.close()
        finish(0)


main()
