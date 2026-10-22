# -*- coding: utf-8 -*-
"""诊断（不入册）：R143-l ④ 的**红色直角标记** —— 目视 + 像素判据。

两态各截一张：
  A 未吸附（角 ~60°，`_tri90=null`）  ⇒ 红色像素应为 **0**
  B 吸附中（角被吸到 90.000，按住不放）⇒ 红色像素应 **> 0**，且标记落在那个角上
"""
import math
import os
import sys

from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))
VW, VH = 1400, 900

SAME = open("_diag_r143l_trisnap.py", encoding="utf-8").read()
SETUP = SAME.split('SETUP = r"""', 1)[1].split('"""', 1)[0]


def redpix(pg):
    return pg.evaluate(r"""()=>{
      var c=document.getElementById('cv'),g=c.getContext('2d');
      var W=c.width,H=c.height,d=g.getImageData(0,0,W,H).data,n=0;
      for(var i=0;i<d.length;i+=4){
        var r=d[i],gg=d[i+1],b=d[i+2],a=d[i+3];
        if(a>200&&r>120&&r<230&&gg<110&&b<110&&(r-gg)>60&&(r-b)>60)n++;
      }
      return n;
    }""")


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url); pg.wait_for_timeout(800)
        st = pg.evaluate(SETUP)
        h = st["handles"]
        v1, v2 = h[1], h[2]
        mx, my = (v1[0] + v2[0]) / 2, (v1[1] + v2[1]) / 2
        hx, hy = h[0]
        ux, uy = hx - mx, hy - my
        L = math.hypot(ux, uy) or 1
        ux, uy = ux / L, uy / L
        pg.mouse.move(hx, hy); pg.wait_for_timeout(50)
        pg.mouse.down()
        # A：走到角 ~60°（离 90 还远）—— 顶点 0 到对边中点距离 134 → 60° 大约在 26px 处
        for k in range(1, 5):
            pg.mouse.move(hx - ux * (6 * k), hy - uy * (6 * k)); pg.wait_for_timeout(20)
        aA = pg.evaluate("()=>wTriAngles(window.__T)[0]")
        pg.screenshot(path=os.path.join(OUT, "_shot_r143l_tri_nosnap.png"))
        nA = redpix(pg)
        # B：继续拖到吸附（角 90°）
        for k in range(1, 26):
            pg.mouse.move(hx - ux * (24 + 4 * k), hy - uy * (24 + 4 * k)); pg.wait_for_timeout(16)
            if pg.evaluate("()=>window.__T._tri90!=null"):
                break
        aB = pg.evaluate("()=>wTriAngles(window.__T)[0]")
        tri90 = pg.evaluate("()=>window.__T._tri90")
        pg.screenshot(path=os.path.join(OUT, "_shot_r143l_tri_snap.png"))
        nB = redpix(pg)
        pg.mouse.up()
        print("A 未吸附：角0=%.3f°  红像素=%d  → _shot_r143l_tri_nosnap.png" % (aA, nA))
        print("B 吸附中：角0=%.3f°  _tri90=%s  红像素=%d  → _shot_r143l_tri_snap.png"
              % (aB, tri90, nB))
        print("判别：A 红像素应为 0，B 应 > 0  ⇒ %s"
              % ("OK" if (nA == 0 and nB > 0) else "不符合"))
        print("页内异常：", s.pageerrors[:3])
        print("R143L_TRISNAPSHOT: True")


if __name__ == "__main__":
    main()
