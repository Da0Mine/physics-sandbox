# -*- coding: utf-8 -*-
"""确认 mkBoundary 的「不生于地面线以下」规则是否抬动了 tub，以及抬了多少。

用法：  python _diag_r75_ground.py [index.html]
"""
import sys

from _harness import Suite

JS = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  function probe(a,b,c,d){
    wipe();
    var o=shapeOutline('tub',a,b,c,d);
    var h=mkBoundary(o.pts,{shape:'tub',closed:true,arcs:o.arcs});
    if(!h)return {err:'null'};
    // bndPts = 真实世界点（mkBoundary 之后）
    var wp=bndPts(h);
    var xs=wp.map(function(q){return q[0];}),ys=wp.map(function(q){return q[1];});
    // 槽底：x 在 中位附近 ±220 的点里的最大 y（避开外框底边角点）
    var xc=(Math.min.apply(null,xs)+Math.max.apply(null,xs))/2, fy=-1e9, fx=0;
    for(var k=0;k<wp.length;k++)
      if(Math.abs(wp[k][0]-xc)<220&&wp[k][1]>fy){fy=wp[k][1];fx=wp[k][0];}
    return {x:Math.round(h.x),y:Math.round(h.y),
            worldX0:Math.round(Math.min.apply(null,xs)),worldX1:Math.round(Math.max.apply(null,xs)),
            worldY0:Math.round(Math.min.apply(null,ys)),worldY1:Math.round(Math.max.apply(null,ys)),
            floorX:Math.round(fx),floorY:Math.round(fy)};
  }
  var out={groundY:(typeof groundY!=='undefined')?groundY:null};
  out.gA=probe(380,330,1020,770);     // 原样（底边 770）
  out.gB=probe(380,300,1020,700);     // 整体抬高 70
  out.gC=probe(380,200,1020,600);     // 再抬高
  return out;
}"""


def main():
    with Suite(html=sys.argv[1] if len(sys.argv) > 1 else "index.html") as s:
        s.page.goto(s.url)
        s.page.wait_for_timeout(900)
        d = s.page.evaluate(JS)
        print("groundY =", d["groundY"])
        for k, lbl in (("gA", "tub(380,330,1020,770) 底边770"),
                       ("gB", "tub(380,300,1020,700) 底边700"),
                       ("gC", "tub(380,200,1020,600) 底边600")):
            r = d[k]
            print("  %s" % lbl)
            print("     B=(%s,%s)  实际世界范围 x %s..%s  y %s..%s  槽底=(%s,%s)"
                  % (r["x"], r["y"], r["worldX0"], r["worldX1"], r["worldY0"], r["worldY1"],
                     r["floorX"], r["floorY"]))


main()
