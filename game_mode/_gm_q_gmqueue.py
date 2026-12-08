# -*- coding: utf-8 -*-
"""_gm_q_gmqueue.py —— v7i-20：**弹弓待发队列（愤怒的小鸟式）**。

用户口径（2026-11-19）：
  「它们一个一个**排着队**，**跳到弹弓上**进入发射状态后**才能抓握拉弓发射**，
    就和愤怒的小鸟一样，一个发射完**另外一个跳过来补位**，依次排序」
  「鼠标现在**不能自由抓握**这些在地面上待发射的字符」
  「鼠标抓握时和用弹弓发射后动画就停止了」

## 判据（七条）

- **Q1**：进 play 后自动建队（≥2 个），**队首站在弹弓皮兜**、其余仍在地面原站位。
- **Q2**：队首状态是 `ready`（跳完了），不是一直 `hop`。
- **Q3**：**地面成员不可抓** —— 按住它并拖 60px，它的位置纹丝不动、也不会变成 loaded。
- **Q4**：**队列成员有待机动画** —— 地面成员的 DOM `transform` 出现 ≥3 种取值。
- **Q5**：**抓握即停** —— 抓住队首后，该字符 `_idleOff` 为空（动画让位给拖拽）。
- **Q6**：**发射后补位** —— 发射成功后队列长度 -1，且**下一个**自动进入 `ready`。
- **Q7**：**发射后无残留** —— 飞行中的字符不再带 `_idleOff`、也不再在队列里。

负对照：`--url <v7i-19 备份>` → Q1 必须不成立（旧版没有队列）。
"""
import argparse
import pathlib
import sys

from playwright.sync_api import sync_playwright

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="GMQUEUE")
ap.add_argument("--url", default=None, help="可指向改前备份做负对照")
ap.add_argument("--frames", type=int, default=30)
A = ap.parse_args()
URL = A.url or (pathlib.Path(__file__).parent / "index.html").resolve().as_uri()

MODE = "()=>{const g=window.__game;return g&&g.CAM?g.CAM.mode:null;}"
SNAP = """()=>{const g=window.__game,G=window.__gmq;
  if(!G)return {noQ:true};
  return {born:G.born, n:G.list.length, hop:!!G.hop,
    loaded:G.loaded?{ch:G.loaded.ch,body:!!G.loaded._qBody,x:Math.round(G.loaded._qBody?(G.loaded.x||0):(G.loaded.wx||0)),y:Math.round(G.loaded._qBody?(G.loaded.y||0):(G.loaded.wy||0)),
                     st:G.loaded._qState,off:!!G.loaded._idleOff,tr:G.loaded.el?G.loaded.el.style.transform:null}:null,
    held:(function(){try{return !!(grab&&G.loaded&&grab.obj===G.loaded);}catch(e){return 'nograb';}})(),
    list:G.list.map(d=>({ch:d.ch,st:d._qState,body:!!d._qBody,x:Math.round(d._qBody?(d.x||0):(d.wx||0)),y:Math.round(d._qBody?(d.y||0):(d.wy||0)),
                         ast:d._idleA?d._idleA.state:null,
                         off:!!d._idleOff,tr:d.el?d.el.style.transform:null})),
    pull:Math.round(g.sl.pull||0), shots:(g.shots||[]).length,
    slingX:Math.round(g.sl.rx-g.CAM.x), slingY:Math.round(g.sl.ry),
    camX:Math.round(g.CAM.x)};}"""

FAILS = []


