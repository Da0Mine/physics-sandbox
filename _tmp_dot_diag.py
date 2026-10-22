# -*- coding: utf-8 -*-
"""_tmp_dot_diag.py —— 诊断「为什么看不到历史记录按钮的红点」+ 顺带量齿轮的圆弧定位。

用户 2026-10-09 追问：「我怎么没有看到历史记录那里的红点」。

假设（按实现推演出来的唯一可能）：**红点的「已读」是记在 localStorage 的**
  · 齿轮用 `sandbox_upd_seen_g`（R140b 才新增 ⇒ 用户浏览器里**必然没有** ⇒ 齿轮红点一定出现）
  · 历史记录用 `sandbox_upd_seen`（**上一轮 R140 就在用** ⇒ 用户如果那时点开过历史记录，
    这个键已经被写成 `R140` ⇒ 红点**不再出现**，符合需求「看过一次后消失」）

本探针把这件事**量出来**，而不是靠猜。两种 localStorage 状态各跑一遍：
  A 干净 context（两个键都没有）      ⇒ 两个红点都应出现
  B 模拟用户当前状态（历史键已读）    ⇒ 齿轮亮 / 历史**不亮**（复现用户所见）
另外：
  C 裁剪检查：红点四边与 `#smenu` 可视盒比一次，确认**不是被 overflow 裁掉**、也没撑出横向滚动条
  D 两种 device_scale_factor（1 / 2）都量 —— 排除「高分屏下偏移」
  E 齿轮红点圆心落在**边框中心线圆弧的 45° 点**上（R140b-2 口径）

★★**探针自身的坑（本文件第一版踩过，留档）**：点开设置面板会**按设计清掉齿轮红点**，
  所以「先点齿轮、再量齿轮」永远量到一个已经灭掉的红点 ⇒ 会得到假的 FAIL（"齿轮红点亮" 判红）。
  正解 = **在点之前量齿轮**（推开通往工具行的 `#ttoggle` 不会动红点）。
"""
import os
import pathlib

ROOT = os.path.dirname(os.path.abspath(__file__))
IDX = pathlib.Path(os.path.join(ROOT, "index.html")).as_uri()
OUT = os.path.join(ROOT, "_tmp_dotshot")

from playwright.sync_api import sync_playwright  # noqa: E402

R = []
TOL = 0.5


def chk(name, ok, detail=""):
    R.append((name, bool(ok)))
    print("%-5s %s   %s" % ("PASS" if ok else "FAIL", name, detail))


def _r2(x):
    return None if x is None else round(x * 100) / 100


# 点齿轮**之前**：齿轮红点该在，能量它的几何
PRE = """()=>{
  function geo(el){
    if(!el) return null;
    var s=getComputedStyle(el,'::after'), w=parseFloat(s.width)||0, hh=parseFloat(s.height)||0;
    var b=el.getBoundingClientRect(), cs=getComputedStyle(el);
    if(!w||!b.width) return {w:0};
    var pr=parseFloat(cs.borderRightWidth)||0, pt=parseFloat(cs.borderTopWidth)||0;
    var padR=b.right-pr, padT=b.top+pt;
    var cx=padR-(parseFloat(s.right)||0)-w/2, cy=padT+(parseFloat(s.top)||0)+hh/2;
    var r=parseFloat(cs.borderTopRightRadius)||0, bw=(pr+pt)/2;
    var delta=r*(1-1/Math.SQRT2)+bw/(2*Math.SQRT2);
    return {w:w,h:hh,right:s.right,top:s.top,radius:r,border:bw,delta:delta,
            boxRight:b.right,boxTop:b.top,
            dx:cx-(b.right-delta), dy:cy-(b.top+delta),
            dot:(function(){var dr=padR-(parseFloat(s.right)||0), dt=padT+(parseFloat(s.top)||0);
                            return {l:dr-w,r:dr,t:dt,b:dt+hh};})()};
  }
  var g=document.querySelector('.tbtn[data-tool="settings"]'), h=document.getElementById('histbtn');
  return {gCls:String(g.className), hCls:String(h.className), gGeo:geo(g),
          lsG:(function(){try{return localStorage.getItem('sandbox_upd_seen_g');}catch(e){return 'ERR';}})(),
          lsH:(function(){try{return localStorage.getItem('sandbox_upd_seen');}catch(e){return 'ERR';}})()};
}"""

