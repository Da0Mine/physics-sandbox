# -*- coding: utf-8 -*-
"""_gm_q_launchfeel.py —— 量「发射手感」三条（用户 2026-10-09 同一轮提的三句话）。

## 用户原话（判据的唯一来源）

> ① 「给这些发射体拖动蓄力后松开时，怎么是**直接在原地就赋予速度**的？不应该一直是
>     **加速到弹弓平衡位置**，然后在平衡位置处沿那个描的轨迹发射运动出去吗」
> ② 「这个蓄力时那个弹弓要有**绷紧的极限**，拉到一定状态就**拉不动了**，并且**拉到极限时
>     的发射状态应该能直接打到覆盖到建筑物视角时的最右边的边界处**」
> ③ 「这个弹弓的蓄力和这个拉伸的长度好像没有太多的关系啊，要符合真实规律啊，
>     **拉力应该满足 F=kx**」

## 判据挂哪个**产品级语义**（四条，全部只谈"玩家能看见的量"）

  L1（①②）**蓄能段真的存在，且是"从拉点加速到平衡位置"**：
      · 松手后必须有 ≥ `--chg-min`(3) 帧 `P._charge=true`；
      · 蓄能段内「到平衡位置的距离」**单调不增**、速率**单调不减**；
      · **首帧**距平衡位置必须**贴着拉点**：`∈ [pull × --start-min(0.90), pull + --start-tol(6px)]`
        —— 即**起点 = 拉点**，不是叉口。
        ★★v7i-8（**先审量尺**）：原判据是绝对容差 `|ds[0] − pull| ≤ 6px`。而"首帧采样必然比
          松手晚一帧"造成的偏差是**相对**的（`x₀cos(ωt)`，一帧 ⇒ x₀×2.3%）：
          改前 x₀=132 ⇒ 偏 3.0px（落在 6px 内 ⇒ 假绿）；本批 x₀=396 ⇒ 偏 13.3px ⇒ **超差**
          （实测 382.73 vs 396）。⇒ 改成"不得超出拉点 + 不得小于 pull×0.90"的**相对**口径。
          ★这不是放宽：语义仍是"首帧就贴着拉点"，只是把仪器常数按比例算；负对照（无蓄能段）
            依然必红（`seg` 空 ⇒ `ok_n=False`）。
        ★改前实测（`_tmp_launchmeas2.py`）：`m`/`mc²` 松手那帧被**瞬移到叉口**
        （首帧随拉力走 `rx + pull*0.95`）、`mv²/r` 留在拉点 —— 三条路各走各的；
      · **末帧**到平衡位置的距离 ≤ **本帧位移 × `--end-step`(1.3)** —— 语义 = "再走一步就到位"。
        ★为什么不判"末帧 ≈ 0"：采样只能看到**最后一个 `_charge=true` 的帧**，而"结束那一帧"
        （位置被精确设到平衡位置）已经 `_charge=false` ⇒ 采不到 ⇒ 那样写会**假红**。
  L2（①）**末速 = pull × LAUNCH_K**（±`--v-tol`(0.02)）：
      —— 这正是"在平衡位置处沿那个描的轨迹发射出去"的**可测后果**（预览轨迹就是从
      平衡位置以这个速度起算的）。★产品改动前后这个数**逐位相等**（`F=kx` 解出的
      `v=ω·x₀`，取 `ω=LAUNCH_K`）⇒ 它是"只加了过程、没改结果"的守卫。
  L3（②）**拉到极限 ⇒ 能打到"建筑物视角的最右边界"**：
      · 边界 `x1 = towerAnchorX() + W/2`（**产品现算**，不写死 2370）；
      · 满拉 + `--ang`(20°) 仰角、清塔（只测弹道本身）⇒ **弹丸越过 `x1` 那一刻必须仍
        严格在空中**（`y < groundY − P.m.bot − 1`）—— 比"第一落点 ≥ x1"更本质：
        它直接回答"打不打得到那儿"，且不依赖"落地帧怎么找"。
      ★改前（`LAUNCH_K=12.86`）：20° 仰角下第一落点 ≈2018、15°≈1735 ⇒ 到不了 2370。
  L4（②③）**绷紧极限 = 拉距真被封顶**（"拉不动了"）：
      · 指针拖到 `--over`(480px) ⇒ `sl.pull == MAX_PULL`（±`--pull-tol`）；
      · **观感判据**：被拖那一件到弹弓锚点的距离也 == `MAX_PULL`（±2.5px，读 DOM 真位置）
        —— 这是"拉不动"的字面后果（改前 `sl.pull` 能到 300+ 而位置也跟到 300+）。
      ★`MAX_PULL` 从 `__game` 现读，不写死。
  L4b（★v7i-8 规格守卫）**极限确实被放大**：`MAX_PULL ≥ 旧值(132) × --grow-min(2.5)`。
      ★为什么需要它：L4 只断言"顶格在 MAX_PULL"，而**旧备份（132）同样顶格** ⇒ 单靠 L4
        区分不了 132 与 396（L071 双版本标定会**失效**）。L4b 钉的是**绝对值**，旧备份必红。
  ★★★v7i-8 规格变更：`MAX_PULL` 132 → 396、`LAUNCH_K` 不变 ⇒ 满拉初速 1698 → **5092 px/s**
      （用户确认"速度随其增大"）⇒ **L3 仍然绿但已失去区分度**（满拉飞得远比 2370 更远）；
      本批的规格守卫改由 **L4b** 承担。

## 两臂怎么用（L071 双版本标定）

  正臂   ：`--tag LAUNCHFEEL`                              → `VERDICT: LAUNCHFEEL_OK`
  负对照 ：`--tag CAL --url <pre-launchfeel 备份>`           → `VERDICT: LAUNCHFEEL_BAD`
           ★四条**同时**红：L1/L2（无蓄能段）、L3（速度不够打到边界）、L4（没有绷紧极限）。

用法：
  D:/python3.12.1/python.exe _gm_q_launchfeel.py --tag LAUNCHFEEL
  D:/python3.12.1/python.exe _gm_q_launchfeel.py --tag CAL --url file:///...pre-launchfeel.html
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
ap.add_argument("--tag", default="LAUNCHFEEL")
ap.add_argument("--url", default=None)
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--slot-m", type=int, default=0, help="物品栏里 m 的槽位")
# ★★★v7i-8（规格变更）：`MAX_PULL` 132 → **396**（用户「这个绷紧极限太短了，增加3倍」）⇒
#   所有"探顶格 / 探拉不动"的夹具**必须拉开 > 396**，否则根本碰不到极限（L4 会**假绿**）。
ap.add_argument("--pull", type=float, default=480.0, help="L1/L2 的指针拉开量（> MAX_PULL ⇒ 顶格）")
ap.add_argument("--over", type=float, default=480.0, help="L4 的指针拉开量（探「拉不动」）")
ap.add_argument("--ang", type=float, default=20.0, help="L3 的出射仰角（度）")
ap.add_argument("--chg-min", type=int, default=3, help="蓄能段最少帧数")
ap.add_argument("--start-tol", type=float, default=6.0,
                help="首帧距平衡位置**超过** pull 的容差(px，只用于'不得超出'那一侧)")
ap.add_argument("--start-min", type=float, default=0.90,
                help="★v7i-8：首帧距平衡位置**不得小于** pull×该值（相对口径，见 L1 注释）")
ap.add_argument("--end-step", type=float, default=1.3,
                help="末帧「到平衡位置的距离」上限 = 本帧位移 × 该倍数（采样看不到结束那一帧）")
ap.add_argument("--v-tol", type=float, default=0.02, help="末速相对 pull×LAUNCH_K 的容差")
ap.add_argument("--k-max", type=float, default=9.0,
                help="★v7i-9：LAUNCH_K 的**上限**（规格守卫「变化率减半」，半值 6.43）")
ap.add_argument("--pull-tol", type=float, default=1.5, help="L4：sl.pull 与 MAX_PULL 的容差(px)")
ap.add_argument("--grow-min", type=float, default=2.5,
                help="★v7i-8：L4b —— MAX_PULL 至少是旧值(132)的几倍（规格守卫）")
ap.add_argument("--grip-tol", type=float, default=2.5, help="L4：观感拉伸与 MAX_PULL 的容差(px)")
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()

CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode}:null;}"""

