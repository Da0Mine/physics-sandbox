# -*- coding: utf-8 -*-
"""量 v7g bug①「左边那些初始弹药，只要鼠标动过它，它就锁在屏幕相对位置、跟着视角走」。

用户原话（2026-10-09）：
    「还有一个bug，左边发射弹药在那里只有鼠标移动了它，它就会开始跟随视角移动而移动，
      始终保持在屏幕相对位置」

## 真因（改前，已定位到行）

`gameTick` 的弹药同步循环里，弹药**一被抓起**就 `_a._ammo=false` ⇒ 它掉进**主程序那条
自由字符通道**（`place()` 把 `wx` 直接写进 `el.style.left`）。那条通道的位置是**屏幕系**、
对相机平移**免疫** ⇒ 相机一走它原地不动 = "锁在屏幕相对位置"。

★注意这条**不是**"弹药没跟上相机"那么轻 —— 它的**世界位**也一样坏掉：摘掉 `_ammo` 之后
  没人再按 `sl.x+dx` 重算 `gx`，那个 `gx` 就**冻在出生值**上。所以改前的症状是两头空：
  · DOM（`cx`）跟着指针走到落点、此后**再也不动**（屏幕系）；
  · 世界位（`gx`）冻在弹弓旁 —— 与 DOM 已经**不是同一个点**了（差一整个拖动距离）。
改后：`_ammoFree` 接管，`gx` 跟着指针走、松手后在**世界系**里阻尼积分并触地即停，
每帧按 `wx=gx−CAM.x` 写屏幕位 ⇒ 两个口径重新自洽，而且**跟着世界走**。

## 判据（一律挂产品级语义：用户看得见的那两件事 = "在世界里不动" + "跟着相机走"）

    F1 摘标签  ：拖到空地松手之后，那一颗必须 `ammo=false` **且** `free=true`
                 （两件事拆开：摘的是"道具身份"，留的是"位置口径"）。
    F2 两口径自洽（松手后、相机静止）：`|cx − (gx − camX)| ≤ 3px`。
                 ★这是"同步真的在跑"的判据：改前 `gx` 冻在弹弓旁而 `cx` 在落点，
                   这一项当场就红（落差 = 拖动距离，几百 px），不是靠猜。
    F3 世界位不动 + 跟着相机走（★主判据）：真实点右箭头把镜头切到建筑视角，
                 · `ΔCAM.x > 200`（否则这一步什么都没测）
                 · `|gx − gx0| ≤ 0.5px`   —— 它**在世界里没动**
                 · `|cx − cx0| ≥ 150px`   —— 它**在屏幕上跟着相机走了**
                 · 并且**再次**满足 `|cx − (gx − camX)| ≤ 3px`
                 ★★★"世界位不动"与"屏幕位跟着动"**必须同时成立** —— 这就是
                   "世界系锚定"的定义本身。只查一条都会被别的机制骗过去：
                   · 只看 `gx` 不动 ⇒ "压根没同步"（改前就是 `gx` 冻住）也能过；
                   · 只看 `cx` 动了 ⇒ "屏幕系被阻尼推着漂"也能过。
                   两臂一起，才等价于"它是一个待在场景里的物件"。
    F4 回 play 后仍成立：再点左箭头回 play ⇒ F2 的关系与 F3 的"世界位不变"照旧。
    F5 不打扰发射链路：全程 `shots.length === 0`（初始弹药不许被自动装填）。

## 三臂

  正臂   ：`--tag GFREE`                        → 期望 `VERDICT: AMMOFREE_OK`
  校准臂 ：`--tag CAL --url <pre-bugfix 备份>`  → 期望 `VERDICT: AMMOFREE_BAD`
           ★意义：证明这套读数**不是探针自己算出来的**。那个备份里 `_ammoFree` 不存在、
             `gx` 冻在弹弓旁 ⇒ F1/F2 必红。若正臂绿而它不红，说明尺子接错了地方。
  退化臂 ：镜头切不过去 / 拖不动 ⇒ `INCONCLUSIVE`（不许当成 OK）。

用法：
  D:/python3.12.1/python.exe _gm_q_ammofree.py --tag GFREE
  D:/python3.12.1/python.exe _gm_q_ammofree.py --tag CAL --url <file:///...pre-bugfix.html>
"""
import argparse
import json
import pathlib
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="GFREE")
ap.add_argument("--url", default=None, help="可指向备份做校准臂（必须报 AMMOFREE_BAD）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--tol-sync", type=float, default=3.0, help="F2/F3 两口径自洽容差")
ap.add_argument("--tol-gx", type=float, default=0.5, help="F3 世界位允许的变化")
ap.add_argument("--min-dcam", type=float, default=200.0, help="F3 这一步必须真的移动相机")
ap.add_argument("--min-cx", type=float, default=150.0, help="F3 屏幕位必须跟着移动的最小量")
A = ap.parse_args()
if A.url:
    URL = A.url

