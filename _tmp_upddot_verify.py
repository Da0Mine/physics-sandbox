# -*- coding: utf-8 -*-
"""_tmp_upddot_verify.py —— 验收 R140b 的「红点通知」：位置钉在**圆角弧**上 + 点哪个灭哪个。

需求（用户 2026-10-09 逐字，三轮）
  第一轮：「增加一个红点通知功能，用户打开会看到设置按钮右上角有一个通知的红点，点进去，
          更新记录的历史记录按钮右上角也有一个红点，点进去查看里面的记录后则这些红点消失，
          每次这里发生更新时则红点出现，看过一次后消失」。★经用户拍板：红点只挂设置齿轮。
  第二轮：①「放在那个按钮 ui 的框的右上角，也就是**点的中心和框的右上角的角重叠**」；
          ②「设置按钮的红点，**点一下设置按钮就消失**，**哪个 ui 的红点，点哪个 ui 就消失**」。
  第三轮（本轮定稿）：①「那个设置的按钮的红点还是放在那个**圆角矩形框的角**的**边框的中心**那里，
          因为这里不是直角，所以偏移了一些」 —— 即**不要**压外框直角顶点，而要落在**边框中心线那段
          圆弧**上；②追问「我怎么没有看到历史记录那里的红点」（诊断见 `_tmp_dot_diag.py`）。

判据（全部是末态 + 绝对量；★几何量用**绝对值**钉死，不用「比之前好」这类相对量）：
  R1  首访：两个红点都亮（`__updUnread(齿轮键)` / `__updUnread(历史键)` 均为真 + 两处 class 在）
  R2  展开工具行后：齿轮红点已画出（`::after` 有尺寸），且 **圆心落在「边框中心线圆弧的 45° 点」**上：
      期望点 = 框右上顶点沿两轴各内缩 Δ = r·(1−1/√2) + b/(2√2)（r=圆角半径、b=边框宽）
      （判据 = |Δx| ≤ 0.5px ∧ |Δy| ≤ 0.5px）。★直角按钮会自动退化到顶点。
  R2c/R2d **两条负对照**（证明尺子有分辨力、且把正确答案夹在中间）：
      · 换成 `3px/3px`（R140 首版：往框内缩 8px）⇒ 必红；
      · 换成 `-5px/-5px`（R140b-1：压**外框直角**顶点，正是用户说「偏移了一些」的那版）⇒ 必红。
  R3  点开设置面板（= 点设置按钮）⇒ **只有齿轮红点灭、历史红点仍在**，且齿轮键已写 `R140`、
      历史键**没被写**；历史红点也画出且**圆心落在同一口径的圆弧点上**；
  R3e 历史记录的负对照（换成 `-5px/-5px`）⇒ 必红。
  R4  再点历史记录 ⇒ 历史红点也灭；历史键写 `R140`；未读转假（两处）。
  R5  **重新加载**：两处都不出现（已读态持久化到 localStorage）。
  R6  **模拟又有新更新**（把**两个**已读键都改回旧值）后再加载 ⇒ 两个红点都**复现**。
  R7  全程无 pageerror。

★为什么要单独立几何判据：R140 首版 `3px/3px`、R140b-1 `-5px/-5px`，**功能判据都全绿**（红点在不在、
  看不看得见都对），但位置都不是用户要的 ⇒ **「有红点」与「红点在正确的位置」是两条判据**。
"""
import os
import pathlib

ROOT = os.path.dirname(os.path.abspath(__file__))
IDX = pathlib.Path(os.path.join(ROOT, "index.html")).as_uri()
OUT = os.path.join(ROOT, "_tmp_dotshot")

from playwright.sync_api import sync_playwright  # noqa: E402

R = []
TOL = 0.5          # 圆心与角点的允许偏差（CSS px；device_scale_factor=2 下即 1 物理像素）


def chk(name, ok, detail=""):
    R.append((name, bool(ok)))
    print("%-5s %s   %s" % ("PASS" if ok else "FAIL", name, detail))


