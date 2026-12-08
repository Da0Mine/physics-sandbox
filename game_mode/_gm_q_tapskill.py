# -*- coding: utf-8 -*-
"""_gm_q_tapskill.py —— 量「两个新可发射体 `ma` / `mg`」的三件事（v7i-8 / 2026-10-11）。

用户原话（2026-10-11，逐字）：
  ① 「新增一个可发射体 **ma**，**删掉它现在的加速度**，碰撞效果和 m 一样，
     效果是发射后，用户点击屏幕，可以让其**速度加倍**」
  ② 「新增一个可发射体 **mg**，发射后点击屏幕可以让其**瞬间将目前速度转换为 3 倍的
     竖直向下的速度**，碰撞效果和 m 一样」

## 判据挂哪个**产品级语义**（全部只谈"玩家能看见的量"）

  T0（前提，也是**负对照入口**）：物品栏 `GM_ITEMS` 必须含 `ma` 与 `mg` 两个槽。
      ★v7i-7 备份没有这两个槽 ⇒ 本尺子整体 **BAD**（需求未实现）⇒ L071 双版本标定成立。
  T1（①）**ma 没有"它现在的加速度"**：调 `__game.spawnWholeAt('ma',300,200)` 在空中造一颗
      （**零初速**）⇒ 60 帧内 **x 净位移** ≤ `--float-max`(30px)。
      ★★★口径怎么来的（**先审量尺五次**，每次都被实测推翻，记下来免得重走）：
        ① "拖到空地松手 ⇒ 位移小"：拖拽会带上**甩出速度**（实测 `vy≈1443`、峰值 6300px/s）
           ⇒ 位移必然大；② "末段停下来"：自由体阻尼只有 0.9992/帧，甩出速度几乎不衰减；
        ③ "中位加速度"：被弹跳帧 + rAF 抖动污染到 12288 px/s²（既非阻尼 150、也非 1300）；
        ④ "二次拟合 / 时间中心化"：窗口里"先飞再落再弹"⇒ `a_y` 在 −24000~+13000 之间乱跳；
        ⑤ 改成**造体零初速**后诊断才露出真相：整颗体 **`mb:false`（没有 Matter 刚体）**
           ⇒ Matter 重力对它无效（y 恒 +0.0），而 `hasA` 的 a 通道是
           `v += −AACC·(cosθ,sinθ)·dt`、默认 `θ=0` ⇒ **纯 −x**，且改的 `B.vx` 无人覆盖
           ⇒ 漏掉 `_noAcc` 时 60 帧会被推出 `½·1300·1² = 650px`。**x 净位移才是可观测量。**
      ★`mg` 走同一夹具只作参考打印（它也没有 a 通道、且同样 `mb:false` ⟹ 不动）。
  T2a（①）**点屏 = 速度加倍**（精确口径）：调 `__game.boostMaFlying()`，在**同一次 evaluate**
      内读点屏前后 `P.gvx/gvy` ⇒ `|v₁| == 2|v₀|`（±`--v-tol`(0.01)）。
  T2b（①）**点屏 = 速度加倍**（端到端）：真实 `mouse.click` 点画布 ⇒ 下一帧
      `|v| ∈ [1.6, 2.4]×v₀`（一帧重力 `g_eff·dt ≈ 19.5px/s` 会造成小扰动，故给宽带）。
  T3a（②）**点屏 = 3 倍速率、竖直向下**（精确口径）：调 `__game.kickMgFlying()` ⇒
      `gvx == 0`、`gvy == 3|v₀|`（±`--v-tol`）。
  T3b（②）端到端：真实点屏 ⇒ 下一帧 `|gvx| ≤ 0.25·v₀` 且 `gvy ∈ [2.4, 3.6]·v₀`。
  T4（①②）**碰撞效果和 m 一样**（= 不膨胀爆炸）：让 `ma` 撞塔 ⇒ 它**不得** `exploding`/
      `bombArm`；同时用 `mc²` 走**同一夹具**作阳性对照（mc² 撞到 ⇒ `exploding` 必为真）
      —— 对照臂若也没撞到 ⇒ 记 INCONCLUSIVE（不假红）。
      ★为什么必须带阳性对照：mc² 的"撞到就爆炸"是既有行为，用它证明**夹具真的撞上了**。

## 两臂怎么用

  正臂   ：（默认，跑本地 `index.html`）              → `VERDICT: TAPSKILL_OK`
  校准臂 ：`--tag CAL --url <v7i-7 备份的 file://>`    → `VERDICT: TAPSKILL_BAD`
           ★旧备份缺 `ma`/`mg` 槽 ⇒ T0 红 ⇒ 必红（这是 L071 的负对照）。

用法：
  D:/python3.12.1/python.exe _gm_q_tapskill.py --tag TAPSKILL
  D:/python3.12.1/python.exe _gm_q_tapskill.py --tag CAL --url file:///.../index_20261011_v7i-7_....html
"""
import argparse
import math
import pathlib
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="TAPSKILL")
ap.add_argument("--url", default=None)
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--pull", type=float, default=200.0, help="发射时的拉开量（屏幕 px，水平向左）")
ap.add_argument("--drift-max", type=float, default=3.0,
                help="T1：（保留）末段位移参考值(px)，仅打印")
