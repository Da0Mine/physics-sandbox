# -*- coding: utf-8 -*-
"""_gm_q_orbitctr.py —— 量「mv²/r 挂上弹弓之后，那个表达式到底挂在哪儿」。

★★v7h 规格变更（2026-10-09，用户拍板）：
    「我把那个表达式挂到弹弓上后，拉长，结果那个表达式**一直位于弹弓的平衡位置**，
      而不是**随着拉点动**」
  ⇒ **新规格**：挂载期「可见虚线圆的圆心 = **拉点（皮兜）**」，不再是弹弓锚点。
     拉点走到哪，整圈轨道（虚线圆 + 表达式墨迹）就跟到哪；表达式相对皮兜做公转。
  ⇒ 本支的判据从此**按新规格**钉（旧规格「圆心 = 弹弓锚点」已作废）。

## 判据挂哪个**产品级语义**

挂载期玩家在屏幕上只看得到三样东西，且**全部**由「圆心」与「`orb.gx/gy`」导出：
  ① 虚线圆（`orbGeom`，圆心 = `(B.x, B.y−R)`）；
  ② 公式字形墨迹（`syncGlyphs` → `place(...)`，落点 = `orb.gx/gy`）；
  ③ 圆心 → 墨迹的那根箭头。
⇒ 只要「圆心跟着指针走」且「墨迹牢牢落在以它为心的轨道上」，用户就不可能看到
  「表达式钉在平衡位置不动」。

## 三臂（**抓取点**是自变量 —— 用户口径「不管我是抓着哪里挂上的」）

  A1 抓**圆心**（那个空圈的中心）：走主程序 `hitTest` 的圆盘命中区。
  A2 抓**字形墨迹**（公式本身）：走 `.char` 自己的 pointerdown。
  A3 抓**圆周上的偏心点**（圆心 + 0.7R）：仍在圆盘命中区内。
  ⇒ 三条路径的 `grab.gx/gy`（抓取偏移）各不相同，但**挂上之后圆心都必须跟着指针走**。

## 判据

  前提 A{n}a：挂载真的成立（`lw && same` 的采样帧 ≥ MIN_FRAMES），否则 INCONCLUSIVE。
  A{n}b ★**可见圆心 = 夹后的指针（世界）**：`max |(B.x, B.y−R) − clamp(指针)| ≤ CTR_TOL`
        ★★指针位置取自**浏览器事件本身**（页面里一个 `pointermove` 监听记 `clientX/Y`），
          与被测产品的任何内部量**无关** —— 本支唯一的外部真值，**反自证**。
        ★★★需求⑲（2026-10-09 用户新规格）：「蓄力时那个弹弓要有**绷紧的极限**，拉到一定
          状态就**拉不动了**」。⇒ 挂载期的"拉点"从此**过一道径向夹紧**（产品侧唯一真源
          `slingClampXY`：以弹弓锚点为圆心、`MAX_PULL` 为半径）。
          ⇒ 判据必须比 **`clamp(指针)`** 而不是"原指针" —— 直接拿原指针比会在**新规格的
            正确实现上**报红（实测：拖到 300px ⇒ 圆心只到 132px ⇒ 偏离 168px）。
          ★夹的参数**不写死**：`MAX_PULL` 从 `__game.MAX_PULL` 现读（与产品同源）。
          ★旧规格（圆心 = 原指针）的负对照仍然有效：`clamp(指针)` 与"圆心钉在 300px"
            差 168px ⇒ 必红（见下方 CAL）。
  A{n}c ★**飞行期墨迹不冻结**：松手后（指针先摆到左下 260px 再松，避开「瞄左侧
        ⇒ 取消发射」那条门）`max|Δ orb.gx| ≥ FLY_MIN`。
        （守 **v7h 那条守卫**：体一旦被 `walls` 的 `shatterIfFast` 从 `bodies` 摘掉，
          `tickOrbs` 就**停止遍历它** ⇒ `orb.gx/gy` 冻结 ⇒ 表达式不再绕体公转。
          取证：`_tmp_v7h_whosplice.py` 抓到 `delete k=11` + `length 12→11` ⇒ 摘体；
          `_tmp_mv2r_scan.py` 实测冻结态「首 = 末 = −117.5」。）
  A{n}d **拉距确实随指针变化**：`max|pull| − min|pull| ≥ PULL_SWING`。
        （支撑读数，**不是判别项**：它守「`sl.p*` 回写」这一环还在；改前圆心虽不动、
          这一项也是对的 ⇒ 判别项是 A{n}b 与 A{n}c。）

★★量尺踩过的坑（记下来，别再犯）：本支**第一版**把 A{n}c 写成「`orb.gx/gy` 到圆心的距离
   = Rk」。它在两边都红（实测偏 39.74 / 32.21 / 16.31 px）——**是量尺跨了帧**：`orb.gx`
   由 `tickOrbs` 在 `_frame0` 里算（**早于** `gameTick` 的挂载回写），而 `B.x`/`spin`
   在帧末读 ⇒ 偏差 ≈ `Rk·ω·dt` ≈ 120×21×0.0167 ≈ 42px，与实测同量级。
   ⇒ 先审量尺、再判产品。轨道几何自洽这件事**在产品里是构造性成立的**（`tickOrbs`
   直接算出 `orb.gx`），把它当判据只会自证；正解是换成上面 A{n}c 那条**末态绝对量**。

## 三臂怎么用（★★两条判据各有**自己的**负对照，别串用）

  正臂      ：`--tag ORBITCTR`                              → `VERDICT: ORBITCTR_OK`
  CAL（A*b）：`--tag CAL --url <pre-v7h 备份>`                → `VERDICT: ORBITCTR_BAD`
        ★改前圆心钉在弹弓锚点（`x=[170,170] y=[588,588]` 一条直线），指针能走到 367px 外
          ⇒ A*b 偏离 = 拉距（实测中位 192、最大 367.70）⇒ 必红。
          ★注意：**改前 A*c 是绿的**（改前挂载位姿在锚点上方 ⇒ `walls` 的地面安全网不触发
            ⇒ 体没被摘）。所以 A*c 拿它当负对照是**串了尺子** —— 见下一条。
  CALGUARD（A*c）：`--tag CALGUARD --url <v7h 无守卫备份>`     → `VERDICT: ORBITCTR_BAD`
        ★A*c 守的是 **v7h 那条守卫**（`stepPhysics` 跳过 `B._shotBody.mv2r`）—— 缺陷是
          v7h 引入的 ⇒ 负对照必须是「v7h 但还没加守卫」那一版（实测孤儿帧 42~43 ⇒ A*c 红）。

用法：
  D:/python3.12.1/python.exe _gm_q_orbitctr.py --tag ORBITCTR
  D:/python3.12.1/python.exe _gm_q_orbitctr.py --tag CAL      --url file:///...pre-v7h.html
  D:/python3.12.1/python.exe _gm_q_orbitctr.py --tag CALGUARD --url file:///...v7h-pre-shotguard.html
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
ap.add_argument("--tag", default="ORBITCTR")
ap.add_argument("--url", default=None, help="可指向改前备份做校准臂（必须报 ORBITCTR_BAD）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--min-frames", type=int, default=40, help="挂载态最少采样帧数")
ap.add_argument("--ctr-tol", type=float, default=3.0, help="圆心偏离指针的容差(px)")
ap.add_argument("--fly-min", type=float, default=30.0, help="飞行期 orb.gx 相邻帧变动下限(px)")
ap.add_argument("--pull-swing", type=float, default=120.0, help="拉距变化下限(px)")
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()

CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode}:null;}"""

