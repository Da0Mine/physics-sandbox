# -*- coding: utf-8 -*-
"""R77 诊断：实验段掉掉的能量去哪了？——先查最省事的一条假设：**转进自转里了**。

物理依据：弹力是作用在**锚点**上的（`springForceOn(h,fx,fy,dt,e0.x,e0.y)`），锚点相对质心有
30px 偏移 ⇒ 有矩 ⇒ 两个方块会自转。而 _diag_r77_sprmin.py 的 E 只记 ½μv_rel² + PE，
**不含转动能**；只要本体转起来，量到的 E 就会「守恒不了」。

本诊断只打印本体姿态/角速度随时间的变化（不改产品、不改夹具）。
跑法：D:/python3.12.1/python.exe _diag_r77_spin.py [index.html]
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
VW, VH = 1400, 900

D = open(os.path.join(HERE, "_diag_r77_sprmin.py"), encoding="utf-8").read()
SETUP = D.split('SETUP = r"""', 1)[1].split('"""', 1)[0]
READ = D.split('READ = r"""', 1)[1].split('"""', 1)[0]

PROBE = r"""()=>{
  var st=window.__d77,A=st.A,B=st.B2;
  return {ph:st.phase,f:st.frames,
    aA:+A.mb.angle.toFixed(4),aB:+B.mb.angle.toFixed(4),
    wA:+A.mb.angularVelocity.toFixed(6),wB:+B.mb.angularVelocity.toFixed(6),
    mA:+A.mb.mass.toFixed(3),mB:+B.mb.mass.toFixed(3),
    iA:+A.mb.inertia.toFixed(1),iB:+B.mb.inertia.toFixed(1),
    airA:A.mb.frictionAir,airB:B.mb.frictionAir,
    muA:A.mb.friction,muB:B.mb.friction,
    sleepA:!!A.mb.isSleeping,sleepB:!!B.mb.isSleeping,
    yA:+A.mb.position.y.toFixed(3),yB:+B.mb.position.y.toFixed(3),
    d:+st.S.cur.toFixed(2)};
}"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        pg.on("pageerror", lambda e: print("PAGEERR", e))
        pg.goto(URL); pg.wait_for_timeout(800)
        st = pg.evaluate(SETUP)
        print("夹具:", {k: st[k] for k in ("anchored", "len", "cur", "minLen", "ks", "damp", "grp")})
        print("\n  帧 | 段 |   d    |  aA      aB     |    wA        wB      | sleep")
        for _ in range(12):
            pg.wait_for_timeout(800)
            q = pg.evaluate(PROBE)
            print("  %3d | %s | %7.2f | %7.4f %7.4f | %9.6f %9.6f | %s%s"
                  % (q["f"], "控" if q["ph"] == 1 else "实", q["d"], q["aA"], q["aB"],
                     q["wA"], q["wB"], "A" if q["sleepA"] else "-", "B" if q["sleepB"] else "-"))
        q = pg.evaluate(PROBE)
        print("\n末态: mass=%.3f/%.3f  inertia=%.1f/%.1f  air=%s/%s  μ=%s/%s  y=%.3f/%.3f"
              % (q["mA"], q["mB"], q["iA"], q["iB"], q["airA"], q["airB"],
                 q["muA"], q["muB"], q["yA"], q["yB"]))
        print("末态角量: aA=%.4f aB=%.4f  wA=%.6f wB=%.6f" % (q["aA"], q["aB"], q["wA"], q["wB"]))
        br.close()


if __name__ == "__main__":
    main()
