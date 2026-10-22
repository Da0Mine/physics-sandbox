# -*- coding: utf-8 -*-
"""_diag_r335_arcvis.py —— 只量不改：判别「肉眼可见的弧」到底有没有真的飞走。

## 为什么必须做这一步
_diag_r334 已确立两件事：
  · 唯一触发因子是 **th ≠ 0**（a1 是否触底无关）：th=0 时位置**一个像素都不动**，
    th=141.73° 时位置指数发散到 1e8 量级；
  · 而**世界椭圆圆心 wc 全程恒定**（560,420）⇒ 至少这一个表示量没动。
这两条同时成立就意味着：发散可能只是「`B.x` 与本地 `lc/lcy` 反向漂移」这种**表示层**现象，
真正被用户看到的几何未必动过。用户原话是「圆弧…最后直接飞出整个屏幕」——
所以必须直接量**渲染与交互真正读的那几个量**，而不是只量 B.x。

## 本支量什么（每一步一次 evaluate 内取全，原子取数）
  1. `bndPts` 得到的**世界多边形** bbox（渲染 traceWPath 与碰撞 bndSegs 的共同来源）
  2. `arcEndWorld(0/1)`（端点手柄 #ark0/#ark1 的定位量）
  3. `#ark0/#ark1` 的 getBoundingClientRect（DOM 真值；FIXED 定位、left/top 由产品写）
  4. `B.mb.position`（Matter 真值）与 `B.mb.bounds`
  5. `B.x/B.y` 与 `e.lcx/lcy`（表示量，用作对照）

判据（只记录 + 一条硬断言）：
  V1 仪器自证：`B.x` 确实发散（|B.x| > 1e6）——否则本支没复现，读数无意义
  V2 可见量是否同步发散：世界 bbox 中心 / 端点手柄 rect 是否也离开视口
"""
import math
import sys
import os

from _harness import Suite

TARGET = os.environ.get("R335_HTML", "index.html")

JS_SETUP = """()=>{
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
    if(B.kind==='W'){if(B.mb&&MW)Matter.Composite.remove(MW.wLayer,B.mb);B.dead=true;}}
  var r=shapeArcPts(560,420,150,150,0,Math.PI/2);
  var B=mkBoundary(r.pts,{shape:'arc',closed:false,ell:r.ell});
  if(!B)return null;
  window.__ARC=B;B.vx=0;B.vy=0;B.om=0;B.fixed=true;B.editLock=true;
  if(B.mb)Matter.Body.setStatic(B.mb,true);
  var th=141.73*Math.PI/180;
  var bc=arcWorldCenter(B);
  B.th=th;if(B.mb)Matter.Body.setAngle(B.mb,th);
  var ac=arcWorldCenter(B);
  B.x+=bc.x-ac.x;B.y+=bc.y-ac.y;
  if(B.mb)Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});
  arcResample(B);
  return 1;
}"""

JS_ONE = """(pt)=>{
  var B=window.__ARC;
  var wcA=arcWorldCenter(B);
  arcSetAngle(B,1,arcParamFromWorldAng(B,snapAngle90(Math.atan2(pt[1]-wcA.y,pt[0]-wcA.x))));
  /* ---- 原子取数：一次 evaluate 内取完全部量 ---- */
  var wp=bndPts(B),n0=1e9,n1=-1e9,m0=1e9,m1=-1e9,bad=0;
  for(var i=0;i<wp.length;i++){
    if(!isFinite(wp[i][0])||!isFinite(wp[i][1])){bad++;continue;}
    if(wp[i][0]<n0)n0=wp[i][0];if(wp[i][0]>n1)n1=wp[i][0];
    if(wp[i][1]<m0)m0=wp[i][1];if(wp[i][1]>m1)m1=wp[i][1];
  }
  var e0=arcEndWorld(B,0), e1=arcEndWorld(B,1);
  var r0=document.getElementById('ark0').getBoundingClientRect();
  var r1=document.getElementById('ark1').getBoundingClientRect();
  var wc=arcWorldCenter(B);
  return {bx:B.x,by:B.y,lcx:B.ell.lcx,lcy:B.ell.lcy,a1:B.ell.a1,
          wcx:wc.x,wcy:wc.y,
          bboxCx:(n0+n1)/2, bboxCy:(m0+m1)/2, bboxW:n1-n0, bboxH:m1-m0, bad:bad,
          e0x:e0.x,e0y:e0.y, e1x:e1.x,e1y:e1.y,
          ark0x:r0.left+r0.width/2, ark0y:r0.top+r0.height/2,
          ark1x:r1.left+r1.width/2, ark1y:r1.top+r1.height/2,
          mbx:B.mb?B.mb.position.x:null, mby:B.mb?B.mb.position.y:null};
}"""


