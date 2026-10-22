# -*- coding: utf-8 -*-
"""一次性：量测「浏览器强制深色（Auto Dark Mode）」对产品可视性的影响。
只读产品，不写任何产品文件。
输出：每种启动参数下 body 背景的实测像素亮度 + 字母墨色亮度。"""
import io
import os
from PIL import Image
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

CASES = [
    ("基线（无强制深色）", []),
    ("--force-dark-mode", ["--force-dark-mode"]),
    ("WebContentsForceDark", ["--enable-features=WebContentsForceDark"]),
    ("AutoDarkMode+force_dark",
     ["--enable-features=WebContentsForceDark:force_dark_mode_enabled/true",
      "--force-dark-mode"]),
]


def lum(px):
    r, g, b = px[0], px[1], px[2]
    return 0.299 * r + 0.587 * g + 0.114 * b


with sync_playwright() as pw:
    for name, args in CASES:
        try:
            b = pw.chromium.launch(args=args)
        except Exception as e:
            print("%-28s 启动失败: %s" % (name, e))
            continue
        pg = b.new_page(viewport={"width": 900, "height": 620})
        pg.goto(URL)
        try:
            pg.wait_for_function("typeof placeLetter === 'function'", timeout=20000)
        except Exception:
            pass
        pg.wait_for_timeout(700)
        # 放一个大字母 r 到画布中央偏左（远离面板）
        pg.evaluate("""()=>{
          var d=GD('r');
          d.cat=1;d.pop=0;d.state='free';d.wx=430;d.wy=330;d.vx=0;d.vy=0;
          if(freeL.indexOf(d)<0)freeL.push(d);
          placeLetter(d);
          var R=d.el.getBoundingClientRect();
          window.__lr={x:Math.round(R.left+R.width/2),y:Math.round(R.top+R.height/2),
                       l:Math.round(R.left),t:Math.round(R.top),
                       w:Math.round(R.width),h:Math.round(R.height)};
        }""")
        pg.wait_for_timeout(300)
        lr = pg.evaluate("()=>window.__lr")
        png = pg.screenshot()
        im = Image.open(io.BytesIO(png)).convert("RGB")

        # 背景 = 画面右下角空地
        bg = lum(im.getpixel((850, 560)))
        # 字母墨色 = 字母 box 内最暗的像素
        darkest = 255
        for yy in range(max(0, lr["t"]), min(im.height, lr["t"] + lr["h"])):
            for xx in range(max(0, lr["l"]), min(im.width, lr["l"] + lr["w"])):
                v = lum(im.getpixel((xx, yy)))
                if v < darkest:
                    darkest = v
        contrast = abs(bg - darkest)
        print("%-28s 背景亮度=%6.1f  字母最暗=%6.1f  对比度=%6.1f  %s"
              % (name, bg, darkest, contrast,
                 "可见 ✅" if contrast > 60 else "几乎不可见 ❌"))
        b.close()
