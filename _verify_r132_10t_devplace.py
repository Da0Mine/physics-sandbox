# -*- coding: utf-8 -*-
"""_verify_r132_10t_devplace.py —— R132-10t 在册守卫：触屏「器件模式点一下放一个」不许读旧坐标。

## 用户原话（2026-10-06）
> 「触屏点放器件会读旧坐标这个bug还存在吗，存在的话就修，我记得好像修过一次」

## 机理（读源码）
  `cv` 的 `pointerdown` 里，`TOOL.mode==='device'` 分支（改前 L7177）在
  **「按本次事件坐标刷新 pointer」那一句（改前 L7193）之前**就
  `placeDevice(TOOL.device,pointer.x,pointer.y)` 并 `return`。
  R131-59 / R131-27 两轮只把刷新插到**命中扫描之前**，没覆盖器件分支 ⇒ 漏网。
  触屏按下前没有任何 pointermove ⇒ `pointer` 停在**上一次 pointerup 的坐标**。

## 改前实测（`_diag_r132_10t_devplace_pre.txt`，真触摸 CDP）
  连点三下（120,470）→（340,620）→（90,790），落点分别是
  **（356,56）→（120,470）→（340,620）** —— 每一次都落在**上一次**的位置上，
  第 2 个与第 1 个点击点距离 **0.0px**。铁证。

## 修法（R132-10t）
  把刷新**上移到函数入口**（`if(e.button!==0)return;` 之后一句话），与 gdDown 同口径；
  删掉原来散在中段的两处重复刷新。**全函数一个入口** ⇒ 以后加任何新分支都不会再漏。

## 判据（末态 + 绝对量）
  V0  前提：三个落点都在画布内、且不被字母面板/垃圾桶遮挡（第一版夹具踩过这个坑）
  V1  前提：器件工具确实武装成 hinge 且处于连续模式（放完不自解除，否则后面全是空转）
  V2  第 1 个器件落在**本次**点击处（改前落在武装前 pointer 的位置）
  V3  第 2 个器件落在**本次**点击处（★主判据：改前落在第 1 次点击处，d=0.0px）
  V4  第 3 个器件落在**本次**点击处（独立复现，防单次巧合）
  V5  三次点击恰好放下 3 个（没丢放/多放）
  V6  ★**解析式尺子**：源码里 `pointer.x=e.clientX` 的**首次**出现必须**早于** `placeDevice(`
      —— 这条把「统一入口、别再分叉」钉成不变量（R131-59 与本次两次栽在同一处）。
  V7  全程无 pageerror
"""
import io
import json
import math
import os
import re
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = "file:///" + os.path.join(HERE, HTML).replace("\\", "/")

# 落点必须落在画布内、且**不被字母面板遮住**：手机上武装器件时字母面板停在右上角
# ★R143-z5：用户 2026-10-19 拍板「强制横屏那个你做不到就算了，删了吧」⇒ `#rotguard` 已删除，
# 本套件恢复原来的 **412×915 竖屏**夹具（竖屏不再被盖住）。落点也回到原值。
P1 = (120, 470)
P2 = (340, 620)
P3 = (90, 790)
R = []


def chk(name, ok, detail=""):
    R.append((name, bool(ok), detail))
    print("%-6s %s   %s" % ("PASS" if ok else "FAIL", name, detail))


