# -*- coding: utf-8 -*-
"""R88② 追加诊断（5）：**修正**上一支脚本的公式错误 —— 弧的矢高必须按「弧的实际扫描角 ÷ 弧段数」算。

自我纠错（`_diag_r88k_sides.py` 的错）：那支把 N = 体的**总点数**代进「整圆」的矢高公式
`r(1−cos(π/N))`，得出「全凹槽 R=900 矢高 8.13px」。**错**：凹槽的弧只扫 90°（滑梯）/ 180°（浴缸），
其余点在与圆弧无关的直壁上。正解 = 弧段的**每段转角** φ = 扫描角 / 弧段数，矢高 = r(1−cos(φ/2))。

用法： D:/python3.12.1/python.exe _diag_r88n_arcspan.py [html]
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
  var N=B.pts.length,out=[];
  if(cfg.shape==='ring'||cfg.shape==='circle'){
    var ph=(2*Math.PI)/N;
    out.push({r:B.rad,arcN:N,spanDeg:360,kinkDeg:360/N,
              chord:+(2*B.rad*Math.sin(ph/2)).toFixed(2),
              sag:+(B.rad*(1-Math.cos(ph/2))).toFixed(4)});
  }else if(B.arcs&&B.arcs.length){
    for(var j=0;j<B.arcs.length;j++){
      var A=B.arcs[j],nseg=A.i1-A.i0;
      // 扫描角：由弧的两端点相对圆心的极角差求得（元数据只给 i0/i1 与圆心/半径）
      var p0=B.pts[A.i0],p1=B.pts[A.i1];
      var a0=Math.atan2(p0[1]-A.lcy,p0[0]-A.lcx),a1=Math.atan2(p1[1]-A.lcy,p1[0]-A.lcx);
      var da=a1-a0;while(da<=-Math.PI)da+=2*Math.PI;while(da>Math.PI)da-=2*Math.PI;
      var span=Math.abs(da)*180/Math.PI;
      var kink=span/nseg, phi=kink*Math.PI/180;
      out.push({r:A.r,arcN:nseg,spanDeg:+span.toFixed(1),kinkDeg:+kink.toFixed(2),
                chord:+ (2*A.r*Math.sin(phi/2)).toFixed(2),
                sag:+(A.r*(1-Math.cos(phi/2))).toFixed(4)});
    }
  }
  return {shape:cfg.shape,ptsN:N,arcs:out,hasArcs:!!(B.arcs&&B.arcs.length)};
}"""

def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("基线 = %s" % html)
        for sh in ["circle", "ring", "trough", "tub"]:
            print("── %s" % sh)
            for R in [150, 300, 600]:
                pg.goto(s.url); pg.wait_for_timeout(400)
                st = pg.evaluate(M, {"shape": sh, "R": R})
                if st.get("err"):
                    print("   R=%-4d %s" % (R, st)); continue
                if not st["arcs"]:
                    print("   R=%-4d ptsN=%d  **无 arcs 元数据 ⇒ 渲染只能是折线**" % (R, st["ptsN"]))
                    continue
                for a in st["arcs"]:
                    print("   R=%-4d ptsN=%-4d 弧: r=%7.1f 段数=%3d 扫描=%6.1f° 每段=%5.2f° "
                          "弦长=%7.2f 矢高=%.4fpx"
                          % (R, st["ptsN"], a["r"], a["arcN"], a["spanDeg"], a["kinkDeg"],
                             a["chord"], a["sag"]))
                sys.stdout.flush()
        print()
        print("读法：矢高 < 0.5px ⇒ 亚像素，肉眼不是折线；> 1.5px 才谈得上看得见。")

if __name__ == "__main__":
    main()
