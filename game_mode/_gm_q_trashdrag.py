# -*- coding: utf-8 -*-
"""量 第十三批「右下角垃圾桶拖动跟手」。

用户原话（2026-10-07）：
  「还有那个右下角垃圾桶的图标，怎么拖动的时候**偏移很大**，我鼠标在这里，
    它却**偏移到右下角去了**」

## 这个尺子在量什么（产品级语义）

K1 **拖动时垃圾桶就在光标底下**：按住它、拖到别处 ⇒ 它的**中心**与光标**两个轴都**贴住。
   ★这条就是用户那句话的字面意思（"我鼠标在这里，它却……"= 图标不在鼠标处）。
K2 **松手回位**：松手后垃圾桶回到右下角（`right:24px; bottom:24px`）。

## ★★前提必须由判据自己造（第十二批 ⑯ 的教训）

这条 bug 只在 **`CAM.x ≠ 0`**（镜头相对世界平移了）时露出来 —— `CAM.x === 0` 时
"世界坐标"与"屏幕坐标"恰好相等，旧产品**也是绿的**。
所以本尺子**两个镜头状态都量**，并且**要求至少一个状态的 `|CAM.x| ≥ 50`**：
没造出这个条件就不许静默通过，直接判 `FAIL（判据空转）`。

## 三臂

  正臂    ：`--tag B13TRASH`                         → 期望 `VERDICT: TRASH_OK`
  校准臂  ：`--tag CALTRASH --url <pre-batch13 备份>` → 期望 `VERDICT: TRASH_FAIL`
            （`_backups/index_20261007_pre-batch13_d12cd58c.html` = 修之前那一版）
"""
import argparse
import pathlib
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
DEF_URL = (HERE / "index.html").as_uri()

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="B13TRASH")
ap.add_argument("--url", default=None)
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--tol", type=float, default=2.5, help="跟手容差（px）")
A = ap.parse_args()
URL = A.url or DEF_URL

CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode,x:+g.CAM.x.toFixed(2)}:null;}"""

# 一次把「DOM 真值」与「产品内部三个坐标」并排读出来 —— 红的时候能直接看出差在哪
TRASH_JS = """()=>{const t=document.getElementById('trash');if(!t)return null;
  const r=t.getBoundingClientRect();
  const g=window.__game;
  return {cx:+(r.left+r.width/2).toFixed(2),cy:+(r.top+r.height/2).toFixed(2),
          w:+r.width.toFixed(1),
          drag:(typeof trashDrag!=='undefined'&&trashDrag)?!!trashDrag.active:null,
          px:(typeof pointer!=='undefined')?+pointer.x.toFixed(1):null,
          psx:(typeof pointer!=='undefined'&&typeof pointer.sx==='number')?+pointer.sx.toFixed(1):null,
          py:(typeof pointer!=='undefined')?+pointer.y.toFixed(1):null,
          camx:(g&&g.CAM)?+g.CAM.x.toFixed(2):null,
          left:t.style.left,top:t.style.top,right:t.style.right,bottom:t.style.bottom};}"""


def main():
    lines = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_trashdrag_%s.txt" % A.tag).write_text("\n".join(lines), encoding="utf-8")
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

        def wait_mode(mode, ms=15000):
            t = 0
            while t < ms:
                s = pg.evaluate(CAM_JS) or {}
                if s.get("m") == mode:
                    return s
                pg.wait_for_timeout(120)
                t += 120
            return None

        if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
            # ★★探针修缮（2026-10-08）：`TRAY_LOCKED=true` 起点把手打不开（第十五批②）。
            #   本支不依赖面板内容所以之前没红，但展开是**空转** ⇒ 一并改成摘类。
            pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
            pg.wait_for_timeout(400)
        st = wait_mode("play")
        if not st:
            out("[%s] VERDICT: INCONCLUSIVE（开场没回 play）" % A.tag)
            finish(3)
        out("[%s] 产品 md5 由 --url 指定；开场 CAM = %s" % (A.tag, st))

        home = (A.vw - 24 - 17.0, A.vh - 24 - 17.0)      # right:24 bottom:24 + 34×34 的一半
        results = {}                                       # 状态名 -> (K1 是否绿, CAM.x, 最大偏差)

        def measure(label):
            t0 = pg.evaluate(TRASH_JS)
            if not t0:
                out("[%s] %s ⇒ 找不到 #trash" % (A.tag, label))
                return None
            out("[%s] %s 在家：中心(%.1f,%.1f) CAM.x=%s ｜ pointer.x=%s pointer.sx=%s pointer.y=%s"
                % (A.tag, label, t0["cx"], t0["cy"], t0["camx"], t0["px"], t0["psx"], t0["py"]))
            worst = 0.0
            pg.mouse.move(t0["cx"], t0["cy"])
            pg.wait_for_timeout(70)
            pg.mouse.down()
            pg.wait_for_timeout(70)
            for (mx, my) in [(t0["cx"] - 180, t0["cy"] - 180), (500, 400), (350, 260)]:
                pg.mouse.move(mx, my, steps=8)
                pg.wait_for_timeout(70)
                t1 = pg.evaluate(TRASH_JS)
                dx, dy = t1["cx"] - mx, t1["cy"] - my
                k = max(abs(dx), abs(dy))
                if k > worst:
                    worst = k
                out("[%s]    光标(%4d,%4d) ⇒ 垃圾桶(%8.1f,%8.1f)  Δ=(%+8.1f,%+7.1f)%s"
                    % (A.tag, mx, my, t1["cx"], t1["cy"], dx, dy,
                       "" if k <= A.tol else "   ← ★超容差"))
            pg.mouse.up()
            pg.wait_for_timeout(160)
            t2 = pg.evaluate(TRASH_JS)
            back = max(abs(t2["cx"] - home[0]), abs(t2["cy"] - home[1]))
            out("[%s]    %s 松手后：中心(%.1f,%.1f) 期望(%.1f,%.1f) 偏差 %.1fpx（K2）"
                % (A.tag, label, t2["cx"], t2["cy"], home[0], home[1], back))
            cam = pg.evaluate(CAM_JS) or {}
            return (worst <= A.tol, back <= A.tol, cam.get("x"), worst, back)

        r_play = measure("K1a play 位")
        # 进建造模式（镜头会移到建筑机位 ⇒ CAM.x 换个值，这是本条 bug 的主场）
        # ★#71 后 #ttoggle 已删、#trow 默认常显，无需展开工具行
        bb = pg.evaluate("""(sel)=>{const e=document.querySelector(sel);if(!e)return null;
            const r=e.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2};}""",
                         '#trow [data-tool="build"]')
        if bb:
            pg.mouse.click(bb["x"], bb["y"])
            if wait_mode("towerhold", 9000):
                pg.wait_for_timeout(500)
                r_build = measure("K1b 建筑机位")
            else:
                out("[%s] 没停在建筑视角 ⇒ 只量了 play 位" % A.tag)
                r_build = None
        else:
            out("[%s] 找不到建造按钮 ⇒ 只量了 play 位" % A.tag)
            r_build = None

        out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))

        # ---------------- 判定 ----------------
        arms = [r for r in (r_play, r_build) if r]
        if not arms:
            out("[%s] VERDICT: INCONCLUSIVE（一个镜头状态都没量到）" % A.tag)
            finish(3)
        # ⑯：条件必须自己造出来 —— 没造出「镜头偏移」这个前提，就不许静默通过
        cams = [abs(r[2] or 0.0) for r in arms]
        armed = max(cams) >= 50.0
        out("[%s] 前提检查：各状态 |CAM.x| = %s（要求至少一个 ≥ 50，否则判据空转）"
            % (A.tag, [round(c, 1) for c in cams]))
        ok_k1 = all(r[0] for r in arms) and armed
        ok_k2 = all(r[1] for r in arms)
        out("[%s] ─────────────" % A.tag)
        out("[%s]   K1 拖动跟手      %s（最大偏差 %s px，容差 %s）"
            % (A.tag, "OK" if ok_k1 else ("FAIL" if armed else "FAIL(判据空转：镜头没偏)"),
               [round(r[3], 1) for r in arms], A.tol))
        out("[%s]   K2 松手回位      %s（偏差 %s px）" % (A.tag, "OK" if ok_k2 else "FAIL",
                                                       [round(r[4], 1) for r in arms]))
        verdict = "TRASH_OK" if (ok_k1 and ok_k2) else "TRASH_FAIL"
        out("[%s] VERDICT: %s" % (A.tag, verdict))
        finish(0 if verdict == "TRASH_OK" else 1)


if __name__ == "__main__":
    main()
