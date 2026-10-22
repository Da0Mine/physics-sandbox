# -*- coding: utf-8 -*-
"""_shot_r101c_hinge.py —— R101c「光滑铰链 chip 图标」候选的真实像素取证。

★与 _shot_r101_appearance.py 的关键区别（错误修正）：
  那一版把「3× 放大」实现成 DOM 上 `transform:scale(3)` + `image-rendering:pixelated`。
  但 `image-rendering` 只对**位图**（img/canvas）生效，对**内联 SVG 无效** ——
  浏览器会把 SVG 按 3× 的**矢量**重新光栅化，得到的是「形状在 90px 下长什么样」，
  **不是**「30px 下真正糊成什么样」。R101c 的候选页里我自己把这条写清楚了
  （§30.2：外观没有诚实的机器判据，但**取证图本身必须诚实**）。
  本脚本改成真正的做法：**1× 原样截图 → PIL `Image.NEAREST` 放大 4×**，
  放大的是**真像素**（每个原像素变 4×4 方块）。

产出（写到 `_shot_r101c/`）：
  1_compare_4x.png    5 行对照（现行 + 铰1..铰4）：每行左=真实 1×，右=同图 NEAREST 4×
  2_active_4x.png     选中态（深底反白）4 行，同样 1× / 4× 并排 —— 验证实心块跟着反色
  3_zoom_4x.png       只放 4 个候选的 4× 大图（更大，方便盯形状）

用法：python _shot_r101c_hinge.py [candidates.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite                                    # noqa: E402
from PIL import Image, ImageDraw, ImageFont                   # noqa: E402

HTML = (sys.argv[1] if len(sys.argv) > 1 else "_r101c_icon_candidates.html")
OUT = "_shot_r101c"
os.makedirs(OUT, exist_ok=True)
Z = 4                       # NEAREST 放大倍数
GAP = 14                    # 行间距
PAD = 10                    # 每行内边距
BG = (244, 241, 234)        # #F4F1EA，产品底色
SEP = (208, 200, 188)


def _font(size):
    for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\segoeui.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def _clip_shot(pg, sel_box, path):
    """按给定 bbox 截一张 1× 图，返回 PIL Image。

    ★必须 full_page=True：`clip` 用的是**文档坐标**，而默认截图只覆盖视口
      （1000px 高）。候选页 section 三 在 1000px 以下 ⇒ 不加这条会报
      "Clipped area is either empty or outside the resulting image"（R101c 实测踩到）。
    """
    x, y, w, h = sel_box
    pg.screenshot(path=path, full_page=True,
                  clip=dict(x=int(x), y=int(y), width=int(w), height=int(h)))
    return Image.open(path).convert("RGB")


def _strip_box(pg, row_sel):
    """一行里「序号徽章 + 器件行」的联合 bbox（这样标签跟着图走，不用 PIL 画中文字）。"""
    return pg.evaluate(
        """(sel)=>{
          var row=document.querySelector(sel);
          var idx=row.querySelector('.idx');
          var d=row.querySelector('.dsub');
          var a=idx.getBoundingClientRect(), b=d.getBoundingClientRect();
          var x0=Math.min(a.left,b.left), x1=Math.max(a.right,b.right);
          var y0=Math.min(a.top,b.top),  y1=Math.max(a.bottom,b.bottom);
          return [x0,y0,x1-x0,y1-y0];
        }""", row_sel)


def main():
    sheets = {}

    with Suite(viewport=(1500, 1000), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        print("打开 %s" % s.url)

        # ---- 一、真实尺寸对照（section 一 的前 5 行：现行 + 铰1..铰4）----
        n = pg.evaluate("()=>document.querySelectorAll('.row').length")
        print("页面上 .row 总数 = %d" % n)
        # section 一 的行是前 5 个 .row（之后是放大行、选中态行）
        cand_rows, active_rows = [], []
        kinds = pg.evaluate(
            """()=>Array.prototype.map.call(document.querySelectorAll('.row'), function(r){
                 return (r.querySelector('.zoom')?'zoom':(r.querySelector('.idx')?'strip':'?'));
               })""")
        print("行类型 %s" % kinds)
        # 前 5 个「无 .zoom」的行 = section 一（现行/铰1..铰4）
        idx_all = [i for i, k in enumerate(kinds) if k == "strip"]
        cand_rows = idx_all[:5]
        active_rows = idx_all[5:9]
        print("section一 行号 %s / section三 行号 %s" % (cand_rows, active_rows))

        def grab(row_list, tag):
            ims = []
            for i in row_list:
                box = _strip_box(pg, ".row:nth-of-type(%d)" % (i + 1))
                im = _clip_shot(pg, box, os.path.join(OUT, "_%s_row%d.png" % (tag, i)))
                ims.append((im, box))
                print("  row#%d 1× = %dx%d" % (i, im.width, im.height))
            return ims

        real = grab(cand_rows, "real")
        act = grab(active_rows, "act")

        # ---- 合成 1_compare_4x.png：每行 左=1×、右=NEAREST 4× ----
        zoomed = [(im.resize((im.width * Z, im.height * Z), Image.NEAREST), box) for im, box in real]
        row_h = [max(a.height, b.height) for a, b in zip([x[0] for x in real], [x[0] for x in zoomed])]
        W = max(a.width for a, _ in real) + GAP + max(b.width for b, _ in zoomed) + 2 * PAD
        H = sum(h + GAP for h in row_h) + GAP + 24
        sheet = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(sheet)
        d.text((PAD, 6), "1x (real pixels, as in the toolbar)          ->          x4 NEAREST", fill=(138, 128, 115), font=_font(13))
        y = 24 + GAP
        for k in range(len(real)):
            base, _ = real[k]
            big, _ = zoomed[k]
            sheet.paste(base, (PAD, y))
            sheet.paste(big, (PAD + max(a.width for a, _ in real) + GAP, y))
            y += row_h[k] + GAP
        p1 = os.path.join(OUT, "1_compare_4x.png")
        sheet.save(p1)
        print("  -> %s  (%dx%d)" % (p1, sheet.width, sheet.height))

        # ---- 合成 2_active_4x.png ----
        if act:
            zact = [(im.resize((im.width * Z, im.height * Z), Image.NEAREST)) for im, _ in act]
            base_act = [im for im, _ in act]
            W2 = max(i.width for i in base_act) + GAP + max(i.width for i in zact) + 2 * PAD
            H2 = sum(max(a.height, b.height) + GAP for a, b in zip(base_act, zact)) + GAP + 24
            sh2 = Image.new("RGB", (W2, H2), (38, 34, 28))     # 深底，看反白
            d2 = ImageDraw.Draw(sh2)
            d2.text((PAD, 6), "selected state (.act, dark bg) - 1x | x4 NEAREST",
                    fill=(180, 172, 160), font=_font(13))
            y = 24 + GAP
            for a, b in zip(base_act, zact):
                sh2.paste(a, (PAD, y))
                sh2.paste(b, (PAD + max(i.width for i in base_act) + GAP, y))
                y += max(a.height, b.height) + GAP
            p2 = os.path.join(OUT, "2_active_4x.png")
            sh2.save(p2)
            print("  -> %s  (%dx%d)" % (p2, sh2.width, sh2.height))

        # ---- 合成 3_zoom_4x.png：只放候选的 4× 大图 ----
        cands = zoomed[1:]                                     # 去掉「现行」
        W3 = max(i.width for i, _ in cands) + 2 * PAD
        H3 = sum(i.height + GAP for i, _ in cands) + GAP
        sh3 = Image.new("RGB", (W3, H3), BG)
        y = GAP
        for im, _ in cands:
            sh3.paste(im, (PAD, y))
            y += im.height + GAP
        p3 = os.path.join(OUT, "3_zoom_4x.png")
        sh3.save(p3)
        print("  -> %s  (%dx%d)" % (p3, sh3.width, sh3.height))

        # 清掉中间单行文件，只留三张成品
        for f in os.listdir(OUT):
            if f.startswith("_"):
                os.remove(os.path.join(OUT, f))

        print("HINGE_SHOTS_DONE")
    return True


if __name__ == "__main__":
    main()
