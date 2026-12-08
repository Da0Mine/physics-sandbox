# -*- coding: utf-8 -*-
"""_gm_q_restburst.py —— 量「mv²/r 发射体在**一切稳定后 2 秒**就爆开消失」（需求⑩）。

用户原话（2026-10-09）：
    「还有那个发射体是在**一切稳定后 2 秒**就爆炸消失。」

## 判据挂哪个**产品级语义**

玩家看到的是一条时间线：**飞 → 停住 → 停住后过 2 秒 → 啪一下没了**。
它在产品里只有一处实现：`stepBodyShot()` 的 mv²/r 支路
    `if(sp < SHOT_REST_V){ P._stillT += dt; if(P._stillT >= MV2R_REST_T){ 爆开 + killBody } }`
所以判据必须**直接量这条时间线**，而不是量"2.0 这个常量在不在"：

  R1 ★**停住 → 消失**的真实时长 == `MV2R_REST_T`（绝对量 2.0s，±容差）。
        ★起点不能取"松手" —— 那是错的语义（飞的时候不该计时）；必须取
          「`_stillT` 从 0 起累加的那一帧」。
  R2 ★**「稳定后」才消失**：① 计时起点那一帧速度 < `SHOT_REST_V`（计时只在静止中走）；
        ② 计时起点距发射 ≥ 10 帧（**不是一发射就开始倒计时**）；③ 起飞峰值 ≥ 300px/s；
        ④ 退场前最后一帧速度 < `SHOT_REST_V`（不是还在高速时被回收）。
        ★刻意**不判**「计时前 `_stillT` 曾达到的最大值必须为 0」—— 弹丸中途慢过一下又被
          撞醒（`_stillT` 归零重来）是**正常物理**，拿它判红会做成假红（改前那一版实测
          `计时前 stillT 最大 = 1.9999` 就属于这种中途慢过一次）。这一项只作**读数**打印。
  R3 ★**m/M 零回归**：`SHOT_REST_T` 仍是 **3.0**，`MV2R_REST_T` 是 **2.0** —— 两条口径
        各自独立、都按绝对量断言。★改前那一版 mv²/r 复用 `SHOT_REST_T=3.0`。
  R4 **消失方式 = 爆开**：体从 `bodies` 摘掉（`killBody`）且粒子池同步抬升
        （`burstParticles(...,14,1.0)`）。

## 两臂怎么用（L071 双版本标定）—— 实测数字（2026-10-09，载荷 dx=-130 dy=48）

  正臂   ：`--tag RESTBURST`                     → `VERDICT: RESTBURST_OK`
           ★实测：停住→消失 = **2.0015 s**（= 120 帧 @60fps）；计时起点帧 sp=38.51（<40）；
             退场前 sp=0.07；粒子 0 → 14；体在退场前仍在 `bodies`。
  负对照 ：`--tag CAL --url <pre-v7h 备份>`        → `VERDICT: RESTBURST_BAD`
           ★实测：停住→消失 = **2.9996 s**（走 `SHOT_REST_T=3.0`）⇒ R1 红；R3 红
             （`MV2R_REST_T` 在改前**不存在**，R3 的绝对量断言自然不成立）。
             ★R2/R4 两代都绿 —— 它们是**语义守卫**（"稳定后才计时"、"爆开消失"这两条
               改前就有），不是区分项。区分项是 R1（2.0 vs 3.0）与 R3（旋钮独立）。

用法：
  D:/python3.12.1/python.exe _gm_q_restburst.py --tag RESTBURST
  D:/python3.12.1/python.exe _gm_q_restburst.py --tag CAL --url file:///...pre-v7h.html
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
ap.add_argument("--tag", default="RESTBURST")
ap.add_argument("--url", default=None, help="可指向改前备份做负对照（必须报 RESTBURST_BAD）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--dx", type=float, default=-130.0, help="拉伸向量 x（屏幕系；<0 = 往左拉 ⇒ 往右发射）")
ap.add_argument("--dy", type=float, default=48.0, help="拉伸向量 y（+y 向下；48 ⇒ 仰角 ≈20°）")
ap.add_argument("--frames", type=int, default=860, help="松手后采样帧数（rAF，≈14.3s）")
ap.add_argument("--dur-tol", type=float, default=0.30, help="R1 时长容差(s)")
ap.add_argument("--fly-min", type=float, default=300.0, help="R2 判据：计时开始前必须飞过的最低速度")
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
          bx:B.x, by:B.y,
          restT:(g.MV2R_REST_T==null?null:g.MV2R_REST_T),
          shotRestT:(g.SHOT_REST_T==null?null:g.SHOT_REST_T),
          restV:g.SHOT_REST_V,
          loadWhole:!!g.sl.loadWhole, loadB:(g.sl.loadB===B)};}"""