def main():
    print("== _verify_r132_10t_devplace  html=%s ==" % HTML)

    # ---------------------------------------------------------------- V6 解析式尺子（先跑，纯文本）
    #   ★必须**先剥掉整行注释**再找：本轮的修复注释里就写着
    #   `` `placeDevice(TOOL.device,pointer.x,pointer.y)` `` 这句原文，
    #   不剥注释的话第一版尺子会被自己的注释骗到（实测两边都红 = 尺子失效）。
    src = io.open(os.path.join(HERE, HTML), encoding="utf-8").read()
    lines = src.split("\n")
    try:
        st = next(i for i, l in enumerate(lines)
                  if "cv.addEventListener('pointerdown'" in l)
    except StopIteration:
        st = -1
    en = st
    for j in range(st + 1, len(lines)):
        if lines[j].rstrip() == "});":
            en = j
            break
    code = [(i + 1, l) for i, l in enumerate(lines[st:en + 1], st)
            if not re.match(r"^\s*(//|/\*|\*)", l)]
    MARK_REF = "pointer.x=e.clientX;pointer.y=e.clientY;}"
    MARK_DEV = "placeDevice(TOOL.device,pointer.x,pointer.y)"
    i_ref = next((ln for ln, l in code if MARK_REF in l and "e.clientX===" in l), None)
    i_dev = next((ln for ln, l in code if MARK_DEV in l), None)
    ok6 = (st >= 0 and i_ref is not None and i_dev is not None and i_ref < i_dev)
    chk("V6 解析式尺子：pointer 刷新早于 placeDevice（统一入口，不许再分叉）", ok6,
        "handler=L%d~L%d 刷新=L%s placeDevice=L%s（要求 刷新 < placeDevice）"
        % (st + 1, en + 1, i_ref, i_dev))

    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ctx = b.new_context(viewport={"width": 412, "height": 915},
                            has_touch=True, is_mobile=True, device_scale_factor=2)
        pg = ctx.new_page()
        pageerrors = []
        pg.on("pageerror", lambda e: pageerrors.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(1200)
        pg.evaluate("()=>{try{localStorage.setItem('sandbox_ui_mode','touch')}catch(e){} }")
        pg.reload()
        pg.wait_for_timeout(1500)
        cdp = ctx.new_cdp_session(pg)

        def tap(x, y, settle=300):
            cdp.send("Input.dispatchTouchEvent",
                     {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
            pg.wait_for_timeout(70)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            pg.wait_for_timeout(settle)

        # ---- V0 前提：落点几何
        geo = pg.evaluate("""(pts)=>{var c=cv.getBoundingClientRect();
            var p=document.getElementById('panel'), t=document.getElementById('trash');
            var pr=p?p.getBoundingClientRect():null, tr=t?t.getBoundingClientRect():null;
            var out=[];
            for(var i=0;i<pts.length;i++){var x=pts[i][0],y=pts[i][1];
              out.push({pt:[x,y],
                inCanvas:(x>=c.left+4&&x<=c.right-4&&y>=c.top+4&&y<=c.bottom-4),
                inPanel:!!(pr&&x>=pr.left&&x<=pr.right&&y>=pr.top&&y<=pr.bottom),
                inTrash:!!(tr&&x>=tr.left&&x<=tr.right&&y>=tr.top&&y<=tr.bottom)});}
            return out;}""", [list(P1), list(P2), list(P3)])
        chk("V0 前提：三个落点都在画布内、且不被面板/垃圾桶遮挡",
            all(q["inCanvas"] and not q["inPanel"] and not q["inTrash"] for q in geo),
            json.dumps(geo, ensure_ascii=False))

        # 面板收起，避免遮住画布
        tg = pg.evaluate("""()=>{var t=document.getElementById('panelToggle');if(!t)return null;
            var r=t.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2};}""")
        if tg:
            tap(tg["x"], tg["y"], settle=500)
            pg.wait_for_timeout(300)

        # ---- V1 前提：武装（产品自己的 toolTap 连点两次 = 双击按钮 → 连续模式）
        arm = pg.evaluate("""()=>{
          toolTap('device:hinge','device',function(){TOOL.device='hinge';});
          toolTap('device:hinge','device',function(){TOOL.device='hinge';});
          return {mode:TOOL.mode,device:TOOL.device,cont:!!TOOL.cont};}""")
        chk("V1 前提：器件工具已武装为 hinge 且处于连续模式（放完不自解除）",
            arm["mode"] == "device" and arm["device"] == "hinge" and arm["cont"] is True,
            json.dumps(arm, ensure_ascii=False))

        HINGES = """()=>{var a=[];
          for(var i=0;i<bodies.length;i++){var B=bodies[i];
            if(B&&!B.dead&&B.hinge)a.push([Math.round(B.x),Math.round(B.y)]);}
          return {n:a.length,all:a};}"""

        def step(prev, pt):
            before = prev["all"]
            tap(*pt)
            s = pg.evaluate(HINGES)
            new = [q for q in s["all"] if q not in before]
            tgt = new[0] if new else None
            d = math.hypot(tgt[0] - pt[0], tgt[1] - pt[1]) if tgt else 9999
            return s, tgt, d

        s1, t1, d1 = step(pg.evaluate(HINGES), P1)
        chk("V2 第 1 个器件落在**本次**点击 P1", t1 is not None and d1 < 6,
            "新=%s d=%.1f" % (t1, d1))

        s2, t2, d2 = step(s1, P2)
        dP1 = math.hypot(t2[0] - P1[0], t2[1] - P1[1]) if t2 else 9999
        chk("V3 ★主判据：第 2 个器件落在本次点击 P2（改前落在 P1，d=0.0px）",
            t2 is not None and d2 < 6 and d2 < dP1 - 50,
            "新=%s d(P2)=%.1f d(P1)=%.1f" % (t2, d2, dP1))

        s3, t3, d3 = step(s2, P3)
        chk("V4 第 3 个器件落在本次点击 P3（独立复现）", t3 is not None and d3 < 6,
            "新=%s d=%.1f" % (t3, d3))

        chk("V5 三次点击恰好放下 3 个器件（没丢放/多放）", s3["n"] == 3,
            "n=%d all=%s" % (s3["n"], s3["all"]))

        errs = list(pageerrors)
        chk("V7 全程无 pageerror", not errs, "pageerror=%s" % json.dumps(errs[:2], ensure_ascii=False))
        pg.screenshot(path="_shot_r132_10t_devplace.png")
        b.close()

    print("\n=== 汇总 ===")
    nf = [x for x in R if not x[1]]
    for n, ok, d in R:
        print("  %-6s %s" % ("PASS" if ok else "FAIL", n))
    print("\npass=%d fail=%d" % (len(R) - len(nf), len(nf)))
    print("R132_10T_DEVPLACE_ALL_OK: %s" % (len(nf) == 0))


main()