# 点齿轮**之后**：历史红点该在（面板已打开）
POST = """()=>{
  var h=document.getElementById('histbtn'), sm=document.getElementById('smenu');
  var s=getComputedStyle(h,'::after'), w=parseFloat(s.width)||0, hh=parseFloat(s.height)||0;
  var b=h.getBoundingClientRect(), cs=getComputedStyle(h);
  var pr=parseFloat(cs.borderRightWidth)||0, pt=parseFloat(cs.borderTopWidth)||0;
  var padR=b.right-pr, padT=b.top+pt;
  var cx=padR-(parseFloat(s.right)||0)-w/2, cy=padT+(parseFloat(s.top)||0)+hh/2;
  var r=parseFloat(cs.borderTopRightRadius)||0, bw=(pr+pt)/2;
  var delta=r*(1-1/Math.SQRT2)+bw/(2*Math.SQRT2);
  var dr=padR-(parseFloat(s.right)||0), dt=padT+(parseFloat(s.top)||0);
  var sb=sm.getBoundingClientRect(), sc=getComputedStyle(sm);
  return {hCls:String(h.className), hGeo:{w:w,h:hh,right:s.right,top:s.top,radius:r,delta:delta,
            dx:cx-(b.right-delta), dy:cy-(b.top+delta),
            dot:{l:dr-w,r:dr,t:dt,b:dt+hh}},
          smBox:{left:sb.left,top:sb.top,right:sb.right,bottom:sb.bottom,
                 ox:sc.overflowX, oy:sc.overflowY, scrollW:sm.scrollWidth, clientW:sm.clientWidth},
          gCls:String(document.querySelector('.tbtn[data-tool="settings"]').className),
          lsG:(function(){try{return localStorage.getItem('sandbox_upd_seen_g');}catch(e){return 'ERR';}})(),
          lsH:(function(){try{return localStorage.getItem('sandbox_upd_seen');}catch(e){return 'ERR';}})()};
}"""


