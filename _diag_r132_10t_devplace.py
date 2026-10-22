# -*- coding: utf-8 -*-
"""_diag_r132_10t_devplace.py —— R132-10t 取证：触屏「器件模式点一下放一个」读旧坐标。

## 用户原话（2026-10-06）
> 「触屏点放器件会读旧坐标这个bug还存在吗，存在的话就修，我记得好像修过一次」

## 机理（读源码）
  `cv` 的 `pointerdown` 里 `TOOL.mode==='device'` 分支（改前 L7177）在
  **「按本次事件坐标刷新 pointer」那一句（改前 L7193）之前**就
  `placeDevice(TOOL.device,pointer.x,pointer.y)` 并 `return`。
  R131-59 / R131-27 两轮只把刷新插到**命中扫描之前**，没覆盖器件分支 ⇒ 漏网。
  触屏按下前没有任何 pointermove ⇒ `pointer` 停在**上一次 pointerup 的坐标**。

## 复现（真实触摸 CDP `Input.dispatchTouchEvent`；禁用合成事件假绿）
  ① 用产品自己的 `toolTap` **连点两次**武装器件工具并进连续模式（= 双击按钮那条路）
  ② 点 P1 ⇒ 第 1 个器件；点 P2（离 P1 很远）⇒ 第 2 个；点 P3 ⇒ 第 3 个
  判据：每次新器件必须落在**本次**点击处；若落在上一次点击处 ⇒ 读旧坐标（bug）。
  器件选 `hinge`：`makeHinge(cx,cy)` 把 `B.x/B.y` 逐位设成 (cx,cy)，且**没有**地面线
  「不许埋在土里」那类 y 平移（`ground`/`belt` 会被 L14904 的 clamp 挪动，量不准）。

## 用法
  D:/python3.12.1/python.exe _diag_r132_10t_devplace.py [html]
  传 backups/index_20261006_R132-10t_pre.html 得**改前对照**。
"""
import io
import json
import math
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = "file:///" + os.path.join(HERE, HTML).replace("\\", "/")
TAG = "pre" if "pre" in HTML else "cur"
OUT = []
FAILS = []
TOTAL = 6
# 落点必须落在画布内、且**不被字母面板遮住**：手机上武装器件时字母面板停在右上角
# （实测 x∈[205,455]、y∈[28,340]），戳进去就变成「点面板」而不是「点画布」——
# 第一版夹具把 P3 选在 (300,180) 正好戳进面板，于是第 3 次什么都没放下（夹具缺陷，不是产品）。
P1 = (120, 470)
P2 = (340, 620)
P3 = (90, 790)


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    OUT.append(s)


