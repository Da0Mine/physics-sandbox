# -*- coding: utf-8 -*-
"""R81-E 诊断：rest=1 的代价是「抖动」吗？——为修法取向提供判据（**只打印数据，不改产品**）

前置结论（_diag_r81b/c/d）：
  · high 默认（μ=0,e=0,air=0）球在碗里纯滑动 ⇒ 振幅每周期 ×0.889（14s 保留 22%）。
  · 通道 = pair restitution=0（R70 ⑥ 注释已记同一机制）；子步细分饱和、分面加密无效。
  · 挂上 R70 ⑥（显式 μ=0 ⇒ pair rest=1）⇒ 保留 95%。但 R70 注释自称微弹 ~0.04px「肉眼不可见」，
    与我在 mu0 里看到的 y 存在 ~4px 起伏矛盾 ⇒ 必须**直接把「抖动」量出来**才能选修法。

本实验定义两个正交指标（页内 rAF 60Hz）：
  · 包络 amp(t) = 碗底 − 该 2s 窗内 y 的最小值（= 该窗口的摆幅）⇒ 量下沉。
  · 粗糙度 rough(t) = RMS( y − MA9(y) )，MA9 = 9 帧(0.15s)滑动平均 ⇒ 量抖动。
    平滑滑动 ~0.1px；跳跃/微弹 ~1-4px。

arm：
  high/base   现状
  high/mu0    R70 ⑥ 全开（显式 μ=0）—— 量它的抖动
  uni/base    μ=0.08,e=0.52（用户没抱怨过的参照）—— 作为「可接受抖动」的上界
  high/gate   **提案**：只对「持续接触 ≥100ms」的球-边界 pair 置 rest=1
              （首次撞击仍是 e=0 ⇒ 不会永远弹）—— 猴子补丁 refreshAllPairs，产品不改

用法： D:/python3.12.1/python.exe _diag_r81e.py [index.html]
"""
import sys

from _harness import Suite

SETUP = r"""(cfg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  if(window.__rec)window.__rec.on=false;
  if(window.__armOrig)Matter.Collision.collides=window.__armOrig;
  if(window.__rpOrig)refreshAllPairs=window.__rpOrig;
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
  var C={x:ar.cx,y:ar.cy},den=Math.hypot(P[0]-C.x,P[1]-C.y);
  var ux=(P[0]-C.x)/den,uy=(P[1]-C.y)/den,rad=cfg.rad;
  var bx=P[0]-ux*rad, by=P[1]-uy*rad-cfg.drop;
  var p=[],kk,aa;
  for(kk=0;kk<40;kk++){aa=kk/40*6.2832;p.push([bx+rad*Math.cos(aa),by+rad*Math.sin(aa)]);}
  var ball=mkBoundary(p,{shape:'circle',rad:rad,closed:true});
  if(!ball)return {err:'no-ball'};
  Matter.Body.setVelocity(ball.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(ball.mb,0);
  Matter.Sleeping.set(ball.mb,false);

  var note='现状';
  if(cfg.arm==='mu0'){host.wFrict=0;applyWFrict(host);ball.wFrict=0;applyWFrict(ball);note='R70⑥ 全开（显式 μ=0）';}
  else if(cfg.arm==='gate'){
    note='提案：仅持续接触 pair 置 rest=1';
    refreshAllPairs();
    window.__rpOrig=refreshAllPairs;
    var GATE=cfg.gate;
    refreshAllPairs=function(){
      window.__rpOrig();
      var id=window.__g?window.__g.ball.mb.id:-1;
      var list=MW.engine.pairs.list,ts=MW.engine.timing.timestamp;
      for(var i=0;i<list.length;i++){var q=list[i];
        if(!q||!q.isActive||!q.collision)continue;
        if(!q.activeContacts||!q.activeContacts.length)continue;
        var ia=q.bodyA&&(q.bodyA.id===id||(q.bodyA.parent&&q.bodyA.parent.id===id));
        var ib=q.bodyB&&(q.bodyB.id===id||(q.bodyB.parent&&q.bodyB.parent.id===id));
        if(!ia&&!ib)continue;
        if(ts-(q.timeCreated||ts)>=GATE)q.restitution=1;
      }
    };
  }
  if(cfg.arm!=='gate')refreshAllPairs();

  window.__g={ball:ball,host:host};
  window.__rec={on:true,y:[],wx:0,n:0};
  (function loop(){
    var R=window.__rec;if(!R||!R.on)return;
    var b=window.__g.ball.mb;
    R.y.push(Math.round(b.position.y*1000)/1000);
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

  return {mode:PHYS_MODE,arm:cfg.arm,note:note,ball0:[Math.round(bx),Math.round(by)],
          mbRest:ball.mb.restitution,mbMu:ball.mb.friction,air:ball.mb.frictionAir,
          wMuIdeal:wMuIdeal(ball),effRest:effRest(ball),groundY:groundY};
}"""

