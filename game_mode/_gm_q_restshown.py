# -*- coding: utf-8 -*-
"""量 #35：发射完的字符「一直位于屏幕右下角、随屏幕移动」+「不动后几秒没有爆开消失」。

用户原话：
> 「还有一个bug，发射完的字符怎么一直位于屏幕的右下角，好像随着屏幕的移动也在移动，
>   而且发射完不动后几秒应该爆开消失啊」

## 已知（本探针要把它从"观察"变成"定性"）

`FORK.md` §18.7 当时记过一条**未核验的观察**：撞击后某帧弹丸出现在画面右缘、而
`stats.shots` 已空 ⇒ 它已不在 `shots` 里，而 `placeShot()` 的相机补偿
（`el.style.left=(wx−CAM.x)−w/2`）**只对 `shots` 里的弹丸生效**。
本轮用户从**观看侧**报出了同一现象 ⇒ 现在做**像素/DOM 级核验**。

## 两条判据（都挂产品级语义，不挂实现位）

  ① **显示一致性**：屏幕上的字符中心 == `wx − CAM.x`（相机把画布整体按 −CAM.x 平移）。
     取 `|渲染中心x − (wx − CAM.x)|` 作残差；改前后对比。
     ★量尺取 `getBoundingClientRect()`（**渲染层真值**），不取 `wx/gx`（那是物理量）。
  ② **清场**：一发停住（速度 < 阈值）之后 `SHOT_REST_T` 秒内必须**爆开消失**
     （字符 `dead` / 不再出现在场上）。

## 关键手法：**跨"退出 shots"这一刻盯住同一个对象**

退出之后就读不到 `shots[0]` 了，所以探针在页内第一帧就把字符对象存进 `window.__L`，
之后每帧都读**同一个对象**的 `wx` 与 `el` ⇒ 退出前后同一把尺子（否则拿两个不同的量比 = 假红）。

用法：
  D:/python3.12.1/python.exe _gm_q_restshown.py --tag REST --ch M
  D:/python3.12.1/python.exe _gm_q_restshown.py --tag REST_CAL --ch M --url <备份 file:// URI>
"""
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import argparse
import pathlib

