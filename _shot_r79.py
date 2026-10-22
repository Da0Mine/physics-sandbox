# -*- coding: utf-8 -*-
"""R79 视觉取证：参数面板数字框（hover 态）不画原生 spinner。不参与回归。"""
import os, sys
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
TAG = sys.argv[2] if len(sys.argv) > 2 else "post"
with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1400, "height": 900}, device_scale_factor=2)
    pg.goto(URL); pg.wait_for_timeout(900)
    pg.evaluate("""()=>{
      var B=mkBoundary([[420,300],[600,300],[600,420],[420,420]],{shape:'poly',closed:true});
      window.__B=B; openParams(B);
      var dd=document.querySelector('#prows .pdd'); if(dd)dd.click();
    }""")
    pg.wait_for_timeout(500)
    inp = pg.query_selector("#prows .prow input[type=number]")
    box = inp.bounding_box()
    inp.hover()                                  # hover 态才是用户报的那个「鼠标悬浮时出现」
    pg.wait_for_timeout(350)
    # 裁到参数面板：把该行放大 + 右侧 60px 留白（spinner 就是画在数字框右端）
    pg.screenshot(path=os.path.join(HERE, "_shot_r79_%s_hover.png" % TAG),
                  clip={"x": max(0, box["x"] - 130), "y": max(0, box["y"] - 190),
                        "width": min(560, 1400 - max(0, box["x"] - 130)),
                        "height": 400})
    br.close()
print("saved _shot_r79_%s_hover.png" % TAG)
