# -*- coding: utf-8 -*-
"""_diag_r120c.py —— R120：急刹探针「两条通道互相矛盾」的裁决仪器

## 为什么要有这个文件
`_diag_r118a.py` 修好后同时输出两条时间线：
  · 通道 A `frames` —— rAF（≈60Hz 墙钟）采 `mb.velocity*60` / `mb.position`
  · 通道 B `sub`    —— 页面里挂在 `Matter.Events.on(engine,'afterUpdate')` 上，240 条/模拟秒
现产品跑 S2 时两条线**互相打脸**：
  · A：`t=4754ms x=685 vx 80.0 → −10.8`（球一直在滚，撞墙才减速）
  · B：末 900 条（≈最后 3.75 模拟秒）**全是 0.00/0.00/0.00**
两者不可能同真。★纪律：**两把尺子打架时，先判哪把坏了，再谈物理**（R105/§42.3）。

## 本文件做什么
只跑 S2（+ S1 作对照），把 B 通道补上 `x/y/sl/tok/墙钟`，缓冲放到 8000 条（6s×240=1440 全留），
于是两条线可以按**时间**逐点对齐。判据：
  · C1  B 通道有没有在记（B 条数 ≥ 1200 而不是卡在 900）→ 抓「环形缓冲移位造成的时间错觉」
  · C2  A/B 在同一墙钟时刻的 `vx` 是否一致（|Δ| ≤ 5 px/s）→ 不一致的那条就是坏尺子
  · C3  球在 t≈4750ms 撞方框侧面时，B 通道的 `vx` 序列到底长什么样（逐子步打印）
  · C4  末态 `isSleeping` 与 `velocity` 是否同时为 0（Matter 睡眠**不清 velocity** ⇒ 区分「真停」和「冻结读数」）

末行 `R120C_ALL_OK: True`（扫描完成即 True；结论看打印）。
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- 补丁 1：B 通道带 x/y/sl/tok/墙钟，缓冲 900 → 8000 ----
OLD_PUSH = """      L.sub.push({vx:+(mb.velocity.x*60).toFixed(2), vy:+(mb.velocity.y*60).toFixed(2),
                  om:+(mb.angularVelocity*60).toFixed(2),
                  pair:st});
      if(L.sub.length>900)L.sub.shift();"""
NEW_PUSH = """      L.sub.push({t:+(performance.now()-(window.__L.t0||0)).toFixed(1),
                  x:+mb.position.x.toFixed(1), y:+mb.position.y.toFixed(1),
                  vx:+(mb.velocity.x*60).toFixed(2), vy:+(mb.velocity.y*60).toFixed(2),
                  om:+(mb.angularVelocity*60).toFixed(2),
                  sl:!!mb.isSleeping,
                  tok:(typeof RING_DBG!=='undefined'&&RING_DBG)?RING_DBG.tok:-1,
                  pair:st});
      if(L.sub.length>8000)L.sub.shift();"""
SETUP = A.SETUP.replace(OLD_PUSH, NEW_PUSH)
assert SETUP != A.SETUP, "补丁 1 没打上（OLD_PUSH 不匹配）"

# ---- 补丁 2：KICK 里记墙钟零点 ----
KICK = A.KICK.replace("window.__L.trace=true;   // 启动子步级记录",
                      "window.__L.trace=true; window.__L.t0=performance.now();")
assert KICK != A.KICK, "补丁 2 没打上（KICK 锚点不匹配）"

# ---- 补丁 3：DROP 记下球心（供判定「是不是同一个体」）----
SETUP = SETUP.replace("window.__L={frames:[],colls:[],sub:[],trace:false",
                      "window.__L={frames:[],colls:[],sub:[],trace:false,nsub:0")


def merged(pg, scn, ball_geo, kick, settle_ms=1200, ms=6000):
    pg.reload()
    pg.wait_for_timeout(900)
    info = pg.evaluate(SETUP, {"scn": scn})
    x, cy, r = ball_geo
    pg.evaluate(A.DRAW_BALL, {})
    pg.mouse.move(x, cy - r)
    pg.mouse.down()
    pg.mouse.move(x, cy + r, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(settle_ms)
    d = pg.evaluate(A.DROP, {})
    if d.get("err"):
        print("  !! %s 没找到球：%s" % (scn, d))
        return None
    k = pg.evaluate(KICK, {"vx": kick.get("vx", 240), "vy": kick.get("vy", 0),
                           "om": kick.get("om", 0), "ms": ms})
    if k.get("err"):
        print("  !! %s kick 失败：%s" % (scn, k))
        return None
    pg.wait_for_timeout(ms + 400)
    rd = pg.evaluate(A.READ)
    return {"info": info, "drop": d, "kick": k, "rd": rd}


def report(scn, r):
    frames = r["rd"]["L"]["frames"]
    sub = [s for s in r["rd"]["L"]["sub"] if s.get("t") is not None]
    print("\n== %s ==" % scn)
    print("  [球] rest=%s fric=%s r=%s 起=%s"
          % (r["kick"].get("rest"), r["kick"].get("fric"), r["kick"].get("r"), r["kick"].get("pos")))
    print("  A 通道 frames=%d 条 (%.0fms)   B 通道 sub=%d 条"
          % (len(frames), frames[-1]["t"] if frames else -1, len(sub)))
    # ---------- C1 B 通道是否在记 ----------
    c1 = len(sub) >= 1200
    print("  [C1] B 通道条数 %d %s（6s×240=1440 应全留；≪1440 ⇒ 缓冲被移位或钩子早停）"
          % (len(sub), "OK" if c1 else "★不足"))
    if not sub:
        print("  !! B 通道空 —— 后面 C2/C3 无法判")
        return
    print("      B 首/末： t=%s vx=%s x=%s   →   t=%s vx=%s x=%s"
          % (sub[0]["t"], sub[0]["vx"], sub[0]["x"], sub[-1]["t"], sub[-1]["vx"], sub[-1]["x"]))
    # ---------- C2 两通道对齐 ----------
    print("  [C2] 同一墙钟时刻 A/B 的 vx 对照（最近邻配对，|Δ|>5 ⇒ 有一把是坏尺子）：")
    bad = 0
    shown = 0
    for f in frames:
        best = None
        for s in sub:
            if best is None or abs(s["t"] - f["t"]) < abs(best["t"] - f["t"]):
                best = s
        if best is None or abs(best["t"] - f["t"]) > 8.4:
            continue
        dv = abs(best["vx"] - f["vx"])
        if dv > 5:
            bad += 1
            if shown < 12:
                print("      t=%7.1f  A vx=%8.1f (x=%7.1f sl=%s)   B vx=%8.1f (x=%7.1f sl=%s)   Δ=%.1f"
                      % (f["t"], f["vx"], f["x"], f["sl"], best["vx"], best["x"], best["sl"], dv))
                shown += 1
    print("      ⇒ 不一致点 %d / %d 帧" % (bad, len(frames)))
    # ---------- C3 撞墙瞬间逐子步 ----------
    print("  [C3] 撞方框侧面（墙钟 4300~5300ms）逐子步：")
    win = [s for s in sub if 4300 <= s["t"] <= 5300]
    print("      窗口内 %d 条" % len(win))
    prev = None
    for s in win:
        mark = ""
        if prev is not None and abs(s["vx"] - prev["vx"]) > 8:
            mark = "  <<< 骤变 Δ=%+.1f" % (s["vx"] - prev["vx"])
        if mark or (s["sl"] != prev["sl"] if prev else False):
            print("      t=%7.1f tok=%5d x=%7.1f vx=%8.2f vy=%7.2f om=%7.2f sl=%-5s%s"
                  % (s["t"], s["tok"], s["x"], s["vx"], s["vy"], s["om"], s["sl"], mark))
        prev = s
    # ---------- C4 末态是不是「冻结读数」 ----------
    last = sub[-1]
    print("  [C4] 末态 sub: vx=%.2f om=%.2f sl=%s   frames: vx=%.1f sl=%s"
          % (last["vx"], last["om"], last["sl"], frames[-1]["vx"], frames[-1]["sl"]))
    print("      ⇒ %s" % ("两通道**一致**（球真的停了）" if abs(last["vx"] - frames[-1]["vx"]) <= 5
                         else "两通道**仍不一致** —— 参见 C2"))


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(A.URL)
        pg.wait_for_timeout(1000)
        # S1 对照（无障碍，球应一直 80px/s 滚）；S2 撞方框侧面（用户原症状场景）
        r1 = merged(pg, "S1", (300, A.FLOOR_Y - 30, 30), {"vx": 240}, ms=6000)
        if r1:
            report("S1", r1)
        r2 = merged(pg, "S2", (300, A.FLOOR_Y - 30, 30), {"vx": 240}, ms=6000)
        if r2:
            report("S2", r2)
        br.close()
    print("\n== 页面异常 ==")
    print(errs[:5] if errs else "无")
    print("\nR120C_ALL_OK: %s" % (not errs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
