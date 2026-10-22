# -*- coding: utf-8 -*-
"""_tmp_probe_tray.py —— 定位台：右上角**符号面板（托盘）折叠事件**在「电脑版 / 手机版」下的真实差异。

背景（用户原话 2026-10-08）：「把电脑版的右上角托盘折叠事件改成和手机版一样」。
代码现状（读码所得，待实测确认）：
  · 折叠真源 = body 上的 `touch-panel-folded` 类；CSS = `body.touch-panel-folded #panel{translateY(-110%)}`。
  · 唯一写它的地方 = `#panelToggle` 的 click 处理（L18496~18504，`classList.toggle`）。
  · 模式初始化 = `applyUIModeClasses()`：`uiTouch()` 真 ⇒ **加上** `touch-panel-folded`（面板默认收起）；
    假 ⇒ **移除**（面板默认展开）。
⇒ 待验的两个候选差异：
  ① 电脑版初始态是「展开」、手机版是「收起」（同一颗钮，点下去的动作方向相反）；
  ② 电脑版点把手到底有没有反应（是否被遮挡 / 命中扫描被别的元素吃掉）。

★本探针只用**真实鼠标**（`page.mouse.move/down/up`）走产品自己的 click 链路；
  读数一律走 `getBoundingClientRect` + `getComputedStyle().transform` + `elementFromPoint`（命中层）。
用法： python _tmp_probe_tray.py
"""
import json
import sys

sys.path.insert(0, r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
from _rig import Rig  # noqa: E402

SNAP = """()=>{
  var b=document.body;
  var p=document.getElementById('panel'), t=document.getElementById('panelToggle');
  var pr=p?p.getBoundingClientRect():null, tr=t?t.getBoundingClientRect():null;
  var hit=null;
  if(tr){var el=document.elementFromPoint(tr.x+tr.width/2, tr.y+tr.height/2); hit=el?(el.id||el.className||el.tagName):null;}
  return {
    uiMode:(typeof UI_MODE!=='undefined')?UI_MODE:null,
    uiTouch:(typeof uiTouch==='function')?!!uiTouch():null,
    isTouchHW:(typeof isTouchDevice==='function')?!!isTouchDevice():null,
    body:b.className,
    folded:b.classList.contains('touch-panel-folded'),
    panelTop:pr?+pr.top.toFixed(1):null,
    panelBottom:pr?+pr.bottom.toFixed(1):null,
    panelH:pr?+pr.height.toFixed(1):null,
    panelOpacity:p?getComputedStyle(p).opacity:null,
    panelTf:p?getComputedStyle(p).transform:null,
    tgX:tr?+tr.x.toFixed(1):null,
    tgY:tr?+tr.y.toFixed(1):null,
    tgCls:t?t.className:null,
    tgStroke:t?getComputedStyle(t.querySelector('svg')||t).stroke:null,
    tgHit:hit
  };}"""


def center_of_toggle(page):
    return page.evaluate(
        """()=>{var t=document.getElementById('panelToggle');
             if(!t)return null;var r=t.getBoundingClientRect();
             return {x:r.x+r.width/2,y:r.y+r.height/2};}""")


def real_click(page, x, y):
    page.mouse.move(x, y)
    page.wait_for_timeout(70)
    page.mouse.down()
    page.wait_for_timeout(50)
    page.mouse.up()
    page.wait_for_timeout(480)          # 等 0.3s 的 transform 过渡跑完


def say(tag, o):
    if o is None:
        print("[%-14s] (null)" % tag)
        return
    print("[%-14s] uiMode=%s uiTouch=%s hwTouch=%s | folded=%s body=%s"
          % (tag, o["uiMode"], o["uiTouch"], o["isTouchHW"], o["folded"], o["body"]))
    print("[%-14s]   panel top=%s bottom=%s h=%s op=%s tf=%s"
          % (tag, o["panelTop"], o["panelBottom"], o["panelH"], o["panelOpacity"], o["panelTf"]))
    print("[%-14s]   toggle @(%s,%s) cls=%s stroke=%s hit=%s"
          % (tag, o["tgX"], o["tgY"], o["tgCls"], o["tgStroke"], o["tgHit"]))


def arm(r, tag, mode, do_click=True, extra_click=None):
    r.reload()
    r.page.evaluate("""(m)=>{ try{setUIMode(m);applyUIModeClasses();}catch(e){} }""", mode)
    r.page.wait_for_timeout(420)
    a = r.page.evaluate(SNAP)
    say(tag + ":init", a)
    if do_click:
        c = center_of_toggle(r.page)
        if c:
            real_click(r.page, c["x"], c["y"])
            b = r.page.evaluate(SNAP)
            say(tag + ":after1", b)
            real_click(r.page, c["x"], c["y"])
            c2 = r.page.evaluate(SNAP)
            say(tag + ":after2", c2)
    if extra_click:
        real_click(r.page, extra_click[0], extra_click[1])
        d = r.page.evaluate(SNAP)
        say(tag + ":outhit", d)


def main():
    print("=" * 78)
    print("A. 三种 uiMode 下的初始态 + 点把手两次（真实鼠标）")
    print("=" * 78)
    with Rig(html="index.html", viewport=(1400, 900)) as r:
        arm(r, "mode=desktop", "desktop")
        arm(r, "mode=touch", "touch")
        arm(r, "mode=auto", "auto")
        print("pageerrors =", r.pageerrors)
    print()
    print("=" * 78)
    print("B. 电脑版下点「画布中央」会不会自动收起（手机版是否有这个行为）")
    print("=" * 78)
    with Rig(html="index.html", viewport=(1400, 900)) as r:
        arm(r, "desktop-hitcv", "desktop", do_click=False, extra_click=(700, 500))
        arm(r, "touch-hitcv", "touch", do_click=False, extra_click=(700, 500))
        print("pageerrors =", r.pageerrors)
    print()
    print("=" * 78)
    print("C. 冷启动（localStorage=desktop，不调 setUIMode）—— 面板会不会「先展开再滑上去」")
    print("=" * 78)
    for mode in ("desktop", None):
        with Rig(html="index.html", viewport=(1400, 900)) as r:
            if mode:
                r.page.evaluate(
                    "()=>{try{localStorage.setItem('sandbox_ui_mode','%s');}catch(e){}}" % mode)
            else:
                r.page.evaluate(
                    "()=>{try{localStorage.removeItem('sandbox_ui_mode');}catch(e){}}")
            r.reload()                      # 冷启动：类在首帧就挂上 ⇒ 不该有滑入动画
            samples = []
            prev = 0
            for dt in (0, 60, 160, 340, 600):
                if dt > prev:
                    r.page.wait_for_timeout(dt - prev)
                s = r.page.evaluate(SNAP)
                samples.append((dt, s["folded"], s["panelTop"], s["panelOpacity"]))
                prev = dt
            print("[cold mode=%s]" % mode)
            for t, fo, tp, op in samples:
                print("    t=%4dms  folded=%-5s  panelTop=%-8s  opacity=%s" % (t, fo, tp, op))
            print("    pageerrors=%s" % r.pageerrors)
    print("TRAY_PROBE_DONE")


if __name__ == "__main__":
    main()
