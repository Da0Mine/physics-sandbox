# -*- coding: utf-8 -*-
"""R88② 追加诊断（4）：各形状的点数随半径怎么变 —— 判定「矢高是否随 R 涨」。

背景：`outlineSides(R)` 只钉住**环**的矢高（N ∝ √R ⇒ 矢高恒定 ≈0.30px）。
若 tub/trough 的点数是**固定**的（不随 R 变），那它们的矢高 = R·(1−cos(π/N)) **∝ R**：
   R=300 → 0.55px（看不见）、R=600 → 1.29px、R=1000 → 2.14px（**看得见的折线**）。
⇒ 这条才是「大尺寸的弧看起来是折线」的真正机理；而 R88 的 R68 修复（改画真弧）
  对它**直接生效**（渲染不再走折线，与点数无关）。

用法： D:/python3.12.1/python.exe _diag_r88k_sides.py [html]
"""
import sys
from _harness import Suite

M = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  var R=cfg.R,cx=700,cy=340;
  var r=shapeOutline(cfg.shape,cx-R,cy-R,cx+R,cy+R);
  var opt={shape:r.shape,rad:r.rad,closed:!(r.shape==='arc'||r.open),notch:r.notch,ell:r.ell,arcs:r.arcs};
  var B=mkBoundary(r.pts,opt);
  if(!B)return {err:'no-body'};
  var N=B.pts.length;
  var rr=(cfg.shape==='ring'||cfg.shape==='circle')?B.rad:(B.arcs&&B.arcs.length?B.arcs[0].r:B.rad);
  return {shape:cfg.shape,ptsN:N,rad:+rr.toFixed(1),
          kinkDeg:+(360/N).toFixed(3),
          sagittaPx:+(rr*(1/Math.cos(Math.PI/N)-1)).toFixed(4),
          sides:(typeof outlineSides==='function')?outlineSides(rr):null};
}"""

def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("基线 = %s" % html)
        print("%-8s %7s %8s %9s %11s %11s" % ("形状", "R", "ptsN", "转角/°", "矢高/px", "outlineSides(R)"))
        for sh in ["ring", "tub", "trough"]:
            for R in [150, 300, 600, 900]:
                pg.goto(s.url); pg.wait_for_timeout(400)
                st = pg.evaluate(M, {"shape": sh, "R": R})
                if st.get("err"):
                    print("  %-7s R=%-4d %s" % (sh, R, st)); continue
                print("  %-7s %7d %7d %8.2f %11.4f %11s"
                      % (sh, R, st["ptsN"], st["kinkDeg"], st["sagittaPx"], st["sides"]))
                sys.stdout.flush()
        print()
        print("读法：ptsN 随 R 涨 ⇒ 矢高恒定（看不见折线）；ptsN 恒定 ⇒ 矢高 ∝ R（大尺寸就是折线）。")

if __name__ == "__main__":
    main()
