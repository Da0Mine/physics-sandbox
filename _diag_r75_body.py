# -*- coding: utf-8 -*-
"""把 tub 碰撞体（Matter body）的真实 parts / vertices / bounds 打出来，
与画出来的 48 点几何对比 —— 判断 fromVertices 分解是否退化。

用法：  python _diag_r75_body.py [index.html]
"""
import sys

from _harness import Suite

JS = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  var o=shapeOutline('tub',380,330,1020,770);
  var h=mkBoundary(o.pts,{shape:'tub',closed:true,arcs:o.arcs});
  if(!h)return {err:'no-host'};
  var mb=h.mb;
  function partInfo(p){
    var v=p.vertices||[];
    var xs=v.map(function(q){return q.x;}),ys=v.map(function(q){return q.y;});
    return {n:v.length,
            x0:Math.round(Math.min.apply(null,xs)),x1:Math.round(Math.max.apply(null,xs)),
            y0:Math.round(Math.min.apply(null,ys)),y1:Math.round(Math.max.apply(null,ys)),
            verts:v.map(function(q){return [Math.round(q.x),Math.round(q.y)];})};
  }
  var parts=(mb.parts||[]).slice(1);      // parts[0] 是父体
  return {
    nParts:parts.length,
    bodyPos:[Math.round(mb.position.x),Math.round(mb.position.y)],
    isStatic:mb.isStatic,
    drawX:Math.round(h.x),drawY:Math.round(h.y),
    drawN:h.pts.length,
    bounds:(function(){var b=mb.bounds;return {x0:Math.round(b.min.x),x1:Math.round(b.max.x),
                                              y0:Math.round(b.min.y),y1:Math.round(b.max.y)};})(),
    parts:parts.map(partInfo).map(function(q){return {n:q.n,x0:q.x0,x1:q.x1,y0:q.y0,y1:q.y1};}),
    // 每个 part 的顶点明细（最多前 6 个 part）
    detail:parts.slice(0,6).map(function(p){return partInfo(p).verts;})
  };
}"""


def main():
    with Suite(html=sys.argv[1] if len(sys.argv) > 1 else "index.html") as s:
        s.page.goto(s.url)
        s.page.wait_for_timeout(900)
        d = s.page.evaluate(JS)
        if "err" in d:
            print("ERR", d["err"]); return
        print("绘制几何: n=%s 于 (x=%s,y=%s)" % (d["drawN"], d["drawX"], d["drawY"]))
        print("碰撞体  : parts=%d  pos=%s  static=%s" % (d["nParts"], d["bodyPos"], d["isStatic"]))
        print("碰撞体 bounds: x %s..%s   y %s..%s" % (d["bounds"]["x0"], d["bounds"]["x1"],
                                                      d["bounds"]["y0"], d["bounds"]["y1"]))
        print("绘制几何范围: x 380..1020   y 330..770")
        print()
        print("parts 包围盒:")
        for i, p in enumerate(d["parts"]):
            print("  #%d n=%-3d x %5d..%-5d  y %5d..%-5d" % (i, p["n"], p["x0"], p["x1"], p["y0"], p["y1"]))
        print()
        for i, v in enumerate(d["detail"]):
            print("  #%d 顶点:" % i)
            for k in range(0, len(v), 6):
                print("      " + " ".join("(%4d,%4d)" % (p[0], p[1]) for p in v[k:k + 6]))


main()
