# -*- coding: utf-8 -*-
"""_cmp5_r106h.py —— 用净画 PNG（白底只有铰链）做紧裁切对比，彻底避开方框边框污染。"""
import os, json
from PIL import Image, ImageDraw

BASE = os.path.dirname(os.path.abspath(__file__))
HALF = 60.0; SCALE = 6

mp = json.load(open(os.path.join(BASE, "_shot3_r106h_pre.json"), encoding="utf-8"))
mc = json.load(open(os.path.join(BASE, "_shot3_r106h_cur.json"), encoding="utf-8"))

def crop(im, cx, cy):
    x0 = int(cx - HALF); y0 = int(cy - HALF)
    c = im.crop((x0, y0, x0 + int(HALF*2), y0 + int(HALF*2)))
    return c.resize((int(HALF*2*SCALE), int(HALF*2*SCALE)), Image.NEAREST)

def ink_near(im, cx, cy):
    """净画里除了铰链什么都没有 ⇒ 直接数暗像素，并给最远距离。"""
    px = im.convert("RGB").load(); W,H = im.size
    n=0; dmax=0.0
    x0=max(0,int(cx-HALF)); x1=min(W,int(cx+HALF))
    y0=max(0,int(cy-HALF)); y1=min(H,int(cy+HALF))
    for y in range(y0,y1):
        for x in range(x0,x1):
            a,b,c = px[x,y]
            if a<130 and b<130 and c<130:
                n+=1
                d=((x-cx)**2+(y-cy)**2)**0.5
                if d>dmax: dmax=d
    return n, dmax

ok = True
for jk, key, label in (("idle","1_idle","半连接静置"), ("rot90","2_rot90","解析转90°")):
    # ★各自销心对齐（改后销钉跟着方框走了，用同一个中心会把销钉裁到圈外 → 伪影）
    cx, cy = mp[jk]["pin"]
    kx, ky = mc[jk]["pin"]
    ip = Image.open(os.path.join(BASE, mp[jk]["file"]))
    ic = Image.open(os.path.join(BASE, mc[jk]["file"]))
    np_, dp = ink_near(ip, cx, cy)
    nc_, dc = ink_near(ic, kx, ky)
    print("%-12s 销心 改前(%d,%d) 改后(%d,%d)" % (label, cx, cy, kx, ky))
    print("   改前 墨%4d px 最远%.1f (d=%.2f arm=%s)" % (np_, dp, mp[jk]["d"], mp[jk]["arm"]))
    print("   改后 墨%4d px 最远%.1f (d=%.2f arm=%s)" % (nc_, dc, mc[jk]["d"], mc[jk]["arm"]))
    # 判据：臂的特征是「销外 20px 还有墨」。销钉本体半径 7.2px ⇒ 20px 外只可能是臂。
    if dp > 20 and dc <= 20:
        print("   ✓ 销外 20px 的墨消失（改前最远 %.1f → 改后 %.1f）" % (dp, dc))
    elif dp <= 20:
        print("   ~ 改前销外本就无墨（静置时臂只有 2.33px，压在销钉本体上）")
    else:
        print("   !! 改后销外仍有墨"); ok = False
    a = crop(ip, cx, cy); b = crop(ic, kx, ky)
    W2 = a.width*2+14
    out = Image.new("RGB", (W2, a.height+30), (255,255,255))
    out.paste(a,(0,30)); out.paste(b,(a.width+14,30))
    dr = ImageDraw.Draw(out)
    for off,tag in ((0,"PRE  d=%.2f"%mp[jk]["d"]), (a.width+14,"CUR  d=%.2f"%mc[jk]["d"])):
        ox=off+HALF*SCALE; oy=30+HALF*SCALE
        dr.ellipse((ox-20*SCALE,oy-20*SCALE,ox+20*SCALE,oy+20*SCALE),outline=(0,0,255),width=2)
        dr.text((off+8,10), tag, fill=(0,0,0))
    out.save(os.path.join(BASE,"_cmp5_r106h_%s.png"%key))
    print("   -> _cmp5_r106h_%s.png  (左=PRE 右=CUR，蓝圈=销外20px)"%key)

print("R106H_VIS_OK: %s"%ok)
