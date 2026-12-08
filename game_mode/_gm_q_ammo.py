# -*- coding: utf-8 -*-
"""量 第十批 ③「弹弓旁初始就放着 3 个 m + 1 个 M」。

用户原话：「然后在左边的弹弓那里，初始就放置着三个 m 和一个 M」。

## 口径（判据挂**产品级语义**，不挂引擎实现位）

    A1 数量    ：初始场上恰好 **3 个 m + 1 个 M**。两路交叉核验：
                  · 产品自报 `__game.ammoInfo().counts`（世界位那一套）
                  · DOM 真值  `document.querySelectorAll('.gm-ammo')` 的文本多重集
                ★两路必须一致 —— 只看产品自报，会把"自报与渲染脱节"放过去。
    A2 落位    ：每颗的**渲染中心**必须等于自己的世界位减去相机（`cx == gx − CAM.x`，±3px）。
                ★这条是"同步真的在跑"的判据，不是"恰好摆在正确的地方"。
    A3 就在弹弓那儿：**弹药堆必须在弹弓的左边**，且横距、离地高各有上下界：
                · `60 ≤ slingScreenX − cx ≤ 420` —— 差分方向就是判据本身。用户第十批原话
                  是「在**左边**的弹弓那里」（说的其实是弹弓在屏幕左边），第十一批把这句话
                  拧正了：「那些字符最开始要放到弹弓的**左边**，而不是右边」。
                  ★写成 `slingScreenX − cx`（而不是 `cx − slingScreenX`）是为了让
                    **越界的方向**一眼可读：读数 > 0 ⇒ 弹药在弹弓左边（要的），
                    < 0 ⇒ 又跑回右边去了（第十一批改前就是这个符号）。
                · `12 ≤ groundY − cy ≤ 24` —— "**站在**地面上"的独立下界（字形中心高出
                  地面线约半个字高）。
                  ★刻意不引用产品自报的 `dy`（那就是自证）：低于 12px = 埋进地面、
                    高于 24px = 浮在空中。
    A4 静止    ：连续 90 帧，每颗的 `cx/cy` **极差 ≤ 1.0px**。
                （"初始就放置着" ⇒ 它们是静止的道具，不许抖、不许漂。）
    A5 跟相机  ：真实点击右箭头（`navInfo().r`）把镜头切到建筑视角 →
                · `CAM.x` 确实变了（|Δ| > 200，否则这一步什么都没测）
                · 每颗的**世界位 gx/gy 不变**（它是 `sl.x+dx`，与相机无关）
                · 每颗**仍然**满足 A2 的同步关系与 A3 的落位
                ⇒ 弹药是**场景的一部分**（跟着弹弓走），不是钉在屏幕上的一张贴纸。
                再点左箭头回 play，落位必须回到 A3 的读数（±3）。
    A6 抓起即摘掉"道具身份"：真实把一颗弹药拖到空地松手 →
                · 拖动中它的 `ammo` 标志就该变 false（它不再是"摆在弹弓旁的那一件"）
                · 松手后它**没有**被摆回"钉住位"（与 `slingScreenX+dx` 相差 > 60px）。
                ★★v7g 校准：**"摘 `ammo`"≠"脱离世界位托管"**。改前这一条被读成
                  "不再被世界位同步"，而 v7g 起另打 `_ammoFree` 继续按世界位接管
                  （用户 bug①：「只有鼠标移动了它，它就会开始跟随视角移动而移动」——
                   摘掉之后的**屏幕系**通道就是那条 bug）。
                  所以这条只守"道具身份已摘"，**位置口径**由 `_gm_q_ammofree.py` 专管。
                ★★落点必须让**拖动路径离弹弓 ≥ LOAD_R+40**：否则路过弹弓就把这颗
                  偷装填了、松手还会直接发射（初始弹药就在弹弓旁边，这是真会踩的坑 ——
                  本尺子第一版把 M 拖到左上方 (400,260)，路径离弹弓只有 99px < LOAD_R 112
                  ⇒ 真的发射了一发，镜头转成 follow→peek）。尺子自己会打印这个距离。
    A7 不打扰发射链路：全程 `shots.length === 0` —— 初始待机、A4 采样期、
                以及 A5/A6 的"点视角按钮 / 拖动一颗弹药"之后，都不许凭空多出弹丸。
                （初始弹药**不能**被自动装填：`shotCandidate()` 只认"用户正在拖的那颗"。）

## 三臂

  正臂   ：`--tag B10_ammo`             → 期望 `VERDICT: AMMO_OK`
  校准臂①：`--tag CAL --url <pre-b10c3 备份>` → 期望 `VERDICT: NO_AMMO`（量尺必须能红）
           ★意义：证明"读到 4 颗"这件事**不是**探针自己算出来的，
             而是产品真的摆在那里（改前的备份里一颗都没有）。
  校准臂②：`--tag CALR --url <pre-batch11 备份>` → 期望 `VERDICT: AMMO_BAD`
           ★★第十一批加的**这一臂才是真的在测 A3**：那个备份里弹药**在右边**
             （四档 dx = +96/+158/+220/+292），改后是**负**的。若 A3 的符号写反了、
             或压根没接上，这一臂就会**误报绿** —— 它守的是"判据方向"本身，
             不是"有没有弹药"。改前那一臂（NO_AMMO）对方向是**天然盲**的。

用法：
  D:/python3.12.1/python.exe _gm_q_ammo.py --tag B11_ammo
  D:/python3.12.1/python.exe _gm_q_ammo.py --tag CAL  --url <pre-b10c3 备份的 file:// URI>
  D:/python3.12.1/python.exe _gm_q_ammo.py --tag CALR --url <pre-batch11 备份的 file:// URI>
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
ap.add_argument("--tag", default="B10_ammo")
ap.add_argument("--url", default=None, help="可指向备份做校准臂（必须报 NO_AMMO）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--still-frames", type=int, default=90, help="A4 采样帧数（rAF）")
ap.add_argument("--tol-sync", type=float, default=3.0, help="A2/A5 渲染位与世界位的容差")
ap.add_argument("--tol-still", type=float, default=1.0, help="A4 极差上限")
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
  /* ★DOM 真值：按产品挂的语义类名（`.gm-ammo`）数，不靠自报。 */
  const els=[...document.querySelectorAll('.gm-ammo')];
  o.domCounts={}; o.dom=[];
  for(const e of els){
    o.domCounts[e.textContent]=(o.domCounts[e.textContent]||0)+1;
    const r=e.getBoundingClientRect();
    o.dom.push({ch:e.textContent,cx:+(r.left+r.width/2).toFixed(1),
                cy:+(r.top+r.height/2).toFixed(1)});
  }
  o.domN=els.length;
  o.shots=g.shots?g.shots.length:null;
  return o;}"""
