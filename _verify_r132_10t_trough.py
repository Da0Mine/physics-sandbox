# -*- coding: utf-8 -*-
"""_verify_r132_10t_trough.py —— R132-10t 在册守卫：极窄半凹槽的弧半径不得为负。

## 来源
GitHub `shiheishan/physics-sandbox` PR#6 最后一个 commit
`7d71674b fix: 拖出很小的半凹槽时弧半径为负导致绘制异常`。
本机**独立复核成立**（`_diag_r132_10t_trough.py`，改前）：

  · `shapeOutline('trough')` 改前 L14975 `R5=Math.min(hT,wT-t5)`，`t5=Math.max(12,wT-hT)`
    ⇒ 包围盒宽 `wT<12` 时 `wT-t5<0` ⇒ `R5<0`；实测 **wT=4/8/11 ⇒ R5=−8/−4/−1**。
  · 真鼠标拖 5px 宽半凹槽 ⇒ 落体 `arcs[0].r=−7` ⇒ 渲染链
    `render → drawBoundaries → traceWPath` 抛
    `IndexSizeError: … The radius provided (-7) is negative.`
    而 `render()` 每帧都跑 ⇒ 那个形状一存在就**每帧抛**、画面一直画不完整。
  · canvas 实测：`r=−7` 抛、**`r=0` 与 `r=2` 都不抛**。
  · ★同一个文件里的 `tub`（全凹槽）L15024 **早就写了 `Math.max(2,…)`** ⇒ trough 是漏网。

## 修法（R132-10t）
  L14975 →`R5=Math.max(2,Math.min(hT,wT-t5))`，与 tub 分支的既有写法对齐。

## 判据（末态 + 绝对量；两条前提门防空转）
  V0  前提：真鼠标拖出的确实是 `wshape==='trough'` 的 W 体（否则全是空转）
  V1  极窄宽度（wT=4/8/11/12/13）的 R5 **全部 ≥ 0**（改前 −8/−4/−1/0/1）
  V2  真路径：落体 `arcs[0].r === 2`，且**渲染链无异常**（rig 无 err、无 pageerror）
  V3  几何护栏：**正常尺寸逐位不变** —— 对 wT≥14 必须 `R5 === min(hT, wT−12)`
      （这条是「修窄盒不许改宽盒」的护栏；wT=40/140 分别 28/128）
  V4  口径一致：`tub` 分支对同类包围盒的 R6 同样 ≥ 2（两分支不许再分叉）
  V5  全程无 pageerror（含拖拽与落体前后的每一帧）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
R = []


def chk(name, ok, detail=""):
    R.append((name, bool(ok), detail))
    print("%-6s %s   %s" % ("PASS" if ok else "FAIL", name, detail))


ARM = """()=>{
  toolTap('shape:trough','shape',function(){TOOL.shape='trough';});
  return {mode:TOOL.mode,shape:TOOL.shape};}"""


def out_js(x0, y0, x1, y1, shape="trough"):
    return ("()=>{var o=shapeOutline('%s',%d,%d,%d,%d);"
            "return {r:o.arcs[0].r,npts:o.pts.length,shape:o.shape};}" % (shape, x0, y0, x1, y1))


LASTW = """()=>{var B=null;
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(b&&!b.dead&&b.kind==='W'){B=b;break;}}
  if(!B)return {none:true,nbody:bodies.length};
  return {none:false,ws:B.wshape,hw:Math.round(B.hw*100)/100,hh:Math.round(B.hh*100)/100,
          arcs:(B.arcs||[]).map(function(a){return Math.round(a.r*1000)/1000;}),
          npt:(B.pts||[]).length};}"""


def main():
    print("== _verify_r132_10t_trough  html=%s ==" % HTML)
    with Rig(HTML, viewport=(1400, 900)) as r:
        # ---------------------------------------------------------------- V1
        narrow = {}
        for w in (4, 8, 11, 12, 13):
            narrow[w] = r.probe(out_js(300, 200, 300 + w, 400))["r"]
        chk("V1 极窄包围盒的弧半径全部 ≥ 0（改前 4/8/11 ⇒ −8/−4/−1）",
            all(v >= 0 for v in narrow.values()),
            "wT→R5 %s" % narrow)

        # ---------------------------------------------------------------- V3
        wide = {}
        ok3 = True
        for w, h in ((14, 200), (40, 200), (140, 200), (300, 120), (160, 90)):
            got = r.probe(out_js(300, 200, 300 + w, 200 + h))["r"]
            exp = min(h, w - max(12, w - h))
            wide["%dx%d" % (w, h)] = [got, exp]
            if abs(got - exp) > 1e-9:
                ok3 = False
        chk("V3 几何护栏：宽盒（wT≥14）逐位不变 = min(hT, wT−12)", ok3,
            "实测/期望 %s" % wide)

        # ---------------------------------------------------------------- V4
        tubs = {}
        for w, h in ((4, 200), (11, 200), (140, 200)):
            tubs[w] = r.probe(out_js(300, 200, 300 + w, 200 + h, "tub"))["r"]
        chk("V4 口径一致：tub 分支同类包围盒的 R6 同样 ≥ 2（两分支不分叉）",
            all(v >= 2 for v in tubs.values()), "wT→R6 %s" % tubs)

        # ---------------------------------------------------------------- V0 / V2
        arm = r.build(ARM)
        r.tick(2)
        pg = r.page
        pg.mouse.move(400, 250)
        pg.mouse.down()
        for i in range(1, 9):
            pg.mouse.move(400 + 5 * i / 8.0, 250 + 190 * i / 8.0)
            pg.wait_for_timeout(16)
        pg.mouse.up()
        pg.wait_for_timeout(120)
        r.tick(6)
        last = r.probe(LASTW)
        chk("V0 前提：真鼠标拖出的确实是 trough 的 W 体 + 工具曾武装",
            arm.get("shape") == "trough" and not last.get("none") and last.get("ws") == "trough",
            "arm=%s 落体=%s" % (arm, last))

        gerr = r.errors().get("err")
        pageerr = [e for e in r.pageerrors]
        chk("V2 真路径：落体 arcs[0].r === 2 且渲染链无异常（改前 r=−7 且抛 IndexSizeError）",
            last.get("arcs") == [2.0] and gerr is None and not pageerr,
            "arcs=%s rig_err=%s pageerr=%s" % (last.get("arcs"), gerr, pageerr[:1]))

        # ---------------------------------------------------------------- V5
        # 再拖一个「比阈值刚好小 1」的和一个「刚好到阈值」的，双点覆盖边界
        for dxx in (11, 12):
            pg.mouse.move(700, 250)
            pg.mouse.down()
            for i in range(1, 7):
                pg.mouse.move(700 + dxx * i / 6.0, 250 + 200 * i / 6.0)
                pg.wait_for_timeout(16)
            pg.mouse.up()
            pg.wait_for_timeout(90)
            r.tick(4)
        err2 = r.errors().get("err")
        chk("V5 边界宽度（11 / 12）各再拖一个：仍然无 pageerror / 无 rig err",
            err2 is None and not r.pageerrors,
            "rig_err=%s pageerr_n=%d" % (err2, len(r.pageerrors)))

    print("\n=== 汇总 ===")
    nf = [x for x in R if not x[1]]
    for n, ok, d in R:
        print("  %-6s %s" % ("PASS" if ok else "FAIL", n))
    print("\npass=%d fail=%d" % (len(R) - len(nf), len(nf)))
    print("R132_10T_TROUGH_ALL_OK: %s" % (len(nf) == 0))


main()