# 一次取回「圆心/墨迹/抓取点」的全部原始量。★只读，不写任何产品状态。
GEOM_JS = """()=>{
  const g=window.__game; if(!g) return null;
  let B=null;
  for(let i=0;i<bodies.length;i++){const b=bodies[i];
    if(b&&!b.dead&&b._ammoMv2r&&b.orb){B=b;break;}}
  if(!B) return null;
  const R=B.orb.R||120;
  const o={camx:g.CAM.x, rx:g.sl.rx, ry:g.sl.ry, R:R,
           bx:B.x, by:B.y, Rk:R*Math.max(B.orb.k,0.001),
           loadWhole:!!g.sl.loadWhole, loadB:(g.sl.loadB===B),
           pull:g.sl.pull||0};
  try{
    const el=B.glyphs&&B.glyphs[0]&&B.glyphs[0].el;
    if(el){const r=el.getBoundingClientRect();
      o.inkx=r.left+r.width/2; o.inky=r.top+r.height/2;}
  }catch(e){}
  return o;}"""

# ★★采样器（rAF 自循环）：**排在产品 `frame()` 之后**（页面加载后才注册）
#   ⇒ 每次读到的都是「本帧 `gameTick()` 写完挂载位姿之后」的末态 = 用户看得见的那一帧。
#   ★为什么不包 `tickOrbs`：那是在 `_frame0` 里、**早于** `gameTick` 的挂载回写，
#     读到的是**上一帧**的位姿 ⇒ 快速拖动时天然落后一个步长（实测 ≈12px），
#     会把「跟手」误判成「不跟手」。
#   ★`__PM` 是**外部真值**：浏览器 pointermove 事件的 `clientX/Y`，产品碰不到它。
SAMPLER = """()=>{
  if(window.__OCW)return 'already';
  window.__OC=[]; window.__PM=[null,null];
  try{
    document.addEventListener('pointermove',function(e){
      window.__PM[0]=e.clientX; window.__PM[1]=e.clientY; },true);
  }catch(e){}
  const sample=()=>{
    try{
      const g=window.__game;
      if(g){
        let B=null;
        for(let i=0;i<bodies.length;i++){const b=bodies[i];
          if(b&&!b.dead&&b._ammoMv2r&&b.orb){B=b;break;}}
        /* ★★「体不见了」必须是一条**可判的读数**，不能只是「没采到」：
         *   守卫缺失时 `walls` 的 `shatterIfFast` 把体从 `bodies` 里 `splice` 掉
         *   ⇒ 本采样器（只遍历 `bodies`）**看不到它** ⇒ 旧版只能报 INCONCLUSIVE
         *   （改前实测：满屏"飞行态 0 帧"），那不叫"没红"，那叫"尺子瞎了"。
         *   正解 = 用 `shots`（产品自己的发射代理队列）当**独立见证**：
         *   代理还在（`nShots>0`）却找不到体 ⇒ 体被摘掉 ⇒ 记一条 orphan。 */
        const nS=(g.shots||[]).length;
        if(!B){
          if(nS>0)window.__OC.push({orphan:1, nShots:nS,
            pmx:window.__PM[0], pmy:window.__PM[1]});
        }else{
          const R=B.orb.R||120;
          const rk=R*Math.max(B.orb.k,0.001);
          window.__OC.push({
            bx:+B.x.toFixed(2), by:+B.y.toFixed(2), R:R, rk:+rk.toFixed(3),
            spin:+B.orb.spin.toFixed(4),
            gx:+((B.orb.gx==null)?0:B.orb.gx).toFixed(2),
            gy:+((B.orb.gy==null)?0:B.orb.gy).toFixed(2),
            rx:+g.sl.rx.toFixed(2), ry:+g.sl.ry.toFixed(2),
            pdx:+(g.sl.pdx||0).toFixed(2), pdy:+(g.sl.pdy||0).toFixed(2),
            pull:+(g.sl.pull||0).toFixed(2), camx:+g.CAM.x.toFixed(2),
            maxp:g.MAX_PULL,
            pmx:window.__PM[0], pmy:window.__PM[1],
            shot:!!B._shotBody, nShots:nS,
            lw:!!g.sl.loadWhole, same:(g.sl.loadB===B)});
        }
      }
    }catch(e){ window.__OC.push({err:String(e)}); }
    requestAnimationFrame(sample);
  };
  requestAnimationFrame(sample);
  window.__OCW=1; return 'wrapped';
}"""


