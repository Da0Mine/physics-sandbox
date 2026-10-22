# -*- coding: utf-8 -*-
"""R81-D 诊断：下沉是否来自「弧的多边形分面」？（**只打印数据，不改产品**）

模型（由 _diag_r81c 的量测反推）：
  tub 弧 = 41 段折线近似 180° 圆弧 ⇒ 相邻分段法线跳变 Δθ = 4.39°。
  球在 μ=0（纯滑动）时跨段，切向速度在新分段法向的分量 v·sinΔθ 被 e=0 求解器杀掉
  ⇒ 每次跨段损失 ≈ ½v²sin²Δθ ⇒ 与 dt 无关（所以 _diag_r81c 的子步细分会饱和），
    且 ∝ Δθ² ∝ 1/分面数²。
  粗算：sin²(Δθ/2)=1.47e-3，半摆跨 ~41 段 ⇒ ~6%/半摆 ⇒ ~12%/周期；
  实测 high/base 振幅衰减 (10.5/47)^(1/14) = 9.4%/周期 —— 量级吻合。

可证伪预测：把弧的分面数 ×FAC，下沉应 ~∝ 1/FAC²（FAC=2 → 约 1/4，FAC=4 → 约 1/16）。
  若下沉不随分面数变化 ⇒ 该模型错，另有通道。

做法：猴子补丁 `shapeOutline`，用 `o.arcs` 元数据把弧段按角度**线性重采样**成 FAC 倍点数
（倒序处理，仅针对单弧形状 tub），其余几何一字不动。

用法： D:/python3.12.1/python.exe _diag_r81d.py [index.html]
"""
import sys

from _harness import Suite

FAC_PATCH = r"""(fac)=>{
  if(!window.__soOrig){
    window.__soOrig=shapeOutline;
    shapeOutline=function(shape,x0,y0,x1,y1){
      var o=window.__soOrig(shape,x0,y0,x1,y1);
      var FAC=window.__fac||1;
      if(FAC<=1||!o||!o.arcs||!o.arcs.length)return o;
      if(o.arcs.length!==1)throw new Error('FAC 补丁只支持单弧形状');
      var ar=o.arcs[0],i0=ar.i0,i1=ar.i1,n=i1-i0;
      if(n<3)return o;
      var pts=o.pts,cx=ar.cx,cy=ar.cy,r=ar.r;
      var ts=[],prev=Math.atan2(pts[i0][1]-cy,pts[i0][0]-cx);ts.push(prev);
      for(var k=i0+1;k<=i1;k++){
        var a=Math.atan2(pts[k][1]-cy,pts[k][0]-cx),d=a-prev;
        while(d>Math.PI)d-=2*Math.PI;while(d<-Math.PI)d+=2*Math.PI;
        prev=prev+d;ts.push(prev);
      }
      var m=Math.round(n*FAC),arr=[];
      for(var j=0;j<=m;j++){
        var t=ts[0]+(ts[n]-ts[0])*j/m;
        arr.push([cx+Math.cos(t)*r,cy+Math.sin(t)*r]);
      }
      o.pts=pts.slice(0,i0).concat(arr,pts.slice(i1+1));
      ar.i1=i0+m;
      return o;
    };
  }
  window.__fac=fac;
  return {fac:fac};
}"""

SETUP = r"""(cfg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  if(window.__rec)window.__rec.on=false;
  if(window.__armOrig)Matter.Collision.collides=window.__armOrig;
  window.__g=null;window.__rec=null;window.__arm=null;

  var w=cfg.w,h=cfg.h,cx=cfg.cx,cy=cfg.cy;
  var x0=cx-w/2,y0=cy-h/2,x1=cx+w/2,y1=cy+h/2;
  var o=shapeOutline('tub',x0,y0,x1,y1);
  if(!o)return {err:'no-outline'};
  var host=mkBoundary(o.pts,{shape:'tub',closed:true,arcs:o.arcs});
  if(!host)return {err:'no-host'};
  host.fixed=true;Matter.Body.setStatic(host.mb,true);

  var ar=o.arcs[0];
  var want=ar.cx-cfg.offX,bd=1e9,P=null;
  for(var k=ar.i0;k<=ar.i1;k++){var d=Math.abs(o.pts[k][0]-want);if(d<bd){bd=d;P=o.pts[k];}}
  if(!P)return {err:'no-launch'};
  var C={x:ar.cx,y:ar.cy};
  var den=Math.hypot(P[0]-C.x,P[1]-C.y);
  var ux=(P[0]-C.x)/den,uy=(P[1]-C.y)/den;
  var rad=cfg.rad;
  var bx=P[0]-ux*rad, by=P[1]-uy*rad-cfg.drop;
  var p=[],kk,aa;
  for(kk=0;kk<40;kk++){aa=kk/40*6.2832;p.push([bx+rad*Math.cos(aa),by+rad*Math.sin(aa)]);}
  var ball=mkBoundary(p,{shape:'circle',rad:rad,closed:true});
  if(!ball)return {err:'no-ball'};
  Matter.Body.setVelocity(ball.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(ball.mb,0);
  Matter.Sleeping.set(ball.mb,false);
  refreshAllPairs();

  var nfac=o.arcs[0].i1-o.arcs[0].i0;
  var nbox=host.mb&&host.mb.parts?host.mb.parts.length:null;
  var dth=180/nfac;

  window.__g={ball:ball,host:host};
  window.__rec={on:true,y:[],wx:0,n:0};
  (function loop(){
    var R=window.__rec;if(!R||!R.on)return;
    var b=window.__g.ball.mb;
    R.y.push(Math.round(b.position.y*100)/100);
    var wv=Math.abs(b.angularVelocity);if(wv>R.wx)R.wx=wv;
    R.n++;requestAnimationFrame(loop);
  })();
  window.__arm={n:0,ana:0,sat:0};
  var orig=Matter.Collision.collides;window.__armOrig=orig;
  Matter.Collision.collides=function(a,b,pairs){
    var c=orig(a,b,pairs);
    try{var A=window.__g&&window.__g.ball&&window.__g.ball.mb;
      if(c&&c.collided&&A&&(c.bodyA===A||c.bodyB===A)){window.__arm.n++;if(c._circleX)window.__arm.ana++;else window.__arm.sat++;}
    }catch(e){window.__arm.err=(window.__arm.err||0)+1;}
    return c;
  };

  return {fac:cfg.fac,nfac:nfac,dth:dth,arcPts:o.pts.length,hostParts:nbox,
          ball0:[Math.round(bx),Math.round(by)],mbRest:ball.mb.restitution,
          mbMu:ball.mb.friction,air:ball.mb.frictionAir,groundY:groundY};
}"""