READ = """()=>{
  var g=document.querySelector('.tbtn[data-tool="settings"]'),
      h=document.getElementById('histbtn');
  function geo(el, which){          /* 红点几何：伪元素读 computed + 按钮 rect 反推圆心 */
    if(!el) return null;
    var s=getComputedStyle(el,'::after');
    var w=parseFloat(s.width)||0, hh=parseFloat(s.height)||0;
    var box=el.getBoundingClientRect(), cs=getComputedStyle(el);
    var pr=parseFloat(cs.borderRightWidth)||0, pt=parseFloat(cs.borderTopWidth)||0;
    /* 绝对定位包含块 = padding box；right/top 为负 = 越过 padding 边往外 */
    var padR=box.right-pr, padT=box.top+pt;
    var dotR=padR-(parseFloat(s.right)||0), dotT=padT+(parseFloat(s.top)||0);
    var cx=dotR-w/2, cy=dotT+hh/2;
    /* ★R140b-2 期望位置 = 边框中心线圆弧的 45° 点（通用式，直角会自动退化到顶点）
       Δ = r·(1−1/√2) + b/(2√2)  —— 该点在各轴上距「外框顶点」的内缩量 */
    var r=parseFloat(cs.borderTopRightRadius)||0, b=(pr+pt)/2;
    var delta=r*(1-1/Math.SQRT2)+b/(2*Math.SQRT2);
    var ex=box.right-delta, ey=box.top+delta;
    return {which:which, w:w, h:hh, bg:s.backgroundColor, right:s.right, top:s.top,
            radius:r, border:b, delta:+delta.toFixed(3),
            boxRight:box.right, boxTop:box.top, expX:ex, expY:ey,
            cx:cx, cy:cy, dx:cx-ex, dy:cy-ey};
  }
  var lsOk=true; try{ localStorage.setItem('__probe_t','1'); localStorage.removeItem('__probe_t'); }
  catch(e){ lsOk=false; }
  var U=(typeof __updUnread==='function')?__updUnread:null;
  var KG=(typeof __UPD_SEEN_G_KEY==='string')?__UPD_SEEN_G_KEY:null;
  var KH=(typeof __UPD_SEEN_KEY==='string')?__UPD_SEEN_KEY:null;
  return {gUnread:U&&KG?U(KG):null, hUnread:U&&KH?U(KH):null, KG:KG, KH:KH,
          gCls:g?String(g.className):null, hCls:h?String(h.className):null,
          gGeo:geo(g,'gear'), hGeo:geo(h,'hist'), lsOk:lsOk,
          lsG:(function(){try{return localStorage.getItem('sandbox_upd_seen_g');}catch(e){return 'ERR';}})(),
          lsH:(function(){try{return localStorage.getItem('sandbox_upd_seen');}catch(e){return 'ERR';}})(),
          n:(typeof UPDATE_LOG!=='undefined')?UPDATE_LOG.length:null,
          v0:(typeof UPDATE_LOG!=='undefined'&&UPDATE_LOG[0])?UPDATE_LOG[0].v:null,
          items0:(typeof UPDATE_LOG!=='undefined'&&UPDATE_LOG[0])?UPDATE_LOG[0].items:null};
}"""