def run_case(pg, label, seed_hist, dsf):
    """seed_hist=True ⇒ 模拟用户现状：历史键已读、齿轮键清掉。"""
    pg.goto(IDX, wait_until="domcontentloaded", timeout=120000)
    pg.wait_for_timeout(700)
    if seed_hist:
        # ★2026-10-13 R142：**别再硬编码版本号** —— 原来写死 `'R140'`，UPDATE_LOG 一加条目
        #   （现在首条是 `R142`）这句就从「模拟已读」变成「模拟未读」，红点判据会静默反相。
        pg.evaluate("()=>{ try{"
                    " var v=(window.UPDATE_LOG&&UPDATE_LOG[0]&&UPDATE_LOG[0].v)||'';"
                    " localStorage.setItem('sandbox_upd_seen',v);"
                    " localStorage.removeItem('sandbox_upd_seen_g'); }catch(_){} }")
        pg.goto(IDX, wait_until="domcontentloaded", timeout=120000)
        pg.wait_for_timeout(700)
    pg.click("#ttoggle")          # 只推开工具行，不动红点
    pg.wait_for_timeout(350)
    pre = pg.evaluate(PRE)
    pg.click('.tbtn[data-tool="settings"]')   # ★这一步按设计会清掉齿轮红点
    pg.wait_for_timeout(450)
    post = pg.evaluate(POST)
    print("\n[%s dsf=%d] 点齿轮前 = %s\n           点齿轮后 = %s" % (label, dsf, pre, post))
    return pre, post


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        br = p.chromium.launch()
        for dsf in (1, 2):
            print("\n================ device_scale_factor = %d ================" % dsf)
            ctx = br.new_context(viewport={"width": 900, "height": 700}, device_scale_factor=dsf)
            pg = ctx.new_page()

            # ---- A 干净 ----
            a_pre, a_post = run_case(pg, "A 干净", False, dsf)
            chk("A1 [dsf=%d] 干净：点齿轮**前**齿轮红点亮" % dsf, "upddot" in a_pre["gCls"], a_pre["gCls"])
            chk("A2 [dsf=%d] 干净：点齿轮前历史红点也亮（class 带 uphdot）" % dsf,
                "uphdot" in a_pre["hCls"], a_pre["hCls"])
            chk("A3 [dsf=%d] 干净：点齿轮**后**历史红点仍亮且真画出（w=8）" % dsf,
                "uphdot" in a_post["hCls"] and a_post["hGeo"]["w"] == 8,
                "%s w=%s" % (a_post["hCls"], a_post["hGeo"]["w"]))
            chk("A4 [dsf=%d] 齿轮红点圆心落在**边框中心线圆弧的 45° 点**上（Δ ≤ %.1fpx）" % (dsf, TOL),
                a_pre["gGeo"]["w"] == 8 and abs(a_pre["gGeo"]["dx"]) <= TOL and abs(a_pre["gGeo"]["dy"]) <= TOL,
                "Δx=%s Δy=%s (r=%s Δ=%s)" % (_r2(a_pre["gGeo"]["dx"]), _r2(a_pre["gGeo"]["dy"]),
                                              a_pre["gGeo"]["radius"], _r2(a_pre["gGeo"]["delta"])))
            chk("A5 [dsf=%d] 历史红点圆心同样落在圆弧 45° 点上（Δ ≤ %.1fpx）" % (dsf, TOL),
                abs(a_post["hGeo"]["dx"]) <= TOL and abs(a_post["hGeo"]["dy"]) <= TOL,
                "Δx=%s Δy=%s (r=%s Δ=%s)" % (_r2(a_post["hGeo"]["dx"]), _r2(a_post["hGeo"]["dy"]),
                                              a_post["hGeo"]["radius"], _r2(a_post["hGeo"]["delta"])))

            # ---- C 裁剪检查（用 A 的实测点盒）----
            sm, dot = a_post["smBox"], a_post["hGeo"]["dot"]
            chk("C1 [dsf=%d] 历史红点**没被 `#smenu` 裁掉**（点盒完全落在面板可视盒内）" % dsf,
                dot["l"] >= sm["left"] - 0.5 and dot["r"] <= sm["right"] + 0.5
                and dot["t"] >= sm["top"] - 0.5 and dot["b"] <= sm["bottom"] + 0.5,
                "overflowX=%s 点盒=(%s,%s)-(%s,%s) 面板=(%s,%s)-(%s,%s)"
                % (sm["ox"], _r2(dot["l"]), _r2(dot["t"]), _r2(dot["r"]), _r2(dot["b"]),
                   _r2(sm["left"]), _r2(sm["top"]), _r2(sm["right"]), _r2(sm["bottom"])))
            chk("C2 [dsf=%d] `#smenu` 没有横向溢出（scrollW == clientW，红点没撑出滚动条）" % dsf,
                sm["scrollW"] == sm["clientW"], "scrollW=%s clientW=%s" % (sm["scrollW"], sm["clientW"]))

            # ---- B 模拟用户现状 ----
            b_pre, b_post = run_case(pg, "B 历史键已读", True, dsf)
            chk("B1 [dsf=%d] ★历史键已 =R140：齿轮红点仍亮（新键，用户浏览器里必然没有）" % dsf,
                "upddot" in b_pre["gCls"], "%s lsG=%s" % (b_pre["gCls"], b_pre["lsG"]))
            chk("B2 [dsf=%d] ★历史键已 =R140：历史红点**按设计不出现** —— 精确复现用户所见" % dsf,
                "uphdot" not in b_pre["hCls"] and "uphdot" not in b_post["hCls"],
                "%s / %s lsH=%s" % (b_pre["hCls"], b_post["hCls"], b_post["lsH"]))
            chk("B3 [dsf=%d] 且历史按钮**确实没有** ::after（不是被裁、是真没画）" % dsf,
                b_post["hGeo"]["w"] == 0, "w=%s" % b_post["hGeo"]["w"])
            ctx.close()
        br.close()
    n_fail = sum(1 for _, ok in R if not ok)
    print("\n---- pass=%d fail=%d ----" % (len(R) - n_fail, n_fail))
    print("DOT_DIAG_OK: %s" % (n_fail == 0))


main()