CAM_JS = """()=>{const g=window.__game;
  return (g&&g.CAM)?{m:g.CAM.mode,x:+g.CAM.x.toFixed(2)}:null;}"""
NAV_JS = """()=>{const g=window.__game;const n=(g&&g.navInfo)?g.navInfo():null;
  return n?{canR:!!n.canR,canL:!!n.canL,r:n.r,l:n.l}:null;}"""
HIT_JS = """(p)=>{const e=document.elementFromPoint(p.x,p.y);
  return e?{tag:e.tagName,cls:(e.className||'').toString()}:null;}"""
AMMO_JS = """()=>{const g=window.__game;
  if(!g||typeof g.ammoInfo!=='function')return null;
  const o=g.ammoInfo();
  const els=[...document.querySelectorAll('.gm-ammo')];
  o.dom=[];
  for(const e of els){
    const r=e.getBoundingClientRect();
    o.dom.push({ch:e.textContent,cx:+(r.left+r.width/2).toFixed(1),
                cy:+(r.top+r.height/2).toFixed(1)});
  }
  o.domN=els.length;
  o.shots=g.shots?g.shots.length:null;
  return o;}"""


def R(v, n=1):
    return None if v is None else round(v, n)


def main():
    lines = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_ammofree_%s.txt" % A.tag).write_text("\n".join(lines), encoding="utf-8")
        br.close()
        sys.exit(code)

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": A.vw, "height": A.vh}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(A.settle)
        # 与 `_gm_q_ammo.py` 同款：只摘**纯表现层**的折起类（没有任何玩法代码读它）；
        # 对没有这个类的版本是空操作 ⇒ 校准臂继续有效。
        if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
            pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
            pg.wait_for_timeout(420)

        t = 0
        while t < 15000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
            pg.wait_for_timeout(150)
            t += 150
        cam0 = pg.evaluate(CAM_JS)
        if not cam0 or cam0.get("m") != "play":
            out("[%s] VERDICT: INCONCLUSIVE（开场视角没回到 play）" % A.tag)
            finish(3)

        a0 = pg.evaluate(AMMO_JS)
        if a0 is None:
            out("[%s] 产品没有 `ammoInfo` 出口 ⇒ INCONCLUSIVE" % A.tag)
            finish(3)
        out("[%s] play 位 CAM.x=%s ｜ 弹弓屏幕 x=%s ｜ groundY=%s ｜ 字符弹药 %d 颗"
            % (A.tag, a0["camX"], a0["slingScreenX"], a0["groundY"], a0.get("domN")))

        # ---------- 挑一颗：唯一的那颗 M（dx=−292；DOM 里 textContent=='M' 唯一定位）----------
        tgt = None
        for i, it in enumerate(a0["items"]):
            if it["ch"] == "M":
                tgt = it
                break
        if tgt is None:
            out("[%s] VERDICT: INCONCLUSIVE（没找到那颗 M，弹药堆不在）" % A.tag)
            finish(3)
        tdom = None
        for d in a0["dom"]:
            if d["ch"] == "M":
                tdom = d
                break
        if tdom is None:
            out("[%s] VERDICT: INCONCLUSIVE（DOM 里没找到 M 字形）" % A.tag)
            finish(3)
        out("[%s] 目标：%s 出生 dx=%s ｜ 世界位 (%s,%s) ｜ DOM 中心 (%s,%s)"
            % (A.tag, tgt["ch"], tgt["dx"], tgt["gx"], tgt["gy"], tdom["cx"], tdom["cy"]))

        # ---------- 拖到空地松手 ----------
        REST = pg.evaluate("""()=>{const g=window.__game;
            return {sx:g.sl.rx-g.CAM.x, sy:g.sl.ry, LOAD_R:(g.LOAD_R||112)};}""")
        sling = (REST["sx"], REST["sy"])
        need = REST["LOAD_R"] + 40

        def seg_min_dist(p, q, c):
            px, py = p
            qx, qy = q
            cx, cy = c
            dx, dy = qx - px, qy - py
            L2 = dx * dx + dy * dy
            if L2 <= 0:
                return ((px - cx) ** 2 + (py - cy) ** 2) ** 0.5
            t0 = max(0.0, min(1.0, ((cx - px) * dx + (cy - py) * dy) / L2))
            return ((px + t0 * dx - cx) ** 2 + (py + t0 * dy - cy) ** 2) ** 0.5

        # ★落点全部**在弹弓左边**（弹药堆本来就在左边 ⇒ 继续往左拖，路径必然远离弹弓）。
        cand_pts = [(240, 300), (int(A.vw * 0.12), int(A.vh * 0.30)),
                    (int(A.vw * 0.10), int(A.vh * 0.55)), (int(A.vw * 0.08), int(A.vh * 0.18))]
        dv, best = None, None
        for pt in cand_pts:
            h = pg.evaluate(HIT_JS, {"x": pt[0], "y": pt[1]})
            d = seg_min_dist((tdom["cx"], tdom["cy"]), pt, sling)
            out("[%s] 候选落点 %s 命中=%s ｜ 拖动路径离弹弓最短 %dpx（需 ≥ %d）"
                % (A.tag, pt, h, int(d), int(need)))
            if h and h.get("tag") == "CANVAS" and d >= need:
                dv, best = pt, d
                break
        if dv is None:
            out("[%s] VERDICT: INCONCLUSIVE（找不到既空白又不会路过弹弓的落点）" % A.tag)
            finish(3)

        dvx, dvy = dv
        out("[%s] 抓起 M @ (%s,%s) 拖到 (%g,%g)（路径离弹弓 %dpx）"
            % (A.tag, tdom["cx"], tdom["cy"], dvx, dvy, int(best)))
        pg.mouse.move(tdom["cx"], tdom["cy"])
        pg.mouse.down()
        for i in range(1, 17):
            pg.mouse.move(tdom["cx"] + (dvx - tdom["cx"]) * i / 16,
                          tdom["cy"] + (dvy - tdom["cy"]) * i / 16)
            pg.wait_for_timeout(16)
        mid = pg.evaluate(AMMO_JS)
        mheld = None
        if mid:
            for it in mid["items"]:
                if it["ch"] == "M":
                    mheld = it
        loaded = pg.evaluate("()=>!!window.__game.sl.load")
        out("[%s] 拖动中：M 的 ammo=%s free=%s ｜ 弹弓被顺手装填 = %s（应 False）"
            % (A.tag, (mheld or {}).get("ammo"), (mheld or {}).get("free"), loaded))
        # ★松手前先**停稳**：`grab.svx/svy` 取的是"最后一次 pointermove 的速度"
        #   （`(pointer.sx-grab.lx)/dt`），一路甩到底再松手会带出一段甩出速度
        #   ⇒ 松手后它自己再滑几十 px（阻尼很强、约几 px～十几 px）⇒ 与"世界位必须不动"
        #   这条判据打架。这里补一步"小位移 + 长间隔"的收尾移动，让 `dtt` 变大、
        #   速度落到产品自己的 `spd>40` 门之下（主程序那句 `else{L.vx=0;L.vy=0;}`）。
        pg.wait_for_timeout(350)
        pg.mouse.move(dvx + 0.4, dvy)
        pg.wait_for_timeout(350)
        pg.mouse.up()
        pg.wait_for_timeout(900)

        def pick_M(o):
            if not o:
                return None
            for it in o.get("items", []):
                if it["ch"] == "M":
                    return it
            return None

        a1 = pg.evaluate(AMMO_JS)
        m1 = pick_M(a1)
        f1 = bool(m1) and (m1.get("ammo") is False) and (m1.get("free") is True)
        out("[%s] F1 摘标签：M 的 ammo=%s free=%s ⇒ %s"
            % (A.tag, (m1 or {}).get("ammo"), (m1 or {}).get("free"), "OK" if f1 else "FAIL"))
        if not m1:
            out("[%s] VERDICT: INCONCLUSIVE（松手后 M 从弹药数组里消失了）" % A.tag)
            finish(3)

        def resid(item, camx):
            if item is None or item.get("cx") is None or item.get("gx") is None:
                return None
            return abs(item["cx"] - (item["gx"] - camx))

        r1 = resid(m1, a1["camX"])
        f2 = (r1 is not None) and (r1 <= A.tol_sync)
        out("[%s] F2 松手后两口径自洽：cx=%s gx=%s camX=%s ⇒ |cx−(gx−cam)|=%s（容差 %g）⇒ %s"
            % (A.tag, R(m1["cx"]), R(m1["gx"]), a1["camX"], R(r1, 2), A.tol_sync,
               "OK" if f2 else "FAIL"))
        gx0, cx0 = m1["gx"], m1["cx"]
        out("[%s] 松手后的基准：世界位 gx0=%s ｜ 屏幕位 cx0=%s（落点 %g,%g）"
            % (A.tag, R(gx0), R(cx0), dvx, dvy))
        pg.screenshot(path="_gm_q_ammofree_%s_0_dropped.png" % A.tag)

        # ---------- F3 切到建筑视角：世界位不动 + 屏幕位跟着走 ----------
        f3 = None
        nv = pg.evaluate(NAV_JS)
        if not nv or not nv.get("r"):
            out("[%s] F3 SKIP：play 态没拿到右箭头位置" % A.tag)
        elif not nv.get("canR"):
            out("[%s] F3 SKIP：右箭头此刻不可点（canR=False）" % A.tag)
        else:
            pg.mouse.click(nv["r"]["x"], nv["r"]["y"])
            t, tv = 0, None
            while t < 8000:
                s = pg.evaluate(CAM_JS)
                if s and s["m"] == "towerhold":
                    tv = s
                    break
                pg.wait_for_timeout(120)
                t += 120
            if not tv:
                out("[%s] F3 SKIP：镜头没到 towerhold" % A.tag)
            else:
                pg.wait_for_timeout(300)
                a2 = pg.evaluate(AMMO_JS)
                m2 = pick_M(a2)
                if not m2:
                    out("[%s] F3 SKIP：镜头切过去后 M 不见了（被别的机制删了？）" % A.tag)
                else:
                    dcam = abs(a2["camX"] - a1["camX"])
                    dgx = abs(m2["gx"] - gx0)
                    dcx = abs(m2["cx"] - cx0)
                    r2 = resid(m2, a2["camX"])
                    f3 = ((dcam > A.min_dcam) and (dgx <= A.tol_gx) and (dcx >= A.min_cx)
                          and (r2 is not None) and (r2 <= A.tol_sync))
                    out("[%s] F3 镜头 ΔCAM.x=%.0f（>%g 才算真测了）｜ 世界位变化 %s（≤%g）"
                        " ｜ 屏幕位变化 %s（≥%g）｜ |cx−(gx−cam)|=%s ⇒ %s"
                        % (A.tag, dcam, A.min_dcam, R(dgx, 2), A.tol_gx, R(dcx, 1), A.min_cx,
                           R(r2, 2), "OK" if f3 else "FAIL"))
                    pg.screenshot(path="_gm_q_ammofree_%s_1_tower.png" % A.tag)

                    # ---------- F4 回 play ----------
                    nv2 = pg.evaluate(NAV_JS)
                    if nv2 and nv2.get("l"):
                        pg.mouse.click(nv2["l"]["x"], nv2["l"]["y"])
                        t = 0
                        while t < 8000:
                            s = pg.evaluate(CAM_JS)
                            if s and s["m"] == "play":
                                break
                            pg.wait_for_timeout(120)
                            t += 120
                        pg.wait_for_timeout(300)
                        a3 = pg.evaluate(AMMO_JS)
                        m3 = pick_M(a3)
                        if m3:
                            r3 = resid(m3, a3["camX"])
                            dgx3 = abs(m3["gx"] - gx0)
                            f3 = f3 and (r3 is not None) and (r3 <= A.tol_sync) and (dgx3 <= A.tol_gx)
                            out("[%s] F4 回 play：世界位变化 %s（≤%g）｜ |cx−(gx−cam)|=%s ⇒ 并入 F3"
                                % (A.tag, R(dgx3, 2), A.tol_gx, R(r3, 2)))
                        else:
                            f3 = False
                            out("[%s] F4 回 play 后 M 不见了 ⇒ F3 判 FAIL" % A.tag)
                    else:
                        out("[%s] F4 SKIP：回程箭头不可用（不影响 F3 主判）" % A.tag)
        if f3 is None:
            f3 = False

        shots_end = pg.evaluate("()=>window.__game.shots.length")
        f5 = (a0.get("shots") == 0) and (a1.get("shots") == 0) and (shots_end == 0)
        out("[%s] F5 shots 数：初始=%s ｜ 松手后=%s ｜ 收尾=%s ⇒ %s"
            % (A.tag, a0.get("shots"), a1.get("shots"), shots_end, "OK" if f5 else "FAIL"))

        verdict = "AMMOFREE_OK" if (f1 and f2 and f3 and f5) else "AMMOFREE_BAD"
        if verdict != "AMMOFREE_OK":
            out("[%s] 未过项：%s" % (A.tag,
                  [n for n, v in (("F1", f1), ("F2", f2), ("F3", f3), ("F5", f5)) if v is not True]))
        out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        out("[%s] VERDICT: %s" % (A.tag, verdict))
        finish(0)


main()
