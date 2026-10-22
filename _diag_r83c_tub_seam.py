# -*- coding: utf-8 -*-
"""R83-C 诊断：凹槽里的小球「越滚越慢」——耗散到底在哪条通道上？（只打印，不改产品）

用户原话（R83 第②条）：「小球在凹槽里还是越滚越慢」。

已复现（_diag_r81e.py，high/base）：
    2s 窗摆幅 [76.2, 41.7, 32.9, 26.0, 20.5, 15.3, 11.8] px ⇒ 14s 只剩 15.5%；
    而挂上 R70⑥（显式 μ=0 ⇒ pair rest=1）可留 66.5%，代价是粗糙度 RMS 2.18px（微弹抖动）。

本脚本把「耗散」拆成两条互斥的候选通道，各给一个 arm：
  A flat     —— **平面**接触。球以 250px/s 在水平地面上滑（μ=0/e=0/air=0，高中模式）。
                平面接触没有「法线方向跳变」，若速度仍然衰减 ⇒ 耗散在 Matter 接触求解本身，
                与多边形分面无关；若速度恒定 ⇒ 平面无损，嫌疑落到曲面上。
  B seam41   —— 手工构造的浴缸（与产品 shapeOutline('tub') 逐式一致），弧 **41** 段（产品现值）。
  C seam161  —— 同一个构造函数，只把弧段数改成 **161**。
                两者唯一的差别就是「每段转角」：41 段 = 4.39°/段，161 段 = 1.12°/段。
                若越滚越慢源自分面接缝（每次跨段法线突变 ⇒ e=0 把法向分量吃掉），
                段数 ×4 应让衰减显著变慢；若两条曲线重合，接缝假设被证伪。
  判据 = 「每 2s 窗的包络摆幅」（与 R81E 同口径，可直接对比），末态只当观测打印。
"""
import sys

from _harness import Suite

SETUP = r"""(cfg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  if(window.__rec)window.__rec.on=false;
  window.__g=null;window.__rec=null;

  var out={arm:cfg.arm};

  if(cfg.arm==='flat'){
    var rad=20;
    var bx=180, by=groundY-BND_INK-rad-0.5;
    var p=[],k,a;
    for(k=0;k<40;k++){a=k/40*6.2832;p.push([bx+rad*Math.cos(a),by+rad*Math.sin(a)]);}
    var ball=mkBoundary(p,{shape:'circle',rad:rad,closed:true});
    if(!ball)return {err:'no-ball'};
    Matter.Body.setVelocity(ball.mb,{x:250/60,y:0});   // ⚠ setVelocity 单位 = px/(1/60 步)
    Matter.Body.setAngularVelocity(ball.mb,0);
    Matter.Sleeping.set(ball.mb,false);
    refreshAllPairs();
    window.__g={ball:ball};
    out.start=[bx,by];out.v0=250;
    window.__rec={on:true,x:[],n:0};
    (function loop(){
      var R=window.__rec;if(!R||!R.on)return;
      R.x.push(Math.round(window.__g.ball.mb.position.x*100)/100);
      R.n++;requestAnimationFrame(loop);
    })();
    return out;
  }

  // ---- 浴缸：与 shapeOutline('tub') 规范形逐式一致，只有弧段数 N 是参数 ----
  var ax=cfg.ax,ay=cfg.ay,bx2=cfg.bx,by2=cfg.by,N=cfg.N;
  var w=bx2-ax,h=by2-ay;
  var R6=Math.max(10,Math.min(h*0.92,w*0.43));
  var t6=Math.max(10,w/2-R6);
  var cx6=(ax+bx2)/2,base=[],k6;
  base.push([ax,ay],[ax+t6,ay]);
  for(k6=0;k6<=N;k6++){var a6=Math.PI-Math.PI*k6/N;
    base.push([cx6+Math.cos(a6)*R6,ay+Math.sin(a6)*R6]);}
  base.push([bx2-t6,ay],[bx2,ay],[bx2,by2],[ax,by2]);
  var arcs=[{i0:2,i1:2+N,cx:cx6,cy:ay,r:R6,mx:cx6,my:ay+R6}];
  var host=mkBoundary(base,{shape:'tub',closed:true,arcs:arcs});
  if(!host)return {err:'no-host'};
  host.fixed=true;Matter.Body.setStatic(host.mb,true);

  // 球从左侧弧面上方落下（起点由弧元数据解析给出：沿半径向内 offset 后抬高 drop）
  var want=arcs[0].cx-cfg.offX,bd=1e9,P=null;
  for(k6=arcs[0].i0;k6<=arcs[0].i1;k6++){var d=Math.abs(base[k6][0]-want);if(d<bd){bd=d;P=base[k6];}}
  if(!P)return {err:'no-launch'};
  var C={x:arcs[0].cx,y:arcs[0].cy},den=Math.hypot(P[0]-C.x,P[1]-C.y);
  var ux=(P[0]-C.x)/den,uy=(P[1]-C.y)/den,rad=cfg.rad;
  var rbx=P[0]-ux*rad, rby=P[1]-uy*rad-cfg.drop;
  var p2=[],aa2;
  for(k6=0;k6<40;k6++){aa2=k6/40*6.2832;p2.push([rbx+rad*Math.cos(aa2),rby+rad*Math.sin(aa2)]);}
  var ball2=mkBoundary(p2,{shape:'circle',rad:rad,closed:true});
  if(!ball2)return {err:'no-ball'};
  Matter.Body.setVelocity(ball2.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(ball2.mb,0);
  Matter.Sleeping.set(ball2.mb,false);
  refreshAllPairs();
  window.__g={ball:ball2,host:host};
  out.N=N;out.segDeg=180/N;out.arcR=R6;out.start=[Math.round(rbx),Math.round(rby)];
  out.bowlBottom=Math.round(ay+R6);
  window.__rec={on:true,y:[],n:0};
  (function loop(){
    var R=window.__rec;if(!R||!R.on)return;
    R.y.push(Math.round(window.__g.ball.mb.position.y*1000)/1000);
    R.n++;requestAnimationFrame(loop);
  })();
  return out;
}"""