READ = r"""()=>{window.__rec.on=false;
  if(window.__armOrig)Matter.Collision.collides=window.__armOrig;
  return {y:window.__rec.y,wx:window.__rec.wx,n:window.__rec.n,
          cn:window.__arm.n,ana:window.__arm.ana,sat:window.__arm.sat};}"""


def sec(t):
    print("\n" + "=" * 78)
    print(t)
    print("=" * 78)


def apexes(Y):
    out = []
    for i in range(2, len(Y) - 2):
        if Y[i] <= Y[i - 1] and Y[i] <= Y[i + 1] and Y[i] <= Y[i - 2] and Y[i] <= Y[i + 2]:
            if out and i - out[-1][0] < 8:
                if Y[i] < out[-1][1]:
                    out[-1] = (i, Y[i])
            else:
                out.append((i, Y[i]))
    return out


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html) as s:
        pg = s.page
        sec("A  弧分面数 × 下沉（high 模式、μ=0/e=0/air=0，14s，60Hz）")
        res = []
        for fac in (1, 2, 4):
            pg.goto(s.url)
            pg.wait_for_timeout(700)
            pg.evaluate("(m)=>{PHYS_MODE=m;}", "high")
            pg.evaluate(FAC_PATCH, fac)
            cfg = {"w": 640, "h": 380, "cx": 700, "cy": 430, "rad": 20, "drop": 40,
                   "offX": 150, "fac": fac}
            st = pg.evaluate(SETUP, cfg)
            if "err" in st:
                print("  [skip] %s" % st)
                continue
            print("\n  --- FAC=%d ---" % fac)
            print("    弧分面 %d 段（Δθ=%.2f°）| 弧点 %d | 边界部件 %s | 体e=%s 体μ=%s air=%s"
                  % (st["nfac"], st["dth"], st["arcPts"], st["hostParts"],
                     st["mbRest"], st["mbMu"], st["air"]))
            pg.wait_for_timeout(14000)
            r = pg.evaluate(READ)
            Y = r["y"]
            ap = apexes(Y)
            top = [(i, v) for i, v in ap if v < 486]
            h = [v for _, v in top]
            print("    采样 %d 帧 |ω|max=%.4f | 上顶点 %d 个 | 接触 %d（解析 %d / SAT %d）"
                  % (len(Y), r["wx"], len(h), r["cn"], r["ana"], r["sat"]))
            if len(h) >= 3:
                k = min(3, len(h) // 2) or 1
                sink = sum(h[-k:]) / k - sum(h[:k]) / k
                amp0, ampN = 490.4 - h[0], 490.4 - h[-1]
                per = (ampN / amp0) ** (1.0 / max(1, len(h) - 1))
                print("    上顶点 y = %s ... %s" % ([round(v, 1) for v in h[:5]],
                                                    [round(v, 1) for v in h[-3:]]))
                print("    ▶ 下沉 = %+.1f px | 振幅 %.1f -> %.1f（保留 %.1f%%）| 每周期振幅比 %.4f"
                      % (sink, amp0, ampN, 100 * ampN / amp0, per))
            res.append((fac, st, h, max(Y) < st["groundY"] - 40))
        sec("B  小结：下沉 vs 分面数（模型预测 ∝1/FAC²）")
        print("  %-5s %-8s %-9s %-10s %-9s %s" % ("FAC", "分面数", "上顶点数", "下沉(px)", "振幅保留", "有效"))
        for fac, st, h, ok in res:
            if len(h) >= 3:
                k = min(3, len(h) // 2) or 1
                print("  %-5d %-8d %-9d %+9.1f %9.1f%% %s"
                      % (fac, st["nfac"], len(h), sum(h[-k:]) / k - sum(h[:k]) / k,
                         100 * (490.4 - h[-1]) / (490.4 - h[0]), ok))
        print("\nPAGEERRORS:", s.pageerrors[:5])


if __name__ == "__main__":
    main()
