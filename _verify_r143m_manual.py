# -*- coding: utf-8 -*-
"""_verify_r143m_manual.py —— R143-m ⑦ 守卫：设置 → 更新记录下的「说明书」全屏板块。

用户逐字（2026-10-16 第七批）：
> 「并且在设置里面的更新记录下面增加一个**说明书**的按钮，点击后进入说明书板块，**铺满全屏**，
>  里面逐一板块化的介绍各个功能及其使用路径（简洁美观）」
> ＋「说明书上面有**搜索**（搜索下面的关键词并进行跳转）和**下载**（点击后下载一个完整的 md 的
>  说明书文档）按钮」

判据（真点击；下载走 Playwright 的 download 事件，不猜文件名）：
  A1 设置面板「更新记录」区同时有「历史记录」与「说明书」两颗按钮，且**同一行**
  A2 点「说明书」⇒ `#manual` 显示，且外框**逐位等于视口**（铺满全屏）
  A3 板块数 ≥ 8、条目数 ≥ 40（"逐一板块化"）
  A4 搜索「90°」⇒ 只剩含该词的条目（0 < 命中 < 全部）、关键词被 `.mk` 高亮、
     且已经跳到第一个命中（`.mhit` 存在）
  A5 清空搜索 ⇒ 条目回到全部
  A6 点「下载 Markdown」⇒ 真的产生下载；文件名以 `.md` 结尾；内容以 `# 物理沙盒` 开头，
     且含各板块的 `## ` 标题（≥ 8 个）
  A7 点 ✕ ⇒ 关闭
  Z  全程无 JS 异常

★负对照（判据的牙）：`backups/index_20261016_R143l_df4de43b_final.html`（改前版本）
  ⇒ `#manualbtn` 根本不存在 ⇒ A1 红，后续各组以 FAIL 记（不静默跳过）。

运行：`python _verify_r143m_manual.py [html]`   末行：`R143M_MANUAL_ALL_OK: True`
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))
VW, VH = 1400, 900

ST = r"""()=>{
  var m=document.getElementById('manual');
  if(!m)return {noEl:true};
  var r=m.getBoundingClientRect();
  return {on:m.classList.contains('on'),
          rect:[Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)],
          vp:[window.innerWidth,window.innerHeight],
          nsec:document.querySelectorAll('#manbody .mgroup').length,
          nitem:document.querySelectorAll('#manbody .mcard').length,
          nmk:document.querySelectorAll('#manbody .mk').length,
          nhit:document.querySelectorAll('#manbody .mhit').length,
          mks:(function(){var a=[],k=document.querySelectorAll('#manbody .mk');
               for(var i=0;i<k.length;i++)a.push(k[i].textContent);return a;})(),
          firstHit:(function(){var e=document.querySelector('#manbody .mhit');
            return e?e.textContent.slice(0,40):null;})(),
          titles:(function(){var a=[],h=document.querySelectorAll('#manbody .mgroup .mgt');
            for(var i=0;i<h.length;i++)a.push(h[i].textContent.replace(/^\d+/,''));return a;})(),
          hasBtn:!!document.getElementById('manualbtn'),
          btnTxt:(function(){var b=document.getElementById('manualbtn');return b?b.textContent:null;})(),
          dlTxt:(function(){var b=document.getElementById('mandl');return b?b.textContent:null;})(),
          barKids:(function(){var bar=document.querySelector('#manual .mbar');if(!bar)return [];
            var a=[],kids=bar.children;
            for(var i=0;i<kids.length;i++)a.push(kids[i].id||kids[i].className);return a;})(),
          /* ★R143-p：下载按钮从工具条挪到**正文末尾**（用户第十批：「放到界面最下面的右边，
             也就是说明界面的末尾」）⇒ 四条结构量：不在工具条里 / 在正文里 / 是最后一行 /
             那一行靠右（按钮右缘贴住正文区右缘）；再加一条「它的 top 在最后一张卡之下」。 */
          dlInBar:(function(){var b=document.getElementById('mandl');
            return !!(b&&b.closest&&b.closest('.mbar'));})(),
          dlInBody:(function(){var b=document.getElementById('mandl');
            return !!(b&&b.closest&&b.closest('#manbody'));})(),
          dlLast:(function(){var b=document.getElementById('mandl');if(!b)return null;
            var w=b.closest('.mwrap');if(!w)return null;
            var f=b.closest('.mfoot');if(!f)return null;
            return w.lastElementChild===f;})(),
          dlRight:(function(){var b=document.getElementById('mandl');
            var w=b&&b.closest('.mwrap');if(!b||!w)return null;
            return Math.round(w.getBoundingClientRect().right-b.getBoundingClientRect().right);})(),
          dlBelow:(function(){var b=document.getElementById('mandl');if(!b)return null;
            var cs=document.querySelectorAll('#manbody .mcard');if(!cs.length)return null;
            return b.getBoundingClientRect().top>cs[cs.length-1].getBoundingClientRect().top;})(),
          secTitles:(function(){var a=[],d=document.querySelectorAll('#smenu .sdiv');
            for(var i=0;i<d.length;i++)a.push(d[i].textContent.trim());return a;})(),
          ncardCls:document.querySelectorAll('#manbody .mgrid').length,
          nct:document.querySelectorAll('#manbody .mcard .mct').length,
          npos:document.querySelectorAll('#manbody .mcard .mpos').length,
          nico:document.querySelectorAll('#manbody .mgroup .mgh .mico svg').length,
          ngrid:document.querySelectorAll('#manbody .mgrid').length,
          ital:(function(){var out={},sel=['#manual .mttl','#manbody .mgt','#manbody .mct','#manbody .mcd'];
            for(var i=0;i<sel.length;i++){var e=document.querySelector(sel[i]);
              out[sel[i]]=e?getComputedStyle(e).fontStyle:null;}return out;})(),
          cols:(function(){var cs=document.querySelectorAll('#manbody .mcard'),tops={};
            for(var i=0;i<cs.length;i++){var t=Math.round(cs[i].getBoundingClientRect().top);
              tops[t]=(tops[t]||0)+1;}
            var mx=0;for(var k in tops)if(tops[k]>mx)mx=tops[k];return mx;})(),
          histBtn:(function(){var b=document.getElementById('histbtn');return b?b.textContent:null;})()};}"""


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate("()=>{if(typeof openSettings==='function')openSettings();}")
        pg.wait_for_timeout(250)
        r0 = pg.evaluate(ST)
        has_btn = bool(r0.get("hasBtn"))
        print("  A1 设置面板：说明书的按钮存在=%s ｜ 更新记录区同一行的另一颗=%r"
              % (has_btn, r0.get("histBtn")))
        # A1（★★R143-o 规格变更，第二次）：用户第九批逐字「还有**说明书板块和更新记录板块
        #   换一个位置上下**」⇒ ③ 从「在更新记录**下面**」翻面成「在更新记录**上面**」。
        #   ★①②（独立 `.sdiv` 标题「说明书」+ 按钮逐字「立即阅读」）仍是 R143-n 的规格，保留。
        sec_t = (r0.get("secTitles") or [])
        has_sec = "说明书" in sec_t
        above = False
        if has_btn and has_sec:
            above = bool(pg.evaluate(r"""()=>{
              var d=document.querySelectorAll('#smenu .sdiv'),a=null,b=null;
              for(var i=0;i<d.length;i++){
                var t=d[i].textContent.trim();
                if(t==='更新记录')a=d[i]; if(t==='说明书')b=d[i];}
              if(!a||!b)return false;
              return b.getBoundingClientRect().bottom<=a.getBoundingClientRect().top+2;}"""))
        s.chk("A1 ★「说明书」有**独立标题**（`.sdiv` 逐字「说明书」）+ 按钮逐字「立即阅读」"
              "+ ★在「更新记录」**上方**（R143-o 互换）",
              has_btn and (r0.get("btnTxt") or "").strip() == "立即阅读" and has_sec and above,
              "按钮文案=%r 标题列表=%s 在上方=%s" % (r0.get("btnTxt"), sec_t, above))
        rect_ok = False
        r1 = r0
        if has_btn:
            pg.locator("#manualbtn").click()
            pg.wait_for_timeout(350)
            r1 = pg.evaluate(ST)
            rect_ok = (r1.get("rect") is not None and r1.get("vp") is not None
                       and r1["rect"][2] == r1["vp"][0] and r1["rect"][3] == r1["vp"][1])
            print("  A2 点它之后：显示=%s  外框=%s  视口=%s  ⇒ 铺满全屏=%s"
                  % (r1.get("on"), r1.get("rect"), r1.get("vp"), rect_ok))
            print("  A3 分组 %d 个、条目卡 %d 张" % (r1["nsec"], r1["nitem"]))
            print("     分组：%s" % " ｜ ".join(r1["titles"]))
            pg.screenshot(path=os.path.join(OUT, "_shot_r143m_manual.png"))
        else:
            for nm in ("A2 点开 ⇒ 铺满全屏", "A3 分组数/条目数"):
                s.chk(nm, False, "#manualbtn 不存在（改前版本应走到这里）")
        s.chk("A2 点开 ⇒ 说明书板块显示且外框逐位等于视口（铺满全屏）",
              bool(r1.get("on")) and rect_ok, "rect=%s vp=%s" % (r1.get("rect"), r1.get("vp")))
        s.chk("A3 「逐一板块化」：分组 ≥ 8 且条目卡 ≥ 40",
              r1.get("nsec", 0) >= 8 and r1.get("nitem", 0) >= 40,
              "分组 %s / 卡片 %s" % (r1.get("nsec"), r1.get("nitem")))

        # ★★★R143-o（用户第九批第六八句）：版式改成「分组标题 + 条目卡片（标题/说明/位置）」，
        #   并把下载按钮挪到工具条最左、文案缩成「下载」。
        #   ★旧判据 A3b/A3c/A3d（`.msec.mscard` / 每块一个图标 / 一行多块）已被这次改版作废 ——
        #     结构换了，尺子必须跟着换（规格变更 ⇒ 改尺子、不动产品）。
        s.chk("A3b ★**分组 + 卡片网格**：`.mgroup` 数 == 组数、每组一个 `.mgrid`、"
              "`.mcard` 数 == 条目数",
              r1.get("ngrid", 0) == r1.get("nsec") and r1.get("nitem", 0) >= 40,
              "grid=%s/%s card=%s" % (r1.get("ngrid"), r1.get("nsec"), r1.get("nitem")))
        s.chk("A3c ★每张卡都有**标题**与**位置**行（`.mct` / `.mpos` 数 == 卡片数）",
              r1.get("nct") == r1.get("nitem") and r1.get("npos") == r1.get("nitem"),
              "标题 %s / 位置 %s / 卡片 %s" % (r1.get("nct"), r1.get("npos"), r1.get("nitem")))
        s.chk("A3d ★每个**分组**配一个图标（`.mgh .mico svg` 数 == 组数）",
              r1.get("nico") == r1.get("nsec"),
              "图标 %s / 分组 %s" % (r1.get("nico"), r1.get("nsec")))
        s.chk("A3e ★**一行有多个条目**（同一水平行上的卡片数 ≥ 2）",
              r1.get("cols", 0) >= 2, "最密一行 %s 张卡" % r1.get("cols"))
        # ★★★R143-p 规格变更（第二次挪位）：用户第十批逐字「把说明书界面的**下载按钮放到界面
        #   最下面的右边，也就是说明界面的末尾**」⇒ 判据从「工具条最左（下标 0）」翻面成
        #   「**不在工具条里** + 在正文里 + 是正文最后一行 + 那一行靠右 + 在最后一张卡片下方」。
        s.chk("A9 ★下载按钮在**说明书末尾**（正文最后一行、靠右、在最后一张卡下方），"
              "文案逐字「下载」，且**已不在工具条里**",
              (r1.get("dlTxt") or "").strip() == "下载"
              and r1.get("dlInBar") is False and r1.get("dlInBody") is True
              and r1.get("dlLast") is True and r1.get("dlBelow") is True
              and (r1.get("dlRight") is not None and -2 <= r1["dlRight"] <= 24),
              "文案=%r inBar=%s inBody=%s 最后一行=%s 在卡下方=%s 距右缘=%s 工具条=%s"
              % (r1.get("dlTxt"), r1.get("dlInBar"), r1.get("dlInBody"),
                 r1.get("dlLast"), r1.get("dlBelow"), r1.get("dlRight"), r1.get("barKids")))
        it = r1.get("ital") or {}
        s.chk("A8 ★说明书里**没有斜体**（大标题/分组标题/卡标题/卡正文 computed font-style 全 normal）",
              len(it) == 4 and all(v == "normal" for v in it.values()), str(it))
        if has_btn and r1.get("on"):
            # A4 搜索
            pg.fill("#mansearch", "90°")
            pg.wait_for_timeout(400)
            r2 = pg.evaluate(ST)
            print("  A4 搜索「90°」：条目 %d → %d，高亮 %d 处，命中跳转 %d 个"
                  % (r1["nitem"], r2["nitem"], r2["nmk"], r2["nhit"]))
            print("     高亮的词：%s" % r2["mks"][:4])
            print("     跳到的条目：%r" % r2["firstHit"])
            s.chk("A4 搜索后只剩含该词的条目（0 < 命中 < 全部）",
                  0 < r2["nitem"] < r1["nitem"], "%d / %d" % (r2["nitem"], r1["nitem"]))
            s.chk("A4 关键词被高亮（.mk）且内容是「90」", r2["nmk"] > 0
                  and all("90" in t for t in r2["mks"]), "nmk=%d mks=%s"
                  % (r2["nmk"], r2["mks"][:3]))
            s.chk("A4 已跳到第一个命中条目（.mhit 存在）", r2["nhit"] > 0,
                  "mhit=%d first=%r" % (r2["nhit"], r2["firstHit"]))
            pg.screenshot(path=os.path.join(OUT, "_shot_r143m_manual_search.png"))
            # A5 清空
            pg.fill("#mansearch", "")
            pg.wait_for_timeout(350)
            r3 = pg.evaluate(ST)
            print("  A5 清空搜索：条目回到 %d（原 %d）" % (r3["nitem"], r1["nitem"]))
            s.chk("A5 清空搜索 ⇒ 条目回到全部", r3["nitem"] == r1["nitem"],
                  "%d vs %d" % (r3["nitem"], r1["nitem"]))
            # A6 下载
            dl_name, dl_body, dl_err = None, "", None
            try:
                with pg.expect_download(timeout=8000) as dl:
                    pg.locator("#mandl").click()
                d = dl.value
                dl_name = d.suggested_filename
                p = d.path()
                if p:
                    dl_body = open(p, encoding="utf-8", errors="replace").read()
            except Exception as ex:
                dl_err = str(ex)[:160]
            if dl_err:
                s.chk("A6 点「下载」⇒ 真的产生下载", False, dl_err)
            else:
                heads = re.findall(r"^## (.+)$", dl_body, re.M)
                print("  A6 下载：文件名=%r  字节=%d" % (dl_name, len(dl_body)))
                print("     开头=%r" % dl_body[:24])
                print("     md 里 `## ` 分组 %d 个：%s" % (len(heads), " ｜ ".join(heads[:4]) + " …"))
                subs = re.findall(r"^### (.+)$", dl_body, re.M)
                poss = re.findall(r"^> 位置：(.+)$", dl_body, re.M)
                print("     `### ` 条目 %d 个 ｜ `> 位置：` %d 行" % (len(subs), len(poss)))
                s.chk("A6 文件名是 .md", bool(dl_name) and dl_name.lower().endswith(".md"),
                      "name=%r" % dl_name)
                s.chk("A6 内容是完整 md：以「# 物理沙盒」开头，且含 ≥ 8 个 `## ` 分组标题",
                      dl_body.startswith("# 物理沙盒") and len(heads) >= 8,
                      "开头=%r heads=%d" % (dl_body[:14], len(heads)))
                # ★R143-o：文档结构跟着界面改（每个条目 = `### 标题` + 正文 + `> 位置：…`）。
                s.chk("A6 ★md 结构与界面同源：`### ` 条目 ≥ 40 且 `> 位置：` 行数 == 条目数",
                      len(subs) >= 40 and len(poss) == len(subs),
                      "subs=%d pos=%d" % (len(subs), len(poss)))
            # A7 关闭
            pg.locator("#manclose").click()
            pg.wait_for_timeout(250)
            r4 = pg.evaluate(ST)
            print("  A7 点 ✕：显示=%s" % r4.get("on"))
            s.chk("A7 点 ✕ ⇒ 关闭", not r4.get("on"), "on=%s" % r4.get("on"))
        else:
            for nm in ("A4 搜索", "A5 清空搜索", "A6 下载 md", "A7 关闭"):
                s.chk(nm, False, "说明书没打开，无法测")

        print("")
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        if s.failed:
            print("  失败断言：%s" % s.failed)
        print("R143M_MANUAL_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