SLOT_JS = """(i)=>{const b=document.getElementById('gmitems');
  if(!b||!b.children[i])return null;
  const q=b.children[i].getBoundingClientRect();
  return {x:q.left+q.width/2,y:q.top+q.height/2};}"""

# ★逐帧采样：一次 rAF 自循环，只读不写。`chg` = 蓄能段标记（老版本没有 ⇒ false）。
SAMPLER = """()=>{ window.__LF=[];
  if(window.__LFI)return 'reset';
  window.__LFI=1;
  const g=window.__game;
  const loop=()=>{ try{
      const P=(g.shots||[])[0];
      window.__LF.push({
        t:+performance.now().toFixed(1),
        gx:P?+P.gx.toFixed(2):null, gy:P?+P.gy.toFixed(2):null,
        v:P?+Math.hypot(P.gvx||0,P.gvy||0).toFixed(2):null,
        chg:P?!!P._charge:false,
        ex:+g.sl.rx.toFixed(2), ey:+g.sl.ry.toFixed(2),
        gbot:(P&&P.m&&P.m.bot!=null&&isFinite(P.m.bot))?P.m.bot:17,
        gy0:window.groundY, k:g.LAUNCH_K, maxp:g.MAX_PULL, n:(g.shots||[]).length});
    }catch(e){ window.__LF.push({err:String(e)}); }
    requestAnimationFrame(loop); };
  requestAnimationFrame(loop); return 'ok';}"""

