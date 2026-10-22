# -*- coding: utf-8 -*-
"""R85-C 诊断：圆家族的「折线」究竟出在哪一条渲染通道上（先量，不改码）。

用户原话（R84 第 2 条）：
  「还有那个大圆我还是看见有很多折线」

⚠ 这句话有歧义，不许猜。工作目录里**没有**用户截图 ⇒ 只能从「哪条通道会把墨线画成折线」
  这个可测的事实出发，逐形状定位。已知的通道事实（源码 R82/R83/R72-E）：
    · drawBoundaries 里 `if(B.wshape==='circle'&&B.rad)` ⇒ **canvas 真弧** cvx.arc(0,0,rad,…)
      —— 实心圆根本**不经过** traceWPath；
    · 其余形状走 `traceWPath(cvx,B.pts,B.closed,B.arcs,B.ell)`：
        · 带 `ell` 元数据（arc 工具）⇒ c.ellipse(...) 真弧（R72-E 修的正是这条）；
        · 带 `arcs` 元数据（tub/trough，R68）⇒ c.arc(...) 真弧；
        · 两者都没有 ⇒ **逐点 lineTo 折线**（环 ring 就是这一类）。
  ⇒ 判据不是「我以为它走哪条」，而是**数 canvas 调用**：把 traceWPath 收到的 ctx 换成一个
     Proxy，只统计它内部发出的 lineTo / arc / ellipse 次数。这是「画出来的线」的直接证据。

本脚本三组，全部只打印：
  A 通道身份：circle / ring / tub / trough / arc / poly 各造一个（**按产品同一条提交路径**
    mkBoundary 的 opt 字段，见 index.html 8697-8701），报告每「一次绘制」里 lineTo/arc/ellipse
    的次数 ⇒ 谁是折线、谁是真弧。
      · 正对照：poly（矩形）必须 lineTo≈4~5、arc=0；
      · 正对照：circle 必须 traceWPath **调用数 = 0**（走 drawBoundaries 的真弧直通道）。
      · 负对照：ring 若 arc=0 且 lineTo≈N ⇒ 折线坐实。
  B 分面几何：ring 在 R=80/140/200/300/500 下的实际段数 N、每段转角 360/N、弦长、半径偏差
    （就是 R83 用 OUTLINE_PP_MAX=0.30 钉住的那个量）。用来回答「0.30px 的几何判据为什么
    还是被眼睛看出来」——眼睛看的是**每段转角 + 弦长**，不是矢高。
  C 升段数的代价：R=300 的环，把段数从 48 推到 314（改 OUTLINE_PP_MAX / OUTLINE_MAX_SIDES
    这两个全局量，outlineSides 每次调用现读），用 240 次 stepMatter(1000/60) 计时，
    报告 ms/步 与环的 parts 数。用来判断「保持『画出来的线 = 碰撞的线』这条纪律、只把段数
    加密」这条路走不走得通（走不通才轮到「渲染画真弧、碰撞留折线」）。

用法： D:/python3.12.1/python.exe _diag_r85c_facets.py [index.html]
"""
import sys

from _harness import Suite

SHAPES = ["circle", "ring", "tub", "trough", "arc", "poly"]