READ = r"""()=>{window.__rec.on=false;
  return {x:window.__rec.x,y:window.__rec.y,n:window.__rec.n};}"""


def sec(t):
    print("\n" + "=" * 78)
    print(t)
    print("=" * 78)


def main():
    with Suite(viewport=(1400, 900)) as s:
        pg = s.page

        # ---------------- A 平面 ----------------
        sec("A  平面接触（μ=0/e=0/air=0，高中模式）：平面本身耗不耗能？")
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        st = pg.evaluate(SETUP, {"arm": "flat"})
        if "err" in st:
            print("  [skip]", st)
        else:
            print("  起点=%s  初速=%s px/s  地面 y=%s" % (st["start"], st["v0"], st.get("groundY")))
            pg.wait_for_timeout(4000)
            r = pg.evaluate(READ)
            X = r["x"]
            if len(X) < 60:
                print("  ★采样太少 %d" % len(X))
            else:
                fps = r["n"] / 4.0
                win = int(len(X) / 4)
                sp = []
                for i in range(4):
                    a, b = X[i * win], X[min(len(X) - 1, (i + 1) * win - 1)]
                    sp.append((b - a) / (win / fps))
                print("  采样 %d 帧（%.0f fps）| 每 1s 窗的平均速度：%s px/s"
                      % (r["n"], fps, "  ".join("%.1f" % v for v in sp)))
                print("  ▶ 末段/首段 = %.4f（平面无损时应 ≈1.000）" % (sp[-1] / sp[0]))

        # ---------------- B/C 接缝 ----------------
        for tag, N in (("seam41", 41), ("seam161", 161)):
            sec("%s  浴缸弧 %d 段（每段 %.2f°）" % (tag, N, 180.0 / N))
            pg.goto(s.url)
            pg.wait_for_timeout(700)
            cfg = {"arm": "seam", "ax": 320, "ay": 200, "bx": 1080, "by": 645,
                   "N": N, "offX": -150, "rad": 20, "drop": 6}
            st = pg.evaluate(SETUP, cfg)
            if "err" in st:
                print("  [skip]", st)
                continue
            print("  弧半径 R=%.1f  碗底 y=%s  球起点=%s  段数=%d（%.2f°/段）"
                  % (st["arcR"], st["bowlBottom"], st["start"], st["N"], st["segDeg"]))
            pg.wait_for_timeout(14000)
            r = pg.evaluate(READ)
            Y = r["y"]
            if len(Y) < 200:
                print("  ★采样太少 %d" % len(Y))
                continue
            fps = r["n"] / 14.0
            win = int(len(Y) / 7)
            amps = []
            for i in range(7):
                segY = Y[i * win:(i + 1) * win]
                amps.append(st["bowlBottom"] - min(segY))
            print("  采样 %d 帧（%.0f fps）| 2s 窗摆幅 = %s"
                  % (r["n"], fps, "  ".join("%.1f" % v for v in amps)))
            print("  ▶ 保留 %.1f%%  每 2s 比 = %.4f"
                  % (100.0 * amps[-1] / amps[0], (amps[-1] / amps[0]) ** (1.0 / 6)))

        print("\nPAGEERRORS:", s.pageerrors[:5])


if __name__ == "__main__":
    main()
