# -*- coding: utf-8 -*-
"""_diag_r94h_dragpath.py —— 只打印：垂直拖拽过程中逐帧的 B.y 与 grab.axis。

A1/A4 在「拖拽峰值」下 Δy≈-200px（=完全没约束），而静态探问 dragAxisLock 明明返回 (1,0)。
本脚本把鼠标**一步一步**往下走，每步回读 (B.y, grab.axis, grab.lx/ly)，定位约束在哪一步丢失。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("=" * 110)
print("R94h 诊断：垂直拖拽逐帧路径   基线 = %s" % HTML)
print("=" * 110)

SETUP = r"""(cfg)=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE=(cfg.mode||'high');
  if(typeof ensureMatter==='function')ensureMatter();
  if(window.__g0==null)window.__g0=GRAV;
  GRAV=(cfg.grav==null)?window.__g0:cfg.grav;MW.engine.gravity.y=GRAV/1000;
  var hA=45,hB=45,L=250,R=cfg.R,X0=cfg.X0;
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var S=makeSpring(X0,R,X0+L,R);
  var A=box(X0,R+hA+8,hA),B=box(X0+L,R-hB-8,hB);
  springTryAnchor(S);
  if(cfg.aFix){A.fixed=true;Matter.Body.setStatic(A.mb,true);}
  window.__A=A;window.__B=B;window.__S=S;window.__DRAG=B;
  return {err:null,a0:!!S.anc[0],a1:!!S.anc[1]};}"""

SNAP = r"""()=>{var B=window.__B,g=(typeof grab!=='undefined')?grab:null;
  return {by:B.y,bx:B.x,mby:B.mb.position.y,mbx:B.mb.position.x,
          kind:g?g.kind:null,axis:g?g.axis:null,gx:g?g.gx:null,gy:g?g.gy:null,
          lx:g?g.lx:null,ly:g?g.ly:null,ax0:g?g.ax0:null,ay0:g?g.ay0:null};}"""


def main():
    with Suite(viewport=(1500, 1000), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        st = pg.evaluate(SETUP, {"kind": "h", "X0": 420, "R": 702, "aFix": True})
        print("夹具 anc=%s,%s" % (st["a0"], st["a1"]))
        pg.wait_for_timeout(1200)

        g = pg.evaluate(SNAP)
        gx = g["mbx"] - 45
        gy = g["mby"]
        print("按下点 = (%.1f, %.1f)" % (gx, gy))
        pg.mouse.move(gx, gy)
        pg.wait_for_timeout(80)
        pg.mouse.down()
        pg.wait_for_timeout(80)
        print("\n%6s %8s %8s %8s %8s %8s %10s %10s" %
              ("step", "B.y", "mb.y", "axis", "gx", "gy", "ax0", "ay0"))
        for i in range(0, 13, 2):
            pg.mouse.move(gx, gy - i * 16)
            pg.wait_for_timeout(60)
            d = pg.evaluate(SNAP)
            ax = d["axis"]
            print("%6d %8.2f %8.2f %8s %8s %8s %10s %10s" %
                  (i, d["by"], d["mby"], str(ax), str(d["gx"]), str(d["gy"]),
                   str(d["ax0"]), str(d["ay0"])))
        pg.mouse.up()
        pg.wait_for_timeout(400)
        d = pg.evaluate(SNAP)
        print("松手后 400ms: B.y=%.2f mb.y=%.2f" % (d["by"], d["mby"]))

        # ---------------- 判决性实验：强制 axis=(0,1)，再水平移指针 200px ----------------
        print("\n[判决实验] 按下 → 强制 grab.axis=(0,1) → 水平移动 200px")
        pg.mouse.move(gx, gy)
        pg.wait_for_timeout(80)
        pg.mouse.down()
        pg.wait_for_timeout(80)
        f0 = pg.evaluate("()=>{grab.axis={x:0,y:1};return {by:window.__B.y,bx:window.__B.x,axis:grab.axis};}")
        print("   强制后 axis=%s B=(%.2f,%.2f)" % (f0["axis"], f0["bx"], f0["by"]))
        for i in (1, 2, 3, 4):
            pg.mouse.move(gx + i * 50, gy)
            pg.wait_for_timeout(60)
            d = pg.evaluate(SNAP)
            print("   +%3dpx 后 B=(%.2f,%.2f) axis=%s" % (i * 50, d["bx"], d["by"], d["axis"]))
        dec = pg.evaluate(SNAP)
        pg.mouse.up()
        print("   ⇒ 若投影生效：Δx 应 ≈0（位移垂直于 axis）；若 Δx≈200 ⇒ 该分支未被走到")
        print("   实测 Δx=%.2fpx Δy=%.2fpx" % (dec["bx"] - f0["bx"], dec["by"] - f0["by"]))

        print("\n[页内错误] %s" % (s.pageerrors or "无"))
    print("=" * 110)


if __name__ == "__main__":
    main()
