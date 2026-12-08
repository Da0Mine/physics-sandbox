# -*- coding: utf-8 -*-
"""量 v7g bug④(a)「松手之后：要**绕着轨道转**（公转），不是**疯狂自转**」。

用户原话（2026-10-09）：
    「还有这个bug也没解决，并且我一松手怎么就不转了，现在是我一松手他就疯狂自转，
      但是我要的是它和之前一样围绕着轨道旋转啊」

## 「公转」与「自转」在这份产品里是两个不同的量（判据挂哪个量）

  · **公转** = `orb.spin`：`tickOrbs` 用它算出墨迹落点
      `orb.gx = B.x + Rk·cos(spin)`、`orb.gy = B.y − R + Rk·sin(spin)`
      ⇒ 墨迹沿「以体为圆心、半径 `Rk` 的圆」走 —— **这就是用户在挂载期看到的那件事**
      （挂载期圆心被钉在弹弓锚点，所以看着是"绕着弹弓上的轨道转"）。
  · **自转** = `B.th`：`syncGlyphs` 里 `th2 = B.th + B.wob`，只改**字形自身的朝向**
      ⇒ 字形原地打转，位置不动。

用户口径是「和之前（挂载期）一样围绕着轨道旋转」⇒ **要推进的是 `orb.spin`，不是 `B.th`**。

## 真因（改前）

`tryLaunch` 里把挂载期的 ω 夹好后交给 `stepBodyShot`：
    `WB._spinOmega = clamp(WB._orbitOmega, ±MV2R_SPIN_MAX)`   // 上限 14 rad/s
    `stepBodyShot`: `B.th = (B.th||0) + B._spinOmega*dt`      // ← 写的是**自转**
而 `tickOrbs` 对 `_ammoMv2r` 有一句 `if(!B._ammoMv2r)o.spin+=dt*0.8` ⇒ **飞行期 `orb.spin` 冻死**
（发射时被 `tryLaunch` 拧到 `π/2` 之后再不动）。
⇒ 实测（`_tmp_v7f_orbit.py` P4，改前）：松手后 `th 0 → 70.23 rad`（≈14 rad/s，`MV2R_SPIN_MAX` 顶格）
   而 `orb.spin` Δ=0 —— 与用户「疯狂自转、不再绕轨道」逐字对上。

## 判据（每个量都取**末态 + 绝对量**）

  L1 前提：真的发射了 —— `stats.lastLaunch.ch === 'mv2r'` 且 `shots` 增 1；否则 INCONCLUSIVE。
  L2 **公转在继续**：飞行窗口内 `orb.spin` 净增量 `Δspin ≥ SPIN_MIN`（改前 Δ=0）。
  L3 **不再自转**：同一窗口 `|Δ B.th| ≤ TH_MAX`（改前 ≈ 17 rad）。
  L4（**守卫，不是判别量**）墨迹跟着体飞：`max |墨迹质心 − (B.x,B.y)| ≤ Rk + FOLLOW_PAD`
      —— 防"公式被留在弹弓那儿、体自己飞走"这种改坏法。
      ★读数别被它误导：改前 **19.8px** / 改后 **254.3px** —— **改后更大是对的**。
        改前 `orb.spin` 冻在 `π/2` ⇒ 墨迹偏移恰好为 0 ⇒ 公式与体**重合**（所以只有 19.8px）；
        改后 `orb.spin` 在推进 ⇒ 墨迹沿半径 `Rk=120` 的圆走 ⇒ 到体心 ≈ `Rk + |布局质心|`。
        也就是说 **L4 只是"别断链"的守卫**，它变大正是本 bug 被修好的副产品。
  L5 体真的在飞：`|B.x_末 − B.x_释放| ≥ FLY_MIN`（否则是原地没出去，L2/L3 无意义）。

★★L4 换过一次，理由是**尺子无牙**（记录下来，别再踩）：
  第一版写成「墨迹到圆心距离 vs Rk」，改前 12.37 / 改后 11.80 —— 两边几乎一样，
  那个量由**字形槽位布局**主导，跟本 bug 无关。
  第二版写成「残差 `墨迹 − orb 标记点` 的漂移 drift」：改前 **20.80** / 改后 **6.49** ——
  只差 3 倍。原因很实在：`orbGeom/syncGlyphs` 那套里 4 个公式字形的**质心几乎压在体心上**
  （实测残差均值只有 10~15px），所以 `B.th` 自转只让质心**轻微打转**。
  ⇒ 这条量**天然钝**，拿它当判据就只能靠"把阈值卡在 20.8 与 6.5 中间"= **拟合**。
  本 bug 真正强分离的量是 **L2（0.000 vs +10.35）与 L3（10.485 vs 0.000）** —— 一个数量级
  以上的差距 ⇒ 判据只挂这两条，L4 降级成守卫（用**口径标定**顺带把 DOM 口径钉死）。

## 三臂

  正臂   ：`--tag LAUNCHREV`                    → `VERDICT: LAUNCHREV_OK`
  校准臂 ：`--tag CAL --url <改前备份>`          → `VERDICT: LAUNCHREV_BAD`（L2 与 L3 必红）

★松手点在弹弓**左侧**（`dx<0`）—— 这是唯一能真发射的姿态（见 `_gm_q_aimdir.py` 的方向口径）；
  往右拉在 bug② 之后会被判为"瞄准朝左"而终止发射。

用法：
  D:/python3.12.1/python.exe _gm_q_launchrev.py --tag LAUNCHREV
  D:/python3.12.1/python.exe _gm_q_launchrev.py --tag CAL --url <file:///...pre-bug34.html>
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
ap.add_argument("--tag", default="LAUNCHREV")
ap.add_argument("--url", default=None, help="可指向改前备份做校准臂（必须报 LAUNCHREV_BAD）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--pull", type=float, default=150.0, help="松手前的拉开量（屏幕 px，往左）")
ap.add_argument("--fly-ms", type=int, default=1300, help="松手后采样窗口(ms)")
ap.add_argument("--spin-min", type=float, default=1.0, help="公转净增量下限(rad)")
ap.add_argument("--th-max", type=float, default=0.10, help="自转净增量上限(rad)")
ap.add_argument("--drift-tol", type=float, default=4.0, help="墨迹相对轨道的漂移上限(px)（仅供参考，不当判据）")
ap.add_argument("--follow-max", type=float, default=320.0,
                help="墨迹到体心的上限(px)：Rk(120) + 公式布局半展宽(实测质心约 200~255) ⇒ 留到 320")
ap.add_argument("--fly-min", type=float, default=80.0, help="末态位移下限(px)")
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()

CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode}:null;}"""

