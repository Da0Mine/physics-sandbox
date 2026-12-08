# -*- coding: utf-8 -*-
"""_gm_q_spinhandoff.py —— 量「mv²/r 松手那一瞬，旋转速度有没有突然掉一截」（bug⑥）
                        +「拉紧时转得够不够快」（需求⑦）。

用户原话（2026-10-09）：
    bug⑥：「还有在我**松手的一瞬间**，那个旋转的速度好像突然就变慢了一截是怎么回事儿」
    需求⑦：「还有**继续增加拉紧时旋转的速度**」

## 判据挂哪个**产品级语义**

玩家能看见的只有一件事：**表达式绕中心转的快慢**（`orb.spin` 的角速度）。
它在产品里有两条路径：
  · 挂载期：`gameTick` 的挂载支路 —— `_w.orb.spin += mv2rOmega(_pullSm)*dt`；
  · 飞行期：`stepBodyShot` —— `B.orb.spin += B._spinOmega*dt`。
用户报的 bug⑥ 就是「两条路径的 ω 不一样 / 交接处相位被重置一次」——
**交接前后 ω 必须连续**，这就是判据要钉的东西。

## 判据

  前提 H0：挂载段 ≥ 8 帧、飞行段 ≥ 8 帧、且**没有孤儿帧**
           （孤儿 = 发射后体被摘出 `bodies`，见 `_gm_q_orbitctr.py` 的 A*c）。
        ★★★**2026-10-09 需求⑲ 规格变更**：原判据是「被测窗口的 `pull ≥ 280`」——
          那建立在"`sl.pull` **没有上限**"这一**已作废**的旧规格上。用户新规格：
          「蓄力时那个弹弓要有**绷紧的极限**，拉到一定状态就**拉不动了**」
          ＋「**拉力应该满足 F=kx**」⇒ `sl.pull` 从此**夹在 `MAX_PULL`**。
          ⇒ H0 变成**正面判据**：探针把指针拖到 `--pull` 处，
            产品的 `sl.pull` **必须顶格在 `MAX_PULL`**（± `--pull-top-tol`）。
          ★★★v7i-8（2026-10-11）：`MAX_PULL` **132 → 396**（用户「绷紧极限增加3倍」）
            ⇒ `--pull` 默认随之 300 → **480**（否则拉不到极限 ⇒ H0 假绿）。
            ★`H3` 的满拉期望也从 20.97 抬到 **62.91**（= `MV2R_OMEGA_FULL × MAX_PULL /
              MV2R_OMEGA_REF`，见产品里 `MV2R_OMEGA_REF` 的注释）⇒ 下限 18.5 → **55**。
            ★注意：本条的负对照**已不能区分** 132 与 396（两版都"顶格"）——
              规格守卫改由 `_gm_q_launchfeel.py` 的 **L4b**（绝对值）承担。
  H1 ★**交接比**：`|ω_飞行首段 / ω_挂载末段 − 1| ≤ RATIO_TOL`。
        本期**稳态**实测（pull 顶格，保持 1.0s，让 `_pullSm` 收敛）：
          改前 **0.8488**（掉 15.1%）｜ 改后 **1.0045**。
        ★对照：`_tmp_mv2r_scan.py` 的**非稳态**读数是 0.9061 / 1.043~1.046
          —— 那是"边拉边测"窗口，`_pullSm` 还没收敛。两者都记下来，别拿一个当结论。
        ★★**夹具必须清塔**（`--keep-tower` 可关）：飞行段一旦撞到方块或落地，
          `stepBodyShot` 的子步循环会 `break` ⇒ **那一帧的自转只跑了一部分子步**
          ⇒ 飞行窗口的 ω 被拉低，H1 变成"测碰撞"而不是"测交接"。
          实测（未清塔、封顶后）：飞行首段读到 **18.56** 而真值是 20.97 ⇒ 假红。
          ⇒ 清塔后弹丸只受重力/地面，飞行段 ω 纯粹。**这是仪器窗口问题，不是产品问题。**
  H2 ★★**跨松手帧相位跳变**：`|Δspin| ≤ JUMP_MAX`（rad）。
        ★这是 bug⑥ 的**最干净信号**：改前那一版在 `tryLaunch` 里把 `orb.spin` 重置成
          `π/2` ⇒ 松手当帧相位凭空跳 —— 本支稳态实测 **13.96984 rad（≈ 2.2 圈！）**，
          同帧序正常量级只有 **0.278 rad**（差 50 倍）。改后 **0.34854 rad**
          （正常量级 0.329，即**无跳变**）。
        ★对照：scan 探针的非稳态读数是 2.4769 rad —— 同样别混用。
  H3 ★**需求⑦：拉紧更快**：`ω_挂载末段 ≥ OMEGA_MIN`（rad/s）。
        v7i-7 口径：改前 `MV2R_PULL_OMEGA=0.055` ⇒ ω(300) = **16.5564** ｜
                    改后 `0.07` ⇒ ω(300) = **20.9680**（阈值 18.5 落在中间）。
        ★★★v7i-8：满拉 ω = **62.91**（拉距 396）⇒ 下限抬到 **55**。
          负对照因此**更严**：旧备份满拉 20.97 < 55 ⇒ 必红。
        ★另打印 `MV2R_SPIN_MAX`：v7i-8 为 **180**（与拉距同倍率；满拉 62.91 够不到）。

## 两臂怎么用

  正臂   ：`--tag SPINHANDOFF`                  → `VERDICT: SPINHANDOFF_OK`
  校准臂 ：`--tag CAL --url <pre-v7h 备份>`      → `VERDICT: SPINHANDOFF_BAD`
           ★改前 H1/H2/H3 三条**同时**红（这是 bug⑥+需求⑦ 的同一份负对照）。

用法：
  D:/python3.12.1/python.exe _gm_q_spinhandoff.py --tag SPINHANDOFF
  D:/python3.12.1/python.exe _gm_q_spinhandoff.py --tag CAL --url file:///...pre-v7h.html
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
ap.add_argument("--tag", default="SPINHANDOFF")
ap.add_argument("--url", default=None, help="可指向改前备份做校准臂（必须报 SPINHANDOFF_BAD）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
# ★★★v7i-8（规格变更）：MAX_PULL 132 → 396 ⇒ 夹具必须拉开 > 396 才碰得到极限。
#   ★同时把方向从"左下 45°"改成**水平向左**：45° 拉 396 时 y 分量 ≈280px，拉点会落到
#     `groundY` 之下 148px（弹弓锚点 ry=588、地面 720）—— 那是**夹具穿地**（不是产品 bug），
#     但会让蓄能段被落地线钳住、读数变脏。水平方向 y 不变 ⇒ 拉点恒在 ry=588 ✓。
ap.add_argument("--pull", type=float, default=480.0, help="拉开距离（屏幕 px，水平向左）")
ap.add_argument("--hold", type=int, default=1000, help="拉到位后保持多久（ms，让 _pullSm 收敛）")
ap.add_argument("--win", type=int, default=20, help="ω 差分窗口（帧）")
ap.add_argument("--ratio-tol", type=float, default=0.08, help="交接比容差")
ap.add_argument("--jump-max", type=float, default=1.20, help="跨松手帧相位跳变上限(rad)")
# ★★★v7i-8：满拉 ω 从 20.97 抬到 **62.91**（= `MV2R_OMEGA_FULL × MAX_PULL/MV2R_OMEGA_REF`）
#   ⇒ 下限随之从 18.5 抬到 55（≈ 62.91 的 87%）。
# ★★★v7i-9（2026-10-12）：用户「那个旋转的变化率**减小两倍**」⇒ 满拉 ω **31.46**
#   ⇒ 下限 55 → **27**（≈ 31.46 的 86%）。
#   ★★注意：单靠"下限"**区分不了 v7i-8 与 v7i-9**（62.91 与 31.46 都 ≥ 27）——
#     规格守卫改由新增的 **H3b（上限）**承担：满拉 ω 必须 **≤ `--omega-max`(45)**，
#     于是 v7i-8 备份（62.91）必红。★这就是"顶格类判据在规格变更后丧失区分力"的同一课。
ap.add_argument("--omega-min", type=float, default=27.0, help="满拉时挂载 ω 下限(rad/s)")
ap.add_argument("--omega-max", type=float, default=45.0,
                help="★v7i-9：满拉时挂载 ω **上限**（规格守卫，用来区分「减半前/后」）")
ap.add_argument("--pull-top-tol", type=float, default=1.5,
                help="★需求⑲：被测窗口的 sl.pull 必须顶格在 MAX_PULL（容差 px）")
ap.add_argument("--keep-tower", action="store_true",
                help="保留塔（默认清塔：飞行段撞块会截断自转 ⇒ 污染 H1，见 docstring）")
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
          pull:(g.sl.pull||0),
          loadWhole:!!g.sl.loadWhole, loadB:(g.sl.loadB===B)};}"""

