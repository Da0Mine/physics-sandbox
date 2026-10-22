# -*- coding: utf-8 -*-
"""_tmp_dotshot.py —— 只看不改：把「红点通知」要挂靠的 4 处现场各拍一张，人眼比对。

需求（用户 2026-10-09）：红点通知 —— 打开看到「设置按钮」右上角有红点 → 点进去 →
「历史记录」按钮右上角也有红点 → 进历史记录看过 ⇒ 红点消失；以后每次更新再出现。

本探针**不动 index.html**，只负责把现场画出来：
  A_init.png   = 页面初始状态（工具行收起）
  B_tools.png  = 点开左上角工具按钮后（露出「设置」齿轮按钮）
  C_settings.png = 设置面板（含「更新记录 / 历史记录」）
  D_hist.png   = 历史记录次级菜单
并打印相关节点的可见性 / rect，回答一个关键疑问：
  **「设置按钮」在初始状态下到底可不可见？**
"""
import os
import pathlib

ROOT = os.path.dirname(os.path.abspath(__file__))
IDX = pathlib.Path(os.path.join(ROOT, "index.html")).as_uri()
OUT = os.path.join(ROOT, "_tmp_dotshot")

from playwright.sync_api import sync_playwright  # noqa: E402

GEO = """()=>{
  function r(sel){ var e=document.querySelector(sel); if(!e) return {found:false};
    var b=e.getBoundingClientRect(), st=getComputedStyle(e);
    var vis=(st.display!=='none'&&st.visibility!=='hidden'&&b.width>0&&b.height>0);
    return {found:true, vis:vis, x:Math.round(b.x), y:Math.round(b.y),
            w:Math.round(b.width), h:Math.round(b.height),
            pos:String(st.position)}; }
  return {ttoggle:r('#ttoggle'), trow:r('#trow'), settings:r('.tbtn[data-tool="settings"]'),
          histbtn:r('#histbtn'), histbox:r('#histbox'), smenu:r('#smenu')};
}"""


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 820, "height": 620}, device_scale_factor=2)
        pg.on("pageerror", lambda e: None)
        pg.goto(IDX, wait_until="domcontentloaded", timeout=120000)
        pg.wait_for_timeout(900)
        print("A 初始      :", pg.evaluate(GEO))
        pg.locator("#tools").screenshot(path=os.path.join(OUT, "A_init.png"))

        pg.click("#ttoggle")
        pg.wait_for_timeout(500)
        print("B 工具行展开:", pg.evaluate(GEO))
        pg.locator("#tools").screenshot(path=os.path.join(OUT, "B_tools.png"))

        pg.click('.tbtn[data-tool="settings"]')
        pg.wait_for_timeout(500)
        print("C 设置面板  :", pg.evaluate(GEO))
        pg.locator("#smenu").screenshot(path=os.path.join(OUT, "C_settings.png"))

        pg.click("#histbtn")
        pg.wait_for_timeout(500)
        print("D 历史记录  :", pg.evaluate(GEO))
        pg.locator("#histbox").screenshot(path=os.path.join(OUT, "D_hist.png"))
        br.close()
    print("SHOT_DIR = %s" % OUT)
    print("DOTSHOT_DONE: True")


main()