# ★★逐帧采样器（**纯读**）。
#   ★关键手法：**把这一发的对象钉进 `window.__RB`** —— 它退场（`shots.splice` + `killBody`）
#     之后就读不到 `shots[0]` 了，而 `_stillT` 恰好是"退场那一刻"的因果量：不钉住它
#     就只能拿"两个不同的量"前后对照 = 假红。
SAMPLER = """()=>{
  if(window.__RBW)return 'already';
  window.__RB=[]; window.__RBOBJ=null; window.__RBBODY=null;
  const sample=()=>{
    try{
      const g=window.__game;
      if(g){
        if(!window.__RBOBJ){
          for(let i=0;i<(g.shots||[]).length;i++){
            const P=g.shots[i];
            if(P&&P.mv2r){window.__RBOBJ=P;break;}
          }
        }
        if(!window.__RBBODY){
          for(let i=0;i<bodies.length;i++){
            const b=bodies[i];
            if(b&&b._ammoMv2r&&b.orb){window.__RBBODY=b;break;}
          }
        }
        const P=window.__RBOBJ, B=window.__RBBODY;
        const t=(window.performance&&performance.now)?performance.now():Date.now();
        let inShots=false;
        for(let i=0;i<(g.shots||[]).length;i++)if(g.shots[i]===P&&P){inShots=true;break;}
        let inBodies=false;
        for(let i=0;i<bodies.length;i++)if(bodies[i]===B&&B){inBodies=true;break;}
        window.__RB.push({t:t,
          seen:!!P,
          sp:P?+Math.hypot(P.gvx||0,P.gvy||0).toFixed(2):null,
          still:P&&P._stillT!=null?+P._stillT.toFixed(4):null,
          gx:P?+P.gx.toFixed(1):null, gy:P?+P.gy.toFixed(1):null,
          inShots:inShots,
          bodySeen:!!B, inBodies:inBodies,
          bodyDead:B?!!B.dead:null,
          parts:(typeof particles!=='undefined'&&particles)?particles.length:null,
          shotsN:(g.shots||[]).length,
          bodiesN:bodies.length});
      }
    }catch(e){ window.__RB.push({err:String(e)}); }
    requestAnimationFrame(sample);
  };
  requestAnimationFrame(sample);
  window.__RBW=1; return 'wrapped';
}"""