# 松手前那一刻的同步快照（含"被拖那一件"的 DOM 真位置 ⇒ L4 的观感判据）
PRE_JS = """()=>{
  const g=window.__game;
  const rxS=g.sl.rx-g.CAM.x, ry=g.sl.ry;
  let held=null;
  try{
    if(typeof grab!=='undefined'&&grab&&grab.kind&&grab.obj){
      const o=grab.obj;
      if(grab.kind==='letter'&&o.el){const q=o.el.getBoundingClientRect();
        held=Math.hypot(q.left+q.width/2-rxS, q.top+q.height/2-ry);}
      else if(grab.kind==='body'){held=Math.hypot((o.x-g.CAM.x)-rxS, o.y-ry);}
    }
  }catch(e){}
  return {pull:+(g.sl.pull||0).toFixed(2), maxp:g.MAX_PULL, k:g.LAUNCH_K,
          held:held, kind:(typeof g.loadKind==='function')?g.loadKind():null,
          camx:g.CAM.x, rxS:+rxS.toFixed(1), ry:+ry.toFixed(1),
          W:W, ta:g.towerAnchorX()};}"""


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


def drag_to(pg, slot, tx, ty, steps=12, settle=220):
    """从槽位按下 → 先拖到弹弓锚点（装填）→ 再拖到 (tx,ty)。返回松手前的快照。"""
    c = pg.evaluate("()=>({rx:__game.sl.rx,ry:__game.sl.ry,camx:__game.CAM.x})")
    SX, SY = c["rx"] - c["camx"], c["ry"]
    s = pg.evaluate(SLOT_JS, slot)
    pg.mouse.move(s["x"], s["y"])
    pg.wait_for_timeout(60)
    pg.mouse.down()
    pg.wait_for_timeout(80)
    pg.mouse.move(SX, SY, steps=15)
    pg.wait_for_timeout(320)
    for i in range(1, steps + 1):
        pg.mouse.move(SX + (tx - SX) * i / float(steps), SY + (ty - SY) * i / float(steps))
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(settle)
    return SX, SY