# ★采样器：rAF 自循环（排在产品 `frame()` 之后 = 读到本帧末态）。
#   `t` 用 performance.now() —— ω 一律**按时间**算，不按帧数（帧长会抖）。
SAMPLER = """()=>{
  if(window.__SHW)return 'already';
  window.__SH=[]; window.__PM=[null,null];
  try{document.addEventListener('pointermove',function(e){
    window.__PM[0]=e.clientX; window.__PM[1]=e.clientY;},true);}catch(e){}
  const sample=()=>{
    try{
      const g=window.__game;
      if(g){
        let B=null;
        for(let i=0;i<bodies.length;i++){const b=bodies[i];
          if(b&&!b.dead&&b._ammoMv2r&&b.orb){B=b;break;}}
        const nS=(g.shots||[]).length;
        const t=(window.performance&&performance.now)?performance.now():Date.now();
        if(!B){
          if(nS>0)window.__SH.push({orphan:1,nShots:nS});
        }else{
          window.__SH.push({t:t, spin:+(B.orb.spin||0).toFixed(5),
            pull:+(g.sl.pull||0).toFixed(1),
            lw:!!g.sl.loadWhole, same:(g.sl.loadB===B),
            shot:!!B._shotBody, nShots:nS});
        }
      }
    }catch(e){ window.__SH.push({err:String(e)}); }
    requestAnimationFrame(sample);
  };
  requestAnimationFrame(sample);
  window.__SHW=1; return 'wrapped';
}"""


