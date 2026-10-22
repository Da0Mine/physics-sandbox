# -*- coding: utf-8 -*-
"""_r101c_hinge_scan.py —— 一次性：把候选扫描页每一行的 `.dsub` 拍成「1× 原样 + NEAREST 4×」对照条。

只是给我自己看 4× 真像素用的（§30.2：外观判定归根到底交人眼，我先把眼睛的活干完再给用户选项）。
用法：python _r101c_hinge_scan.py <scan.html> <out.png>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite                                    # noqa: E402
from PIL import Image                                          # noqa: E402

SRC = sys.argv[1] if len(sys.argv) > 1 else "_r101c_hinge_scan.html"
DST = sys.argv[2] if len(sys.argv) > 2 else "_r101c_hinge_scan6.png"
Z, GAP, PAD, BG = 4, 12, 8, (244, 241, 234)


def main():
    with Suite(viewport=(1200, 900), html=SRC) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(500)
        n = pg.evaluate("()=>document.querySelectorAll('.row').length")
        boxes = pg.evaluate(
            """()=>Array.prototype.map.call(document.querySelectorAll('.dsub'), function(d){
                 var r=d.getBoundingClientRect();
                 return [r.left, r.top, r.width, r.height];})""")
        print("行数 %d" % n)
        ims = []
        for i, b in enumerate(boxes):
            p = "_tmp_hinge_row%d.png" % i
            pg.screenshot(path=p, full_page=True,
                          clip=dict(x=int(b[0]), y=int(b[1]), width=int(b[2]), height=int(b[3])))
            im = Image.open(p).convert("RGB")
            os.remove(p)
            ims.append(im)
            print("  #%d 1x = %dx%d" % (i, im.width, im.height))
        w1 = max(i.width for i in ims)
        W = w1 + GAP + w1 * Z + 2 * PAD
        # ★行高必须取 max(1×, 4×)：只按 1× 算会把 4× 的下半截裁掉（R101c 实测踩到）。
        H = sum(max(i.height, i.height * Z) + GAP for i in ims) + GAP
        sheet = Image.new("RGB", (W, H), BG)
        y = GAP
        for im in ims:
            sheet.paste(im, (PAD, y))
            sheet.paste(im.resize((im.width * Z, im.height * Z), Image.NEAREST),
                        (PAD + w1 + GAP, y))
            y += max(im.height, im.height * Z) + GAP
        sheet.save(DST)
        print("-> %s (%dx%d)" % (DST, sheet.width, sheet.height))
    return True


if __name__ == "__main__":
    main()
