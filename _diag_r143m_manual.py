# -*- coding: utf-8 -*-
"""诊断（不入册）：⑦ 说明书板块（设置 → 更新记录 → 说明书）。

用户第七批原话：「在设置里面的更新记录下面增加一个**说明书**的按钮，点击后进入说明书板块，
**铺满全屏**，里面逐一板块化的介绍各个功能及其使用路径（简洁美观）」
＋「说明书上面有**搜索**（搜索下面的关键词并进行跳转）和**下载**（点击后下载一个完整的 md 的
说明书文档）按钮」

判据（真点击；下载走 Playwright 的 download 事件，不猜）：
  A1 设置面板里「更新记录」区同时有「历史记录」与「说明书」两颗按钮
  A2 点「说明书」⇒ `#manual` 显示，且**铺满全屏**（外框 = 视口）
  A3 板块数 = 10、条目数 ≥ 40（"逐一板块化"）
  A4 搜索：输入「90°」⇒ 只剩含该词的条目、关键词被高亮（`.mk`）、且已跳到第一个（`.mhit`）
  A5 搜索空词 ⇒ 全部回来
  A6 点「下载 Markdown」⇒ 真的产生下载，文件名 `.md`，内容以 `# 物理沙盒` 开头且含各板块标题
  A7 点 ✕ ⇒ 关闭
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
  var r=m.getBoundingClientRect();
  return {on:m.classList.contains('on'),
          rect:[Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)],
          vp:[window.innerWidth,window.innerHeight],
          nsec:document.querySelectorAll('#manbody .msec').length,
          nitem:document.querySelectorAll('#manbody .mitem').length,
          nmk:document.querySelectorAll('#manbody .mk').length,
          nhit:document.querySelectorAll('#manbody .mhit').length,
          firstHit:(function(){var e=document.querySelector('#manbody .mhit');
            return e?e.textContent.slice(0,40):null;})(),
          titles:(function(){var a=[],h=document.querySelectorAll('#manbody .msec h3');
            for(var i=0;i<h.length;i++)a.push(h[i].textContent.replace(/^\d+/,''));return a;})(),
          hasBtn:!!document.getElementById('manualbtn'),
          histBtn:(function(){var b=document.getElementById('histbtn');return b?b.textContent:null;})()};}"""


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate("()=>{if(typeof openSettings==='function')openSettings();}")
        pg.wait_for_timeout(250)
        r0 = pg.evaluate(ST)
        print("  A1 设置面板：说明书的按钮存在=%s ｜ 同一区还有=%r" % (r0["hasBtn"], r0["histBtn"]))
        pg.locator("#manualbtn").click()
        pg.wait_for_timeout(350)
        r1 = pg.evaluate(ST)
        print("  A2 点它之后：显示=%s  外框=%s  视口=%s  ⇒ 铺满全屏=%s"
              % (r1["on"], r1["rect"], r1["vp"],
                 (r1["rect"][2] == r1["vp"][0] and r1["rect"][3] == r1["vp"][1])))
        print("  A3 板块 %d 个、条目 %d 条" % (r1["nsec"], r1["nitem"]))
        print("     板块：%s" % " ｜ ".join(r1["titles"]))
        pg.screenshot(path=os.path.join(OUT, "_shot_r143m_manual.png"))
        # A4 搜索
        pg.fill("#mansearch", "90°")
        pg.wait_for_timeout(400)
        r2 = pg.evaluate(ST)
        print("  A4 搜索「90°」：条目 %d → %d，高亮 %d 处，已跳转命中 %d 个"
              % (r1["nitem"], r2["nitem"], r2["nmk"], r2["nhit"]))
        print("     跳到的条目：%r" % r2["firstHit"])
        pg.screenshot(path=os.path.join(OUT, "_shot_r143m_manual_search.png"))
        # A5 清空
        pg.fill("#mansearch", "")
        pg.wait_for_timeout(350)
        r3 = pg.evaluate(ST)
        print("  A5 清空搜索：条目回到 %d（原 %d）" % (r3["nitem"], r1["nitem"]))
        # A6 下载
        try:
            with pg.expect_download(timeout=8000) as dl:
                pg.locator("#mandl").click()
            d = dl.value
            p = d.path()
            name = d.suggested_filename
            body = ""
            if p:
                body = open(p, encoding="utf-8", errors="replace").read()
            print("  A6 下载：文件名=%r  字节=%d" % (name, len(body)))
            print("     开头=%r" % body[:26])
            heads = re.findall(r"^## (.+)$", body, re.M)
            print("     md 里的板块数=%d：%s" % (len(heads), " ｜ ".join(heads[:4]) + " …"))
        except Exception as ex:
            print("  A6 下载失败：%s" % str(ex)[:160])
        # A7 关闭
        pg.locator("#manclose").click()
        pg.wait_for_timeout(250)
        r4 = pg.evaluate(ST)
        print("  A7 点 ✕：显示=%s（应 False）" % r4["on"])
        print("")
        print("页内异常：", s.pageerrors[:3])
        print("R143M_MANUAL_MEASURED: True")


if __name__ == "__main__":
    main()
