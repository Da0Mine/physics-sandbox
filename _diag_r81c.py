# -*- coding: utf-8 -*-
"""R81-C 诊断：下沉量是否 ∝ 子步步长？（**只打印数据，不改产品**）

判据（可证伪）：
  · 若下沉是**时间离散化伪影**（每子步重力注入的法向速度被 e=0 求解器吸收），
    则每个周期的能量损失 ∝ 子步步长 dt_sub ⇒ 总下沉 ∝ 1/N_sub。
  · 若下沉与 N_sub 无关，则另有产品级根因（解析圆通道 / refreshAllPairs / 位置修正）。

做法（产品一字不改）：猴子补丁 `Matter.Engine.update(eng, 1000/240)` —— 把这一整步
在内部拆成 N 次 `Engine.update(eng, 1000/240/N)`。物理总时长不变，只是求解器步长变小。
  ⚠ 速度读出单位随 N 变（velocity 是「px/该步」）⇒ 跨 arm 只比 y（顶点高度），
    能量核算只在 baseline(N=4) 上做。

能量核算（baseline）：包 `Matter.Resolver.solveVelocity(pairs, delta)`，对球参与的
每个活动 pair 记 `Δ = ½(v_n,前² − v_n,后²)`（单位质量，Matter 内部速度单位），
换算到 px²/s² 需 ×(240)²。再与「顶点高度损失」对照：
  E_apex = GRAV·y_apex（顶点处 v≈0 ⇒ 全是势能）⇒ ΔE_obs = GRAV·(y_末顶点 − y_首顶点)
  比值 = Σ法向损耗 / ΔE_obs ⇒ 该通道占全部耗散的份额。

用法： D:/python3.12.1/python.exe _diag_r81c.py [index.html]
"""
import sys

from _harness import Suite

