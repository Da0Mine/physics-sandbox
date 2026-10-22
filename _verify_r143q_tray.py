# -*- coding: utf-8 -*-
"""_verify_r143q_tray.py —— R143-q 守卫③：刷新后托盘**一出现就是收起的**（不许先展开再收起）。

用户原话（2026-10-16 第十一批）：
> 「每次网页刷新的时候，右上角的托盘都有一个**收起的动作**，为啥不能**直接以收起的
>   状态打开**，而不是打开后再收起来」

真因（`_diag_r143q_tray.py` 逐帧实测）：折叠类 `touch-panel-folded` 是**主脚本末尾**
（`applyUIModeClasses()`）才挂到 `body` 的，那时**首帧已经画过** ⇒ `#panel` 有"变化前样式"，
`#panel{transition:transform .3s ease}` 当场起动画：实测首帧 rect y=**24**、transform=y0，
0.3s 内滑到 **−292.6**。修法 = 把该类的**初值**提到解析期（`<body>` 开标签后的那行内联脚本）。

判据：
  T1 ★**首帧就已就位且此后不动**：从第一次能测到 `#panel` 起，整个观察窗内 y 的
     max−min ≤ 1px，且 y < 0（收起）。改前：y 从 24 一路变到 −269（跨度 **293px**）⇒ 红。
  T2 ★**折叠类在首帧就已存在**（body 上）。
  T3 ★★**反向自检：过渡没被我禁掉** —— 点一次把手，托盘必须**动**（y 变化 > 100px）。
     这条是防止"把动画一刀砍掉"式的假修：T1 用 `transition:none` 也能过，T3 过不了。
  T4 ★再点一次能**回到收起位**（状态机没坏，|y − 首帧 y| ≤ 2px）。
  Z  全程无 JS 异常

运行：`python _verify_r143q_tray.py [html]`   末行：`R143Q_TRAY_ALL_OK: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

# ★在任何页面脚本之前注入采样器（`add_init_script` 收的是**JS 源码字符串**）。
SAMPLER = r"""(()=>{
  window.__TR=[];
  var t0=(window.performance&&performance.now)?performance.now():Date.now();
  function snap(){
    var t=((window.performance&&performance.now)?performance.now():Date.now())-t0;
    var p=document.getElementById('panel');
    var rec={t:+t.toFixed(1),
             cls:(document.body?' '+document.body.className+' ':'')};
    if(p){var cs=getComputedStyle(p),r=p.getBoundingClientRect();
      rec.y=+r.top.toFixed(1);rec.tr=cs.transform;rec.op=cs.opacity;}
    else{rec.y=null;}
    window.__TR.push(rec);
    if(window.__TR.length<900)requestAnimationFrame(snap);
  }
  requestAnimationFrame(snap);
})();"""


def seg(rows, a, b):
    return [r for r in rows if r.get("y") is not None and a <= r["t"] < b]


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.add_init_script(SAMPLER)
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        r1 = pg.evaluate("()=>window.__TR.slice()")
        print("=" * 92)
        print(" ③ 托盘首帧就位 ｜ 产品=%s ｜ 采样 %d 帧" % (HTML, len(r1)))
        print("=" * 92)

        first = next((r for r in r1 if r.get("y") is not None), None)
        ys = [r["y"] for r in r1 if r.get("y") is not None]
        span = (max(ys) - min(ys)) if ys else None
        print("  首帧：#panel y=%s ｜ transform=%s ｜ body='%s'"
              % (first and first["y"], first and first["tr"], first and (first["cls"] or "").strip()))
        print("  头 12 帧的 y：%s" % [r["y"] for r in r1[:12] if r.get("y") is not None])
        print("  y 的跨度（首帧→观察窗结束）= %s px" % span)
        s.chk("T1 ★★首帧就已就位、之后**一动不动**（y 跨度 ≤ 1px）且 y < 0（收起）"
              "—— 改前一上来 y=24、0.3s 滑到 −269（跨度 293px）",
              bool(ys) and span is not None and span <= 1 and ys[0] < 0,
              "y 跨度=%s 首帧 y=%s" % (span, ys and ys[0]))
        s.chk("T2 ★折叠类在首帧就已经挂在 body 上",
              bool(first) and "touch-panel-folded" in (first["cls"] or ""),
              "首帧 body='%s'" % (first and first["cls"]))

        # ★T3/T4：点两次把手 —— 证明过渡还在、状态机没坏
        # ★T4 的基准取**观察窗末帧**（不是首帧）：改前首帧还在动画中途（y=24），
        #   拿它当基准会让 T4 跟着 T1 一起红 = 假级联。末帧在两种版本上都是"动画走完的收起位"。
        y_ref = ys[-1] if ys else None
        tmark = pg.evaluate("()=>window.__TR[window.__TR.length-1].t")
        pg.locator("#panelToggle").click()
        pg.wait_for_timeout(700)
        r2 = pg.evaluate("()=>window.__TR.slice()")
        s2 = seg(r2, tmark + 1, tmark + 700)
        y2 = [r["y"] for r in s2]
        moved = (max(y2) - min(y2)) if y2 else 0
        end2 = y2[-1] if y2 else None
        print("")
        print("  点一次把手后：y 从 %s 变到 %s（窗内跨度 %.0fpx）" % (y2[0] if y2 else None, end2, moved))
        s.chk("T3 ★★反向自检：**过渡没被禁掉** —— 点把手后托盘必须真的动（y 变化 > 100px）"
              "（T1 用 `transition:none` 也能过，这条过不了 ⇒ 防「一刀砍掉动画」式的假修）",
              moved > 100, "跨度 %.0fpx ｜ y: %s → %s" % (moved, y2[0] if y2 else None, end2))

        tmark3 = pg.evaluate("()=>window.__TR[window.__TR.length-1].t")
        pg.locator("#panelToggle").click()
        pg.wait_for_timeout(700)
        r3 = pg.evaluate("()=>window.__TR.slice()")
        s3 = seg(r3, tmark3 + 1, tmark3 + 700)
        end3 = s3[-1]["y"] if s3 else None
        print("  再点一次后：y 回到 %s（观察窗末帧 %s）" % (end3, y_ref))
        s.chk("T4 ★再点一次能回到收起位（|y − 观察窗末帧 y| ≤ 2px）—— 状态机没坏",
              end3 is not None and y_ref is not None and abs(end3 - y_ref) <= 2,
              "末帧 y=%s 基准 y=%s" % (end3, y_ref))

        print("")
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        if s.failed:
            print("  失败断言：%s" % s.failed)
        print("R143Q_TRAY_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