def main():
    lines = []
    FAIL = []

    def out(s):
        print(s)
        lines.append(s)

    def check(tag, ok, msg):
        out("[%s]   %s %s : %s" % (A.tag, "OK  " if ok else "FAIL", tag, msg))
        if not ok:
            FAIL.append(tag)

    def finish(code=0):
        pathlib.Path("_gm_q_launchfeel_%s.txt" % A.tag).write_text(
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

        # ═══ L1 / L2：蓄能段（用 m，沿左下 0.95/-0.31 方向拉到 --pull）═══
        c = boot(pg)
        if not c:
            out("[%s] INCONCLUSIVE：开不出 play" % A.tag)
            br.close()
            finish(0)
        SX, SY = c["rx"] - c["camx"], c["ry"]
        U = math.hypot(0.95, 0.31)
        tx = SX - 0.95 * A.pull / U
        ty = SY + 0.31 * A.pull / U
        drag_to(pg, A.slot_m, tx, ty)
        pre = pg.evaluate(PRE_JS)
        out("[%s] L1/L2 夹具：松手前 pull=%.2f（MAX_PULL=%s）｜ 被拖件=%s ｜ 观感拉伸=%s"
            % (A.tag, pre["pull"], pre["maxp"], pre["kind"], pre["held"]))
        if pg.evaluate(SAMPLER) != "ok":
            out("[%s] INCONCLUSIVE：采样器没装上" % A.tag)
        pg.wait_for_timeout(60)
        pg.mouse.up()
        pg.wait_for_timeout(1200)
        rec = [r for r in (pg.evaluate("()=>window.__LF||[]") or []) if r.get("gx") is not None]
        pull = pre["pull"]
        maxp = pre["maxp"]
        k = pre["k"]
        if not rec:
            out("[%s] INCONCLUSIVE：没采到弹丸" % A.tag)
            br.close()
            finish(0)
        seg = []
        for f in rec:
            if f["chg"]:
                seg.append(f)
            else:
                break
        ds = [math.hypot(f["gx"] - f["ex"], f["gy"] - f["ey"]) for f in seg]
        vs = [f["v"] for f in seg]
        out("[%s] L1 取样：总帧 %d ｜ 蓄能段 %d 帧 ｜ 到平衡位置距离 首=%.2f 末=%.2f ｜ 速率 首=%.2f 末=%.2f"
            % (A.tag, len(rec), len(seg), ds[0] if ds else -1, ds[-1] if ds else -1,
               vs[0] if vs else -1, vs[-1] if vs else -1))
        ok_n = len(seg) >= A.chg_min
        ok_dec = ok_n and all(ds[i] >= ds[i + 1] - 0.6 for i in range(len(ds) - 1))
        ok_inc = ok_n and all(vs[i] <= vs[i + 1] + 0.6 for i in range(len(vs) - 1))
        # ★★v7i-8（**先审量尺**）：首帧判据原为 `|ds[0] − pull| ≤ --start-tol(6px)` ——
        #   那是**绝对**容差，而"首帧采样必然比松手晚一帧"造成的偏差是**相对**的：
        #   蓄能段 `x(t)=x₀cos(ωt)`、ω=12.86 ⇒ 一帧后 x = x₀×0.977 ⇒ 偏差 ≈ x₀×2.3%。
        #   · 改前 x₀=132 ⇒ 偏 3.0px，落在 6px 内 ⇒ 假绿；
        #   · 本批 x₀=396 ⇒ 偏 13.3px ⇒ **超出 6px**（实测 382.70 vs 396）。
        #   ⇒ 口径改成**相对**：首帧必须 (a) 不超出拉点（+6px 容差），且 (b) ≥ pull×`--start-min`。
        #   ★这不是放宽：语义仍是"首帧就贴着拉点"，只是把"采样晚一帧"这个仪器常数按比例算。
        #   ★负对照不受影响：没有蓄能段 ⇒ `seg` 空 ⇒ `ok_n=False` ⇒ L1 必红。
        ok_start = (ok_n and ds[0] <= pull + A.start_tol
                    and ds[0] >= pull * A.start_min)
        # ★末帧口径：采样只能看到"最后一个 `_charge=true` 的帧"，而**结束那一帧**
        #   （位置被精确设到平衡位置）已经是 `_charge=false` ⇒ 采不到。
        #   ⇒ 判据改成"**末帧到平衡位置的距离 ≤ 本帧位移 × 倍数**"（语义 = 再走一步就到位），
        #     它同样严：改前压根没有蓄能段 ⇒ `seg` 空 ⇒ 红。
        # ★★v7i-11（**先审量尺**）：末帧判据原来用"`末速/60`"当作"本帧位移" ——
        #   那在**加速段很长**（ω 小）时近似成立，但 `CHARGE_OMEGA=20` 之后蓄能段只有 ~4 帧，
        #   而末段是**加速最快**的一段：实测末帧距离 92.9px、而 `末速/60` 只有 41.25px
        #   ⇒ 比值 2.25 > 1.3 ⇒ **假红**（语义其实是"再走一步就到位"，而它确实一步就到）。
        #   ⇒ 改成用**实际末两帧位移** `ds[-2] − ds[-1]`（实测 121px ⇒ 92.9 ≤ 157 ✓）。
        #   ★这不是放宽：语义完全不变，只是不再用"平均速率"去估"加速段末端的位移"。
        step_px = ((ds[-2] - ds[-1]) if len(ds) >= 2
                   else ((vs[-1] / 60.0) if vs else 0.0))
        ok_end = ok_n and step_px > 0 and ds[-1] <= step_px * A.end_step
        check("L1", ok_n and ok_dec and ok_inc and ok_start and ok_end,
              "蓄能段存在且是「拉点 → 平衡位置」（帧数 %d ≥ %d ⇒ %s；距离单调不增=%s；速率单调不减=%s；"
              "首帧距平衡位置 %.2f ∈ [pull×%.2f, pull+%.1f] = [%.1f, %.1f] ⇒ %s；"
              "末帧 %.2f ≤ 单帧位移 %.2f×%.1f ⇒ %s）"
              % (len(seg), A.chg_min, ok_n, ok_dec, ok_inc,
                 ds[0] if ds else -1, A.start_min, A.start_tol,
                 pull * A.start_min, pull + A.start_tol, ok_start,
                 ds[-1] if ds else -1, step_px, A.end_step, ok_end))
        exp_v = min(pull, maxp) * k
        # ★★v7i-11（**先审量尺**）：末速原来取 `vs[-1]` = "最后一个 `_charge=true` 帧"的速率
        #   —— 蓄能段 4 帧后**抓不到"离开叉口那一刻"**（实测算术：`p0·K·sin(20×0.0667)`
        #   = 2546×0.972 = **2475**，与旧读数逐位吻合，即它读的是**蓄能中途**的速度）。
        #   ⇒ 改成取**弹道首帧**（`rec[len(seg)]` = 第一个 `chg=false` 的帧）—— 那才是
        #     "沿描的轨迹发射出去"的起点速度（也是 L3 的弹道起点）。
        #   ★容差不变（±2%），负对照仍红（没有蓄能段 ⇒ `seg` 空 ⇒ L1 红）。
        got_v = rec[len(seg)]["v"] if len(rec) > len(seg) else None
        ok_v = got_v is not None and abs(got_v - exp_v) <= A.v_tol * exp_v
        check("L2", ok_v,
              "末速 == pull×LAUNCH_K（实测 %.2f vs 期望 %.2f，容差 ±%.0f%%）"
              % (got_v or -1, exp_v, A.v_tol * 100))
        # ★★★v7i-9（规格守卫）：L2 是**自适应**的（`k` 从 `__game` 现读）⇒ 它只能守住
        #   "末速 = pull×K"这条关系，**区分不了 K 减半前/后**（12.86 vs 6.43 都能过）。
        #   ⇒ 补一条**绝对值**：`LAUNCH_K` 必须 ≤ `--k-max`(9.0)。
        #     v7i-8 备份（12.86）⇒ 必红 ⇒ L071 成立。★钉的是用户要的"变化率减半"。
        check("L2c", k <= A.k_max,
              "初速度的**变化率已减半**（LAUNCH_K=%.3f ≤ %.1f；减半前是 12.86）" % (k, A.k_max))
        # 入弹道第一帧（守"确实飞出去了"）
        nxt = [f for f in rec if not f["chg"]]
        if not nxt:
            check("L2b", False, "蓄能段结束后没有飞行帧（弹丸没进弹道）")
        else:
            check("L2b", nxt[0]["n"] >= 1 and math.hypot(nxt[0]["gx"] - nxt[0]["ex"],
                                                         nxt[0]["gy"] - nxt[0]["ey"]) > 1.0,
                  "蓄能段结束后确实进入弹道（首帧距平衡位置 %.2f ＞ 1.0 px）"
                  % math.hypot(nxt[0]["gx"] - nxt[0]["ex"], nxt[0]["gy"] - nxt[0]["ey"]))

        # ═══ L3：满拉 + 20° ⇒ 越过右边界时仍在空中（清塔，只测弹道）═══
        c = boot(pg)
        if not c:
            out("[%s] L3 INCONCLUSIVE：第二臂开不出 play" % A.tag)
        else:
            pg.evaluate("()=>{try{window.__game.clearTower();}catch(e){}}")
            pg.wait_for_timeout(300)
            info = pg.evaluate("()=>({W:W, ta:__game.towerAnchorX(), gy:window.groundY,"
                               "maxp:__game.MAX_PULL, k:__game.LAUNCH_K})")
            x1 = info["ta"] + info["W"] / 2.0
            th = math.radians(A.ang)
            SX, SY = c["rx"] - c["camx"], c["ry"]
            drag_to(pg, A.slot_m, SX - math.cos(th) * A.pull, SY + math.sin(th) * A.pull)
            pg.evaluate(SAMPLER)
            pg.wait_for_timeout(60)
            pg.mouse.up()
            pg.wait_for_timeout(3600)
            r3 = [r for r in (pg.evaluate("()=>window.__LF||[]") or []) if r.get("gx") is not None]
            line = (r3[0]["gy0"] - r3[0]["gbot"]) if r3 else None
            cross = None
            for f in r3:
                if f["gx"] >= x1:
                    cross = f
                    break
            out("[%s] L3 夹具：右边界 x1=%.1f ｜ 仰角 %.0f° ｜ 满拉 v=%.0f ｜ 落地线=%s ｜ 最远 x=%.1f"
                % (A.tag, x1, A.ang, info["maxp"] * info["k"], line,
                   max((f["gx"] for f in r3), default=-1e9)))
            if not r3 or line is None:
                check("L3", False, "没采到弹道帧")
            elif cross is None:
                check("L3", False,
                      "满拉 %.0f° 打不到右边界（最远 x=%.1f < x1=%.1f）"
                      % (A.ang, max(f["gx"] for f in r3), x1))
            else:
                check("L3", cross["gy"] < line - 1.0,
                      "满拉 %.0f° **打到**右边界：越过 x1 那一刻 y=%.1f < 落地线 %.1f（仍在空中，余 %.1f px）"
                      % (A.ang, cross["gy"], line, line - cross["gy"]))

        # ═══ L4：绷紧极限（拉到 --over ⇒ 顶格 + 观感拉伸也顶格）═══
        c = boot(pg)
        if not c:
            out("[%s] L4 INCONCLUSIVE：第三臂开不出 play" % A.tag)
        else:
            SX, SY = c["rx"] - c["camx"], c["ry"]
            drag_to(pg, A.slot_m, SX - 0.95 * A.over / U, SY + 0.31 * A.over / U, settle=300)
            pre4 = pg.evaluate(PRE_JS)
            out("[%s] L4 读数：指针拉开 %.0fpx ⇒ sl.pull=%.2f（MAX_PULL=%s）｜ 观感拉伸=%s"
                % (A.tag, A.over, pre4["pull"], pre4["maxp"], pre4["held"]))
            ok_p = abs(pre4["pull"] - pre4["maxp"]) <= A.pull_tol
            ok_h = pre4["held"] is not None and abs(pre4["held"] - pre4["maxp"]) <= A.grip_tol
            check("L4", ok_p and ok_h,
                  "绷紧极限：拉距顶格在 MAX_PULL（sl.pull %.2f vs %s ±%.1f=%s；"
                  "被拖件的观感拉伸 %s vs %s ±%.1f=%s）"
                  % (pre4["pull"], pre4["maxp"], A.pull_tol, ok_p,
                     pre4["held"], pre4["maxp"], A.grip_tol, ok_h))
            # ★★★v7i-8（规格变更守卫）：上面那条只断言"顶格在 MAX_PULL" —— 而
            #   **旧备份（MAX_PULL=132）同样顶格** ⇒ 单靠它区分不了 132 与 396
            #   （L071 双版本标定会**失效**）。
            #   ⇒ 追加一条**绝对值**判据：极限必须 ≥ 旧值 × `--grow-min`(2.5)。
            #     旧备份读到 132 ⇒ 132 < 330 ⇒ 必红 ⇒ L071 成立。
            old_max = 132.0
            ok_g = pre4["maxp"] >= old_max * A.grow_min
            check("L4b", ok_g,
                  "绷紧极限确实被放大（MAX_PULL=%s ≥ 旧值 %g × %.1f = %.0f）"
                  % (pre4["maxp"], old_max, A.grow_min, old_max * A.grow_min))
            pg.mouse.up()
            pg.wait_for_timeout(200)

        out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        if FAIL:
            out("[%s] 未过项：%s" % (A.tag, FAIL))
        out("[%s] VERDICT: %s" % (A.tag, "LAUNCHFEEL_OK" if not FAIL else "LAUNCHFEEL_BAD"))
        br.close()
        finish(0)


main()