SETUP = r"""(cfg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  if(window.__rec)window.__rec.on=false;
  if(window.__armOrig)Matter.Collision.collides=window.__armOrig;
  if(window.__svOrig)Matter.Resolver.solveVelocity=window.__svOrig;
  if(window.__euOrig)Matter.Engine.update=window.__euOrig;
  window.__g=null;window.__rec=null;window.__arm=null;window.__E=null;

  var w=cfg.w,h=cfg.h,cx=cfg.cx,cy=cfg.cy;
  var x0=cx-w/2,y0=cy-h/2,x1=cx+w/2,y1=cy+h/2;
  var o=shapeOutline('tub',x0,y0,x1,y1);
  if(!o)return {err:'no-outline'};
  var host=mkBoundary(o.pts,{shape:'tub',closed:true,arcs:o.arcs});
  if(!host)return {err:'no-host'};
  host.fixed=true;Matter.Body.setStatic(host.mb,true);

  var ar=o.arcs[0];
  for(var z=1;z<o.arcs.length;z++)if(o.arcs[z].r>ar.r)ar=o.arcs[z];
  var want=ar.cx-cfg.offX,bd=1e9,P=null;
  for(var k=ar.i0;k<=ar.i1;k++){var d=Math.abs(o.pts[k][0]-want);if(d<bd){bd=d;P=o.pts[k];}}
  if(!P)return {err:'no-launch'};
  var C={x:ar.cx,y:ar.cy};
  var ux=(P[0]-C.x)/Math.hypot(P[0]-C.x,P[1]-C.y),uy=(P[1]-C.y)/Math.hypot(P[0]-C.x,P[1]-C.y);
  var rad=cfg.rad;
  var bx=P[0]-ux*rad, by=P[1]-uy*rad-cfg.drop;
  var p=[],kk,aa;
  for(kk=0;kk<40;kk++){aa=kk/40*6.2832;p.push([bx+rad*Math.cos(aa),by+rad*Math.sin(aa)]);}
  var ball=mkBoundary(p,{shape:'circle',rad:rad,closed:true});
  if(!ball)return {err:'no-ball'};
  Matter.Body.setVelocity(ball.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(ball.mb,0);
  Matter.Sleeping.set(ball.mb,false);
  if(cfg.arm==='mu0'){host.wFrict=0;applyWFrict(host);ball.wFrict=0;applyWFrict(ball);}
  refreshAllPairs();

  // ---------------- 子步细分补丁：一次 Engine.update(1000/240) => N 次 (1000/240/N)
  var N=cfg.nsub||4;
  window.__euOrig=Matter.Engine.update;
  if(N!==4){
    Matter.Engine.update=function(eng,dt){
      if(dt===1000/240){var d=dt/N;for(var i=0;i<N;i++)window.__euOrig(eng,d);}
      else window.__euOrig(eng,dt);
    };
  }

  // ---------------- 法向通道能量核算（只 baseline 开）
  var track=!!cfg.energy;
  window.__E={n:0,loss:0,mass:ball.mb.mass};
  if(track){
    window.__svOrig=Matter.Resolver.solveVelocity;
    Matter.Resolver.solveVelocity=function(pairs,delta){
      var A=window.__g&&window.__g.ball&&window.__g.ball.mb;if(!A)return window.__svOrig(pairs,delta);
      var L=pairs.list||pairs,pre=[];
      for(var i=0;i<L.length;i++){var q=L[i];
        if(!q||!q.isActive||!q.collision)continue;
        if(q.bodyA!==A&&q.bodyB!==A)continue;
        if(!q.activeContacts||!q.activeContacts.length)continue;
        var n=q.collision.normal;
        pre.push([q,(A.velocity.x*n.x+A.velocity.y*n.y)]);
      }
      var r=window.__svOrig(pairs,delta);
      for(var j=0;j<pre.length;j++){
        var q2=pre[j][0],v0=pre[j][1],n2=q2.collision.normal;
        if(!n2)continue;
        var v1=A.velocity.x*n2.x+A.velocity.y*n2.y;
        var d=0.5*(v0*v0-v1*v1);
        if(d>0)window.__E.loss+=d;
        window.__E.n++;
      }
      return r;
    };
  }

  // ---------------- rAF 记录器（y / 速度 / 总能量）
  window.__g={ball:ball,host:host};
  window.__rec={on:true,y:[],vx:[],vy:[],E:[],wx:0,n:0};
  (function loop(){
    var R=window.__rec;if(!R||!R.on)return;
    var b=window.__g.ball.mb;
    R.y.push(Math.round(b.position.y*100)/100);
    R.vx.push(b.velocity.x);R.vy.push(b.velocity.y);
    R.E.push(28800*(b.velocity.x*b.velocity.x+b.velocity.y*b.velocity.y)+GRAV*b.position.y);
    var w=Math.abs(b.angularVelocity);if(w>R.wx)R.wx=w;
    R.n++;requestAnimationFrame(loop);
  })();

  // 解析通道计数
  window.__arm={on:true,n:0,ana:0,sat:0};
  var orig=Matter.Collision.collides;window.__armOrig=orig;
  Matter.Collision.collides=function(a,b,pairs){
    var c=orig(a,b,pairs);
    try{var A=window.__g&&window.__g.ball&&window.__g.ball.mb;
      if(c&&c.collided&&A&&(c.bodyA===A||c.bodyB===A)){window.__arm.n++;if(c._circleX)window.__arm.ana++;else window.__arm.sat++;}
    }catch(e){window.__arm.err=(window.__arm.err||0)+1;}
    return c;
  };

  return {mode:PHYS_MODE,nsub:N,onArc:true,ball0:[Math.round(bx),Math.round(by)],
          wMuIdealBall:wMuIdeal(ball),wEffMuBall:wEffMu(ball),effRestBall:effRest(ball),
          mbRestBall:ball.mb.restitution,mbMuBall:ball.mb.friction,air:ball.mb.frictionAir,
          mass:ball.mb.mass,GRAV:GRAV,groundY:groundY,
          gravY:MW.engine.gravity.y,gravScale:MW.engine.gravity.scale};
}"""

