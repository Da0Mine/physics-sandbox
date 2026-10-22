# -*- coding: utf-8 -*-
"""R88② 追加诊断：**从渲染出来的像素**量「这个形状看起来圆不圆」。

动机（一次自我纠错）：R88 把环的墨线从「71 段 lineTo」改成真弧，命令级证据完全成立；
但 1:1 与 6× 的截图**肉眼看不出差别** —— 因为环的矢高被 `OUTLINE_PP_MAX` 钉在 0.30px（亚像素）。
若断言「用户看到的很多折线 = 环的折线」，**证据不足**。
⇒ 换一个不依赖推理的刻度：**直接量画面上那圈墨迹的外缘半径沿角度的起伏**。
   · 真圆：外缘半径 = 常数 ⇒ 起伏 ≈ 抗锯齿量级（< 1px）
   · N 边形：外缘半径随角度以 N 为周期起伏，**峰峰值 ≈ 矢高**
     （更严格地说：外缘起伏 = 弦心距起伏 = 矢高，因为外缘 = 折线 + 常数半宽）

用法：
  D:/python3.12.1/python.exe _diag_r88h_radial.py <html> [R]
对每种候选形状输出一行：ptsN / 转角 / 弦长 / 理论矢高 / **实测量得的外缘起伏**。
"""
import math
import sys

from PIL import Image

from _harness import Suite