def fin(*v):
    return all(isinstance(x, (int, float)) and x == x and abs(x) < 1e15 for x in v)


def main():
    with Suite(viewport=(1400, 900), html=TARGET) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        if not pg.evaluate(JS_SETUP):
            print("SETUP FAIL")
            return 1
        pg.wait_for_timeout(100)
        r0 = pg.evaluate(JS_ONE, [-9999, -9999])   # 先取一次基准（指针在屏幕外）
        print("=== 基准（指针在屏幕外，等价于无外部驱动）===")
        print("  B=(%.3f,%.3f) lc=(%.3f,%.3f) wc=(%.3f,%.3f) bboxC=(%.2f,%.2f) %.1f×%.1f"
              % (r0["bx"], r0["by"], r0["lcx"], r0["lcy"], r0["wcx"], r0["wcy"],
                 r0["bboxCx"], r0["bboxCy"], r0["bboxW"], r0["bboxH"]))
        wc0 = (r0["wcx"], r0["wcy"])
        px = wc0[0] + math.cos(r0["a1"] + math.radians(141.73)) * 150.0
        py = wc0[1] + math.sin(r0["a1"] + math.radians(141.73)) * 150.0
        print("  指针=(%.2f,%.2f)" % (px, py))

        print("\n  %-4s %14s %14s | %12s %12s | %12s %12s | %12s %12s | %12s %12s"
              % ("k", "B.x", "B.y", "wc.x", "wc.y", "bboxC.x", "bboxC.y",
                 "ark1.x", "ark1.y", "mb.x", "mb.y"))
        vis_far = None
        for k in range(12):
            r = pg.evaluate(JS_ONE, [px, py])
            d = math.hypot(r["wcx"] - wc0[0], r["wcy"] - wc0[1]) if fin(r["wcx"], r["wcy"]) else float('nan')
            tag = ""
            if abs(r["bx"]) > 4200:
                tag = "  ★B.x 发散"
            # 可见量是否也离开视口（>3 视口宽）
            if fin(r["bboxCx"], r["bboxCy"]) and (abs(r["bboxCx"]) > 4200 or abs(r["bboxCy"]) > 2700):
                tag += "  ★可见几何出屏"
                if vis_far is None:
                    vis_far = k
            print("  %-4d %14.3f %14.3f | %12.3f %12.3f | %12.3f %12.3f | %12.3f %12.3f | %12.3f %12.3f%s"
                  % (k, r["bx"], r["by"], r["wcx"], r["wcy"], r["bboxCx"], r["bboxCy"],
                     r["ark1x"], r["ark1y"], r["mbx"] or 0, r["mby"] or 0, tag))

        print("\n=== 摘要 ===")
        print("  V1 B.x 发散                : %s" % (abs(r["bx"]) > 1e6))
        print("  V2 可见几何（世界 bbox 中心）: (%.3f, %.3f)  离开视口=%s"
              % (r["bboxCx"], r["bboxCy"], vis_far is not None))
        print("  V3 端点手柄 rect           : (%.3f, %.3f)" % (r["ark1x"], r["ark1y"]))
        print("  V4 wc 漂移                 : %.4f px"
              % (math.hypot(r["wcx"] - wc0[0], r["wcy"] - wc0[1]) if fin(r["wcx"], r["wcy"]) else -1))
        print("pageerrors:", [x for x in s.pageerrors if 'ResizeObserver' not in x][:3])
        print("R335_DIAG_DONE")
        return 0


if __name__ == "__main__":
    sys.exit(main())