READ = r"""()=>{window.__rec.on=false;
  if(window.__svOrig)Matter.Resolver.solveVelocity=window.__svOrig;
  if(window.__euOrig)Matter.Engine.update=window.__euOrig;
  var E=window.__E||{};
  return {y:window.__rec.y,E:window.__rec.E,wx:window.__rec.wx,n:window.__rec.n,
          cn:window.__arm.n,ana:window.__arm.ana,sat:window.__arm.sat,
          loss:E.loss||0,pairs:E.n||0,mass:E.mass||1};}"""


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
    # 只取「上顶点」= 碗底(490.4)以上 8px 的那些
    arms = [(4, "base", False), (8, "base", False), (16, "base", False), (2, "base", False),
            (4, "mu0", False), (4, "base", True)]
    with Suite(html=html) as s:
        pg = s.page
        sec("A  子步细分 × 是否显式 μ=0（14s，页内 rAF 60Hz）")
        res = []
        for nsub, arm, energy in arms:
            pg.goto(s.url)
            pg.wait_for_timeout(700)
            pg.evaluate("(m)=>{PHYS_MODE=m;}", "high")
            cfg = {"w": 640, "h": 380, "cx": 700, "cy": 430, "rad": 20, "drop": 40,
                   "offX": 150, "nsub": nsub, "arm": arm, "energy": energy}
            st = pg.evaluate(SETUP, cfg)
            if "err" in st:
                print("  [skip] %s" % st)
                continue
            print("\n  --- nsub=%-2d arm=%-4s energy=%-5s ---" % (nsub, arm, energy))
            print("    重力: y=%s scale=%s ⇒ a=%.0f px/s² | 质量=%.4f | 体e=%s 体μ=%s air=%s 理想μ=%s 生效μ=%s"
                  % (st["gravY"], st["gravScale"], st["gravY"] / st["gravScale"] * 1.0,
                     st["mass"], st["mbRestBall"], st["mbMuBall"], st["air"],
                     st["wMuIdealBall"], st["wEffMuBall"]))
            pg.wait_for_timeout(14000)
            r = pg.evaluate(READ)
            Y = r["y"]
            ap = apexes(Y)
            top = [(i, v) for i, v in ap if v < 486]          # 上顶点（排除碗底 490.4）
            bot = [(i, v) for i, v in ap if v >= 486]
            print("    采样 %d 帧 |ω|max=%.4f | 顶(上)=%d 个 顶(碗底)=%d 个"
                  % (len(Y), r["wx"], len(top), len(bot)))
            if len(top) >= 3:
                h = [v for _, v in top]
                df = [round(h[i + 1] - h[i], 2) for i in range(min(8, len(h) - 1))]
                k = min(3, len(h) // 2) or 1
                sink = sum(h[-k:]) / k - sum(h[:k]) / k
                amp0 = 490.4 - h[0]
                ampN = 490.4 - h[-1]
                print("    上顶点 y = %s ... %s（首 %d 个差 %s）"
                      % ([round(v, 1) for v in h[:6]], [round(v, 1) for v in h[-3:]], len(df), df))
                print("    ▶ 下沉指标 = %+.1f px（振幅 %.1f -> %.1f px，保留 %.1f%%）"
                      % (sink, amp0, ampN, 100 * ampN / amp0 if amp0 else 0))
            if energy:
                E0, EN = r["E"][0], r["E"][-1]
                obs = st["GRAV"] * (top[-1][1] - top[0][1]) if len(top) >= 2 else float("nan")
                ch = 57600.0 * r["loss"]          # (240)^2
                print("    能量核算：E_首=%.3e E_末=%.3e (Δ=%.3e) | 势能口径 ΔE_obs=GRAV·Δy_top=%.3e px²/s²"
                      % (E0, EN, EN - E0, obs))
                print("      法向通道 Σ法向KE损耗(换算后)=%.3e px²/s²  覆盖 pair 次数=%d  ⇒ 占 ΔE_obs 的 %.0f%%"
                      % (ch, r["pairs"], 100 * ch / obs if obs else 0))
            print("    接触 %d 条（解析 %d / SAT %d）| 球最低点 %.1f vs 地面 %.0f ⇒ %s"
                  % (r["cn"], r["ana"], r["sat"], max(Y), st["groundY"],
                     "停在槽内" if max(Y) < st["groundY"] - 40 else "★异常"))
            res.append((nsub, arm, len(top), Y, st))
        sec("B  小结：下沉 vs 子步数（若 ∝1/N 则 4→8→16 应约折半）")
        for nsub, arm, nt, Y, st in res:
            ap = apexes(Y)
            h = [v for i, v in ap if v < 486]
            if len(h) >= 3:
                k = min(3, len(h) // 2) or 1
                print("  nsub=%-2d arm=%-4s 上顶点=%-3d 下沉=%+7.1f px  振幅 %.1f->%.1f"
                      % (nsub, arm, len(h), sum(h[-k:]) / k - sum(h[:k]) / k, 490.4 - h[0], 490.4 - h[-1]))
            else:
                print("  nsub=%-2d arm=%-4s 上顶点=%d（不足）" % (nsub, arm, len(h)))
        print("\nPAGEERRORS:", s.pageerrors[:5])


if __name__ == "__main__":
    main()