def corner_ok(geo):
    """红点圆心是否落在「按钮边框中心线圆弧的 45° 点」上（R140b-2 用户口径）。"""
    if not geo or not geo["w"]:
        return False, "红点未画出"
    dx = geo["cx"] - geo["expX"]
    dy = geo["cy"] - geo["expY"]
    return (abs(dx) <= TOL and abs(dy) <= TOL), (
        "Δx=%.2f Δy=%.2f (r=%.1f b=%.1f Δ=%.3f w=%.0f)" % (dx, dy, geo["radius"], geo["border"], geo["delta"], geo["w"]))


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        br = p.chromium.launch()
        ctx = br.new_context(viewport={"width": 820, "height": 620}, device_scale_factor=2)
        pg = ctx.new_page()
        ERR = []
        pg.on("pageerror", lambda e: ERR.append(str(e)))

        # ---------- 首访 ----------
        pg.goto(IDX, wait_until="domcontentloaded", timeout=120000)
        pg.wait_for_timeout(900)
        a = pg.evaluate(READ)
        print("首访 =", a)
        chk("R1a localStorage 可用（否则「看过一次」无法持久化）", a["lsOk"] is True, str(a["lsOk"]))
        # ★★2026-10-13 R142：用户点名给 UPDATE_LOG 加了第 3 条 ⇒ 首条由 R140 换成 R142。
        # ★★2026-10-16 R144：用户又点名加了第 5 条 ⇒ 首条换成 R144。
        #   这份脚本钉的是「**红点记的是哪个版本**」，所以版本号必须跟着走（否则是尺子过期，
        #   不是产品退化 —— 同 `_verify_r133_trail_ui.py` U11 一起改）。
        chk("R1b 新条目已在 UPDATE_LOG 最前（v=R144 + 一条文案）",
            a["v0"] == "R144" and a["items0"] == ["新增各类图形的形状调节功能"],
            "%s / %s" % (a["v0"], a["items0"]))
        chk("R1c 首访两个红点都亮（齿轮 upddot + 历史 uphdot）",
            a["gUnread"] is True and a["hUnread"] is True
            and "upddot" in (a["gCls"] or "") and "uphdot" in (a["hCls"] or ""),
            "gUnread=%s hUnread=%s gCls=%s hCls=%s" % (a["gUnread"], a["hUnread"], a["gCls"], a["hCls"]))

        # ---------- R2 齿轮红点可见 + 位置 ----------
        pg.click("#ttoggle")
        pg.wait_for_timeout(450)
        b = pg.evaluate(READ)
        ok2a = b["gGeo"] and b["gGeo"]["w"] > 0 and b["gGeo"]["h"] > 0
        chk("R2a 工具行展开后齿轮红点已画出（截图 E_dot_tools.png）", ok2a, str(b["gGeo"]))
        ok2b, d2b = corner_ok(b["gGeo"])
        chk("R2b ★齿轮红点**圆心落在按钮边框中心线圆弧的 45° 点**上（Δ ≤ %.1fpx）" % TOL, ok2b, d2b)

        # ---------- R2c/R2d 负对照：两种「错的位置」都必须让几何判据变红 ----------
        for tag, css, why in (
            ("R2c", ".tbtn.upddot::after{right:3px;top:3px}",
             "R140 首版 `3px/3px`（往框内缩 8px）"),
            ("R2d", ".tbtn.upddot::after{right:-5px;top:-5px}",
             "R140b-1 `-5px/-5px`（压**外框直角**顶点 —— 用户说「不是直角，偏移了一些」正是这条）"),
        ):
            st = pg.add_style_tag(content=css)
            pg.wait_for_timeout(200)
            nc = pg.evaluate(READ)
            ok_nc, d_nc = corner_ok(nc["gGeo"])
            chk("%s 负对照：%s ⇒ 几何判据必须**变红**（证明尺子有分辨力）" % (tag, why), ok_nc is False, d_nc)
            st.evaluate("el=>el.remove()")
            pg.wait_for_timeout(200)

        pg.locator("#tools").screenshot(path=os.path.join(OUT, "E_dot_tools.png"))
        # 齿轮按钮局部放大（含四周 16px 余量），供人眼复核「圆心压角」这件事
        gg = pg.evaluate("()=>{var r=document.querySelector('.tbtn[data-tool=\\'settings\\']').getBoundingClientRect();"
                         "return {x:r.left-16,y:r.top-16,width:r.width+32,height:r.height+32};}")
        pg.screenshot(path=os.path.join(OUT, "H_gear_corner.png"), clip=gg)

        # ---------- R3 点设置按钮 ⇒ 只灭齿轮红点 ----------
        pg.click('.tbtn[data-tool="settings"]')
        pg.wait_for_timeout(500)
        c = pg.evaluate(READ)
        chk("R3a ★点开设置后**齿轮红点灭、历史红点仍在**（「哪个 ui 的红点，点哪个 ui 就消失」）",
            "upddot" not in (c["gCls"] or "") and "uphdot" in (c["hCls"] or "")
            and c["gUnread"] is False and c["hUnread"] is True,
            "gCls=%s hCls=%s gUnread=%s hUnread=%s" % (c["gCls"], c["hCls"], c["gUnread"], c["hUnread"]))
        chk("R3b 齿轮键已写 R144、历史键**未被写**（两份已读互相独立）",
            c["lsG"] == "R144" and c["lsH"] in (None, "", "None"),
            "lsG=%r lsH=%r" % (c["lsG"], c["lsH"]))
        chk("R3c 历史记录按钮红点已画出（截图 F_dot_settings.png）",
            c["hGeo"] and c["hGeo"]["w"] > 0 and c["hGeo"]["h"] > 0, str(c["hGeo"]))
        ok3d, d3d = corner_ok(c["hGeo"])
        chk("R3d ★历史记录红点**圆心落在按钮边框中心线圆弧的 45° 点**上（Δ ≤ %.1fpx）" % TOL, ok3d, d3d)
        pg.locator("#smenu").screenshot(path=os.path.join(OUT, "F_dot_settings.png"))
        hb = pg.evaluate("()=>{var r=document.getElementById('histbtn').getBoundingClientRect();"
                         "return {x:r.left-16,y:r.top-16,width:r.width+32,height:r.height+32};}")
        pg.screenshot(path=os.path.join(OUT, "I_hist_corner.png"), clip=hb)

        # ---------- R3e 负对照：历史记录按钮也换成「压外框直角」的 -5px ⇒ 必须变红 ----------
        st = pg.add_style_tag(content=".rbtn.uphdot::after{right:-5px;top:-5px}")
        pg.wait_for_timeout(200)
        nc2 = pg.evaluate(READ)
        ok_nc2, d_nc2 = corner_ok(nc2["hGeo"])
        chk("R3e 负对照：历史记录换成 `-5px/-5px`（压外框直角）⇒ 几何判据必须**变红**",
            ok_nc2 is False, d_nc2)
        st.evaluate("el=>el.remove()")
        pg.wait_for_timeout(200)

        # ---------- R4 点历史记录 ⇒ 历史红点也灭 ----------
        pg.click("#histbtn")
        pg.wait_for_timeout(500)
        d = pg.evaluate(READ)
        chk("R4a 打开历史记录后未读转假、两处 class 全摘",
            d["gUnread"] is False and d["hUnread"] is False
            and "upddot" not in (d["gCls"] or "") and "uphdot" not in (d["hCls"] or ""),
            "gCls=%s hCls=%s" % (d["gCls"], d["hCls"]))
        chk("R4b 历史键已写 R144", d["lsH"] == "R144", repr(d["lsH"]))
        pg.locator("#histbox").screenshot(path=os.path.join(OUT, "G_after_read.png"))

        # ---------- R5 重新加载仍不出现 ----------
        pg.goto(IDX, wait_until="domcontentloaded", timeout=120000)
        pg.wait_for_timeout(900)
        e = pg.evaluate(READ)
        chk("R5 重新加载后两个红点都不出现（已读态持久化）",
            e["gUnread"] is False and e["hUnread"] is False
            and "upddot" not in (e["gCls"] or "") and "uphdot" not in (e["hCls"] or ""),
            "gCls=%s hCls=%s" % (e["gCls"], e["hCls"]))

        # ---------- R6 模拟「又有新更新」⇒ 两个都复现 ----------
        pg.evaluate("()=>{ try{ localStorage.setItem('sandbox_upd_seen','R139');"
                    " localStorage.setItem('sandbox_upd_seen_g','R139'); }catch(_){} }")
        pg.goto(IDX, wait_until="domcontentloaded", timeout=120000)
        pg.wait_for_timeout(900)
        f = pg.evaluate(READ)
        chk("R6 两个已读键都回退到旧代后再加载 ⇒ 两个红点都复现（「每次更新则出现」）",
            f["gUnread"] is True and f["hUnread"] is True
            and "upddot" in (f["gCls"] or "") and "uphdot" in (f["hCls"] or ""),
            "gUnread=%s hUnread=%s gCls=%s hCls=%s" % (f["gUnread"], f["hUnread"], f["gCls"], f["hCls"]))

        chk("R7 全程无 pageerror", len(ERR) == 0, str(ERR[:3]))
        ctx.close()
        br.close()
    n_fail = sum(1 for _, ok in R if not ok)
    print("---- pass=%d fail=%d ----" % (len(R) - n_fail, n_fail))
    print("UPDDOT_ALL_OK: %s" % (n_fail == 0))
    print("SHOT_DIR = %s" % OUT)


main()
