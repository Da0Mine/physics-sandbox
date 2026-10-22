# -*- coding: utf-8 -*-
"""R88② 诊断：圆环的墨线到底被画成「一条真圆弧」还是「一圈折线」（改码后验证）。

为什么不能沿用 R85-C 的仪器：那支只 Proxy 了**传给 traceWPath 的 ctx**，于是它只能证明
「traceWPath 没被调用」—— 对「环现在走 drawBoundaries 的直通道」这件事，它给出的 0/0/0/0
与「环根本没被画」逐位同形，**证明不了任何事情**。本轮把 Proxy 挂到
`CanvasRenderingContext2D.prototype` 上：`cvx` 是它的实例，于是**任何**路径命令
（无论来自 drawBoundaries 的直通道还是 traceWPath 内部）都会被记下来。
再把「复位日志 → 调一次产品 drawBoundaries() → 读日志」压进**同一次 evaluate**（JS 单线程，
rAF 无法插进来），得到的就是这一帧、这一个体的**唯一**路径。

判据（全部是「命令级」的直接证据，不做任何推断）：
  A 组 · 正对照
    · poly（矩形）: lineTo ≥ 3, arc = 0          —— 折线通道活着
    · circle      : arc = 1 且 arc 半径 == B.rad —— 直通道活着
  A 组 · 被测量
    · ring        : arc = 1 且 arc 半径 == B.rad，lineTo = 0
                    （改码前实测：arc = 0、lineTo = 71，即 R=300 的 71 段折线）
  B 组 · 负对照（守卫是承重的，不是摆设）
    · 把环的 B.pts 单轴拉伸 6% ⇒ ringIsTrueCircle 必须返回 false，且 drawBoundaries 必须
      退回 lineTo×N —— 若这一条不成立，说明「万一是真圆」这个守卫没有约束力。
  C 组 · arcs 元数据自证（R68 死代码修复的安全性）
    · tub/trough：弧段上的采样点必须**逐点**落在元数据给的圆上（max|d−r| < 0.01px），
      且弧的端点 == 多边形的 i0/i1 顶点 ⇒ 「改用真弧」在拓扑上什么都没换，只是把
      41/29 段折线换成同一族的精确曲线。
    · 负对照：同一条 tub **不传 arcs**（= 改码前的产品行为）⇒ arc = 0、lineTo = 43。
"""
import sys

from _harness import Suite

# ----------------------------------------------------------------------------------
# 路径命令记录器：挂在 CanvasRenderingContext2D 原型上（cvx 的实例方法全部经过它）
# ----------------------------------------------------------------------------------
HOOK = r"""()=>{
  if(window.__pathHooked)return true;
  var P=CanvasRenderingContext2D.prototype;
  window.__log=[];
  function wrap(name){
    var orig=P[name];
    P[name]=function(){
      var a=arguments;
      window.__log.push({m:name,a:[].slice.call(a)});
      return orig.apply(this,a);
    };
  }
  ['beginPath','moveTo','lineTo','arc','ellipse','closePath','rect','bezierCurveTo','quadraticCurveTo'].forEach(wrap);
  window.__pathHooked=true;
  return true;
}"""

