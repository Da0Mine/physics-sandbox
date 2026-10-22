# -*- coding: utf-8 -*-
"""_tmp_e2_diag.py —— E② 夹具诊断（用完即弃）：为什么 host=方块 没锚上？"""
import os
import sys
import json
from playwright.sync_api import sync_playwright

VW, VH = 1400, 900

JS = r"""(arg)=>{
  clearAll(); GRAV=0; if(typeof ensureMatter==='function')ensureMatter();
  var o=shapeOutline('rect',370,270,430,330);
  var H=mkBoundary(o.pts,{shape:'rect',closed:true});
  var S=makeSpring(400,300,400,470); S.len=170; S.anc=[null,null];
  refreshSpringGeom(S);
  var e=S.e0;
  var out={};
  out.kind=H.kind; out.hw=H.hw; out.hh=H.hh; out.x=H.x; out.y=H.y;
  out.inBodies = bodies.indexOf(H)>=0;
  out.inBodies2 = bodies.indexOf(S)>=0;
  out.e0=[+e.x.toFixed(2),+e.y.toFixed(2)];
  out.dist=+distToHost(H,e.x,e.y).toFixed(3);
  out.nBodies=bodies.length;
  out.bKinds=bodies.map(function(b){return b.kind||'?';}).join(',');
  springTryAnchor(S);
  out.anc0=!!S.anc[0]; out.anc1=!!S.anc[1];
  return out;
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        pg.on("pageerror", lambda e: print("PAGEERR", e))
        pg.goto("file:///" + os.path.abspath(html).replace("\\", "/"))
        pg.wait_for_timeout(900)
        print(json.dumps(pg.evaluate(JS, {}), ensure_ascii=False, indent=1))
        br.close()


if __name__ == "__main__":
    main()
