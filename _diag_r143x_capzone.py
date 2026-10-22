# -*- coding: utf-8 -*-
"""_diag_r143x_capzone.py —— 自由端周围「哪里会被隔空推开」的实测地图。

用户截图 + 录屏（`rec_2026-10-18-05-05-03.json`）说：弹簧与物体**斜着**连接时，
「隔着一段距离就推开」。要对齐判据，得先知道**旧版到底在哪个几何上推**。

做法：一根两端自由的水平弹簧 (600,300)-(800,300)，自由端 e1=(800,300)。
把方块（60×60）摆到 e1 周围的一张网格上，**每个点都放开物理 0.35s**（GRAV=0），
量它沿 x 的位移。位移大的格子 = 「隔空推开区」。
另扫一组**斜着**的弹簧（e1 在 (800,300) 但 e0 在 (650,200)）复验方向依赖性。
运行：`python _diag_r143x_capzone.py [html]`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""([gx, gy, probe]) => {
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof freeL!=='undefined'&&freeL)freeL.length=0;
  GRAV=0;TIME_SCALE=1;PHYS_MODE='uni';
  var S=makeSpring(600,300,800,300);
  var BOX=mkBoundary([[gx-30,gy-30],[gx+30,gy-30],[gx+30,gy+30],[gx-30,gy+30]],
                     {shape:'poly',closed:true});
  window.__Z={S:S,BOX:BOX,x0:BOX.x};
  try{springMirror(S);}catch(e){}
  return {ok:true, bx:BOX.x, by:BOX.y, e1:[S.e1.x,S.e1.y], cap:(S._capCmp||0)};
}"""

READ = r"""()=>{
  var Z=window.__Z;
  return {dx:+(Z.BOX.x-Z.x0).toFixed(2), cap:(Z.S._capCmp||0)};
}"""


def main():
    with Suite(html=HTML, viewport=(1432, 751)) as s:
        pg = s.page
        print("=" * 92)
        print(" 自由端「隔空推开」地图（dx = 0.35s 后沿 x 的位移）｜ 产品=%s" % HTML)
        print("=" * 92)
        pg.goto(s.url)
        pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
        pg.wait_for_timeout(300)
        worst = (0, None)
        print("  纵向偏移 ↓ ／ 横向(向外) 偏移 →")
        offs = [0, 4, 8, 12, 20, 30, 40, 55]
        head = "        " + "".join("%8s" % ("x+%d" % o) for o in offs)
        print(head)
        for oy in (-60, -40, -20, -10, 0, 10, 20, 40, 60):
            row = "  y%+4d " % oy
            for ox in offs:
                pg.evaluate(SETUP, [800 + ox, 300 + oy, True])
                pg.wait_for_timeout(350)
                r = pg.evaluate(READ)
                row += "%8.2f" % r["dx"]
                if abs(r["dx"]) > abs(worst[0]):
                    worst = (r["dx"], (ox, oy, r["cap"]))
            print(row)
        print("  ★最大位移 %+.2f px 出现在 (向外+%d, 纵向%+d) cap=%s" % (
            worst[0], worst[1][0], worst[1][1], worst[1][2]) if worst[1] else "  （无）")
        print("  页内错误：%s" % s.pageerrors[:3])
        print("R143X_CAPZONE_DIAG_DONE: True")


if __name__ == "__main__":
    main()
