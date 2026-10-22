# -*- coding: utf-8 -*-
"""_diag_r143q_tray.py —— ③ 诊断：刷新后右上角托盘**头几帧**到底发生了什么。

用户原话：「每次网页刷新的时候，右上角的托盘都有一个**收起的动作**，为啥不能**直接以收起的
状态打开**，而不是打开后再收起来」

嫌疑（读码得出，待量）：
  · `body.touch-panel-folded #panel{transform:translateY(-110%)}`（L67）
  · `#panel{transition:transform .3s ease,opacity .45s ease}`（L69）
  · `applyUIModeClasses()` 给 body 挂 `touch-panel-folded` —— 若是**首帧之后**才挂，
    托盘就先以"展开"的样子被画出来、再动画滑上去 =「打开后再收起来」。

量法：`add_init_script` 在**任何页面脚本之前**注入一个 rAF 采样器，逐帧记
  `#panel` 的 computed transform / opacity / rect、`#panelToggle` 的 rect、`body.className`。
这样量到的是"用户眼睛真正看到的那几帧"，不是事后猜。

用法：`python _diag_r143q_tray.py [html]`
末行：`R143Q_TRAY_MEASURED: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

# ★`add_init_script` 收的是**一段 JS 源码字符串**（不是函数）—— 第一版传了 Python 函数拿了 0 帧。
BOOT = r"""(()=>{
  window.__TR=[];
  var t0=(window.performance&&performance.now)?performance.now():Date.now();
  function snap(){
    var t=((window.performance&&performance.now)?performance.now():Date.now())-t0;
    var p=document.getElementById('panel'),g=document.getElementById('panelToggle');
    var rec={t:+t.toFixed(1),cls:(document.body?' '+document.body.className+' ':''),
             hasPanel:!!p,hasTg:!!g};
    if(p){var cs=getComputedStyle(p),r=p.getBoundingClientRect();
      rec.tr=cs.transform;rec.op=cs.opacity;
      rec.rect=[Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)];}
    if(g){var gr=g.getBoundingClientRect();
      rec.tg=[Math.round(gr.left),Math.round(gr.top),Math.round(gr.width),Math.round(gr.height)];}
    window.__TR.push(rec);
    if(window.__TR.length<200)requestAnimationFrame(snap);
  }
  requestAnimationFrame(snap);
})();"""


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.add_init_script(BOOT)
        pg.goto(s.url)
        pg.wait_for_timeout(1500)
        rows = pg.evaluate("()=>window.__TR||[]")
        print("=" * 96)
        print(" ③ 刷新后头几帧 ｜ 产品=%s ｜ 采样 %d 帧" % (HTML, len(rows)))
        print("=" * 96)
        print(" %-9s %-22s %-30s %-22s" % ("t(ms)", "body.className", "panel 的 transform / opacity / rect", "panelToggle rect"))
        last = None
        for r in rows[:40]:
            key = (r.get("cls"), r.get("tr"), r.get("op"), tuple(r.get("rect") or []), tuple(r.get("tg") or []))
            if key == last:
                continue
            last = key
            print(" %-9.1f %-22s %-30s %-22s"
                  % (r["t"], (r.get("cls") or "")[:22],
                     ("%s / %s / %s" % (r.get("tr"), r.get("op"), r.get("rect")))[:30],
                     str(r.get("tg"))[:22]))
        first = None
        for r in rows:
            if r.get("hasPanel") and r.get("rect") and r["rect"][3] > 0:
                first = r
                break
        folded_first = None
        for r in rows:
            if "touch-panel-folded" in (r.get("cls") or ""):
                folded_first = r
                break
        # 判读（★口径 = **首帧之后 y 有没有变**，不是"类什么时候出现" ——
        #   那两个时刻在改后是同帧的，拿它当依据会输出自相矛盾的结论）
        ys = [r["rect"][1] for r in rows if r.get("rect")]
        span = (max(ys) - min(ys)) if ys else None
        print("")
        print("  首帧能测到 #panel 的时刻 = %s ms ｜ y=%s ｜ rect=%s"
              % (first and first["t"], first and first["rect"] and first["rect"][1],
                 first and first["rect"]))
        print("  折叠类第一次出现的时刻 = %s ms" % (folded_first and folded_first["t"]))
        print("  ★观察窗内 y 的跨度 = %s px" % span)
        if span is not None:
            if span <= 1:
                print("  ⇒ ✅ **首帧就已就位、之后一动不动** ⇒ 刷新时那一下「收起」的动作不存在了")
            else:
                print("  ⇒ ❌ 首帧之后 y 还在变（跨度 %.1fpx）⇒ 用户看到的那段动画还在：" % span)
                print("     头 12 帧 y = %s" % [r["rect"][1] for r in rows[:12] if r.get("rect")])
        print("\n  页内异常：%s" % (s.pageerrors[:3] or "无"))
        print("R143Q_TRAY_MEASURED: True")


if __name__ == "__main__":
    main()