GEOM_JS = """()=>{
  const g=window.__game; if(!g) return null;
  let B=null;
  for(let i=0;i<bodies.length;i++){const b=bodies[i];
    if(b&&!b.dead&&b._ammoMv2r&&b.orb){B=b;break;}}
  if(!B) return null;
  return {camx:g.CAM.x, rx:g.sl.rx, ry:g.sl.ry, R:B.orb.R||120,
          bx:B.x, by:B.y, Rk:(B.orb.R||120)*Math.max(B.orb.k,0.001),
          loadWhole:!!g.sl.loadWhole, loadB:(g.sl.loadB===B),
          pull:g.sl.pull||0, omega:B._orbitOmega||0,
          nShots:(g.shots||[]).length,
          lastCh:(g.stats&&g.stats.lastLaunch)?String(g.stats.lastLaunch.ch):null};}"""

# 采样点 = **主程序 `render()` 被调用的那一刻**（包一层 `render`，只读、不改产品文件）。
# ★为什么不用独立的 rAF 采样器（本支第一版就是那么写的，L4 直接失真成 881px）：
#   · 松手后 `CAM.mode='follow'`，字形 DOM 的 `left` 是**屏幕系**（`wholeScreenOf` 补了 −CAM.x），
#     而 `orb.gx/gy` 是**世界系** ⇒ 残差里混进整整一个 `CAM.x`；
#   · 更麻烦的是**帧序**：`_frame0` 里 `tickOrbs`（写 `orb.gx`）→ `syncGlyphs`（写 DOM）→
#     `render`，而 `−CAM.x` 补偿在**随后**的 `gameTick` 里才刷。
#   ⇒ 在 `render` 入口处采样，`DOM`／`CAM.x`／`orb.gx` **全部属于同一帧**（补偿是上一帧的
#     `CAM.x`，而此刻 `CAM.x` 也还没被本帧 `stepCam` 推进）⇒ 三者自洽，残差才可解释。
REC_START = """()=>{
  window.__LR=[]; window.__lrOn=true;
  window.__lrEnd=performance.now()+%(ms)d;
  if(window.__lrWrapped) return 'already';
  const _r=window.render;
  if(typeof _r!=='function') return 'no render';
  window.__lrWrapped=1;
  window.render=function(){
    try{
      if(window.__lrOn&&performance.now()>window.__lrEnd) window.__lrOn=false;
      if(window.__lrOn){
        const g=window.__game;
        let B=null;
        for(let i=0;i<bodies.length;i++){const b=bodies[i];
          if(b&&!b.dead&&b._ammoMv2r&&b.orb){B=b;break;}}
        if(B){
          const R=B.orb.R||120;
          let ix=0,iy=0,nn=0,lv0=null;
          for(let j=0;j<B.glyphs.length;j++){
            const g2=B.glyphs[j];
            if(!g2||g2.dead||!g2.el) continue;
            if(typeof BAR!=='undefined'&&g2.type===BAR) continue;
            const r=g2.el.getBoundingClientRect();
            ix+=r.left+r.width/2; iy+=r.top+r.height/2; nn++;
            if(lv0===null&&g2.el.style) lv0=parseFloat(g2.el.style.left);
          }
          window.__LR.push({th:B.th||0, spin:B.orb.spin, R:R,
            k:B.orb.k, bx:B.x, by:B.y, gx:B.orb.gx, gy:B.orb.gy,
            camx:g.CAM.x, shot:!!B._shotBody, nS:(g.shots||[]).length,
            inkx:(nn?ix/nn:null), inky:(nn?iy/nn:null), nInk:nn, lv0:lv0});
        }
      }
    }catch(e){}
    return _r.apply(this,arguments);
  };
  return 'rec';}"""