# 帧内原子采样：一次 evaluate 取完（不许在 Python 侧逐个 getattr 拼）
SAMPLE_JS = """(n)=>new Promise(res=>{
  const g=window.__game; const out=[];
  function snap(){
    const o=(typeof g.ammoInfo==='function')?g.ammoInfo():{items:[],camX:0,groundY:0,slingScreenX:0};
    return {camX:o.camX, groundY:o.groundY, slingX:o.slingScreenX,
            items:(o.items||[]).map(it=>({ch:it.ch,ammo:!!it.ammo,dx:it.dx,cx:it.cx,cy:it.cy,
                                          gx:it.gx,gy:it.gy})),
            shots:g.shots?g.shots.length:null};
  }
  let k=0;
  function step(){ out.push(snap()); if(++k<n)requestAnimationFrame(step); else res(out); }
  step();
})"""


def R(v, n=1):
    return None if v is None else round(v, n)


def main():
    lines = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_ammo_%s.txt" % A.tag).write_text("\n".join(lines), encoding="utf-8")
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

        # ★★第十六批 ①（#62）：桌面档托盘从此**恒折起且点不开**（用户口径「折起+锁死，
        #   完全同手机版」）⇒ 原「点一次把手展开」这条兜底在正臂上必然空转。而本支要测的是
        #   **别的机制**，它需要一个符号上场 ⇒ 只把**纯表现层**的那个类摘掉（`#panel` 的折起
        #   就是这一条 CSS 规则，没有任何玩法代码读它），玩法状态一个都没动。托盘自身的行为
        #   由 `_gm_q_panel.py` 专管，那一支不许用这段。
        #   ★对上一代（没有这个类的备份臂）是**空操作** ⇒ 老校准臂继续有效。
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
        out("[%s] 相机 play 位 CAM.x=%s ｜ 弹弓屏幕 x=%s ｜ 地面 groundY=%s"
            % (A.tag, cam0["x"], (a0 or {}).get("slingScreenX"), (a0 or {}).get("groundY")))

        # ---------- A1 数量 ----------
        if a0 is None:
            out("[%s] A1 ✗ 产品没有 `ammoInfo` 出口（改前备份即如此）" % A.tag)
            out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
            out("[%s] VERDICT: NO_AMMO" % A.tag)
            finish(0)
        c, dc = a0.get("counts") or {}, a0.get("domCounts") or {}
        ok1 = (c == {"m": 3, "M": 1}) and (dc == {"m": 3, "M": 1}) and a0.get("domN") == 4
        out("[%s] A1 数量：自报 counts=%s ｜ DOM .gm-ammo=%s (n=%s) ⇒ %s"
            % (A.tag, json.dumps(c, ensure_ascii=False), json.dumps(dc, ensure_ascii=False),
               a0.get("domN"), "OK" if ok1 else "FAIL"))
        if not ok1:
            out("[%s] VERDICT: NO_AMMO" % A.tag)
            out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
            finish(2)
        items = a0["items"]
        out("[%s] A1 明细：%s" % (A.tag, json.dumps(items, ensure_ascii=False)))

        def pinned(snap):
            return [it for it in snap["items"] if it.get("ammo") is True]

        def chk_layout(snap, tag):
            """A2 + A3：逐颗核「渲染位 == 世界位 − 相机」（只对仍被钉住的几颗）。"""
            ps = pinned(snap)
            mx = 0.0
            bad = []
            for it in ps:
                d = abs(it["cx"] - (it["gx"] - snap["camX"]))
                mx = max(mx, d)
                # ★★第十一批：横距是**带符号**的 —— `left = slingScreenX − cx`。
                #   正 = 在弹弓左边（第十一批的规格）｜负 = 又跑回右边（改前那种）。
                left = snap["slingX"] - it["cx"]
                # ★"站在地面上"的**产品级**下界（不引用产品自报的 dy，避免自证）：
                #   字形中心应当高出地面线约半个字高（F=48 ⇒ 17px 上下）。
                #   · 低于 12px ⇒ 半个身子埋进地面（第一版抄了自由字符的落地钳制
                #     `groundY-8`，特写图里就是这么埋着的）；
                #   · 高于 24px ⇒ 浮在地面上方。
                lift = snap["groundY"] - it["cy"]
                if d > A.tol_sync or not (60 <= left <= 420) or not (12 <= lift <= 24):
                    bad.append("%s 同步差=%.1f 离弹弓(左正右负)=%s 离地高=%s（应 12~24）"
                               % (it["ch"], d, R(left), R(lift)))
            out("[%s] %s 同步：%d 颗被钉住，最大 |渲染中心 − (世界位−相机)| = %.2fpx（容差 %g）｜ 越界 %d 颗"
                % (A.tag, tag, len(ps), mx, A.tol_sync, len(bad)))
            for b in bad:
                out("[%s]    ✗ %s" % (A.tag, b))
            return len(ps) > 0 and mx <= A.tol_sync and not bad, mx

        snap0 = {"items": items, "camX": a0["camX"],
                 "groundY": a0["groundY"], "slingX": a0["slingScreenX"]}
        ok2, _ = chk_layout(snap0, "A2/A3")

        # ---------- A4 静止 ----------
        sm = pg.evaluate(SAMPLE_JS, A.still_frames)
        rng = []
        for i in range(len(items)):
            xs = [s["items"][i]["cx"] for s in sm
                  if i < len(s["items"]) and s["items"][i]["cx"] is not None]
            ys = [s["items"][i]["cy"] for s in sm
                  if i < len(s["items"]) and s["items"][i]["cy"] is not None]
            rng.append((max(xs) - min(xs), max(ys) - min(ys)))
        mxr = max([max(a, b) for a, b in rng], default=0.0)
        ok4 = bool(items) and mxr <= A.tol_still
        out("[%s] A4 静止：%d 帧逐颗极差 %s ｜ 最大 %.2fpx（上限 %g）⇒ %s"
            % (A.tag, A.still_frames, [("x%.1f/y%.1f" % r) for r in rng], mxr, A.tol_still,
               "OK" if ok4 else "FAIL"))

        # 取证：play 视角全景 + 弹弓与弹药堆的特写（人工复核清单要看的就这两张）
        pg.screenshot(path="_gm_q_ammo_%s_0_play.png" % A.tag)
        _sx = a0["slingScreenX"]
        pg.screenshot(path="_gm_q_ammo_%s_0_closeup.png" % A.tag,
                      clip={"x": max(0, _sx - 140), "y": max(0, a0["groundY"] - 300),
                            "width": 560, "height": 380})

        # ---------- A5 跟相机（有意排在 A6 之前：此刻 4 颗都还没被碰过）----------
        ok5 = None
        nv = pg.evaluate(NAV_JS)
        out("[%s] A5 点前 lens=%s ｜ 右箭头位置=%s" % (A.tag, pg.evaluate(CAM_JS), nv))
        if not nv or not nv.get("r"):
            out("[%s] A5 SKIP：play 态没拿到右箭头位置" % A.tag)
        elif not nv.get("canR"):
            out("[%s] A5 SKIP：右箭头此刻不可点（canR=False，当前 mode=%s）"
                % (A.tag, (pg.evaluate(CAM_JS) or {}).get("m")))
        else:
            out("[%s] A5 点右箭头 @ (%s,%s) 命中=%s ⇒ 把镜头切到建筑视角"
                % (A.tag, R(nv["r"]["x"]), R(nv["r"]["y"]),
                   pg.evaluate(HIT_JS, {"x": nv["r"]["x"], "y": nv["r"]["y"]})))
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
                out("[%s] A5 SKIP：镜头没到 towerhold" % A.tag)
            else:
                pg.wait_for_timeout(250)
                b = pg.evaluate(AMMO_JS)
                dcam = abs(b["camX"] - a0["camX"])
                # ★按下标配对（不按"过滤后的顺序"配）：A6 已经把最后一颗摘掉了，
                #   两边过滤后会错位 —— 用下标 + `items[i].ammo` 当门。
                pairs = [(x, items[i]) for i, x in enumerate(b["items"])
                         if i < len(items) and items[i].get("ammo") is True]
                mxg = max([abs(x["gx"] - o["gx"]) for x, o in pairs], default=9e9)
                bs = [x for x, _ in pairs]
                ok5a, _ = chk_layout({"items": b["items"], "camX": b["camX"],
                                      "groundY": b["groundY"], "slingX": b["slingScreenX"]}, "A5")
                ok5 = (dcam > 200) and (mxg <= 0.5) and ok5a
                out("[%s] A5 镜头 ΔCAM.x=%.0f（>200 才算真测了）｜ 仍钉住的 %d 颗世界位最大变化 %.2fpx"
                    % (A.tag, dcam, len(bs), mxg if mxg < 9e8 else -1))
                pg.screenshot(path="_gm_q_ammo_%s_2_tower.png" % A.tag)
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
                    pg.wait_for_timeout(250)
                    c2 = pg.evaluate(AMMO_JS)["items"]
                    back = [abs(c2[i]["cx"] - items[i]["cx"]) for i in range(len(items))
                            if i < len(c2) and items[i].get("ammo") is True
                            and c2[i].get("cx") is not None]
                    out("[%s] A5 回 play 后仍钉住的 %d 颗渲染位回位误差 %s px"
                        % (A.tag, len(back), [R(v) for v in back]))
                    if max(back, default=9e9) > A.tol_sync:
                        ok5 = False
                else:
                    out("[%s] A5 回程箭头不可用（不影响 A5 主判）" % A.tag)

        # ---------- A6 抓起即变普通字符 ----------
        # ★前置：必须回到 play（否则"钉住位"这个词没有意义）
        t = 0
        while t < 8000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
            pg.wait_for_timeout(120)
            t += 120
        REST = pg.evaluate("""()=>{const g=window.__game;
            return {sx:g.sl.rx-g.CAM.x, sy:g.sl.ry, LOAD_R:(g.LOAD_R||112),
                    mode:g.CAM.mode};}""")
        ok6 = None
        G = a0["groundY"]

        def seg_min_dist(p, q, c):
            """线段 p→q 到点 c 的最短距离（尺子自用；判"会不会路过弹弓被顺手装填"）。"""
            px, py = p
            qx, qy = q
            cx, cy = c
            dx, dy = qx - px, qy - py
            L2 = dx * dx + dy * dy
            if L2 <= 0:
                return ((px - cx) ** 2 + (py - cy) ** 2) ** 0.5
            t0 = max(0.0, min(1.0, ((cx - px) * dx + (cy - py) * dy) / L2))
            return ((px + t0 * dx - cx) ** 2 + (py + t0 * dy - cy) ** 2) ** 0.5

        tgt = items[-1]                        # 拿最后一颗（M）做实验
        tb = a0["dom"][-1]
        sling = (REST["sx"], REST["sy"])
        need = REST["LOAD_R"] + 40
        # ★★第十一批：弹药堆搬到弹弓**左边**了 ⇒ "往右上角拖"这条路径现在**会路过弹弓**。
        #   头一个候选改到"继续往左上方拖"（与弹弓在 x 上背道而驰，路径必然远离），
        #   下面那几个旧候选照旧留着当后备 —— 命中与否由 elementFromPoint 与路径距离筛。
        cand_pts = [(240, 300), (int(A.vw * 0.12), int(A.vh * 0.30)),
                    (int(A.vw * 0.86), int(A.vh * 0.28)), (int(A.vw * 0.78), int(A.vh * 0.18)),
                    (int(A.vw * 0.80), int(A.vh * 0.44)), (400, 260)]
        dv, best = None, None
        for pt in cand_pts:
            h = pg.evaluate(HIT_JS, {"x": pt[0], "y": pt[1]})
            d = seg_min_dist((tb["cx"], tb["cy"]), pt, sling)
            out("[%s] A6 候选落点 %s 命中=%s ｜ 拖动路径离弹弓最短 %dpx（需 ≥ %d）"
                % (A.tag, pt, h, int(d), int(need)))
            if h and h.get("tag") == "CANVAS" and d >= need:
                dv = pt
                best = d
                break
        if dv is None:
            out("[%s] A6 SKIP：找不到『既空白、又不会路过弹弓』的落点" % A.tag)
        else:
            dvx, dvy = dv
            out("[%s] A6 抓起 %s @ (%s,%s) 拖到 (%g,%g)（路径离弹弓 %dpx）"
                % (A.tag, tgt["ch"], tb["cx"], tb["cy"], dvx, dvy, int(best)))
            pg.mouse.move(tb["cx"], tb["cy"])
            pg.mouse.down()
            for i in range(1, 17):
                pg.mouse.move(tb["cx"] + (dvx - tb["cx"]) * i / 16,
                              tb["cy"] + (dvy - tb["cy"]) * i / 16)
                pg.wait_for_timeout(16)
            pg.wait_for_timeout(180)
            mid = pg.evaluate(AMMO_JS)
            unpinned = [x for x in (mid or {}).get("items", []) if x.get("ammo") is False]
            loaded = pg.evaluate("()=>!!window.__game.sl.load")
            out("[%s] A6 拖动中：`ammo` 已摘掉 %d 颗（应 1）｜ 弹弓被顺手装填 = %s（应 False）"
                % (A.tag, len(unpinned), loaded))
            pg.mouse.up()
            pg.wait_for_timeout(700)
            after = pg.evaluate(AMMO_JS)
            scr = (after or {}).get("slingScreenX")
            pin = None if scr is None else scr + tgt["dx"]
            got = [it for it in (after or {}).get("items", []) if it["ch"] == tgt["ch"]]
            away = [it for it in got
                    if it["cx"] is not None and pin is not None and abs(it["cx"] - pin) > 60]
            ok6 = (len(unpinned) == 1) and (not loaded) and bool(away)
            out("[%s] A6 松手后该颗 ammo 标志 = %s ｜ 钉住位 x≈%s ｜ 偏离 >60px 的颗数=%d ⇒ %s"
                % (A.tag, [(it["ch"], it.get("ammo")) for it in got], R(pin), len(away),
                   "OK" if ok6 else "FAIL"))
            pg.screenshot(path="_gm_q_ammo_%s_1_afterdrag.png" % A.tag)

        # ---------- A7 不打扰发射链路 ----------
        shots_end = pg.evaluate("()=>window.__game.shots.length")
        ok7 = (a0.get("shots") == 0) and all(s["shots"] == 0 for s in sm) and shots_end == 0
        out("[%s] A7 shots 数：初始=%s ｜ A4 采样期=%s ｜ A5/A6 之后=%s ⇒ %s"
            % (A.tag, a0.get("shots"), sorted(set(s["shots"] for s in sm)), shots_end,
               "OK" if ok7 else "FAIL"))

        verdict = "AMMO_OK" if (ok1 and ok2 and ok4 and ok5 and ok6 and ok7) else "AMMO_BAD"
        if verdict != "AMMO_OK":
            out("[%s] 未过项：%s" % (A.tag,
                  [n for n, v in (("A1", ok1), ("A2/A3", ok2), ("A4", ok4),
                                  ("A5", ok5), ("A6", ok6), ("A7", ok7)) if v is not True]))
        out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        out("[%s] VERDICT: %s" % (A.tag, verdict))
        finish(0)


main()