from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="REST")
ap.add_argument("--url", default=None, help="可指向备份做对照")
ap.add_argument("--ch", default="M", help="发射哪个质量字符（m / M）")
ap.add_argument("--dx", type=float, default=-130.0)
ap.add_argument("--dy", type=float, default=48.0)
ap.add_argument("--frames", type=int, default=560, help="发射后采样帧数（rAF，约 9.3s）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
A = ap.parse_args()
if A.url:
    URL = A.url

CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode,x:Math.round(g.CAM.x)}:null;}"""
REST_JS = """()=>{const g=window.__game;return {restX:g.sl.rx-g.CAM.x, restY:g.sl.ry,
  SHOT_REST_T:(g.SHOT_REST_T==null?null:g.SHOT_REST_T),
  SHOT_REST_V:(g.SHOT_REST_V==null?null:g.SHOT_REST_V)};}"""

# ★ 跨"退出 shots"盯住同一对象：第一帧把字符对象钉进 window.__L，之后一直读它。
SAMPLE_JS = """(n)=>new Promise(res=>{
  const g=window.__game; const out=[]; let k=0; let L=null;
  function step(){
    const S=(g.shots&&g.shots.length)?g.shots[0]:null;
    if(!L&&S)L=S;
    let q=null;
    if(L&&L.el&&L.el.parentNode){ try{ q=L.el.getBoundingClientRect(); }catch(e){} }
    out.push({
      n:g.shots.length,
      nRest:(function(){var c=0;for(var i=0;i<g.shots.length;i++)if(g.shots[i]&&g.shots[i]._rest)c++;return c;})(),
      cam:+g.CAM.x.toFixed(2), mode:g.CAM.mode,
      ch:L?L.ch:null,
      gx:L?+L.gx.toFixed(2):null, gy:L?+L.gy.toFixed(2):null,
      wx:L?+L.wx.toFixed(2):null, wy:L?+L.wy.toFixed(2):null,
      gvx:L?+L.gvx.toFixed(3):null, gvy:L?+L.gvy.toFixed(3):null,
      rest:L?!!L._rest:null, still:(L&&L._stillT!=null)?+L._stillT.toFixed(3):null,
      dead:L?!!L.dead:null,
      left:(L&&L.el&&L.el.style)?(L.el.style.left||null):null,
      top:(L&&L.el&&L.el.style)?(L.el.style.top||null):null,
      rx:q?+(q.left+q.width/2).toFixed(2):null,
      ry:q?+(q.top+q.height/2).toFixed(2):null,
      onStage:!!(L&&L.el&&L.el.parentNode),
      letters:document.querySelectorAll('.char').length,
      parts:(typeof particles!=='undefined'&&particles)?particles.length:null,
      gone:g.stats.shotGone, restGone:g.stats.restGone==null?null:g.stats.restGone
    });
    if(++k<n)requestAnimationFrame(step); else res(out);
  }
  step();
})"""


def px(s):
    """'123.4px' -> 123.4"""
    if not s:
        return None
    try:
        return float(str(s).replace("px", ""))
    except Exception:
        return None


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": A.vw, "height": A.vh}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(1500)

        if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
            # ★★探针修缮（2026-10-08）：`TRAY_LOCKED=true` 起 `#panelToggle` 被产品**故意锁死**
            #   （第十五批②「托盘常关 + 点不开」）⇒ 点把手打不开 ⇒ 探针静默空转。
            #   产品侧只写 `touch-panel-folded` 一个类 ⇒ 直接摘类 == 展开。
            pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
            pg.wait_for_timeout(400)

        t = 0
        while t < 15000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
            pg.wait_for_timeout(150)
            t += 150
        assert (pg.evaluate(CAM_JS) or {}).get("m") == "play", "开场视角没回到 play"

        R = pg.evaluate(REST_JS)
        restX, restY = R["restX"], R["restY"]
        print("[%s] 产品常量：SHOT_REST_T=%s  SHOT_REST_V=%s"
              % (A.tag, R["SHOT_REST_T"], R["SHOT_REST_V"]))

        PM = pg.evaluate("""(ch)=>{const els=[...document.querySelectorAll('#panel .char')];
            const e=els.find(x=>x.textContent===ch)||els[0];
            const r=e.getBoundingClientRect();
            return {x:r.left+r.width/2,y:r.top+r.height/2,ch:e.textContent};}""", A.ch)
        print("[%s] 面板拖出 '%s' 从 (%g,%g)" % (A.tag, PM["ch"], PM["x"], PM["y"]))
        pg.mouse.move(PM["x"], PM["y"])
        pg.mouse.down()
        for i in range(1, 17):
            pg.mouse.move(PM["x"] + (restX - PM["x"]) * i / 16, PM["y"] + (restY - PM["y"]) * i / 16)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(120)
        assert pg.evaluate("()=>!!window.__game.sl.load"), "%s 没挂上弹弓" % PM["ch"]

        px_, py_ = restX + A.dx, restY + A.dy
        for i in range(1, 14):
            pg.mouse.move(restX + (px_ - restX) * i / 13, restY + (py_ - restY) * i / 13)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(80)
        pg.mouse.up()
        print("[%s] 已松手发射；开始 9s 采样（%d 帧）" % (A.tag, A.frames))

        sm = pg.evaluate(SAMPLE_JS, A.frames)
        n = len(sm)

        # ---- 分界点：这一发什么时候退出 shots ----
        k1 = None
        for i, s in enumerate(sm):
            if s["n"] == 0:
                k1 = i
                break

        # ---- ① 显示一致性（本探针的主判据）----
        print("[%s] ---- ① 显示一致性：|渲染中心x − (wx − CAM.x)| ----" % A.tag)
        rows = []
        for s in sm:
            if s["wx"] is None or s["rx"] is None:
                continue
            rows.append((s, abs(s["rx"] - (s["wx"] - s["cam"]))))
        if rows:
            print("[%s] 有读数的帧 %d/%d（其余帧字符已不在 DOM 或未取到）" % (A.tag, len(rows), n))
            worst = max(rows, key=lambda r: r[1])
            ok_n = sum(1 for _, e in rows if e <= 1.5)
            print("[%s] 残差 ≤1.5px 的帧：%d/%d（%.0f%%）；最大残差 %.2fpx（帧 %d，cam=%.1f mode=%s）"
                  % (A.tag, ok_n, len(rows), 100.0 * ok_n / len(rows), worst[1],
                     sm.index(worst[0]), worst[0]["cam"], worst[0]["mode"]))
        else:
            print("[%s] ★没取到任何『渲染中心 + wx』的帧 ⇒ 尺子没工作" % A.tag)

        # ---- 退出前/后逐帧对照 ----
        if k1 is None:
            print("[%s] ★9s 内 shots 从未清空（该发没退场？）" % A.tag)
        else:
            print("[%s] ---- 该发在第 %d 帧退出 shots（≈%.0fms）----" % (A.tag, k1, k1 * 1000.0 / 60))
            print("[%s]  帧 | shots(rest) |  cam   mode     |   L.wx    左样式    渲染x   渲染y |"
                  "  ①残差 |  ②退场后无补偿残差" % A.tag)
            lo, hi = max(0, k1 - 3), min(n, k1 + 14)
            for i in range(lo, hi):
                s = sm[i]
                lf = px(s["left"])
                e1 = (s["rx"] - (s["wx"] - s["cam"])) if (s["rx"] is not None and s["wx"] is not None) else None
                e2 = (s["rx"] - s["wx"]) if (s["rx"] is not None and s["wx"] is not None) else None
                mark = "  <<< 退出" if i == k1 else ""
                print("[%s] %4d | %2d(%d)      | %7.1f %-8s | %9.2f %9s %8s %7s | %7s | %7s%s"
                      % (A.tag, i, s["n"], s["nRest"], s["cam"], str(s["mode"]),
                         s["wx"] if s["wx"] is not None else float("nan"),
                         ("%.1f" % lf) if lf is not None else "-",
                         ("%.2f" % s["rx"]) if s["rx"] is not None else "-",
                         ("%.2f" % s["ry"]) if s["ry"] is not None else "-",
                         ("%.2f" % e1) if e1 is not None else "-",
                         ("%.2f" % e2) if e2 is not None else "-",
                         mark))

        # ---- 退出后：相机走了多少、字符在屏幕上动了多少 ----
        if k1 is not None and k1 + 5 < n:
            a, b = sm[k1], sm[min(n - 1, k1 + 240)]
            print("[%s] ---- 退出后 4s 内：CAM.x %+.1f → %+.1f（走 %+.1f）；"
                  "该字符渲染中心 x %s → %s" % (A.tag, a["cam"], b["cam"], b["cam"] - a["cam"],
                                              a["rx"], b["rx"]))
            if a["rx"] is not None and b["rx"] is not None:
                print("[%s] ⇒ 相机走了 %.1fpx，字符在屏幕上只动了 %.1fpx（世界系应该跟着走同样的量）"
                      % (A.tag, abs(b["cam"] - a["cam"]), abs(b["rx"] - a["rx"])))
            if a["rx"] is not None:
                br_ = (a["rx"] > A.vw * 0.5, a["ry"] is not None and a["ry"] > A.vh * 0.5)
                print("[%s] 退出那一刻渲染中心 = (%s, %s)（视口 %dx%d）⇒ 右半屏=%s 下半屏=%s"
                      % (A.tag, a["rx"], a["ry"], A.vw, A.vh, br_[0], br_[1]))

        # ---- ② 清场 ----
        print("[%s] ---- ② 停住之后有没有爆开消失 ----" % A.tag)
        if k1 is None:
            print("[%s] 未退场 ⇒ ② 不适用" % A.tag)
        else:
            after = [s for s in sm[k1:] if s["wx"] is not None]
            last_on = max((i for i, s in enumerate(sm) if s["onStage"]), default=-1)
            still_max = max([s["still"] for s in after if s["still"] is not None], default=None)
            print("[%s] 退出后有读数的帧 %d；字符仍在 DOM 里的最后一帧 = %d（共 %.1fs）"
                  % (A.tag, len(after), last_on, last_on / 60.0))
            print("[%s] 退出后 dead=%s  场上 .char 数 首/末 = %s/%s  粒子池 首/末 = %s/%s"
                  % (A.tag, [s["dead"] for s in after[-3:]],
                     sm[k1]["letters"], sm[-1]["letters"], sm[k1]["parts"], sm[-1]["parts"]))
            print("[%s] _stillT 最大值（退出后）= %s   restGone(末)=%s"
                  % (A.tag, still_max, sm[-1]["restGone"]))
            any_dead = any(s["dead"] for s in sm[k1 + 1:])
            print("[%s] ⇒ 退出后是否爆开消失：%s"
                  % (A.tag, "是" if any_dead else "否（★无此机制）"))

        print("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        br.close()


main()