# ----------------------------------------------------------------------------------
# A/B 组：通道身份 + 分面几何
# ----------------------------------------------------------------------------------
PROBE = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  // ---- 挂钩：只统计 traceWPath **内部**发出的路径命令 ----------------------------------
  if(!window.__inkHooked){
    var orig=window.traceWPath;
    var rec=new Proxy(cvx,{get:function(t,p){
      if(p==='lineTo')return function(){window.__ink.lineTo++;return t.lineTo.apply(t,arguments);};
      if(p==='arc')return function(){window.__ink.arc++;return t.arc.apply(t,arguments);};
      if(p==='ellipse')return function(){window.__ink.ellipse++;return t.ellipse.apply(t,arguments);};
      var v=t[p];
      return (typeof v==='function')?v.bind(t):v;
    }});
    window.traceWPath=function(c,pts,closed,arcs,ell){
      window.__ink.calls++;return orig.call(this,rec,pts,closed,arcs,ell);
    };
    window.__inkHooked=true;
  }
  window.__ink={lineTo:0,arc:0,ellipse:0,calls:0};
  // ---- 按产品同一条路径造体（index.html 8697-8701） ------------------------------------
  var cx=700,cy=430,R=cfg.R;
  var r=shapeOutline(cfg.shape,cx-R,cy-R,cx+R,cy+R);
  var closed=r.shape!=='arc'&&!r.open;
  var opt={shape:r.shape,rad:r.rad,closed:closed,notch:r.notch,ell:r.ell};
  if(cfg.passArcs&&r.arcs)opt.arcs=r.arcs;      // 探针用：显式补 arcs，看通道会不会变
  var B=mkBoundary(r.pts,opt);
  if(!B)return {err:'no-body'};
  Matter.Body.setStatic(B.mb,true);
  window.__B=B;
  var N=B.pts.length,rad=B.rad||R;
  return {shape:cfg.shape,wshape:B.wshape,ptsN:N,closed:!!B.closed,
          hasRad:!!B.rad,hasArcs:!!B.arcs,hasEll:!!B.ell,rad:B.rad||null,
          kinkDeg:360/N,chordPx:2*Math.sin(Math.PI/N)*rad,
          devPx:rad*(1/Math.cos(Math.PI/N)-1),
          outlineSidesAtR:outlineSides(R)};
}"""

READ_INK = r"""()=>{var I=window.__ink,B=window.__B;
  var c=I.calls||1;
  return {calls:I.calls,lineTo:I.lineTo,arc:I.arc,ellipse:I.ellipse,
          lineToPer:I.lineTo/c,arcPer:I.arc/c,ellPer:I.ellipse/c,
          ptsN:B.pts.length,wshape:B.wshape,static:!!B.mb.isStatic};}"""

# ----------------------------------------------------------------------------------
# C 组：升段数的计时代价
# ----------------------------------------------------------------------------------
COST = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  window.OUTLINE_PP_MAX=cfg.pp;
  window.OUTLINE_MAX_SIDES=cfg.maxs;
  var cx=700,cy=430,R=300,ring=null;
  if(!cfg.noRing){
    var r=shapeOutline('ring',cx-R,cy-R,cx+R,cy+R);
    ring=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:true});
    if(!ring)return {err:'no-ring'};
    Matter.Body.setStatic(ring.mb,true);
  }
  // 环内放 cfg.balls 发动态球：W 圆体（与产品同一个 shapeOutline('circle')→mkBoundary 路径）。
  // ⚠ 一发球在环里**静置**时窄相几乎不工作（实测 N=66…315 的 ms/步 全在同一噪声带里、
  //   还不单调）⇒ 那组数据量不出 N 的代价。改成堆 8 发球压在环底内壁上：接触对数量级上去了，
  //   N 若真有代价就该在这里显形。
  var balls=[],nb=cfg.balls||1;
  for(var bi=0;bi<nb;bi++){
    var bx=cx+((bi%3)-1)*70, by=cy-150+Math.floor(bi/3)*50;
    var br=shapeOutline('circle',bx-22,by-22,bx+22,by+22);
    var bb=mkBoundary(br.pts,{shape:'circle',rad:br.rad,closed:true});
    if(!bb)return {err:'no-ball'};
    balls.push(bb);
  }
  // ⚠ 计时口径：**整段一次** performance.now()。逐次调用计时会被浏览器 0.1ms 的时钟量化
  //   吃掉（实测中位数全是 0.0~0.1ms，量不出 48→314 段的差别）。整段 1200 步只量化一次
  //   ⇒ 单步分辨率 0.1ms/1200 ≈ 0.08µs。跑三组取最小（最小 = 最少被 GC/调度打断的那组）。
  var err=null,k,best=null;
  try{
    for(var pass=0;pass<3;pass++){
      var t0=performance.now();
      for(k=0;k<1200;k++)stepMatter(1000/60);
      var el=performance.now()-t0;
      if(best===null||el<best)best=el;
    }
  }catch(e){err=String(e);}
  if(best===null)return {err:'stepMatter threw: '+err};
  return {ringPts:ring?ring.pts.length:0,ringParts:ring?(ring.mb.parts||[]).length:0,
          ballParts:(balls[0].mb.parts||[]).length,balls:balls.length,
          msTotal:best,msPer:best/1200,steps:1200,
          pp:OUTLINE_PP_MAX,maxs:OUTLINE_MAX_SIDES,stepErr:err,
          ballY:balls[0].y};
}"""

