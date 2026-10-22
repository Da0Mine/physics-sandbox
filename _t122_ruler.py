# -*- coding: utf-8 -*-
"""_t122_ruler.py —— 临时：把 Matter 惯量这把尺子的每一个中间量打出来（只量不判）"""
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A

JS = r"""()=>{
  var b=Matter.Bodies.rectangle(200,200,120,80,{});
  var vs=b.vertices.map(function(v){return [+v.x.toFixed(3),+v.y.toFixed(3)];});
  var c=Matter.Vertices.centre(b.vertices);
  var vs2=b.vertices.map(function(v){return {x:v.x-c.x,y:v.y-c.y};});
  var out={
    n:b.vertices.length, vs:vs,
    centre:[+c.x.toFixed(3),+c.y.toFixed(3)],
    pos:[+b.position.x.toFixed(3),+b.position.y.toFixed(3)],
    m:+(+b.mass).toFixed(6),
    I:+(+b.inertia).toFixed(3),
    iscale:(Matter.Body&&Matter.Body._inertiaScale!=null)?Matter.Body._inertiaScale:null,
    area:+(+Matter.Vertices.area(b.vertices)).toFixed(3),
    Iv_raw:+(+Matter.Vertices.inertia(b.vertices,b.mass)).toFixed(3),
    Iv_cm:+(+Matter.Vertices.inertia(vs2,b.mass)).toFixed(3),
    analytic:+(b.mass*(120*120+80*80)/12).toFixed(3)
  };
  return out;
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    import os
    A.HTML = os.path.abspath(html)
    A.URL = "file:///" + A.HTML.replace("\\", "/")
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        pg.goto(A.URL)
        pg.wait_for_timeout(900)
        r = pg.evaluate(JS)
        br.close()
    for k in ("n", "pos", "centre", "m", "I", "iscale", "area",
              "Iv_raw", "Iv_cm", "analytic"):
        print("  %-9s = %s" % (k, r[k]))
    print("  vertices  = %s" % r["vs"])
    print("  比值 I/analytic      = %.6f  ★期望 4.0" % (r["I"] / r["analytic"]))
    print("  比值 Iv_raw/analytic = %.6f" % (r["Iv_raw"] / r["analytic"]))
    print("  比值 Iv_cm/analytic  = %.6f  ★这才是「纯几何物理值」的正确读法" % (r["Iv_cm"] / r["analytic"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