# ----------------------------------------------------------------------------------
# 造一个体 + 只画它一次 + 返回它这一次的路径命令
# ----------------------------------------------------------------------------------
DRAW_ONE = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  var cx=700,cy=430,R=cfg.R;
  var r=shapeOutline(cfg.shape,cx-R,cy-R,cx+R,cy+R);
  var closed=r.shape!=='arc'&&!r.open;
  // ⚠ 与产品**同一条**提交路径（index.html 8697-8701，R88② 已补上 arcs）。
  //   cfg.oldArcs=true 用来复现改码前的行为（漏传 arcs）当负对照。
  var opt={shape:r.shape,rad:r.rad,closed:closed,notch:r.notch,ell:r.ell,arcs:r.arcs};
  if(cfg.oldArcs)opt.arcs=undefined;
  var B=mkBoundary(r.pts,opt);
  if(!B)return {err:'no-body'};
  Matter.Body.setStatic(B.mb,true);
  window.__B=B;
  // ---- 元数据自证（C 组）：弧段采样点是否逐点落在元数据圆上 --------------------------
  var meta=null;
  if(B.arcs&&B.arcs.length){
    var A=B.arcs[0],k,w=0,ep=[];
    for(k=A.i0;k<=A.i1;k++){
      var dx=B.pts[k][0]-A.lcx,dy=B.pts[k][1]-A.lcy;
      var e=Math.abs(Math.hypot(dx,dy)-A.r);if(e>w)w=e;
    }
    var s0=B.pts[A.i0],s1=B.pts[A.i1];
    ep.push(Math.hypot(s0[0]-A.lcx,s0[1]-A.lcy)-A.r);
    ep.push(Math.hypot(s1[0]-A.lcx,s1[1]-A.lcy)-A.r);
    meta={i0:A.i0,i1:A.i1,r:A.r,maxDev:w,ptN:B.pts.length,
          endErr:Math.max(Math.abs(ep[0]),Math.abs(ep[1]))};
  }
  // ---- 只画一次，同一次 evaluate 内读日志 -------------------------------------------
  var guard=null;
  if(cfg.deform&&B.wshape==='ring'){
    for(var q=0;q<B.pts.length;q++)B.pts[q][0]*=cfg.deform;   // 单轴拉伸 ⇒ 不再是正圆
  }
  if(typeof ringIsTrueCircle==='function')guard=ringIsTrueCircle(B);
  window.__log.length=0;
  drawBoundaries();
  var log=window.__log,cnt={},arcs=[],ells=[],moves=0;
  for(var z=0;z<log.length;z++){
    var L=log[z];cnt[L.m]=(cnt[L.m]||0)+1;
    if(L.m==='moveTo')moves++;
    if(L.m==='arc')arcs.push({x:+L.a[0].toFixed(3),y:+L.a[1].toFixed(3),r:+L.a[2].toFixed(4),
                              a0:+L.a[3].toFixed(4),a1:+L.a[4].toFixed(4),ccw:!!L.a[5]});
    if(L.m==='ellipse')ells.push({rx:+L.a[2].toFixed(4),ry:+L.a[3].toFixed(4)});
  }
  var N=B.pts.length;
  return {shape:cfg.shape,wshape:B.wshape,ptsN:N,rad:B.rad||null,guard:guard,
          cnt:cnt,moves:moves,arcs:arcs,ells:ells,
          lineTo:cnt.lineTo||0,arcN:cnt.arc||0,ellN:cnt.ellipse||0,
          kinkDeg:360/N,chordPx:2*Math.sin(Math.PI/N)*(B.rad||R),
          devPx:(B.rad||R)*(1/Math.cos(Math.PI/N)-1),
          meta:meta};
}"""


def show(tag, q):
    if "err" in q:
        print("  %-16s 建体失败: %s" % (tag, q))
        return
    a = q["arcs"][0] if q["arcs"] else None
    as_ = ("arc×%d r=%.3f" % (q["arcN"], a["r"])) if a else "arc×0"
    print("  %-16s wshape=%-6s ptsN=%4d rad=%-8s lineTo=%-4d %-18s ellipse=%d  moveTo=%d"
          % (tag, q["wshape"], q["ptsN"], ("%.3f" % q["rad"]) if q["rad"] else "-",
             q["lineTo"], as_, q["ellN"], q["moves"]))
    if q["rad"] is not None and a is not None:
        d = abs(a["r"] - q["rad"])
        print("%-19s↳ 自证：arc 半径 vs B.rad 偏差 %.6fpx     几何若走折线：%d 段 / 转角 %.2f° / 弦长 %.2fpx / 矢高 %.3fpx"
              % ("", d, q["ptsN"], q["kinkDeg"], q["chordPx"], q["devPx"]))
    if q["meta"]:
        m = q["meta"]
        print("%-19s↳ arcs 元数据自证：i0=%d i1=%d r=%.3f  弧上 max|d−r|=%.2e px  端点误差=%.2e px"
              % ("", m["i0"], m["i1"], m["r"], m["maxDev"], m["endErr"]))


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 112)
        print("R88② 圆环/圆族渲染通道诊断（路径命令级证据，原型挂钩）  基线 = %s" % html)
        print("=" * 112)

        print("\n【A 组】产品 drawBoundaries() 对单个体的**完整路径命令**（R=300）")
        for tag, sh, R, old, dfm in [
            ("正对照 poly", "poly", 300, False, 0),
            ("正对照 circle", "circle", 300, False, 0),
            ("被测量 ring@300", "ring", 300, False, 0),
            ("被测量 ring@80(默认)", "ring", 80, False, 0),
            ("被测量 ring@1000", "ring", 1000, False, 0),
        ]:
            pg.goto(s.url); pg.wait_for_timeout(500)
            pg.evaluate(HOOK)
            q = pg.evaluate(DRAW_ONE, {"shape": sh, "R": R, "oldArcs": old, "deform": dfm})
            show(tag, q); sys.stdout.flush()
            if tag.startswith("正对照 poly"):
                s.chk("A1 poly 走折线通道（lineTo≥3 / arc=0）",
                      q["lineTo"] >= 3 and q["arcN"] == 0,
                      "lineTo=%d arc=%d" % (q["lineTo"], q["arcN"]))
                polyN = q["lineTo"]
            if sh == "circle" and not old and R == 300:
                s.chk("A2 circle 走直通道真弧（arc=1 且 r==B.rad）",
                      q["arcN"] == 1 and q["arcs"] and abs(q["arcs"][0]["r"] - q["rad"]) < 1e-6,
                      "arc=%d" % q["arcN"])
            if sh == "ring" and R == 300:
                s.chk("A3 ring 改走真弧（arc=1 且 r==B.rad，lineTo==0）",
                      q["arcN"] == 1 and q["lineTo"] == 0 and q["arcs"]
                      and abs(q["arcs"][0]["r"] - q["rad"]) < 1e-9,
                      "arc=%d lineTo=%d r=%.6f rad=%.6f"
                      % (q["arcN"], q["lineTo"], q["arcs"][0]["r"] if q["arcs"] else -1, q["rad"]))
                s.chk("A4 ring 整圈：a0==0 且 a1==2π（不是残缺弧段）",
                      q["arcs"] and abs(q["arcs"][0]["a0"]) < 1e-9
                      and abs(q["arcs"][0]["a1"] - 6.2832) < 1e-3,
                      str(q["arcs"][0]) if q["arcs"] else "-")
            if sh == "ring" and R == 80:
                s.chk("A5 ring@80（默认环）也是真弧 —— 用户看到的多边形就在这个尺寸",
                      q["arcN"] == 1 and q["lineTo"] == 0,
                      "arc=%d lineTo=%d 折线本该是 %d 段/转角 %.2f°"
                      % (q["arcN"], q["lineTo"], q["ptsN"], q["kinkDeg"]))
            if sh == "ring" and R == 1000:
                s.chk("A6 ring@1000 真弧（折线本该是 %d 段、弦长 %.1fpx）"
                      % (q["ptsN"], q["chordPx"]),
                      q["arcN"] == 1 and q["lineTo"] == 0)

        print("\n【B 组】负对照：守卫真的承重吗（把 B.pts 单轴拉伸 6%）")
        pg.goto(s.url); pg.wait_for_timeout(500)
        pg.evaluate(HOOK)
        q = pg.evaluate(DRAW_ONE, {"shape": "ring", "R": 300, "oldArcs": False, "deform": 1.06})
        show("环·拉伸 6%", q)
        s.chk("B1 变形环被守卫拦下（ringIsTrueCircle=false）", q["guard"] is False,
              "guard=%s" % q["guard"])
        s.chk("B2 变形环退回折线渲染（lineTo==ptsN−1 段、arc==0）",
              q["arcN"] == 0 and q["lineTo"] == q["ptsN"] - 1,
              "lineTo=%d ptsN=%d（闭合 N 边形 = N−1 段 + closePath）"
              % (q["lineTo"], q["ptsN"]))
        # 守卫的正面证据：变形前必须是 true（否则「拦下」可能只是恒假）
        pg.goto(s.url); pg.wait_for_timeout(500)
        pg.evaluate(HOOK)
        q0 = pg.evaluate(DRAW_ONE, {"shape": "ring", "R": 300, "oldArcs": False, "deform": 0})
        s.chk("B3 守卫正面证据：同一个环未变形时 guard==true", q0["guard"] is True,
              "guard=%s" % q0["guard"])
        # 轻微变形 1.0005（= 0.15px@R=300）应当仍被判为正圆：守卫不是「任何扰动都拒绝」
        pg.goto(s.url); pg.wait_for_timeout(500)
        pg.evaluate(HOOK)
        q1 = pg.evaluate(DRAW_ONE, {"shape": "ring", "R": 300, "oldArcs": False, "deform": 1.0005})
        s.chk("B4 守卫容差合理：0.15px 的扰动仍走真弧（arc=1）", q1["arcN"] == 1,
              "guard=%s arc=%d lineTo=%d" % (q1["guard"], q1["arcN"], q1["lineTo"]))

        print("\n【C 组】R68 死代码修复：arcs 元数据自证 + 改码前后对照（R=300）")
        for tag, sh, old, want_arc in [("tub  改码后", "tub", False, True),
                                       ("trough 改码后", "trough", False, True),
                                       ("tub  **改码前**（不传 arcs）", "tub", True, False),
                                       ("trough **改码前**（不传 arcs）", "trough", True, False)]:
            pg.goto(s.url); pg.wait_for_timeout(500)
            pg.evaluate(HOOK)
            q = pg.evaluate(DRAW_ONE, {"shape": sh, "R": 300, "oldArcs": old, "deform": 0})
            show(tag, q); sys.stdout.flush()
            if want_arc:
                s.chk("C-%s 走真弧且元数据自洽" % sh,
                      q["arcN"] == 1 and q["meta"] and q["meta"]["maxDev"] < 0.01
                      and q["meta"]["endErr"] < 0.01,
                      "arc=%d maxDev=%.2e endErr=%.2e"
                      % (q["arcN"], q["meta"]["maxDev"] if q["meta"] else -1,
                         q["meta"]["endErr"] if q["meta"] else -1))
            else:
                s.chk("C-%s 改码前确实是折线（复现旧行为）" % sh,
                      q["arcN"] == 0 and q["lineTo"] >= 10,
                      "arc=%d lineTo=%d" % (q["arcN"], q["lineTo"]))

        print("\n【D 组】无 JS 异常")
        s.chk("D1 全程无 pageerror", not s.pageerrors, str(s.pageerrors[:2]))

    print("R88A_ALL_OK:", not s.failed)


if __name__ == "__main__":
    main()
