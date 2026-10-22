# -*- coding: utf-8 -*-
"""临时诊断（不入册）：`hostClosestPoint(W, px, py)` 到底返回哪一侧的落点。

背景：录屏 + 复现探针都指向「弹簧端点被瞬移到宿主的**远侧**表面」⇒ 长度突变 ⇒ 猛冲。
实测（_tmp_probe_spring_attach.py）：吸附时 W1 在 (580.74,573.67)、端点 (616.4,580.4)，
  · 端点相对中心 = (+35.66, +6.73)，到**右**边 4.09px、到**左**边 75.41px
  · 最近边应当是**右边** ⇒ ox1 应为 +39.75
  · 但产品记下的是 ox1 = **-39.75**（左边）
本脚本用产品口径逐边算距离，直接看 `hostClosestPoint` 选哪条边。
"""
import sys

from _harness import Suite

FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  PHYS_MODE='uni';
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  var W=mkBoundary([[cfg.x-39.75,cfg.y-25],[cfg.x+39.75,cfg.y-25],
                    [cfg.x+39.75,cfg.y+25],[cfg.x-39.75,cfg.y+25]],{shape:'poly',closed:true});
  if(!W)return {err:'no-W'};
  window.__W1=W;window.__W=W;
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  return {ok:true,w:[W.x,W.y],hw:W.hw,hh:W.hh,pts:W.pts,oxoy:[W.ox,W.oy]};
}"""

ASK = r"""(cfg)=>{
  var W=window.__W1;if(!W)return {err:'no-W'};
  var q=hostClosestPoint(W,cfg.px,cfg.py);
  var d=distToHost(W,cfg.px,cfg.py);
  var c=Math.cos(W.th||0),s=Math.sin(W.th||0),edges=[];
  for(var i=0;i<W.pts.length;i++){
    var a=W.pts[i],b=W.pts[(i+1)%W.pts.length];
    var ax=W.x+a[0]*c-a[1]*s, ay=W.y+a[0]*s+a[1]*c;
    var bx=W.x+b[0]*c-b[1]*s, by=W.y+b[0]*s+b[1]*c;
    var qq=segClosest(ax,ay,bx,by,cfg.px,cfg.py);
    edges.push({i:i,d:+Math.hypot(cfg.px-qq.x,cfg.py-qq.y).toFixed(2),
                q:[+qq.x.toFixed(2),+qq.y.toFixed(2)],
                seg:[[+ax.toFixed(1),+ay.toFixed(1)],[+bx.toFixed(1),+by.toFixed(1)]]});
  }
  // 本地坐标（th≈0 时 lx=px-W.x）
  var lx=(cfg.px-W.x)*c+(cfg.py-W.y)*s, ly=-(cfg.px-W.x)*s+(cfg.py-W.y)*c;
  return {w:[+W.x.toFixed(2),+W.y.toFixed(2)],th:+(W.th||0).toFixed(4),
          local:[+lx.toFixed(2),+ly.toFixed(2)],hw:W.hw,hh:W.hh,
          q:q?[+q.x.toFixed(2),+q.y.toFixed(2)]:null, dist:+d.toFixed(2), edges:edges};
}"""


def main():
    htmls = sys.argv[1:] if len(sys.argv) > 1 else ["index.html"]
    cases = [
        ("① 端点在**内**、离右边 4.09px（录屏吸附瞬间）", 580.74, 573.67, 616.4, 580.4),
        ("② 端点在**外**、距右边 6px", 580.74, 573.67, 626.5, 573.67),
        ("③ 端点在**正中心**", 580.74, 573.67, 580.74, 573.67),
        ("④ 端点在**外**、距上边 5px", 580.74, 573.67, 580.74, 543.7),
        ("⑤ 端点在内、离下边 6px", 580.74, 573.67, 580.74, 592.7),
    ]
    print("=" * 112)
    print("hostClosestPoint / distToHost 落点诊断（矩形 hw=39.75 hh=25）")
    print("=" * 112)
    for html in htmls:
        with Suite(html=html, viewport=(1432, 751)) as s:
            pg = s.page
            print("-" * 112)
            print("目标：%s" % html)
            print("-" * 112)
            pg.goto(s.url)
            pg.wait_for_timeout(700)
            r = pg.evaluate(FIX, {"x": 580.74, "y": 573.67})
            if r.get("err"):
                print("   夹具失败 %s" % r["err"])
                continue
            print("   W=(%.2f,%.2f) hw=%s hh=%s pts=%s oxoy=%s"
                  % (r["w"][0], r["w"][1], r["hw"], r["hh"], r["pts"], r["oxoy"]))
            for name, wx, wy, px, py in cases:
                a = pg.evaluate(ASK, {"px": px, "py": py})
                if a.get("err"):
                    print("   %s  ERR %s" % (name, a["err"]))
                    continue
                # 期望：取 edges 里 d 最小的那条
                best = min(a["edges"], key=lambda e: e["d"])
                ok = a["q"] and abs(a["q"][0] - best["q"][0]) < 0.01 and abs(a["q"][1] - best["q"][1]) < 0.01
                print("   %s" % name)
                print("      端点 (%g,%g)  本地=(%s,%s)  最近边=#%d(d=%.2f)  hostClosestPoint=%s  distToHost=%.2f  ⇒ %s"
                      % (px, py, a["local"][0], a["local"][1], best["i"], best["d"], a["q"], a["dist"],
                         "OK" if ok else "★★★ 选了别的边"))
                print("      各边距离: %s"
                      % "  ".join("#%d d=%.2f q=(%g,%g)" % (e["i"], e["d"], e["q"][0], e["q"][1])
                                  for e in a["edges"]))
    print("=" * 112)


if __name__ == "__main__":
    main()