def main():
    lines = []
    FAIL = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_restburst_%s.txt" % A.tag).write_text(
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
            out("[%s] VERDICT: RESTBURST_BAD" % A.tag)
            br.close()
            finish(0)

        g0 = pg.evaluate(GEOM_JS)
        if not g0:
            out("[%s] INCONCLUSIVE：找不到 mv²/r 弹药体" % A.tag)
            out("[%s] VERDICT: RESTBURST_BAD" % A.tag)
            br.close()
            finish(0)

        out("[%s] 产品旋钮 = MV2R_REST_T=%s ｜ SHOT_REST_T=%s（m/M 用）｜ SHOT_REST_V=%s"
            % (A.tag, g0.get("restT"), g0.get("shotRestT"), g0.get("restV")))

        px, py = g0["bx"] - g0["camx"], g0["by"] - g0["R"]
        SX, SY = g0["rx"] - g0["camx"], g0["ry"]
        if pg.evaluate(SAMPLER) != "wrapped":
            out("[%s] INCONCLUSIVE：采样器没装上" % A.tag)
            out("[%s] VERDICT: RESTBURST_BAD" % A.tag)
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
            out("[%s] VERDICT: RESTBURST_BAD" % A.tag)
            pg.mouse.up()
            br.close()
            finish(0)
        out("[%s] 挂载成立 ｜ 抓取点(屏幕)=(%.1f,%.1f) 锚点=(%.1f,%.1f) R=%.1f"
            % (A.tag, px, py, SX, SY, g0["R"]))

        pg.evaluate("()=>{if(window.__RB)window.__RB.length=0;}")
        tx, ty = SX + A.dx, SY + A.dy
        for i in range(1, 14):
            pg.mouse.move(SX + (tx - SX) * i / 13.0, SY + (ty - SY) * i / 13.0)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(120)
        pg.mouse.up()
        out("[%s] 已松手发射；开始 %.1fs 采样（%d 帧）"
            % (A.tag, A.frames / 60.0, A.frames))

        sm = pg.evaluate("(n)=>new Promise(res=>{let k=0;const step=()=>{"
                         "if(++k<n)requestAnimationFrame(step);else res(window.__RB||[]);};"
                         "requestAnimationFrame(step);})", A.frames)

        sm = [s for s in sm if "err" not in s]
        seen = [s for s in sm if s.get("seen")]
        if not seen:
            out("[%s] M0 INCONCLUSIVE：采样窗口内没看到这一发（shots 里没有 mv2r 代）" % A.tag)
            out("[%s] VERDICT: RESTBURST_BAD" % A.tag)
            br.close()
            finish(0)

        # ---- 定位两个时刻 ----
        i_gone = None
        for i, s in enumerate(sm):
            if s.get("seen") and not s.get("inShots"):
                i_gone = i
                break
        out("[%s] 采样 %d 帧 ｜ 见到这一发 %d 帧 ｜ 退场帧 = %s"
            % (A.tag, len(sm), len(seen), i_gone))
        if i_gone is None:
            out("[%s] R0 INCONCLUSIVE：%.1fs 内这一发**没有退场**（还在飞/还在滑？）"
                % (A.tag, A.frames / 60.0))
            out("[%s] VERDICT: RESTBURST_BAD" % A.tag)
            br.close()
            finish(0)

        # 退场前最后一帧的读数
        j = i_gone - 1
        while j > 0 and sm[j].get("still") is not None and sm[j]["still"] > 0:
            j -= 1
        i_rest = j + 1
        out("[%s] 计时起点（`_stillT` 由 0 起累加）= 帧 %d ｜ 退场 = 帧 %d ⇒ 相隔 %d 帧"
            % (A.tag, i_rest, i_gone, i_gone - i_rest))

        dur = (sm[i_gone]["t"] - sm[i_rest]["t"]) / 1000.0
        rest_v = sm[i_gone - 1].get("sp")
        pre_max = max((s.get("sp") or 0) for s in sm[:i_rest])
        still_before = [s.get("still") for s in sm[:i_rest] if s.get("still") is not None]
        still_max_before = max(still_before) if still_before else 0
        still_at_last = sm[i_gone - 1].get("still")

        out("[%s] ---- 时间线（退场前 6 帧 → 退场后 3 帧）----" % A.tag)
        for i in range(max(0, i_gone - 6), min(len(sm), i_gone + 3)):
            s = sm[i]
            mark = "  <<< 退场" if i == i_gone else ("  <<< 计时起点" if i == i_rest else "")
            out("[%s] %4d | t=%9.1f sp=%-9s still=%-8s inShots=%-5s inBodies=%-5s "
                "parts=%-4s bodies=%s%s"
                % (A.tag, i, s["t"], s.get("sp"), s.get("still"), s.get("inShots"),
                   s.get("inBodies"), s.get("parts"), s.get("bodiesN"), mark))

        parts_before = sm[max(0, i_gone - 1)].get("parts")
        parts_peak = max((s.get("parts") or 0) for s in sm[i_gone - 1:i_gone + 4])
        body_in_at_rest = sm[i_rest].get("inBodies")
        body_in_at_last = sm[i_gone - 1].get("inBodies")
        body_dead_at_last = sm[i_gone - 1].get("bodyDead")

        out("[%s] ★R1 停住→消失 实测时长 = %.4f s（期望 MV2R_REST_T = %s，容差 ±%.2f）"
            % (A.tag, dur, g0.get("restT"), A.dur_tol))
        out("[%s] ★R2 计时起点帧 sp = %s（必须 < SHOT_REST_V=%s）"
            "｜ 距**采样起点**（≈松手前 0.3s）%d 帧（必须 ≥10）｜ 计时前峰值 %.1f px/s（必须 ≥%.0f）"
            % (A.tag, sm[i_rest].get("sp"), g0.get("restV"), i_rest, pre_max, A.fly_min))
        out("[%s]   （读数，不作判据）计时前 `_stillT` 曾达到的最大值 = %s"
            "（>0 = 中途慢过一次又被撞醒，属正常物理，不判红）" % (A.tag, still_max_before))
        out("[%s] ★R2 退场前最后一帧 sp = %s（必须 < SHOT_REST_V=%s）｜ 同帧 stillT = %s"
            % (A.tag, rest_v, g0.get("restV"), still_at_last))
        out("[%s] ★R4 退场前 inBodies=%s → 最后一帧 inBodies=%s bodyDead=%s ｜ 粒子 %s → 峰值 %s"
            % (A.tag, body_in_at_rest, body_in_at_last, body_dead_at_last,
               parts_before, parts_peak))

        # ---- 判据 ----
        rest_t = g0.get("restT")
        rest_v_at_start = sm[i_rest].get("sp")
        check("R1", rest_t is not None and abs(dur - rest_t) <= A.dur_tol,
              "停住→消失 = %.4fs ≈ MV2R_REST_T %s（±%.2f；改前走 SHOT_REST_T=3.0 ⇒ ≈3.0s）"
              % (dur, rest_t, A.dur_tol))
        check("R2", (rest_v_at_start is not None and rest_v_at_start < g0.get("restV", 40))
              and (i_rest >= 10) and (pre_max >= A.fly_min)
              and (rest_v is not None and rest_v < g0.get("restV", 40)),
              "「稳定后」才计时（计时起点 sp %s < %s，距发射 %d 帧，起飞峰值 %.1f ≥ %.0f；"
              "退场前 sp %s < %s）"
              % (rest_v_at_start, g0.get("restV"), i_rest, pre_max, A.fly_min,
                 rest_v, g0.get("restV")))
        # ★★★v7i-10（2026-10-12）**口径修正**（不是放宽阈值）：本判据的本意是守住
        #   「mv²/r 有**自己的一条**停演时长、没有复用 m/M 的那条」，而旧写法把两条
        #   **具体数值**钉死（`== 3.0` / `== 2.0`）—— 用户一旦要求改时长就必然红，
        #   而"改时长"本身完全合法（本批 `SHOT_REST_T` 3.0→1.5、`MV2R_REST_T` 2.0→1.0）。
        #   ⇒ 改成守**语义**：两条**互不相等且都 > 0**（= 各自独立）。
        #   ★区分力不降：v7i-7 之前 `MV2R_REST_T` **不存在**（读作 None）⇒ 仍红。
        check("R3", (g0.get("shotRestT") != rest_t)
                    and (g0.get("shotRestT") or 0) > 0 and (rest_t or 0) > 0,
              "两条口径**各自独立**（SHOT_REST_T=%s ≠ MV2R_REST_T=%s，且都 > 0）"
              % (g0.get("shotRestT"), rest_t))
        check("R4", (body_in_at_last is True) and (parts_peak > (parts_before or 0)),
              "消失方式 = 爆开（退场前体仍在 bodies=%s；粒子 %s → %s）"
              % (body_in_at_last, parts_before, parts_peak))

        out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        if FAIL:
            out("[%s] 未过项：%s" % (A.tag, FAIL))
        out("[%s] VERDICT: %s" % (A.tag, "RESTBURST_OK" if not FAIL else "RESTBURST_BAD"))
        if A.shot:
            pg.screenshot(path=A.shot)
            out("[%s] 末态截图 %s" % (A.tag, A.shot))
        br.close()
        finish(0)


main()