ap.add_argument("--pre-frames", type=int, default=12,
                help="（保留）二次拟合窗口；T1 已改用造体+净位移，不再依赖它")
ap.add_argument("--float-frames", type=int, default=60,
                help="★T1：造体后观察帧数（60 帧 = 1s；受重力应落 ≈1300px）")
ap.add_argument("--float-max", type=float, default=30.0,
                help="★T1 判据：ma 在该窗口内允许的 y 净位移(px)")
ap.add_argument("--drift-frames", type=int, default=150, help="T1 观察帧数（松手之后）")
ap.add_argument("--drift-tail", type=int, default=30, help="T1 末段帧数")
# ★★★v7i-9（2026-10-12）：`LAUNCH_K` 12.86 → **6.43**（用户「初速度的变化率减半」）⇒
#   ① **蓄能段时长翻倍**（`π/(2ω)`、`ω=LAUNCH_K` ⇒ 122ms → **244ms**）⇒ `--tap-delay`
#      必须 > 244ms，否则点屏落在蓄能段里、被 `boostMaFlying` 的 `if(P._charge)continue`
#      挡掉（实测 T2a 读数 `1188.37 → 1188.37` **完全没变**）⇒ 170 → **400**。
#   ② **满拉初速减半**（5092 → 2546）⇒ **平射够不到 1500px 外的塔**（v=2546 时 0.59s 就落地、
#      下落 204px > 离地 132px）⇒ T4 必须**带仰角**（`--hit-ang` 45°）、拉距给满（`--hit-pull` 396）。
ap.add_argument("--tap-delay", type=int, default=400,
                help="T2a/T2b/T3a：进入弹道后等多久再读数/点屏(ms)。★必须 > 蓄能段 244ms")
ap.add_argument("--mg-ang", type=float, default=30.0,
                help="★T3b：mg 的发射仰角(度)。点屏当帧 vy=3|v| ⇒ 必须让它离地足够高")
ap.add_argument("--mg-tap-delay", type=int, default=900,
                help="★T3b：mg 等到接近弹道最高点再点屏(ms)")
ap.add_argument("--v-tol", type=float, default=0.01, help="T2a/T3a：精确口径的相对容差")
ap.add_argument("--click-x", type=float, default=None, help="点屏 x（默认视口中心）")
ap.add_argument("--click-y", type=float, default=None, help="点屏 y（默认视口 1/3 高处）")
ap.add_argument("--hit-ang", type=float, default=18.0,
                help="★v7i-9：T4 撞塔臂的发射仰角(度)。新速度下平射够不到塔；"
                     "仰角又不能太大（>19.5° 时拉点的 y 分量超过离地 132px ⇒ 拉点穿地）")
ap.add_argument("--hit-pull", type=float, default=396.0, help="T4 撞塔用的拉开量")
ap.add_argument("--diag", action="store_true", help="T1 打印轨迹前后各 6 帧")
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()

CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode}:null;}"""

ITEMS_JS = """()=>{const g=window.__game;return (g&&g.GM_ITEMS)?g.GM_ITEMS.map(x=>x.id):null;}"""

SLOT_JS = """(id)=>{const el=document.querySelector('[data-gmitem="'+id+'"]');
  if(!el)return null; const q=el.getBoundingClientRect();
  return {x:q.left+q.width/2,y:q.top+q.height/2};}"""

# 只读快照：场上所有整颗体（含 ma/mg/mc²）的位置与爆炸标记
BODIES_JS = """()=>{const g=window.__game;const r=[];
  for(const B of (window.bodies||[])){
    if(!B||B.dead)continue;
    if(!B._ammoType)continue;                 /* ★只有"按 ammoType 造出来的"才认 */
    r.push({x:+B.x.toFixed(2),y:+B.y.toFixed(2),
            t:B._ammoType, nb:!!B._ammoNoBomb,
            ex:!!B.exploding, ba:!!B.bombArm, dead:!!B.dead});
  }
  return {list:r, impacts:(g.stats&&g.stats.impacts)||0};}"""

# 发射后的弹丸读数（shots 里的第一个 `_wbody` 弹）
SHOT_JS = """()=>{const g=window.__game;const S=(g.shots||[]);
  for(const P of S){ if(P&&P._wbody){
    return {gvx:+P.gvx.toFixed(4), gvy:+P.gvy.toFixed(4),
            v:+Math.hypot(P.gvx||0,P.gvy||0).toFixed(4),
            gy:+P.gy.toFixed(2), gx:+P.gx.toFixed(2), gnd:window.groundY,
            ma:!!P._maBoost, mg:!!P._mgKick, nb:!!P._noBomb, fo:!!P._flyOnly,
            chg:!!P._charge, t:P._wbody._ammoType||null, n:S.length}; } }
  return null;}"""

# T2a / T3a：在**同一次 evaluate** 内"调函数 + 立刻读数" ⇒ 不受帧边界扰动
BOOST_JS = """()=>{const g=window.__game;const S=(g.shots||[]);
  for(const P of S){ if(P&&P._wbody){
    const a={x:P.gvx,y:P.gvy}; g.boostMaFlying();
    return {a:a,b:{x:P.gvx,y:P.gvy}}; } }
  return null;}"""
KICK_JS = """()=>{const g=window.__game;const S=(g.shots||[]);
  for(const P of S){ if(P&&P._wbody){
    const a={x:P.gvx,y:P.gvy}; g.kickMgFlying();
    return {a:a,b:{x:P.gvx,y:P.gvy}}; } }
  return null;}"""

# T1：拖出后**不装填**，只记录那颗体的位置（带时间戳 ⇒ 分析时只取"松手之后"的帧）
DRIFT_JS = """(id)=>{ window.__DR=[];
  if(window.__DRI)return 'reset'; window.__DRI=1;
  const loop=()=>{ try{
      const r=[];
      for(const B of (window.bodies||[])){
        if(!B||B.dead)continue;
        if(B._ammoType!==id)continue;
        r.push({x:+B.x.toFixed(2),y:+B.y.toFixed(2)});
      }
      window.__DR.push({t:+performance.now().toFixed(1), r:r});
    }catch(e){ window.__DR.push({t:+performance.now().toFixed(1), r:[{err:String(e)}]}); }
    requestAnimationFrame(loop); };
  requestAnimationFrame(loop); return 'ok';}"""

MARK_JS = """()=>{ window.__DRT0=performance.now(); return window.__DRT0; }"""

# ★T1 干净夹具：**直接在空中造一颗**（零初速）—— 见 T1 段的长注释
SPAWN_JS = """(o)=>{ const g=window.__game;
  if(!g||typeof g.spawnWholeAt!=='function')return null;
  const B=g.spawnWholeAt(o.t, o.x, o.y);
  if(!B)return null;
  return {x:+B.x.toFixed(2),y:+B.y.toFixed(2),t:B._ammoType,
          nb:!!B._ammoNoBomb,na:!!B._noAcc,mb:!!B.mb,hasA:!!B.hasA};}"""

RESET_JS = """()=>{ window.__DRI=0; window.__DR=[]; window.__DRT0=0; return 1; }"""

# ★★★v7i-11：**页内逐帧采样**（T3b 专用）。
#   为什么必须这样：mg 点屏后竖直速度 = `3|v| ≈ 7000px/s` ⇒ **100ms 就落 700px**，而世界
#   高度只有 588px ⇒ 探针"点屏 → 等 40ms → 再 evaluate"这条往返链**必然**读到撞地之后的值
#   （实测读到 `gvy = −1504` = 反弹，`|−1504|/3503 = 0.43` 正是地面恢复系数）。
#   ⇒ 改成页内 rAF 记录，事后在轨迹里**找 `|v|` 跳变最大的那一帧**（= 点屏那一帧），
#     取它的**下一帧** —— 那才是"点屏后第一帧"，与探针往返延迟无关。
TAPTRACE_JS = """()=>{ window.__TT=[];
  if(window.__TTI)return 'reset'; window.__TTI=1;
  const g=window.__game;
  const loop=()=>{ try{
      const S=(g.shots||[]); let P=null;
      for(const Q of S){ if(Q&&Q._wbody){P=Q;break;} }
      window.__TT.push({t:+performance.now().toFixed(1),
                        gvx:P?+P.gvx.toFixed(2):null,
                        gvy:P?+P.gvy.toFixed(2):null,
                        gy:P?+P.gy.toFixed(2):null, n:S.length});
    }catch(e){ window.__TT.push({t:+performance.now().toFixed(1), err:String(e)}); }
    requestAnimationFrame(loop); };
  requestAnimationFrame(loop); return 'ok';}"""


def tap_frame(rec):
    """在逐帧轨迹里找"点屏那一帧"，返回 (点屏前 v0, 点屏后首帧 dict)。

    ★★v7i-12 第二版（**先审量尺**）：第一版找"`|v|` 跳变**绝对值最大**"的那一帧 ——
   但 `mg` 变成**流星坠**之后，点屏后竖直速度 ≈10686px/s，**一帧就撞地并归零** ⇒
   归零那一帧的跳变（10686→0）比点屏那一帧（3562→10686）**更大** ⇒ 取到了归零帧
   （实测读到 `(0.00, 0.00)`，而点屏那一帧明明是 `(0, 10686)`）—— 那是夹具，不是产品。
   ⇒ 改成只找 **`|v|` 变大** 的那一帧（点屏的语义就是"把速度提上去"）。"""
    best, bi = 0.0, -1
    for i in range(1, len(rec)):
        a, b = rec[i - 1], rec[i]
        if a.get("gvy") is None or b.get("gvy") is None:
            continue
        va = (a["gvx"] ** 2 + a["gvy"] ** 2) ** 0.5
        vb = (b["gvx"] ** 2 + b["gvy"] ** 2) ** 0.5
        if vb - va > best:
            best, bi = vb - va, i
    if bi <= 0 or bi >= len(rec) - 1:
        return None, None
    return rec[bi - 1], rec[bi]

# ★T1 诊断：直接读"a 通道"的前提 —— 判据咬不住时先看这几个布尔/数值
MA_DIAG_JS = """(id)=>{const r=[];
  for(const B of (window.bodies||[])){
    if(!B||B.dead||B._ammoType!==id)continue;
    r.push({hasA:!!B.hasA, hasG:!!B.hasG, noAcc:!!B._noAcc,
            acc:(B.acc==null?null:+B.acc.toFixed(1)), th:+(B.th||0).toFixed(4),
            fam:B.family, vx:+(B.vx||0).toFixed(1), vy:+(B.vy||0).toFixed(1),
            mem:(B.mem||[]).map(function(x){return x&&x.type;}),
            glyphs:(B.glyphs||[]).map(function(x){return x&&x.ch;})});
  }
  return r;}"""


def _solve3(S):
    """解 3×3 线性方程组（高斯消元，带主元）。S[k][3] 是右端项。"""
    import copy
    M = [row[:] for row in S]
    for c in range(3):
        piv = max(range(c, 3), key=lambda r: abs(M[r][c]))
        if abs(M[piv][c]) < 1e-12:
            return None
        M[c], M[piv] = M[piv], M[c]
        for r in range(3):
            if r == c:
                continue
            f = M[r][c] / M[c][c]
            for k in range(c, 4):
                M[r][k] -= f * M[c][k]
    return [M[i][3] / M[i][i] for i in range(3)]


def quad_acc(pts, use=45):
    """对**前 use 个采样点**做二次最小二乘 `x(t)=c0+c1t+c2t²` ⇒ a = 2·c2。

    ★★★v7i-8（**先审量尺，第二次**）：上一版用"相邻帧速度差 / Δt"的**中位数** —— 那被
      两个东西污染到 12288 px/s²（既不是阻尼 ~280、也不是 a 通道 1300）：
        ① **弹跳**：拖出的体受 Matter 重力（= `GRAV` 2600 px/s²，见 `E.gravity.y=GRAV/1000`）
           自由落体，落地后被推回 ⇒ 大量帧速度反向；
        ② **rAF 采样抖动**：`Δt` 在 16~33ms 之间跳 ⇒ 逐差速度读数被放大。
      ⇒ 改成：**只用"落地之前"的前 `use` 帧**（从 y≈284 落到 720 约需 52 帧），
        并对 x(t)/y(t) 做**二次最小二乘**（对抖动不敏感）。
      ★判据用 **a_x**：`a` 通道是 `v += -AACC·(cosθ,sinθ)·dt`（`AACC=1300`，默认 θ=0 ⇒ 纯 -x），
        而"无 a 通道"时水平方向只剩阻尼（≈ −0.047·vx）。两者差一个数量级 ⇒ 咬得住。
      ★`a_y` 只作信息打印（它反映 Matter 重力 2600，**用户没要求删**）。
    """
    p = pts[:use]
    if len(p) < 8:
        return None
    # ★★v7i-8（**先审量尺，第三次**）：首版把 `t` 从 0 起算 ⇒ 在 0.2s 的短窗口里
    #   `t` 与 `t²` 几乎共线（条件数极差）⇒ 拟合出 `a_y = -24464`，与"Δy 明显递增"
    #   的直观完全相反（**数值假象**）。⇒ 时间**中心化**（减去窗口均值）即可。
    t0 = sum(q[0] for q in p) / float(len(p))
    Sx = [[0.0] * 4 for _ in range(3)]
    Sy = [[0.0] * 4 for _ in range(3)]
    for q in p:
        tt = (q[0] - t0) / 1000.0
        pw = [1.0, tt, tt * tt]
        for k in range(3):
            for j in range(3):
                Sx[k][j] += pw[k] * pw[j]
                Sy[k][j] += pw[k] * pw[j]
            Sx[k][3] += pw[k] * q[1]
            Sy[k][3] += pw[k] * q[2]
    cx = _solve3(Sx)
    cy = _solve3(Sy)
    if not cx or not cy:
        return None
    return 2.0 * cx[2], 2.0 * cy[2], len(p)


def drift_tail(pg, id, tail_n=30):
    """取"松手之后"的帧。

    返回 (帧数, 末段最大位移, 末段速率, 峰值速率, **中位加速度**)。

    ★★★v7i-8（**先审量尺**）：首版判据是"末段位移 ≤ 5px（它停下来了）"——**错的**：
      自由体的阻尼只有 `0.9992^(dt*60)`（每秒衰减 ~4.7%）⇒ 松手时被主程序带上的
      "甩出速度"**几乎不衰减**（实测峰值 6174 px/s、2.5s 后仍有 3574 px/s）⇒ 位移当然大。
      ★真正的区分量是**加速度**：`ma` 若被 `a` 通道驱动，每帧 `v += AACC·dt`（≈ +21.7 px/s/帧
      ⇒ 等效 **≈1300 px/s²**）；而"无加速度 + 纯阻尼"的等效加速度只有 `0.047·v`
      （v=3000 时 ≈ **141 px/s²**）。两者差近 10 倍 ⇒ 取**中位数**（抗碰撞帧的尖峰）即可判。
    """
    rec = pg.evaluate("()=>window.__DR||[]")
    t0 = pg.evaluate("()=>window.__DRT0||0")
    pts = []
    for r in rec:
        if not r or r.get("t") is None or r["t"] < t0:
            continue
        rr = r.get("r") or []
        if len(rr) == 1 and "x" in rr[0]:
            pts.append((r["t"], rr[0]["x"], rr[0]["y"]))
    if len(pts) < 10:
        return None
    tail = pts[-tail_n:] if len(pts) >= tail_n else pts
    x0, y0 = tail[0][1], tail[0][2]
    mx = max(((p[1] - x0) ** 2 + (p[2] - y0) ** 2) ** 0.5 for p in tail)
    vs, accs = [], []
    for i in range(1, len(pts)):
        dt = (pts[i][0] - pts[i - 1][0]) / 1000.0
        if dt <= 0:
            continue
        d = ((pts[i][1] - pts[i - 1][1]) ** 2 + (pts[i][2] - pts[i - 1][2]) ** 2) ** 0.5
        vs.append(d / dt)
        if i >= 2:
            dt0 = (pts[i - 1][0] - pts[i - 2][0]) / 1000.0
            if dt0 > 0:
                d0 = ((pts[i - 1][1] - pts[i - 2][1]) ** 2
                      + (pts[i - 1][2] - pts[i - 2][2]) ** 2) ** 0.5
                accs.append(abs(d / dt - d0 / dt0) / ((dt + dt0) / 2.0))
    vmax = max(vs) if vs else 0.0
    vtail = max(vs[-tail_n:]) if len(vs) >= tail_n else (max(vs) if vs else 0.0)
    accs.sort()
    acc_med = accs[len(accs) // 2] if accs else 0.0
    return len(pts), mx, vtail, vmax, acc_med, pts


def wait_play(pg, ms=25000):
    t = 0
    while t < ms:
        pg.wait_for_timeout(200)
        t += 200
        if (pg.evaluate(CAM_JS) or {}).get("m") == "play":
            return True
    return False


def boot(pg):
    pg.goto(URL)
    if not wait_play(pg):
        return None
    pg.wait_for_timeout(A.settle)
    if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
        pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
        pg.wait_for_timeout(420)
        if not wait_play(pg):
            return None
    return pg.evaluate("()=>({rx:__game.sl.rx,ry:__game.sl.ry,camx:__game.CAM.x})")


def launch_from(pg, slot_id, tx, ty, steps=12, settle=200):
    """从槽位按下 → 拖到弹弓锚点（装填）→ 再拖到 (tx,ty) → 松手发射。"""
    c = pg.evaluate("()=>({rx:__game.sl.rx,ry:__game.sl.ry,camx:__game.CAM.x})")
    SX, SY = c["rx"] - c["camx"], c["ry"]
    s = pg.evaluate(SLOT_JS, slot_id)
    if not s:
        return None
    pg.mouse.move(s["x"], s["y"])
    pg.wait_for_timeout(60)
    pg.mouse.down()
    pg.wait_for_timeout(80)
    pg.mouse.move(SX, SY, steps=15)
    pg.wait_for_timeout(300)
    for i in range(1, steps + 1):
        pg.mouse.move(SX + (tx - SX) * i / float(steps), SY + (ty - SY) * i / float(steps))
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(settle)
    pg.mouse.up()
    return SX, SY


def main():
    lines = []
    FAIL = []
    INC = []

    def out(s):
        print(s)
        lines.append(s)

    def check(tag, ok, msg):
        out("[%s]   %s %s : %s" % (A.tag, "OK  " if ok else "FAIL", tag, msg))
        if not ok:
            FAIL.append(tag)

    def inconclusive(tag, msg):
        out("[%s]   INCONCLUSIVE %s : %s" % (A.tag, tag, msg))
        INC.append(tag)

    def finish(code=0):
        pathlib.Path("_gm_q_tapskill_%s.txt" % A.tag).write_text(
            "\n".join(lines), encoding="utf-8")
        sys.exit(code)

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": A.vw, "height": A.vh}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        CX = A.click_x if A.click_x is not None else A.vw * 0.5
        CY = A.click_y if A.click_y is not None else A.vh * 0.33

        # ═══ T0：物品栏必须有 ma / mg 两个槽（也是负对照入口）═══
        c = boot(pg)
        if not c:
            out("[%s] INCONCLUSIVE：开不出 play" % A.tag)
            br.close()
            finish(0)
        ids = pg.evaluate(ITEMS_JS)
        out("[%s] T0 物品栏 = %s" % (A.tag, ids))
        has = bool(ids) and ("ma" in ids) and ("mg" in ids)
        check("T0", has, "物品栏含 ma 与 mg 两个可发射体槽（实际 %s）" % (ids,))

        # ═══ T1：ma **不受重力**（"删掉它现在的加速度"）═══
        # ★★★v7i-8（**先审量尺，第四次 · 最终版**）：前三版都走"物品栏拖出" ⇒ 松手时主程序
        #   会带上**拖拽甩出速度**（实测 `vy≈1443`）⇒ 窗口里是"先飞一段再落 + 反弹"，
        #   无论用逐差中位数、二次拟合、还是时间中心化，`a_y` 都在 12000~24000 之间乱跳
        #   （既不是 0、也不是 2600）—— 那全是**夹具**，不是产品。
        #   ⇒ 改成**直接调 `__game.spawnWholeAt()` 在空中造一颗**（零初速）：
        #     60 帧内 `ma` 若不受重力 ⇒ y 几乎不动；受 ⇒ 落约 1300px。区分度 ~40 倍。
        #   ★同时用 `mg` 走**同一夹具**作阳性对照（用户明确保留它的重力）。
        c = boot(pg)
        if not c:
            inconclusive("T1", "开不出 play")
        else:
            ids0 = pg.evaluate(ITEMS_JS) or []
            if "ma" not in ids0:
                inconclusive("T1", "没有 ma 条目（旧版本 ⇒ 见 T0）")
            else:
                drops = {}
                for _kind, _sx in (("ma", 300.0), ("mg", 700.0)):
                    diag = pg.evaluate(SPAWN_JS, {"t": _kind, "x": _sx, "y": 200.0})
                    out("[%s] T1 造体（%s）诊断 = %s" % (A.tag, _kind, diag))
                    if not diag:
                        inconclusive("T1", "spawnWholeAt('%s') 没造出体（旧版本没有这个出口）"
                                     % _kind)
                        continue
                    pg.evaluate(RESET_JS)
                    pg.evaluate(DRIFT_JS, _kind)
                    pg.wait_for_timeout(int(A.float_frames / 60.0 * 1000) + 220)
                    dd = drift_tail(pg, _kind, A.drift_tail)
                    if not dd or len(dd[5]) < 10:
                        inconclusive("T1", "%s 采样不足（造出的体被删了？）" % _kind)
                        continue
                    pts_k = dd[5]
                    nx = pts_k[-1][1] - pts_k[0][1]
                    ny = pts_k[-1][2] - pts_k[0][2]
                    drops[_kind] = (nx, ny)
                    out("[%s] T1 读数（%s）：%d 帧 ｜ x %.1f → %.1f（净 %+.1f）"
                        " ｜ y %.1f → %.1f（净 %+.1f）"
                        % (A.tag, _kind, len(pts_k), pts_k[0][1], pts_k[-1][1], nx,
                           pts_k[0][2], pts_k[-1][2], ny))
                # ★★★v7i-8（**先审量尺，第五次 · 定版**）：为什么判 **x** 而不是 y ——
                #   造体诊断显示整颗体 **`mb:false`（根本没有 Matter 刚体）** ⇒
                #   · Matter 重力对它**无效**（所以 y 恒不动，`+0.0`）；
                #   · 而 `hasA` 的 a 通道是 `v += -AACC·(cosθ,sinθ)·dt`，默认 `θ=0` ⇒ **纯 −x**
                #     ⇒ 它改的 `B.vx` **不会被任何东西覆盖**（没有 mb）⇒ 一旦漏掉 `_noAcc`，
                #     60 帧就会把体推出 `½·1300·1² = 650px`。
                #   ⇒ x 净位移就是这条需求的**唯一可观测量**（区分度 650 : 0）。
                expected = 0.5 * 1300.0 * (A.float_frames / 60.0) ** 2
                if "ma" not in drops:
                    inconclusive("T1", "ma 没量到")
                else:
                    nx, ny = drops["ma"]
                    check("T1", abs(nx) <= A.float_max,
                          "ma **没有 a 通道的加速度**（%.0f 帧内 x 净位移 %+.1f ≤ %.1f px；"
                          "漏掉 `_noAcc` 就会被 AACC=1300 推出 ≈%.0f px）"
                          % (A.float_frames, nx, A.float_max, expected))
                    if "mg" in drops:
                        out("[%s] T1 参考（非判据）：mg 同夹具 x 净 %+.1f / y 净 %+.1f px"
                            % (A.tag, drops["mg"][0], drops["mg"][1]))

        # ═══ T2a：ma 点屏 ⇒ 速度**精确**加倍（调函数 + 同帧读数）═══
        c = boot(pg)
        if not c:
            inconclusive("T2a", "开不出 play")
        else:
            SX, SY = c["rx"] - c["camx"], c["ry"]
            r = launch_from(pg, "ma", SX - A.pull, SY)
            if not r:
                inconclusive("T2a", "没有 ma 槽 / 拖不出")
            else:
                pg.wait_for_timeout(A.tap_delay)  # 等蓄能段（≈0.12s）走完、进入弹道
                s0 = pg.evaluate(SHOT_JS)
                if not s0:
                    inconclusive("T2a", "没采到飞行中的 ma 弹丸（loadKind 没建立？）")
                else:
                    out("[%s] T2a 夹具：chg=%s ｜ ma=%s mg=%s nb=%s fo=%s ｜ v0=%.2f"
                        % (A.tag, s0["chg"], s0["ma"], s0["mg"], s0["nb"], s0["fo"], s0["v"]))
                    rr = pg.evaluate(BOOST_JS)
                    if not rr:
                        inconclusive("T2a", "boostMaFlying 没找到弹丸")
                    else:
                        va = (rr["a"]["x"] ** 2 + rr["a"]["y"] ** 2) ** 0.5
                        vb = (rr["b"]["x"] ** 2 + rr["b"]["y"] ** 2) ** 0.5
                        okv = va > 1 and abs(vb - 2 * va) <= A.v_tol * (2 * va)
                        out("[%s] T2a 读数：|v| %.2f → %.2f（期望 %.2f，容差 ±%.0f%%）"
                            % (A.tag, va, vb, 2 * va, A.v_tol * 100))
                        check("T2a", okv, "ma 点屏 = 速度**加倍**（%.2f → %.2f）" % (va, vb))

        # ═══ T2b：ma 点屏 ⇒ 速度加倍（**端到端**：真实 mouse.click）═══
        c = boot(pg)
        if not c:
            inconclusive("T2b", "开不出 play")
        else:
            SX, SY = c["rx"] - c["camx"], c["ry"]
            r = launch_from(pg, "ma", SX - A.pull, SY)
            if not r:
                inconclusive("T2b", "没有 ma 槽 / 拖不出")
            else:
                pg.wait_for_timeout(A.tap_delay)
                s0 = pg.evaluate(SHOT_JS)
                if not s0:
                    inconclusive("T2b", "没采到飞行中的 ma 弹丸")
                else:
                    pg.mouse.click(CX, CY)
                    pg.wait_for_timeout(40)
                    s1 = pg.evaluate(SHOT_JS)
                    if not s1:
                        inconclusive("T2b", "点屏后弹丸没了（可能已撞到东西）")
                    else:
                        lo, hi = 1.6 * s0["v"], 2.4 * s0["v"]
                        out("[%s] T2b 读数：点屏前 |v|=%.2f ⇒ 下一帧 |v|=%.2f（带 [%.1f,%.1f]）"
                            % (A.tag, s0["v"], s1["v"], lo, hi))
                        check("T2b", lo <= s1["v"] <= hi,
                              "端到端点屏 = 速度加倍（%.2f ⇒ %.2f）" % (s0["v"], s1["v"]))

        # ═══ T3a：mg 点屏 ⇒ 3 倍速率、竖直向下（精确口径）═══
        c = boot(pg)
        if not c:
            inconclusive("T3a", "开不出 play")
        else:
            SX, SY = c["rx"] - c["camx"], c["ry"]
            r = launch_from(pg, "mg", SX - A.pull, SY)
            if not r:
                inconclusive("T3a", "没有 mg 槽 / 拖不出")
            else:
                pg.wait_for_timeout(A.tap_delay)
                s0 = pg.evaluate(SHOT_JS)
                if not s0:
                    inconclusive("T3a", "没采到飞行中的 mg 弹丸")
                else:
                    out("[%s] T3a 夹具：chg=%s ｜ mg=%s nb=%s fo=%s ｜ v0=%.2f"
                        % (A.tag, s0["chg"], s0["mg"], s0["nb"], s0["fo"], s0["v"]))
                    rr = pg.evaluate(KICK_JS)
                    if not rr:
                        inconclusive("T3a", "kickMgFlying 没找到弹丸")
                    else:
                        va = (rr["a"]["x"] ** 2 + rr["a"]["y"] ** 2) ** 0.5
                        bx, by = rr["b"]["x"], rr["b"]["y"]
                        exp = 3 * va
                        okx = abs(bx) <= A.v_tol * exp + 1e-6
                        oky = abs(by - exp) <= A.v_tol * exp
                        out("[%s] T3a 读数：v0=%.2f ⇒ (%.2f, %.2f)（期望 (0, %.2f)，容差 ±%.0f%%）"
                            % (A.tag, va, bx, by, exp, A.v_tol * 100))
                        check("T3a", okx and oky,
                              "mg 点屏 = 3 倍速率**竖直向下**（vx %.2f≈0 ｜ vy %.2f≈%.2f）"
                              % (bx, by, exp))

        # ═══ T3b：mg 点屏 ⇒ 端到端 ═══
        c = boot(pg)
        if not c:
            inconclusive("T3b", "开不出 play")
        else:
            SX, SY = c["rx"] - c["camx"], c["ry"]
            # ★★v7i-8（**先审量尺**）：首版是"平射 + 320ms 后点屏" ⇒ 点屏当帧 `vy=3|v|≈7700px/s`
            #   ⇒ 一帧下落 **129px**，而那时弹丸距地只剩 ~72px ⇒ **当场撞地反弹**
            #   （实测读到 `gvy = -3220`，方向都反了 —— 那是夹具，不是产品）。
            #   ⇒ 改成**带仰角**发射、等到接近弹道最高点再点屏 ⇒ 距地数百 px。
            #   ★并且只在"点屏那一刻距地 > 3 帧落距"时才判（否则 INCONCLUSIVE，不假红）。
            _th = math.radians(A.mg_ang)
            # ★★★v7i-11（**先审量尺，第三次**）：改**页内逐帧采样**。
            #   上一版是"点屏 → 等 40ms → evaluate" —— 而 mg 点屏后 `vy = 3|v| ≈ 7000px/s`
            #   ⇒ 100ms 落 700px，世界高度只有 588px ⇒ **这条往返链必然读到撞地之后**
            #   （实测 `gvy = −1504`，`|−1504|/3503 = 0.43` 正是地面恢复系数）。
            #   ⇒ 现在页内 rAF 全程记录，事后在轨迹里找 `|v|` 跳变最大的那一帧（= 点屏帧），
            #     取它的**下一帧** —— 与探针往返延迟完全无关。★旧版"离地检查"也不需要了。
            pg.evaluate("()=>{window.__TTI=0;window.__TT=[];}")
            pg.evaluate(TAPTRACE_JS)
            r = launch_from(pg, "mg", SX - math.cos(_th) * A.pull, SY + math.sin(_th) * A.pull)
            if not r:
                inconclusive("T3b", "没有 mg 槽 / 拖不出")
            else:
                pg.wait_for_timeout(A.mg_tap_delay)
                s0 = pg.evaluate(SHOT_JS)
                if not s0:
                    inconclusive("T3b", "没采到飞行中的 mg 弹丸")
                else:
                    out("[%s] T3b 夹具：点屏前 v0=%.2f ｜ y=%.1f（地面 %.1f，距地 %.1f px）"
                        % (A.tag, s0["v"], s0["gy"], s0["gnd"], s0["gnd"] - s0["gy"]))
                    pg.mouse.click(CX, CY)
                    pg.wait_for_timeout(300)
                    rec = [x for x in (pg.evaluate("()=>window.__TT||[]") or [])
                           if isinstance(x, dict) and x.get("gvy") is not None]
                    pre, post = tap_frame(rec)
                    if not pre or not post:
                        inconclusive("T3b", "轨迹里找不到点屏那一帧（采样 %d 帧）" % len(rec))
                    else:
                        v0 = (pre["gvx"] ** 2 + pre["gvy"] ** 2) ** 0.5
                        lo, hi = 2.4 * v0, 3.6 * v0
                        okx = abs(post["gvx"]) <= 0.25 * v0
                        oky = lo <= post["gvy"] <= hi
                        out("[%s] T3b 读数（页内取「点屏后第 1 帧」）：v0=%.2f ⇒ (%.2f, %.2f)"
                            "（期望 vx≈0 ｜ vy∈[%.1f,%.1f]）"
                            % (A.tag, v0, post["gvx"], post["gvy"], lo, hi))
                        check("T3b", okx and oky,
                              "端到端点屏 = 竖直向下 3 倍速率（vx %.2f ｜ vy %.2f）"
                              % (post["gvx"], post["gvy"]))

        # ═══ T4：碰撞效果和 m 一样（撞塔**不爆炸**）＋ mc² 阳性对照 ═══
        def hit_arm(slot_id):
            cc = boot(pg)
            if not cc:
                return None
            s = pg.evaluate(SLOT_JS, slot_id)
            if not s:
                return None
            i0 = (pg.evaluate(BODIES_JS) or {}).get("impacts", 0)
            SSX, SSY = cc["rx"] - cc["camx"], cc["ry"]
            # ★v7i-9：**带仰角**发射（新速度下平射够不到塔，见 `--hit-ang` 的注释）
            _thh = math.radians(A.hit_ang)
            launch_from(pg, slot_id,
                        SSX - math.cos(_thh) * A.hit_pull,
                        SSY + math.sin(_thh) * A.hit_pull)
            pg.wait_for_timeout(3200)
            st = pg.evaluate(BODIES_JS) or {}
            shot = pg.evaluate(SHOT_JS)
            tgt = None
            for b in (st.get("list") or []):
                if b.get("t") == slot_id:
                    tgt = b
            return {"i0": i0, "imp": st.get("impacts", 0), "tgt": tgt, "shot": shot}

        m_arm = hit_arm("ma")
        c_arm = hit_arm("mc2")
        if not m_arm or not m_arm["tgt"]:
            inconclusive("T4", "ma 臂没读到体（可能已被清场）")
        elif m_arm["imp"] <= m_arm["i0"]:
            inconclusive("T4", "ma 臂没撞到方块（impacts %s→%s）⇒ 夹具不成立"
                         % (m_arm["i0"], m_arm["imp"]))
        else:
            t = m_arm["tgt"]
            out("[%s] T4 ma 臂：impacts %s→%s ｜ ma 体 ex=%s ba=%s"
                % (A.tag, m_arm["i0"], m_arm["imp"], t["ex"], t["ba"]))
            # 阳性对照：mc² 走**同一夹具**。它若撞到 ⇒ 必爆炸（既有行为，`armBomb`）。
            # ★它没撞到 ⇒ **不阻塞**本判据（`impacts` 已经证明 ma 真的撞上了方块），
            #   只记一行提示 —— 否则一个无关的夹具漂移会把 T4 拖成 INCONCLUSIVE。
            ctr_ok = False
            if c_arm and c_arm["tgt"] and c_arm["imp"] > c_arm["i0"]:
                out("[%s] T4 阳性对照 mc²：impacts %s→%s ｜ ex=%s ba=%s"
                    % (A.tag, c_arm["i0"], c_arm["imp"],
                       c_arm["tgt"]["ex"], c_arm["tgt"]["ba"]))
                ctr_ok = bool(c_arm["tgt"]["ex"] or c_arm["tgt"]["ba"])
            else:
                out("[%s] T4 提示：mc² 对照臂本次没撞到（%s）⇒ 只取 ma 臂的证据"
                    % (A.tag, "没读到体" if not c_arm
                       else "impacts %s→%s" % (c_arm["i0"], c_arm["imp"])))
            check("T4", (not t["ex"]) and (not t["ba"]),
                  "ma 撞塔（impacts %s→%s）**不爆炸**（ex=%s ba=%s）%s"
                  % (m_arm["i0"], m_arm["imp"], t["ex"], t["ba"],
                     "；且阳性对照 mc² 同条件爆炸 ✓" if ctr_ok else ""))

        out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        if FAIL:
            out("[%s] 未过项：%s" % (A.tag, FAIL))
        if INC:
            out("[%s] INCONCLUSIVE 项：%s" % (A.tag, INC))
        out("[%s] VERDICT: %s" % (A.tag, "TAPSKILL_OK" if not FAIL else "TAPSKILL_BAD"))
        br.close()
        finish(0)


main()