def omega(seg, win):
    """按时间算角速度（rad/s）：取段内首尾相隔约 win 帧的两点。"""
    n = len(seg)
    k = min(win, n - 1)
    if k < 1:
        return None
    a, b = seg[0], seg[k]
    dt = (b["t"] - a["t"]) / 1000.0
    if dt <= 0:
        return None
    return (b["spin"] - a["spin"]) / dt


def main():
    lines = []
    FAIL = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_spinhandoff_%s.txt" % A.tag).write_text(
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
            out("[%s] VERDICT: SPINHANDOFF_BAD" % A.tag)
            br.close()
            finish(0)

        # ★★夹具必须清塔（见 docstring 的 H1）：飞行段撞块 ⇒ `stepBodyShot` 的子步循环
        #   `break` ⇒ 那一帧自转只跑了一部分子步 ⇒ 飞行窗口 ω 被拉低 ⇒ H1 测成"测碰撞"。
        if not A.keep_tower:
            try:
                pg.evaluate("()=>{ if(window.__game&&__game.clearTower)__game.clearTower(); }")
                pg.wait_for_timeout(320)
            except Exception as _e:
                out("[%s] WARN：清塔失败（%s）—— H1 可能被碰撞截断污染" % (A.tag, _e))

        g0 = pg.evaluate(GEOM_JS)
        if not g0:
            out("[%s] INCONCLUSIVE：找不到 mv²/r 弹药体" % A.tag)
            out("[%s] VERDICT: SPINHANDOFF_BAD" % A.tag)
            br.close()
            finish(0)

        # ---- 挂上弹弓：抓圆心（hitTest 圆盘命中区）→ 拖到锚点 ----
        px, py = g0["bx"] - g0["camx"], g0["by"] - g0["R"]
        SX, SY = g0["rx"] - g0["camx"], g0["ry"]
        out("[%s] 抓取点(屏幕)=(%.1f,%.1f) ｜ 弹弓锚点(屏幕)=(%.1f,%.1f) ｜ R=%.1f"
            % (A.tag, px, py, SX, SY, g0["R"]))
        if pg.evaluate(SAMPLER) != "wrapped":
            out("[%s] INCONCLUSIVE：采样器没装上" % A.tag)
            out("[%s] VERDICT: SPINHANDOFF_BAD" % A.tag)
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
            out("[%s] VERDICT: SPINHANDOFF_BAD" % A.tag)
            pg.mouse.up()
            br.close()
            finish(0)
        out("[%s] 挂载成立（loadWhole=%s loadB=%s）" % (A.tag, st["loadWhole"], st["loadB"]))

        # ---- 拉到 480px（**左下 / 发射朝右上**，见 `--pull` 的注释）并保持，让 _pullSm 收敛 ----
        # ★★★v7i-10（2026-10-12）：方向从"水平向左"再改成"左下 0.95/−0.31"。
        #   原因：`MV2R_OMEGA_FULL` ×1.2 ⇒ 满拉 ω 31.46 → **37.75** ⇒ 碰撞箱线速度
        #   `Rk·ω = 120×37.75 ≈ 4530 px/s` ⇒ **水平发射**的弹丸很快就擦到地面，
        #   而 `stepBodyShot` 一撞就把子步循环 `break` ⇒ 那一帧自转只跑一部分子步
        #   ⇒ 飞行窗口 ω 被拉低（实测交接比 **0.9068** = 假红）。★这正是本文件 H1 段
        #   注释里记过的"仪器窗口问题"，只是触发条件从"没清塔"换成了"ω 变大"。
        #   带仰角发射（y 分量 = 396×0.31 ≈ 123 < 离地 132 ⇒ 拉点不穿地）⇒ 弹丸上升，
        #   整个 20 帧窗口都在空中。★方向与 `_gm_q_launchfeel.py` 保持一致。
        pg.evaluate("()=>{window.__SH.length=0;}")
        tx, ty = SX - 0.95 * A.pull, SY + 0.31 * A.pull
        for i in range(1, 13):
            pg.mouse.move(SX + (tx - SX) * i / 12.0, SY + (ty - SY) * i / 12.0)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(A.hold)
        st2 = pg.evaluate(GEOM_JS)
        out("[%s] 拉到位：pull=%.1f（目标 %.0f）｜ loadWhole=%s"
            % (A.tag, st2["pull"], A.pull, st2["loadWhole"]))

        # ---- 松手 ----
        pg.mouse.up()
        pg.wait_for_timeout(900)

        recs = pg.evaluate("()=>window.__SH||[]")
        mount = [r for r in recs if "err" not in r and not r.get("orphan")
                 and r.get("lw") and r.get("same")]
        # ★飞行段必须用 `shot` 标记（松手后 lw 立刻为假；同一帧 lw 与 shot 的先后不保证）
        flight = [r for r in recs if "err" not in r and not r.get("orphan")
                  and r.get("shot")]
        orph = [r for r in recs if "err" not in r and r.get("orphan")]
        out("[%s] 采样 %d 帧 ｜ 挂载段 %d 帧 ｜ 飞行段 %d 帧 ｜ 孤儿帧 %d"
            % (A.tag, len(recs), len(mount), len(flight), len(orph)))

        # ---- H0 前提 ----
        if orph:
            check("H0", False, "发射后体被摘出 `bodies`（孤儿帧 %d ⇒ 与 `_gm_q_orbitctr.py` A*c 同源）"
                  % len(orph))
        if len(mount) < 8 or len(flight) < 8:
            out("[%s] H0 INCONCLUSIVE：挂载段 %d / 飞行段 %d（都要 ≥ 8）"
                % (A.tag, len(mount), len(flight)))
            out("[%s] VERDICT: SPINHANDOFF_BAD" % A.tag)
            br.close()
            finish(0)

        mtail = mount[-A.win:] if len(mount) >= A.win else mount
        fhead = flight[:A.win] if len(flight) >= A.win else flight
        w_m = omega(mtail, len(mtail) - 1)
        w_f = omega(fhead, len(fhead) - 1)
        pull_m = max(r["pull"] for r in mtail)
        ratio = (w_f / w_m) if (w_m and w_m != 0) else None

        # 跨松手帧相位跳变：挂载段最后一帧 → 飞行段第一帧
        last_m = mount[-1]
        first_f = flight[0]
        djump = abs(first_f["spin"] - last_m["spin"])
        # 同帧序的正常量级参考 = ω·Δt
        dtm = (last_m["t"] - mount[-2]["t"]) / 1000.0 if len(mount) >= 2 else 0.0167
        normal = abs(w_m) * dtm if w_m else 0

        kn = pg.evaluate("()=>{const g=window.__game;"
                         "return {PO:(g&&g.MV2R_PULL_OMEGA),SM:(g&&g.MV2R_SPIN_MAX),"
                         "OF:(g&&g.MV2R_OMEGA_FULL),MP:(g&&g.MAX_PULL)};}")

        out("[%s] 挂载末段 ω = %.4f rad/s（窗口 %.3fs）｜ 飞行首段 ω = %.4f rad/s（窗口 %.3fs）"
            % (A.tag, w_m, (mtail[-1]["t"] - mtail[0]["t"]) / 1000.0, w_f,
               (fhead[-1]["t"] - fhead[0]["t"]) / 1000.0))
        out("[%s] ★交接比 飞行/挂载 = %.4f（容差 ±%.2f）｜ 被测窗口 pull = %.1f px"
            % (A.tag, ratio, A.ratio_tol, pull_m))
        out("[%s] ★跨松手帧 |Δspin| = %.5f rad（上限 %.2f）｜ 同帧序正常量级 ≈ ω·Δt = %.5f rad"
            % (A.tag, djump, A.jump_max, normal))
        out("[%s] 旋钮 = MV2R_PULL_OMEGA=%s ｜ MV2R_SPIN_MAX=%s（改前 0.055 / 14 ），"
            "MV2R_OMEGA_FULL=%s ｜ MAX_PULL=%s"
            % (A.tag, kn.get("PO"), kn.get("SM"), kn.get("OF"), kn.get("MP")))

        if abs(pull_m - (kn.get("MP") or 0)) > A.pull_top_tol:
            check("H0", False,
                  "★需求⑲：指针拉到 %.0fpx ⇒ `sl.pull` 必须**顶格**在 MAX_PULL=%.1f，"
                  "实测 %.1f（差 %.1f；旧规格下会读到 %.0f ⇒ 没有绷紧极限）"
                  % (A.pull, kn.get("MP") or 0, pull_m,
                     abs(pull_m - (kn.get("MP") or 0)), A.pull))
        check("H1", ratio is not None and abs(ratio - 1.0) <= A.ratio_tol,
              "交接比 |%.4f − 1| ≤ %.2f（改前 0.9061）" % (ratio or 0, A.ratio_tol))
        check("H2", djump <= A.jump_max,
              "跨松手帧相位不跳变（%.5f rad ≤ %.2f；改前 2.4769）" % (djump, A.jump_max))
        check("H3", w_m is not None and w_m >= A.omega_min,
              "拉紧转更快（挂载 ω %.2f ≥ %.2f；v7i-9 满拉期望 31.46）"
              % (w_m or 0, A.omega_min))
        # ★★★v7i-9（规格守卫）：上面那条只给"下限" —— 而 v7i-8 的 62.91 与 v7i-9 的 31.46
        #   **都 ≥ 下限** ⇒ 单靠它区分不了"减半前/后"（L071 会失效）。⇒ 补一条**上限**。
        #   ★这条钉的是"斜率减半"这个规格本身，不是手感。
        check("H3b", w_m is not None and w_m <= A.omega_max,
              "旋转的变化率**已减半**（挂载 ω %.2f ≤ %.2f；减半前是 62.91）"
              % (w_m or 0, A.omega_max))

        out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        if FAIL:
            out("[%s] 未过项：%s" % (A.tag, FAIL))
        out("[%s] VERDICT: %s" % (A.tag, "SPINHANDOFF_OK" if not FAIL else "SPINHANDOFF_BAD"))
        br.close()
        finish(0)


main()