def chk(name, cond, detail=""):
    log(("  [PASS] " if cond else "  [FAIL] ") + name + "  " + detail)
    if not cond:
        FAILS.append(name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 412, "height": 915},
                        has_touch=True, is_mobile=True, device_scale_factor=2)
    pg = ctx.new_page()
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

    # ---- 面板收起，避免遮住画布
    tg = pg.evaluate("""()=>{var t=document.getElementById('panelToggle');if(!t)return null;
        var r=t.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2};}""")
    if tg:
        tap(tg["x"], tg["y"], settle=500)
        pg.wait_for_timeout(300)
    log("TAG =", TAG, "| panelToggle =", json.dumps(tg, ensure_ascii=False))

    # ---- 前提门：三个落点都必须在画布内、且不在字母面板/垃圾桶的矩形里
    geo = pg.evaluate("""(pts)=>{var c=cv.getBoundingClientRect();
        var p=document.getElementById('panel'), t=document.getElementById('trash');
        var pr=p?p.getBoundingClientRect():null, tr=t?t.getBoundingClientRect():null;
        var out=[];
        for(var i=0;i<pts.length;i++){var x=pts[i][0],y=pts[i][1];
          var inC=(x>=c.left+4&&x<=c.right-4&&y>=c.top+4&&y<=c.bottom-4);
          var inP=!!(pr&&x>=pr.left&&x<=pr.right&&y>=pr.top&&y<=pr.bottom);
          var inT=!!(tr&&x>=tr.left&&x<=tr.right&&y>=tr.top&&y<=tr.bottom);
          out.push({pt:[x,y],inCanvas:inC,inPanel:inP,inTrash:inT});}
        return {cv:[Math.round(c.left),Math.round(c.top),Math.round(c.width),Math.round(c.height)],
                panel:pr?[Math.round(pr.left),Math.round(pr.top),Math.round(pr.width),Math.round(pr.height)]:null,
                pts:out};}""", [list(P1), list(P2), list(P3)])
    log("GEO =", json.dumps(geo, ensure_ascii=False))
    chk("D0z 前提：三个落点都在画布内且不被面板/垃圾桶遮挡",
        all(q["inCanvas"] and not q["inPanel"] and not q["inTrash"] for q in geo["pts"]),
        json.dumps(geo["pts"], ensure_ascii=False))

    # ---- 武装：产品自己的 toolTap 连点两次 = 双击按钮（第一次选定器件，第二次进连续模式）
    arm = pg.evaluate("""()=>{
      toolTap('device:hinge','device',function(){TOOL.device='hinge';});
      toolTap('device:hinge','device',function(){TOOL.device='hinge';});
      return {mode:TOOL.mode,device:TOOL.device,cont:!!TOOL.cont,key:TOOL.armedKey};}""")
    log("ARM =", json.dumps(arm, ensure_ascii=False))
    chk("D0a 前提：器件工具已武装且处于连续模式（放完不自解除）",
        arm["mode"] == "device" and arm["device"] == "hinge" and arm["cont"] is True,
        json.dumps(arm, ensure_ascii=False))

    HINGES = """()=>{var a=[];
      for(var i=0;i<bodies.length;i++){var B=bodies[i];
        if(B&&!B.dead&&B.hinge)a.push([Math.round(B.x),Math.round(B.y)]);}
      return {n:a.length,all:a,p:{x:Math.round(pointer.x),y:Math.round(pointer.y)}};}"""

    def step(prev, pt, label):
        before = prev["all"]
        tap(*pt)
        s = pg.evaluate(HINGES)
        new = [q for q in s["all"] if q not in before]
        tgt = new[0] if new else None
        d = math.hypot(tgt[0] - pt[0], tgt[1] - pt[1]) if tgt else 9999
        log("%s 新器件=%s  本次点击=%s  d=%.1fpx   (pointer 读数=%s)"
            % (label, tgt, pt, d, s["p"]))
        return s, tgt, d

    s1, t1, d1 = step(pg.evaluate(HINGES), P1, "[TAP1]")
    chk("D0b 前提：第 1 个器件确实落在 P1（否则后面全是空转）",
        t1 is not None and d1 < 6, "新=%s d=%.1f" % (t1, d1))

    s2, t2, d2 = step(s1, P2, "[TAP2]")
    d2_toP1 = math.hypot(t2[0] - P1[0], t2[1] - P1[1]) if t2 else 9999
    chk("D1 第 2 个器件落在**本次**点击 P2（不是上一次的 P1）",
        t2 is not None and d2 < 6,
        "新=%s d(P2)=%.1f d(P1)=%.1f" % (t2, d2, d2_toP1))

    s3, t3, d3 = step(s2, P3, "[TAP3]")
    chk("D2 第 3 个器件同样落在本次点击 P3（独立复现）",
        t3 is not None and d3 < 6, "新=%s d=%.1f" % (t3, d3))

    chk("D3 护栏：三次点击共放下 3 个器件（没有丢放/多放）",
        s3["n"] == 3, "n=%d all=%s" % (s3["n"], s3["all"]))

    pg.screenshot(path="_diag_r132_10t_devplace_%s.png" % TAG)
    b.close()


log("")
log("RESULT: %d PASS / %d FAIL" % (TOTAL - len(FAILS), len(FAILS)))
log("ALL_OK:", len(FAILS) == 0)
io.open("_diag_r132_10t_devplace_%s.txt" % TAG, "w", encoding="utf-8").write("\n".join(OUT))