# (标签, OUTLINE_PP_MAX, OUTLINE_MAX_SIDES, 无环, 球数)
COST_CASES = [
    ("仅 8 球·无环（成本地板）", 0.30, 256, True, 8),
    ("N=48（PP=0.35 实际给 65 段）", 0.35, 256, False, 8),
    ("N=71（当前出厂 R=300）", 0.30, 256, False, 8),
    ("N=129（PP=0.09）", 0.09, 256, False, 8),
    ("N=180（PP=0.0457）", 0.0457, 256, False, 8),
    ("N=256（撞 MAX 上限）", 0.0226, 256, False, 8),
    ("N=314（弦≈6px，需抬 MAX）", 0.0150, 512, False, 8),
]


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    only = sys.argv[2] if len(sys.argv) > 2 else ""
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 108)
        print("R85-C 圆家族折线诊断  基线 = %s  组 = %s" % (html, only or "ABC"))
        print("=" * 108)

        if only != "cost":
            print("\n【A 组】通道身份（数 canvas 调用；每次绘制的 lineTo / arc / ellipse 次数）")
            print("  %-7s %-8s %5s %7s %7s %9s %8s %8s %8s"
                  % ("形状", "wshape", "ptsN", "dev/px", "转角°", "traceWPath", "lineTo", "arc", "ellipse"))
            for sh in SHAPES:
                pg.goto(s.url)
                pg.wait_for_timeout(500)
                st = pg.evaluate(PROBE, {"shape": sh, "R": 300, "passArcs": False})
                if "err" in st:
                    print("  %-7s 建体失败: %s" % (sh, st))
                    continue
                pg.wait_for_timeout(400)
                q = pg.evaluate(READ_INK)
                print("  %-7s %-8s %5d %7.3f %7.2f %9d %8.2f %8.2f %8.2f"
                      % (sh, q["wshape"], q["ptsN"], st["devPx"], st["kinkDeg"],
                         q["calls"], q["lineToPer"], q["arcPer"], q["ellPer"]))
                sys.stdout.flush()

            print("\n  【A 组·负对照】ring 显式补上 arcs 元数据（产品提交路径**没有**传）")
            pg.goto(s.url)
            pg.wait_for_timeout(500)
            st = pg.evaluate(PROBE, {"shape": "ring", "R": 300, "passArcs": True})
            pg.wait_for_timeout(400)
            q = pg.evaluate(READ_INK)
            print("    ring+arcs: hasArcs=%s → lineTo/次 %.2f  arc/次 %.2f"
                  % (st["hasArcs"], q["lineToPer"], q["arcPer"]))

            print("\n【B 组】ring 的分面几何（出厂 OUTLINE_PP_MAX=0.30 的实际落点）")
            print("  %6s %6s %9s %10s %10s %10s" % ("R/px", "N", "转角/°", "弦长/px", "矢高/px", "墨带宽/px"))
            for R in [80, 140, 200, 300, 500, 1000]:
                pg.goto(s.url)
                pg.wait_for_timeout(450)
                st = pg.evaluate(PROBE, {"shape": "ring", "R": R, "passArcs": False})
                if "err" in st:
                    print("  %6d 失败: %s" % (R, st))
                    continue
                print("  %6d %6d %9.2f %10.2f %10.3f %10.2f"
                      % (R, st["outlineSidesAtR"], st["kinkDeg"], st["chordPx"],
                         st["devPx"], 3.0 * 1.55))
                sys.stdout.flush()

        print("\n【C 组】加密 ring 段数的计时代价（R=300 环 + 环内 8 发球压底，整段 1200 步 ×3 取最小）")
        print("  %-30s %6s %7s %7s %11s %11s" % ("档位", "N", "parts", "球数", "总 ms", "ms/步"))
        for label, pp, maxs, noRing, nb in COST_CASES:
            pg.goto(s.url)
            pg.wait_for_timeout(500)
            st = pg.evaluate(COST, {"pp": pp, "maxs": maxs, "noRing": noRing, "balls": nb})
            if st.get("err"):
                print("  %-30s 失败: %s" % (label, st))
                continue
            print("  %-30s %6d %7d %7d %11.3f %11.6f"
                  % (label, st["ringPts"], st["ringParts"], st["balls"], st["msTotal"], st["msPer"]))
            sys.stdout.flush()

        print("\nPAGEERRORS:", s.pageerrors[:3])
        print("R85C_DIAG_DONE: True")


if __name__ == "__main__":
    main()
