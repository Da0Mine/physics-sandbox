# -*- coding: utf-8 -*-
"""R143-e 视觉自检：把「编辑尺寸」区块的三种态各截一张，人眼过一遍排版。

★为什么必须做：判据全绿 ≠ 画面对（R140 的教训「首版坏布局里 DOM 序完全一样，只是被拆行搬走了」
  —— 判据绿、画面坏、用户截图打红）。所以 UI 类改动一律**先自己看图**再交付。
出图：_shot_r143e_{1,2,3}.png（参数面板：关 / 打开 / 拖手柄中）
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

JS_SETUP = r"""
()=>{
  clearAll(); GRAV=2600;
  var o=shapeOutline('circle',900,250,1100,450);   // ★造在面板右侧：面板 z-index 10 > 手柄 7，
                                                   //   落在面板后面就看不见（与弧端点手柄同型的既有行为）
  var B=mkBoundary(o.pts,{shape:'circle',rad:o.rad});
  window.__B=B;
  openParams(B,null);
  return {ok:!!B.mb};
}
"""

with Suite(viewport=(1400, 1200), html="index.html") as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_function("typeof openParams === 'function'", timeout=30000)
    pg.wait_for_timeout(600)
    pg.evaluate(JS_SETUP)
    pg.wait_for_timeout(400)
    # ★把面板钉到**左上角**：`openParams` 会把它放在物体旁边 ⇒ 手柄恰好落进面板矩形里，
    #   而面板 z-index 10 > 手柄 7 ⇒ 图上就只剩面板、看不见手柄（与弧端点手柄同型的既有行为）。
    #   两者移到不同象限才能同框自检。
    pg.evaluate("()=>{var p=document.getElementById('pbox');p.style.left='20px';p.style.top='20px';}")
    pg.wait_for_timeout(250)
    pg.screenshot(path=os.path.join(HERE, "_shot_r143e_1.png"))

    pg.locator("#psize [data-sizesw]").click(timeout=8000)
    pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(HERE, "_shot_r143e_2.png"))

    # 悬停圆右缘（手柄应出现）
    c = pg.evaluate("()=>({x:__B.x,y:__B.y,rad:__B.rad})")
    pg.mouse.move(c["x"] + c["rad"], c["y"])
    pg.wait_for_timeout(200)
    print("手柄态:", pg.evaluate("""()=>{var e=document.getElementById('wres');
      var q=e.getBoundingClientRect();
      return {cls:e.className, disp:getComputedStyle(e).display,
              rect:[Math.round(q.left),Math.round(q.top),Math.round(q.width),Math.round(q.height)],
              pointer:[Math.round(pointer.x),Math.round(pointer.y)],
              hoverW:!!hoverW, hoverShape:hoverW?hoverW.wshape:null,
              edit:hoverW?!!hoverW.wedit:null};}"""))
    pg.screenshot(path=os.path.join(HERE, "_shot_r143e_3.png"))
    # 顺手把面板矩形与行矩形打出来（排版有没有被挤出视口）
    print(pg.evaluate("""()=>{
      var pb=document.getElementById('pbox').getBoundingClientRect();
      var rs=document.getElementById('psize').getBoundingClientRect();
      var sw=document.querySelector('#psize [data-sizesw]').getBoundingClientRect();
      var nu=document.querySelector('#psize [data-sizein]');
      var nr=nu?nu.getBoundingClientRect():null;
      return {面板:[Math.round(pb.left),Math.round(pb.top),Math.round(pb.width),Math.round(pb.height)],
              行:[Math.round(rs.left),Math.round(rs.top),Math.round(rs.width),Math.round(rs.height)],
              胶囊:[Math.round(sw.left),Math.round(sw.top),Math.round(sw.width),Math.round(sw.height)],
              输入框:nr?[Math.round(nr.left),Math.round(nr.top),Math.round(nr.width),Math.round(nr.height)]:null,
              视口:[window.innerWidth,window.innerHeight]};
    }"""))