MAKE = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  var cx=700,cy=340,R=cfg.R;
  var r=shapeOutline(cfg.shape,cx-R,cy-R,cx+R,cy+R);
  var opt={shape:r.shape,rad:r.rad,closed:!(r.shape==='arc'||r.open),notch:r.notch,ell:r.ell,arcs:r.arcs};
  var B=mkBoundary(r.pts,opt);
  if(!B)return {err:'no-body'};
  Matter.Body.setStatic(B.mb,true);
  window.__B=B;
  var N=B.pts.length;
  var ic=null;
  if(cfg.shape==='ring'||cfg.shape==='circle')ic={x:B.x,y:B.y,r:B.rad};
  else if(B.arcs&&B.arcs.length)ic={x:B.x+B.arcs[0].lcx,y:B.y+B.arcs[0].lcy,r:B.arcs[0].r};
  return {shape:cfg.shape,wshape:B.wshape,ptsN:N,rad:B.rad,ideal:ic,
          kinkDeg:+(360/N).toFixed(3),
          chordPx:+(2*Math.sin(Math.PI/N)*((ic?ic.r:B.rad)||R)).toFixed(3),
          sagittaPx:+( ((ic?ic.r:B.rad)||R)*(1/Math.cos(Math.PI/N)-1) ).toFixed(4),
          hasArcs:!!(B.arcs&&B.arcs.length),hasEll:!!(B.ell&&B.ell.length)};
}"""

RECT = r"""()=>{var c=document.querySelector('canvas');var r=c.getBoundingClientRect();
  return {x:r.x,y:r.y,w:r.width,h:r.height,cw:c.width,ch:c.height};}"""


def outer_wobble(png, R, center=None, nbins=720, iters=6):
    """墨线的**非圆度**：中线半径沿角度的峰峰（px）。

    仪器三次翻车史（都记下来）：
      ① 环带取 ±20px ⇒ 地面线（y≈721）整条落进来，五个形状的起伏全被污染成 ~30px
         ⇒ 收紧到 ±8，并把形状抬高到 cy=340 让地面落在环带外。
      ② 圆心用「名义中心」量手绘笔画 ⇒ 前末采样不对称 + 起收笔墨团把圆心的偏移量 2δ 全算成起伏
         （实测 15.4px，而该 N 的理论矢高只有 0.40px）。
      ③ 换 Kasa 最小二乘拟合圆心 ⇒ 在这组点上病态，给出 R/2 的假解（拟合半径 150.29）。
      ⇒ 正解 = **一阶谐波迭代消偏心**：把偏心写成 r(θ) ≈ r̄ + dx·cosθ + dy·sinθ，
        对 (dx,dy) 做二元线性回归，迭代几轮到收敛。它**只吃掉一阶谐波**（= 圆心偏），
        剩下的高次谐波才是真正的折线起伏。这是量「圆不圆」的标准做法。
    """
    im = Image.open(png).convert("L")
    px = im.load()
    W, H = im.size
    nx, ny = W / 2.0 - 0.5, H / 2.0 - 0.5        # 裁图中心（名义形状中心）
    pts = []
    for y in range(H):
        for x in range(W):
            if px[x, y] < 128:
                if R - 8 <= math.hypot(x - nx, y - ny) <= R + 8:
                    pts.append((x, y))
    if len(pts) < 8:
        return None
    cx, cy = center if center else (nx, ny)
    dx0 = dy0 = 0.0
    for _ in range(iters):
        sr = [0.0] * nbins
        cn = [0] * nbins
        for (x, y) in pts:
            a = math.atan2(y - cy, x - cx)
            k = int((a + math.pi) / (2 * math.pi) * nbins) % nbins
            sr[k] += math.hypot(x - cx, y - cy)
            cn[k] += 1
        ks = [k for k in range(nbins) if cn[k] > 0]
        if len(ks) < 16:
            return None
        rbar = sum(sr[k] / cn[k] for k in ks) / len(ks)
        # 最小二乘解 [Σc² Σcs; Σcs Σs²]·[dx dy]ᵀ = [Σ(r−r̄)c, Σ(r−r̄)s]ᵀ
        Sc2 = Scs = Ss2 = 0.0
        bc = bs = 0.0
        for k in ks:
            a = (k + 0.5) / nbins * 2 * math.pi - math.pi
            c, si = math.cos(a), math.sin(a)
            d = sr[k] / cn[k] - rbar
            Sc2 += c * c; Scs += c * si; Ss2 += si * si
            bc += d * c; bs += d * si
        det = Sc2 * Ss2 - Scs * Scs
        if abs(det) < 1e-9:
            break
        dx = (bc * Ss2 - bs * Scs) / det
        dy = (bs * Sc2 - bc * Scs) / det
        cx += dx; cy += dy
        dx0 += dx; dy0 += dy
        if math.hypot(dx, dy) < 0.02:
            break
    # 收敛后取每格的中线（(外缘+内缘)/2）半径，峰峰 = 非圆度
    lo = [1e9] * nbins
    hi = [-1e9] * nbins
    for (x, y) in pts:
        a = math.atan2(y - cy, x - cx)
        k = int((a + math.pi) / (2 * math.pi) * nbins) % nbins
        r = math.hypot(x - cx, y - cy)
        if r < lo[k]:
            lo[k] = r
        if r > hi[k]:
            hi[k] = r
    mid = [(lo[k] + hi[k]) / 2.0 for k in range(nbins) if hi[k] > -1e8]
    if len(mid) < 16:
        return None
    return (min(mid), max(mid), max(mid) - min(mid),
            sum(mid) / len(mid), dx0, dy0, len(mid),
            sum(hi[k] - lo[k] for k in range(nbins) if hi[k] > -1e8) / len(mid))


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    R = float(sys.argv[2]) if len(sys.argv) > 2 else 300.0
    shapes = ["circle", "ring", "tub", "trough"]
    rows = []
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        for sh in shapes:
            pg.goto(s.url)
            pg.wait_for_timeout(500)
            st = pg.evaluate(MAKE, {"shape": sh, "R": R})
            if st.get("err"):
                print("  %-7s 造体失败 %s" % (sh, st))
                continue
            pg.wait_for_timeout(450)
            rect = pg.evaluate(RECT)
            sc = rect["w"] / rect["cw"]
            half = (R + 30) * sc
            cx, cy = rect["x"] + 700 * sc, rect["y"] + 340 * sc
            png = "_radial_%s.png" % sh
            pg.screenshot(path=png, clip={"x": cx - half, "y": cy - half,
                                          "width": half * 2, "height": half * 2})
            ic = st.get("ideal")
            if ic:
                cen = (ic["x"] - (cx - half), ic["y"] - (cy - half))
                Rq = ic["r"]
            else:
                cen, Rq = (half, half), R
            w = outer_wobble(png, Rq, center=cen)
            rows.append((sh, st, w))

    print()
    print("基线 = %s   R = %.0f" % (html, R))
    print("说明：非圆度 = **中线半径沿角度（720 格）的峰峰**；圆心偏（一阶谐波）已用迭代消掉。")
    print("%-8s %6s %8s %9s %11s   %s" %
          ("形状", "ptsN", "转角/°", "弦长/px", "理论矢高/px", "★ 实测外缘起伏/px（渲染像素）"))
    for sh, st, w in rows:
        if w is None:
            print("  %-7s 量测失败" % sh)
            continue
        lo, hi, pp, rmean, dx, dy, nb, rw = w
        print("  %-7s %6d %8.3f %9.2f %11.4f   **%.3f**  (中线半径 %.2f，消去圆心偏 (%.2f,%.2f)，线宽 %.2f，%d 格有墨)"
              % (sh, st["ptsN"], st["kinkDeg"], st["chordPx"], st["sagittaPx"], pp, rmean, dx, dy, rw, nb))
    print()
    print("读法：真弧的非圆度只来自抗锯齿（噪声底见下）；N 边形 ≈ 矢高 + 噪声底。")
    print("      若起伏 − 0.908 明显 > 1px ⇒ 那一圈墨线在画面上确实是折线。")


if __name__ == "__main__":
    main()
