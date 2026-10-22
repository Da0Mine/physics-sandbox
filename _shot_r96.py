# -*- coding: utf-8 -*-
"""_shot_r96.py —— R96 的**肉眼核对**（不是判据，只是把三张截图摆出来看）。

探针能证明「点下去多了一个 kind==='S' 的体、虚影的笔迹落在正确位置」，
但证明不了「那个按钮看起来像不像器件、chip 上的字是不是弹簧、虚影长得像不像弹簧」。
这个脚本只做三件事：

  1. `_r96_panel.png`  —— 工具行展开 + 「器件」已点 ⇒ 截图左上角：类别按钮 + 器件行 + chip。
  2. `_r96_ghost.png`  —— 从 chip 拖到画布**不松手** ⇒ 截图：落点虚影（线圈）跟在指针上。
  3. `_r96_placed.png` —— 松手后 ⇒ 截图：真的放下了一条弹簧（实墨线圈）。

用法： D:/python3.12.1/python.exe _shot_r96.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

with Suite(viewport=(1400, 900)) as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(900)

    # 1) 面板：展开工具行 → 点「器件」
    pg.click("#ttoggle"); pg.wait_for_timeout(200)
    pg.click('#trow [data-tool="device"]'); pg.wait_for_timeout(300)
    pg.screenshot(path="_r96_panel.png", clip={"x": 0, "y": 0, "width": 420, "height": 300})
    print("wrote _r96_panel.png")

    # 2) 拖出中（不松手）：虚影跟在指针上
    chip = pg.evaluate("""()=>{var b=document.querySelector('#dsub [data-device="spring"]');
                              var r=b.getBoundingClientRect();
                              return [r.x+r.width/2,r.y+r.height/2];}""")
    pg.mouse.move(chip[0], chip[1]); pg.wait_for_timeout(80)
    pg.mouse.down(); pg.wait_for_timeout(60)
    pg.mouse.move(400, 300, steps=6); pg.wait_for_timeout(80)
    pg.mouse.move(760, 430, steps=8); pg.wait_for_timeout(300)
    pg.screenshot(path="_r96_ghost.png", clip={"x": 560, "y": 330, "width": 400, "height": 200})
    print("wrote _r96_ghost.png  chip=%s" % chip)

    # 3) 松手：真的放下
    pg.mouse.up(); pg.wait_for_timeout(400)
    pg.screenshot(path="_r96_placed.png", clip={"x": 560, "y": 330, "width": 400, "height": 200})
    print("wrote _r96_placed.png")

    n = pg.evaluate("()=>bodies.filter(function(b){return b.kind==='S'&&!b.dead;}).length")
    err = s.pageerrors[:2]
    print("场上弹簧数 = %d    JS 异常 = %s" % (n, err if err else "无"))

    # 4) 图标放大 3 倍看一眼：22px 的图标在整屏截图里只有几像素，判不了「像不像螺母 / 会不会
    #    被误读成心电波形」。只放大 `#trow` 与 `#dsub` 两行（不动折叠钮，否则整块被顶出取景框）；
    #    这只改**本探针页面**的 DOM（zoom），不在产品里落地。必须放在最后做，因为 zoom 会让
    #    后面所有 getBoundingClientRect 改口径。
    pg.evaluate("""()=>{
      document.getElementById('trow').style.zoom='3';
      document.getElementById('dsub').style.zoom='3';
    }""")
    pg.wait_for_timeout(250)
    pg.screenshot(path="_r96_icon_zoom.png", clip={"x": 0, "y": 60, "width": 780, "height": 420})
    print("wrote _r96_icon_zoom.png")