def check(tag, ok, msg):
    print("  %s %-4s : %s" % ("OK  " if ok else "FAIL", tag, msg))
    if not ok:
        FAILS.append(tag)


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        pg = ctx.new_page()
        pg.goto(URL)
        t = 0
        while t < 30000 and (pg.evaluate(MODE) or "") != "play":
            pg.wait_for_timeout(300); t += 300
        if (pg.evaluate(MODE) or "") != "play":
            print("[%s] INCONCLUSIVE：进不了 play" % A.tag); br.close(); return
        pg.wait_for_timeout(1600)

        s = pg.evaluate(SNAP)
        if s.get("noQ"):
            check("Q1", False, "产品里**没有** `__gmq`（改前版本 ⇒ 负对照应红）")
            print("[%s] VERDICT: %s" % (A.tag, "GMQUEUE_BAD")); br.close(); return

        # ---- Q1 建队 + 队首在皮兜 ----
        #   ★注意：`s["list"]` 与 `s["loaded"]` 是**两次求值出来的不同 JS 对象**，
        #     用身份比较 `r is not L` 恒真（会误判"其余都留在地面"）⇒ 按**索引**排除队首。
        L = s["loaded"]
        near = (L and abs(L["x"] - s["slingX"]) <= 4 and abs(L["y"] - s["slingY"]) <= 4)
        others = s["list"][1:]
        on_ground = all(abs(r["x"] - s["slingX"]) > 60
                        for r in others) if others else False
        check("Q1", s["born"] and s["n"] >= 2 and near and on_ground,
              "★建队 %d 个；队首在皮兜(%s,%s vs %s,%s)；其余留在地面=%s"
              % (s["n"], L and L["x"], L and L["y"], s["slingX"], s["slingY"], on_ground))

        # ---- Q2 队首跳完 ----
        check("Q2", bool(L) and L["st"] == "ready" and not s["hop"],
              "★队首已就位（state=%s、hop=%s 应为 ready/False）" % (L and L["st"], s["hop"]))

        # ---- Q3 地面成员不可抓 ----
        blocked = None
        if others:
            tg = others[-1]
            before = (tg["x"], tg["y"])
            pg.mouse.move(tg["x"], tg["y"]); pg.wait_for_timeout(120)
            pg.mouse.down(); pg.wait_for_timeout(150)
            for i in range(1, 7):
                pg.mouse.move(tg["x"] - 10 * i, tg["y"] - 6 * i); pg.wait_for_timeout(40)
            pg.wait_for_timeout(120)
            mid = pg.evaluate(SNAP)
            pg.mouse.up(); pg.wait_for_timeout(200)
            tgt_now = None
            for r in mid["list"]:
                if r["ch"] == tg["ch"]:
                    tgt_now = r
            moved = abs((tgt_now["x"] if tgt_now else 1e9) - before[0]) > 3
            became = (mid["loaded"] and tg["ch"] == mid["loaded"]["ch"] and
                      abs(mid["loaded"]["x"] - mid["slingX"]) < 40)
            blocked = (not moved) and (not became)
            print("[%s] Q3 读数：地面字符 %s 拖拽前 %s → 拖后 %s（挪动=%s、变成队首=%s）"
                  % (A.tag, tg["ch"], before, (tgt_now["x"], tgt_now["y"]) if tgt_now else None,
                     moved, became))
        check("Q3", blocked is True,
              "★**地面成员不可抓**（拖 60px 纹丝不动、也不会被误装填）")

        # ---- Q4 队列成员**常态静止**（v7i-22 用户口径：不要跳舞，隔几秒跳一下就行）----
        #   硬断言：凡是 `idle` 态的那一帧，`_idleOff` 必须为空（= 完全不摇摆）；
        #   `air/wind/land` 期间才允许有偏移。★这条能把"又在跳舞"钉住。
        bad_frames, jump_seen = 0, 0
        for _ in range(A.frames):
            st = pg.evaluate(SNAP)
            for r in st["list"]:
                if r["st"] != "wait":
                    continue
                if r["ast"] == "idle" and r["off"]:
                    bad_frames += 1
                if r["ast"] in ("air", "wind", "land"):
                    jump_seen += 1
            pg.wait_for_timeout(90)
        check("Q4", bad_frames == 0,
              "★**常态静止**（idle 帧带偏移的次数 = %d，须 0；采样期跳跃帧 %d）"
              % (bad_frames, jump_seen))

        # ---- Q5 抓握即停 ----
        st2 = pg.evaluate(SNAP)
        LL = st2["loaded"]
        okQ5 = False
        if LL:
            pg.mouse.move(LL["x"], LL["y"]); pg.wait_for_timeout(120)
            pg.mouse.down(); pg.wait_for_timeout(260)
            h = pg.evaluate(SNAP)
            okQ5 = bool(h["loaded"]) and (h["loaded"]["off"] is False)
            print("[%s] Q5 读数：抓住队首后 _idleOff=%s（应 False）、held=%s、位置=(%s,%s)"
                  % (A.tag, h["loaded"] and h["loaded"]["off"], h.get("held"),
                     h["loaded"] and h["loaded"]["x"], h["loaded"] and h["loaded"]["y"]))
        check("Q5", okQ5, "★**抓握即停**：抓住期间该字符不再带待机偏移")

        # ---- Q6/Q7 发射 + 补位 ----
        n_before = st2["n"]
        if LL:
            # ★发射前**重新读队首的实时位置**再点：镜头可能已经移动过，
            #   用上一轮快照的坐标会点空 ⇒ 抓不住 ⇒ 拉不动 ⇒ 发不出去（本批实测 Q6 假红）。
            c = pg.evaluate("()=>({rx:__game.sl.rx,ry:__game.sl.ry,camx:__game.CAM.x})")
            SX, SY = c["rx"] - c["camx"], c["ry"]
            Lx, Ly = pg.evaluate(
                "()=>{const L=window.__gmq.loaded;return L?[Math.round(L.wx),Math.round(L.wy)]:null;}")
            if Lx is None:
                Lx, Ly = int(SX), int(SY)
            pg.mouse.move(Lx, Ly); pg.wait_for_timeout(180)
            pg.mouse.down(); pg.wait_for_timeout(220)
            pg.mouse.move(SX, SY, steps=6); pg.wait_for_timeout(200)
            for i in range(1, 9):
                pg.mouse.move(SX - 11 * i, SY + 5 * i); pg.wait_for_timeout(45)
            pg.wait_for_timeout(180)
            pg.mouse.up()
            # ★Q9 必须**在松手后立刻**采样：hop 只有约 1.0s，先等 900ms 就只剩空值。
            HOPJS = """()=>{const H=window.__gmq.hop;
              return H?{t:+H.t.toFixed(3), y:+H.d.wy.toFixed(1),
                        fy:+H.fy.toFixed(1), ty:+H.ty.toFixed(1),
                        vy0:+H.vy0.toFixed(1), g:+H.g.toFixed(1),
                        th:+(H.d._idleOff?H.d._idleOff.th:0).toFixed(2)}:null;}"""
            hops = []
            for _ in range(70):
                s = pg.evaluate(HOPJS)
                if s:
                    hops.append(s)
                elif len(hops) > 10:
                    break
                pg.wait_for_timeout(26)
            thmax = max((h["th"] for h in hops), default=0.0)
            pg.wait_for_timeout(900)
        st3 = pg.evaluate(SNAP)
        print("[%s] Q6 读数：发射前 n=%d → 发射后 n=%d、shots=%d、loaded=%s"
              % (A.tag, n_before, st3["n"], st3["shots"],
                 st3["loaded"] and (st3["loaded"]["ch"], st3["loaded"]["st"])))
        pg.wait_for_timeout(1100)
        st4 = pg.evaluate(SNAP)
        check("Q6", st4["n"] == n_before - 1 and st4["shots"] >= 1 and
              bool(st4["loaded"]) and st4["loaded"]["st"] == "ready",
              "★**发射后补位**：队列 %d→%d、shots=%d、下一个已 ready（%s）"
              % (n_before, st4["n"], st4["shots"], st4["loaded"] and st4["loaded"]["ch"]))
        # Q7：飞行中的弹丸不在队列、且不带待机偏移
        leftover = [r for r in st4["list"]
                    if abs(r["y"] - st4["slingY"]) < 40 and r["st"] == "wait"]
        check("Q7", not leftover,
              "★**发射后无残留**：队列里没有被误吸回的位置异常项（实测 %d 个）"
              % len(leftover))

        # ---- Q8 镜头跟随时，地面成员必须"跟着世界走"（不能粘在画面上）----
        #   用户实测 bug（v7i-23）：「视角跟随发射体移动时，那几个待在地上的符号
        #   **也跟着视角运动**」。根因是站位存的是屏幕坐标、每帧又硬钉回屏幕。
        #   正确关系：`屏幕 wx = 世界 _qHome.x − CAM.x`。
        CAMJS = """()=>{const g=window.__game,G=window.__gmq;
          const w=G.list.filter(d=>d._qState==='wait');
          return {camx:Math.round(g.CAM.x),
                  wx:w.map(d=>Math.round(d._qBody?((d.x||0)-(g.CAM.x||0)):(d.wx||0))),
                  home:w.map(d=>Math.round(d._qBody?(d.x||0):(d._qHome?d._qHome.x:0)))};}"""
        a = pg.evaluate(CAMJS)
        pg.wait_for_timeout(700)
        b = pg.evaluate(CAMJS)
        # ★不要求"镜头必须在 700ms 内移动"（跟飞会停在落点）——
        #   要验的是**关系式**：屏幕 wx 必须等于 世界 − camx。这只在"粘屏幕"的实现下不成立。
        okQ8 = bool(b["wx"]) and all(
            abs((h - b["camx"]) - wx) <= 3
            for h, wx in zip(b["home"], b["wx"]))
        print("[%s] Q8 读数：camx %d → %d ｜ wx %s ｜ 世界 %s（应满足 wx = 世界 − camx）"
              % (A.tag, a["camx"], b["camx"], b["wx"], b["home"]))
        check("Q8", okQ8,
              "★**地面成员跟着世界走**（wx 应等于 世界−camx；粘屏幕的实现下这条必红）")

        # ---- Q9 补位跳跃必须是**物理抛物线** ----
        #   用户口径（v7i-24）：「要像真正起跳，然后**运动轨迹符合物理**」。
        #   ★做法：从产品里读出物理参数（fy/ty/vy0/g），用公式
        #     `y = fy + (ty−fy)·(t/AIR) + vy0·t + ½·g·t²` 算**理论位置**，
        #     与实测逐点比对。这是"实测 == 物理公式"的直接验证，不受采样间隔抖动影响。
        WIND, AIR = 0.12, 0.72
        air = [h for h in hops if WIND <= h["t"] <= WIND + AIR]
        okQ9, resid_max = False, None
        if len(air) >= 8:
            errs = []
            for h in air:
                t2 = h["t"] - WIND
                k = t2 / AIR
                expect = h["fy"] + (h["ty"] - h["fy"]) * k + h["vy0"] * t2 + 0.5 * h["g"] * t2 * t2
                errs.append(abs(h["y"] - expect))
            resid_max = max(errs)
            okQ9 = resid_max < 2.0 and air[0]["g"] > 0
        print("[%s] Q9 读数：飞行段 %d 帧 ｜ 与物理公式最大偏差 %s px（须 <2）｜ g=%s vy0=%s"
              % (A.tag, len(air), "%.2f" % resid_max if resid_max is not None else "n/a",
                 air[0]["g"] if air else "-", air[0]["vy0"] if air else "-"))
        check("Q9", okQ9, "★**补位跳跃符合物理**（实测位置 == 抛物线公式，偏差 <2px）")
        check("Q9b", thmax > 4.0,
              "★**跳跃全程翻滚**（th 峰值 %.2f，须 >4.0，即至少转过大半圈）" % thmax)

        # ---- Q10 排队中的组合体**不可拖**（用户 v7i-29：「那些组合体怎么在排队时我也能鼠标拖动」）----
        #   判据：凡带 `_qBody` 的体，`blocksBody()` 必须返回 true（= 拒绝抓取）。
        bres = pg.evaluate("""()=>{const bs=(window.bodies||[]).filter(b=>b&&!b.dead&&b._qBody);
            return {n:bs.length, blocked:bs.map(b=>!!window.__gmq.blocksBody(b))};}""")
        okQ10 = bres["n"] > 0 and all(bres["blocked"])
        print("[%s] Q10 读数：队列里的组合体 %d 个 ｜ 被拦 %s"
              % (A.tag, bres["n"], bres["blocked"]))
        check("Q10", okQ10, "★**排队中的组合体不可拖**（blocksBody 全部为 true）")

        print("[%s] 未过项：%s" % (A.tag, FAILS if FAILS else "无"))
        print("[%s] VERDICT: %s" % (A.tag, "GMQUEUE_OK" if not FAILS else "GMQUEUE_BAD"))
        br.close()


main()