READ = r"""()=>{window.__rec.on=false;
  if(window.__armOrig)Matter.Collision.collides=window.__armOrig;
  if(window.__rpOrig)refreshAllPairs=window.__rpOrig;
  return {y:window.__rec.y,wx:window.__rec.wx,n:window.__rec.n,
          cn:window.__arm.n,ana:window.__arm.ana,sat:window.__arm.sat};}"""


def sec(t):
    print("\n" + "=" * 78)
    print(t)
    print("=" * 78)


def rough(Y, w=9):
    """RMS(y − MA_w(y))：量高频抖动（px）。"""
    n = len(Y)
    if n < w * 2:
        return float("nan"), float("nan")
    acc, mx, c = 0.0, 0.0, 0
    half = w // 2
    for i in range(half, n - half):
        m = sum(Y[i - half:i + half + 1]) / (2 * half + 1)
        d = Y[i] - m
        acc += d * d
        c += 1
        if abs(d) > mx:
            mx = abs(d)
    return (acc / c) ** 0.5, mx


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    arms = [("high", "base", 0), ("high", "mu0", 0), ("uni", "base", 0), ("high", "gate", 100)]
    with Suite(html=html) as s:
        pg = s.page
        sec("A  下沉（包络）vs 抖动（粗糙度）—— 14s，页内 rAF 60Hz")
        out = []
        for mode, arm, gate in arms:
            pg.goto(s.url)
            pg.wait_for_timeout(700)
            pg.evaluate("(m)=>{PHYS_MODE=m;}", mode)
            cfg = {"w": 640, "h": 380, "cx": 700, "cy": 430, "rad": 20, "drop": 40,
                   "offX": 150, "arm": arm, "gate": gate}
            st = pg.evaluate(SETUP, cfg)
            if "err" in st:
                print("  [skip] %s" % st)
                continue
            print("\n  --- mode=%-4s arm=%-5s gate=%sms | %s ---" % (mode, arm, gate, st["note"]))
            print("    体e=%s 体μ=%s air=%s 理想μ=%s 生效e=%s 球起点=%s"
                  % (st["mbRest"], st["mbMu"], st["air"], st["wMuIdeal"],
                     st["effRest"], st["ball0"]))
            pg.wait_for_timeout(14000)
            r = pg.evaluate(READ)
            Y = r["y"]
            if len(Y) < 200:
                print("    ★采样太少 %d" % len(Y))
                continue
            bot = max(Y)
            n = len(Y)
            # 每 2s 窗包络 amp = bot − min(y in window)
            amps = []
            for t0 in range(0, n - 120, 120):
                amps.append(round(bot - min(Y[t0:t0 + 120]), 1))
            rs, rm = rough(Y)
            print("    采样 %d 帧 |ω|max=%.4f | 碗底 y=%.1f | 接触 %s（解析 %s / SAT %s）"
                  % (n, r["wx"], bot, r["cn"], r["ana"], r["sat"]))
            print("    2s窗摆幅 = %s" % amps)
            if amps and amps[0]:
                print("    ▶ 下沉指标 = %.1f -> %.1f px（保留 %.1f%%）| 每 2s 比 = %.4f"
                      % (amps[0], amps[-1], 100 * amps[-1] / amps[0],
                         (amps[-1] / amps[0]) ** (1.0 / max(1, len(amps) - 1))))
            print("    ▶ 粗糙度 RMS = %.3f px  峰值 = %.3f px（平滑滑动应 ≲0.2，抖动 ≳1）"
                  % (rs, rm))
            out.append((mode, arm, amps, rs, rm))
        sec("B  小结")
        print("  %-5s %-6s %-28s %-10s %s" % ("mode", "arm", "2s窗摆幅 首->末", "粗糙RMS", "粗糙峰值"))
        for mode, arm, amps, rs, rm in out:
            print("  %-5s %-6s %-28s %-10.3f %.3f"
                  % (mode, arm, "%.1f -> %.1f px" % (amps[0], amps[-1]) if amps else "n/a", rs, rm))
        print("\nPAGEERRORS:", s.pageerrors[:5])


if __name__ == "__main__":
    main()