def main():
    lines = []
    FAIL = []
    global SX, SY

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_orbitctr_%s.txt" % A.tag).write_text(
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

        def boot():
            pg.goto(URL)
            pg.wait_for_timeout(A.settle)
            # 只摘**纯表现层**的折起类（没有玩法代码读它）；旧版本无此类 ⇒ 空操作。
            if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
                pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
                pg.wait_for_timeout(420)
            t = 0
            while t < 15000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
                pg.wait_for_timeout(150)
                t += 150
            return (pg.evaluate(CAM_JS) or {}).get("m") == "play"

        def sweep():
            """指针持续移动（含一段对角）—— 圆心跟手这件事只在"指针在动"时才验得出来。"""
            def mv(x, y):
                pg.mouse.move(x, y)
                pg.wait_for_timeout(18)
            for trip in range(2):
                for i in range(1, 21):
                    mv(SX + 240 * i / 20.0, SY)
                for i in range(1, 21):
                    mv(SX + 240 - 240 * i / 20.0, SY)
            # 对角那一趟：专门抓"y 不跟手"的情况（沿 x 扫时 y 恰好不动、看不出来）
            for i in range(1, 17):
                mv(SX + 200, SY - 150 * i / 16.0)
            for i in range(1, 17):
                mv(SX + 200, SY - 150 + 150 * i / 16.0)
            pg.wait_for_timeout(500)

        def report(name, arm):
            recs = pg.evaluate("()=>window.__OC||[]")
            good = [r for r in recs
                    if "err" not in r and r.get("lw") and r.get("same")
                    and r.get("pmx") is not None]
            fly = [r for r in recs if "err" not in r and r.get("shot")]
            orph = [r for r in recs if "err" not in r and r.get("orphan")]
            out("[%s] [%s] 采样 %d 帧 ｜ 挂载态 %d 帧 ｜ 飞行态 %d 帧 ｜ 孤儿帧 %d"
                % (A.tag, arm, len(recs), len(good), len(fly), len(orph)))
            # ---- 挂载期（A*b / A*d）----
            if len(good) >= A.min_frames:
                # ★★需求⑲：指针先过**绷紧极限**（径向夹到 MAX_PULL），再与圆心比。
                #   夹法在**屏幕系**做（`slingClampXY` 的口径：锚点屏幕 x = `sl.rx − CAM.x`，
                #   锚点 y 世界 = 屏幕，因为相机只横向平移）。
                def _cpxy(r):
                    ax, ay = r["rx"] - r["camx"], r["ry"]
                    pxx, pyy = r["pmx"], r["pmy"]
                    dd = math.hypot(pxx - ax, pyy - ay)
                    if r["maxp"] and dd > r["maxp"] and dd > 1e-6:
                        kk = r["maxp"] / dd
                        return ax + (pxx - ax) * kk, ay + (pyy - ay) * kk
                    return pxx, pyy
                ctr = []
                for r in good:
                    cxx, cyy = _cpxy(r)
                    ctr.append(((r["bx"] - (cxx + r["camx"])) ** 2
                                + (r["by"] - r["R"] - cyy) ** 2) ** 0.5)
                nclip = sum(1 for r in good
                            if math.hypot(r["pmx"] - (r["rx"] - r["camx"]),
                                          r["pmy"] - r["ry"]) > r["maxp"])
                pulls = [r["pull"] for r in good]
                swing = max(pulls) - min(pulls)
                ctr_s = sorted(ctr)
                out("[%s] [%s] 圆心 vs 夹后指针(世界)：中位=%.2f 最大=%.2f px ｜ >%.1fpx 的帧 = %d/%d"
                    " ｜ ★指针被夹住的帧 = %d/%d（MAX_PULL=%s）"
                    % (A.tag, arm, ctr_s[len(ctr_s) // 2], max(ctr), A.ctr_tol,
                       sum(1 for v in ctr if v > A.ctr_tol), len(ctr),
                       nclip, len(good), good[0]["maxp"]))
                out("[%s] [%s] 拉距 pull ∈ [%.1f, %.1f]（摆动 %.1f px）｜ 圆心(世界)取值域 x=[%.1f,%.1f] y=[%.1f,%.1f]"
                    % (A.tag, arm, min(pulls), max(pulls), swing,
                       min(r["bx"] for r in good), max(r["bx"] for r in good),
                       min(r["by"] - r["R"] for r in good), max(r["by"] - r["R"] for r in good)))
                check("%s-b" % name, max(ctr) <= A.ctr_tol,
                      "可见圆心 = **夹后**指针（最大偏 %.2f px，容差 %.1f；需求⑲ 绷紧极限）"
                      % (max(ctr), A.ctr_tol))
                check("%s-d" % name, swing >= A.pull_swing,
                      "拉距随指针变化（摆动 %.1f px，下限 %.1f）" % (swing, A.pull_swing))
            else:
                out("[%s] %s INCONCLUSIVE：挂载态有效帧数 %d < %d"
                    % (A.tag, name, len(good), A.min_frames))
            # ---- 飞行期（A*c，守 v7h 守卫）----
            if orph:
                out("[%s] [%s] ★孤儿帧：`shots` 还有 %d 颗代理，但 `bodies` 里已找不到那颗 "
                    "mv²/r 体（前 %d 帧）" % (A.tag, arm, orph[0]["nShots"], len(orph)))
                check("%s-c" % name, False,
                      "发射后体仍在 `bodies`（实测被摘掉 %d 帧 ⇒ `tickOrbs` 停止刷新 ⇒ 墨迹冻结）"
                      % len(orph))
            elif len(fly) >= 8:
                jx = [abs(fly[i]["gx"] - fly[i - 1]["gx"]) for i in range(1, len(fly))]
                out("[%s] [%s] 飞行段 b.x 首=%.1f 末=%.1f ｜ orb.gx 首=%.1f 末=%.1f ｜ 相邻帧 Δgx 最大=%.2f px"
                    % (A.tag, arm, fly[0]["bx"], fly[-1]["bx"],
                       fly[0]["gx"], fly[-1]["gx"], max(jx)))
                check("%s-c" % name, max(jx) >= A.fly_min,
                      "飞行期墨迹不冻结（相邻帧最大 Δgx %.2f px，下限 %.1f）"
                      % (max(jx), A.fly_min))
            else:
                out("[%s] %s INCONCLUSIVE：飞行态帧数 %d < 8 且无孤儿帧"
                    "（= 这次根本没发射，多半被「瞄左侧取消发射」门挡下）"
                    % (A.tag, name, len(fly)))

        # ================= 三臂 =================
        for arm, label in (("A1", "抓圆心"), ("A2", "抓字形墨迹"), ("A3", "抓圆周偏心点")):
            if not boot():
                out("[%s] %s INCONCLUSIVE：开场视角没回到 play" % (A.tag, arm))
                continue
            g0 = pg.evaluate(GEOM_JS)
            if not g0:
                out("[%s] %s INCONCLUSIVE：找不到 mv²/r 弹药体" % (A.tag, arm))
                continue
            if arm == "A1":
                px, py = g0["bx"] - g0["camx"], g0["by"] - g0["R"]
            elif arm == "A2":
                if "inkx" not in g0:
                    out("[%s] %s INCONCLUSIVE：拿不到字形墨迹的 DOM 盒" % (A.tag, arm))
                    continue
                px, py = g0["inkx"], g0["inky"]
            else:
                px = g0["bx"] - g0["camx"] + 0.7 * g0["Rk"]
                py = g0["by"] - g0["R"]
            SX, SY = g0["rx"] - g0["camx"], g0["ry"]      # 弹弓锚点（屏幕）
            out("[%s] [%s %s] 抓取点(屏幕)=(%.1f,%.1f) ｜ 弹弓锚点(屏幕)=(%.1f,%.1f) ｜ R=%.1f Rk=%.2f"
                % (A.tag, arm, label, px, py, SX, SY, g0["R"], g0["Rk"]))
            if pg.evaluate(SAMPLER) != "wrapped":
                out("[%s] %s INCONCLUSIVE：采样器没装上" % (A.tag, arm))
                continue
            pg.mouse.move(px, py)
            pg.wait_for_timeout(60)
            pg.mouse.down()
            pg.wait_for_timeout(80)
            # 拖到弹弓锚点（分步，让 tickLoad 每帧都跑）
            for i in range(1, 21):
                pg.mouse.move(px + (SX - px) * i / 20.0, py + (SY - py) * i / 20.0)
                pg.wait_for_timeout(16)
            pg.wait_for_timeout(260)
            st = pg.evaluate(GEOM_JS)
            if not (st["loadWhole"] and st["loadB"]):
                pg.mouse.move(SX, SY + 6)
                pg.wait_for_timeout(260)
                st = pg.evaluate(GEOM_JS)
            if not (st["loadWhole"] and st["loadB"]):
                out("[%s] %s INCONCLUSIVE：弹药没被弹弓挂上（loadWhole=%s loadB=%s）"
                    % (A.tag, arm, st["loadWhole"], st["loadB"]))
                pg.mouse.up()
                continue
            pg.evaluate("()=>{window.__OC.length=0;}")
            sweep()
            # ★松手前先把指针摆到**左下**：`dx>0`（指针在弹弓右侧）会撞「瞄准点在弹弓左侧
            #   才允许发射」那条门 ⇒ 根本没飞行段、A*c 无数据。左下 260px = 真的会发射。
            for i in range(1, 9):
                pg.mouse.move(SX - 260 * i / 8.0, SY + 260 * i / 8.0)
                pg.wait_for_timeout(16)
            pg.wait_for_timeout(200)
            pg.mouse.up()
            pg.wait_for_timeout(700)
            report(arm, "%s %s" % (arm, label))
            pg.wait_for_timeout(200)

        out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        verdict = "ORBITCTR_OK" if not FAIL else "ORBITCTR_BAD"
        if FAIL:
            out("[%s] 未过项：%s" % (A.tag, FAIL))
        out("[%s] VERDICT: %s" % (A.tag, verdict))
        br.close()
        finish(0)


main()
