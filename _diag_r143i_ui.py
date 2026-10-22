# -*- coding: utf-8 -*-
"""诊断（不入册）：把 R143-i 两个新界面**拍下来自己看**。

纪律：「★★**改 UI 必须自己先看画面** —— DOM 序类判据挡不住「换行/归属」错
（判据全绿/画面坏/用户截图打红）」。本脚本只负责出图，不出判据。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

SETUP = r"""()=>{
  try{localStorage.removeItem(window.__scn.key);}catch(e){}
  window.openScenes();
  var a=['弹簧小车实验','斜面与摩擦','电学基座','圆周运动','动量守恒演示'];
  for(var i=0;i<a.length;i++)window.__scn.save(a[i]);
  window.openScenes();
  return {n:window.__scn.list().length};
}"""

# 拖动中：把第 0 行往下拖 1.5 格，停住不松手（看「丝滑补位」的中间态）
DRAGGING = r"""()=>{
  var rows=[].slice.call(document.querySelectorAll('#scnlist .scnit'));
  var g=rows[0].querySelector('.scndrag');
  var r=g.getBoundingClientRect();
  window.__hp={x:r.left+r.width/2,y:r.top+r.height/2,
               h:rows[1].getBoundingClientRect().top-rows[0].getBoundingClientRect().top};
  return window.__hp;
}"""


def main():
    with Suite(html="index.html", viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        print(pg.evaluate(SETUP))
        pg.wait_for_timeout(150)
        pg.screenshot(path="_diag_r143i_ui_panel.png")
        hp = pg.evaluate(DRAGGING)
        pg.mouse.move(hp["x"], hp["y"])
        pg.mouse.down()
        pg.mouse.move(hp["x"], hp["y"] + hp["h"] * 1.5, steps=10)
        pg.wait_for_timeout(260)           # 等让位动画走完
        pg.screenshot(path="_diag_r143i_ui_drag.png")
        pg.mouse.up()
        pg.wait_for_timeout(150)
        # 覆盖确认弹窗
        pg.evaluate("()=>{var r=document.querySelectorAll('#scnlist .scnit')[0];"
                    "var b=r.querySelector('[data-role=\"ovr\"]');if(b)b.click();}")
        pg.wait_for_timeout(220)
        pg.screenshot(path="_diag_r143i_ui_cfm.png")
        print("shots ok")


if __name__ == "__main__":
    main()