def main():
    lines = []
    FAIL = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_launchrev_%s.txt" % A.tag).write_text(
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
            out("[%s] VERDICT: INCONCLUSIVE（开场视角没回到 play）" % A.tag)
            br.close()
            finish(3)

        g0 = pg.evaluate(GEOM_JS)
        if not g0:
            out("[%s] VERDICT: INCONCLUSIVE（找不到 mv²/r 弹药体）" % A.tag)
            br.close()
            finish(3)
        SX, SY = g0["rx"] - g0["camx"], g0["ry"]
        PX = g0["bx"] - g0["camx"] + 0.0
        PY = g0["by"] - g0["R"]                        # 抓圆心（与 `_gm_q_orbitctr.py` A1 同款）
        out("[%s] play 位：弹弓锚点(屏幕)=(%.1f,%.1f) ｜ 圆心(屏幕)=(%.1f,%.1f) ｜ R=%.1f ｜ shots=%s"
            % (A.tag, SX, SY, PX, PY, g0["R"], g0["nShots"]))

        # ---- ① 拖到弹弓上挂好 ----
        pg.mouse.move(PX, PY)
        pg.wait_for_timeout(60)
        pg.mouse.down()
        pg.wait_for_timeout(80)
        for i in range(1, 21):
            pg.mouse.move(PX + (SX - PX) * i / 20.0, PY + (SY - PY) * i / 20.0)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(260)
        st = pg.evaluate(GEOM_JS)
        if not (st["loadWhole"] and st["loadB"]):
            pg.mouse.move(SX, SY + 6)
            pg.wait_for_timeout(280)
            st = pg.evaluate(GEOM_JS)
        if not (st["loadWhole"] and st["loadB"]):
            out("[%s] VERDICT: INCONCLUSIVE（弹药没挂上：loadWhole=%s loadB=%s）"
                % (A.tag, st["loadWhole"], st["loadB"]))
            pg.mouse.up()
            br.close()
            finish(3)
        out("[%s] 已挂上：pull=%.1f ｜ _orbitOmega=%.3f rad/s" % (A.tag, st["pull"], st["omega"]))

        # ---- ② 往**左**拉开（dx<0 ⇒ 唯一能真发射的姿态） ----
        tx, ty = SX - A.pull, SY + 30.0
        for i in range(1, 21):
            pg.mouse.move(SX + (tx - SX) * i / 20.0, SY + (ty - SY) * i / 20.0)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(420)
        b = pg.evaluate(GEOM_JS)
        out("[%s] 松手前：pull=%.1f ｜ _orbitOmega=%.3f rad/s ｜ shots=%d"
            % (A.tag, b["pull"], b["omega"], b["nShots"]))
        pg.evaluate(REC_START % {"ms": A.fly_ms + 4000})
        pg.wait_for_timeout(120)                        # 先采几帧"挂载末态"做基准
        base = pg.evaluate("()=>(window.__LR||[]).length")
        before = pg.evaluate(GEOM_JS)

        # ---- ③ 松手发射 ----
        pg.mouse.up()
        pg.wait_for_timeout(A.fly_ms)
        pg.evaluate("()=>{window.__lrOn=false;}")
        recs = pg.evaluate("()=>window.__LR||[]")
        after = pg.evaluate(GEOM_JS)
        out("[%s] 采样 %d 帧（基准 %d 帧 + 飞行 %d 帧）"
            % (A.tag, len(recs), base, len(recs) - base))
        if len(recs) < 12:
            out("[%s] VERDICT: INCONCLUSIVE（采样帧太少）" % A.tag)
            br.close()
            finish(3)

        fired = bool(after and after["lastCh"] == "mv2r" and after["nShots"] >= 1)
        check("L1", fired, "真的发射了：lastLaunch.ch=%s shots=%s"
              % ((after or {}).get("lastCh"), (after or {}).get("nShots")))
        if not fired:
            out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
            out("[%s] VERDICT: LAUNCHREV_BAD" % A.tag)
            br.close()
            finish(0)

        # 飞行窗口 = 松手之后那一段（丢开头 4 帧：`tryLaunch` 会把 spin 拧到 π/2）
        fly = recs[base:]
        fly = [r for r in fly if r.get("shot")]
        if len(fly) < 8:
            out("[%s] VERDICT: INCONCLUSIVE（飞行态采样帧太少：%d）" % (A.tag, len(fly)))
            br.close()
            finish(3)
        w = fly[4:] if len(fly) > 12 else fly
        spin0, spin1 = w[0]["spin"], w[-1]["spin"]
        th0, th1 = w[0]["th"], w[-1]["th"]
        dspin = spin1 - spin0
        dth = abs(th1 - th0)
        # res = 墨迹质心 − 轨道标记点（`tickOrbs` 写出的 `orb.gx/gy`）。
        # 这一项已经把"公转"减掉了，剩下的只有 `Rot(B.th)·c`（槽位布局随自转的旋转）。
        ww = [r for r in w if r.get("inkx") is not None]
        drift = None
        if len(ww) >= 8:
            # ---- 口径标定：`left`（`syncGlyphs` 刚写下的）到底是**裸世界位**还是**已补 −CAM.x**？
            #   `lv0` = 第一个字形的 `style.left`；槽位偏移至多 ±60px，而 `CAM.x` 是 ±530~970
            #   ⇒ 两个候选差值里，**小的那个**就是真口径。这一步是把口径量出来，不是猜。
            dl = [r["lv0"] - r["bx"] for r in ww if r.get("lv0") is not None]
            dc = [r["lv0"] - (r["bx"] - r["camx"]) for r in ww if r.get("lv0") is not None]
            if dl and dc:
                out("[%s] 口径标定：left−B.x ∈ [%.1f,%.1f]（极差 %.1f）｜ left−(B.x−CAM.x) ∈ [%.1f,%.1f]（极差 %.1f）"
                    % (A.tag, min(dl), max(dl), max(dl) - min(dl),
                       min(dc), max(dc), max(dc) - min(dc)))
            # 字形 DOM 的 x 与世界系 `orb.gx` 差一个相机量 ⇒ 两个候选都算，报**极差小的那个**
            # （正解的特征就是"减掉公转之后残差是个常量"，错口径会带进整个 ΔCAM.x）。
            cand = {}
            for key, fn in (("world", lambda r: r["inkx"]),
                            ("screen", lambda r: r["inkx"] + r["camx"])):
                rx = [fn(r) - r["gx"] for r in ww]
                ry = [r["inky"] - r["gy"] for r in ww]
                mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
                dr = max(math.hypot(rx[i] - mx, ry[i] - my) for i in range(len(rx)))
                cand[key] = (dr, mx, my, rx, ry)
            pick = "world" if cand["world"][0] <= cand["screen"][0] else "screen"
            for key in ("world", "screen"):
                dr, mx, my, rx, ry = cand[key]
                out("[%s] 口径「%s」：残差 drift=%.2f px ｜ 均值=(%.1f,%.1f) ｜ x∈[%.1f,%.1f] y∈[%.1f,%.1f]%s"
                    % (A.tag, key, dr, mx, my, min(rx), max(rx), min(ry), max(ry),
                       "   ← 采用" if key == pick else ""))
            drift = cand[pick][0]
            # L4 守卫用的量：墨迹（世界系）到**体心**的距离。
            # 用**标定出来的那个口径**（`pick`）算，免得又踩相机坑。
            inkw = [((r["inkx"] if pick == "world" else r["inkx"] + r["camx"]), r["inky"])
                    for r in ww]
            foll = [math.hypot(inkw[i][0] - ww[i]["bx"], inkw[i][1] - ww[i]["by"])
                    for i in range(len(ww))]
            followmax = max(foll)
            out("[%s] 墨迹到体心距离：中位=%.1f 最大=%.1f px（守线上限 %.0f）｜ 参考：drift=%.2f px"
                % (A.tag, sorted(foll)[len(foll) // 2], followmax, A.follow_max, drift))
        else:
            followmax = None
        flydx = abs(w[-1]["bx"] - w[0]["bx"])
        out("[%s] 飞行窗口 %d 帧：spin %.3f → %.3f（Δ=%+.3f rad）｜ th %.3f → %.3f（|Δ|=%.3f rad）"
            % (A.tag, len(w), spin0, spin1, dspin, th0, th1, dth))
        out("[%s] 体末态位移 %.1f px（质心 %d 个字形）" % (A.tag, flydx, (ww[0]["nInk"] if ww else 0)))
        check("L2", dspin >= A.spin_min,
              "公转在继续：Δspin=%+.3f rad（下限 +%.2f）" % (dspin, A.spin_min))
        check("L3", dth <= A.th_max,
              "不再自转：|Δth|=%.3f rad（上限 %.2f）" % (dth, A.th_max))
        if followmax is None:
            out("[%s] L4 INCONCLUSIVE：拿不到字形 DOM 盒（nInk=0）" % A.tag)
        else:
            check("L4", followmax <= A.follow_max,
                  "守卫·墨迹跟着体飞（到体心最大 %.1f px，上限 %.0f）" % (followmax, A.follow_max))
        check("L5", flydx >= A.fly_min,
              "体真的打出去了：末态位移 %.1f px（下限 %.0f）" % (flydx, A.fly_min))

        out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        verdict = "LAUNCHREV_OK" if not FAIL else "LAUNCHREV_BAD"
        if FAIL:
            out("[%s] 未过项：%s" % (A.tag, FAIL))
        out("[%s] VERDICT: %s" % (A.tag, verdict))
        br.close()
        finish(0)


main()
