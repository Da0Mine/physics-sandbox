# -*- coding: utf-8 -*-
"""_diag_z_pensweep.py —— 深穿透扫描：把球按 bar0 法向**按不同深度**埋进去，看会不会被"挤"出来。

为什么扫这个（实拍指纹 → 假设，不是猜）：
  · 实拍 t=2427 的球速 |v|=1501、ω=-20.86(-0.3477rad/step)，
    而 **|ω|·R×60 = 0.3477×72.33×60 = 1509 ≈ |v|** ⇒ 球是**按纯滚动**被甩出去的；
  · `circleRollStep` 的"无滑移目标"是 `wt = ((ov-v)·t + ow·pcb)/pca`，`pca` 本该 = R；
    `pca` 由 `collision.supports[0]` 到球心的距离算出 —— **球埋得越深，支撑点越靠近球心**，
    `pca` 越小，`wt` 被放大得越狠 ⇒ 写入的 ω 越大 ⇒ 下一子步摩擦把它换成平动 = 弹飞。
  · 实拍里 t=2377→2394 球**一帧位移 (10.4, 28.0)**（自身速度只有 (5.2,13.2)/帧）⇒ 确有"一帧被塞进去"。

扫描：pen = 0, 4, 8, 12, 16, 20, 26（沿 -n 埋），初速固定 (311.2, 878.1)、ω=4.30、e=0。
判据：出/入速度比 > 1.15 ⇒ 复现；同时抓 `rl`(=pca 的分子) 是否塌陷。
"""
import json
import math

from _harness import Suite

BARS = [
    dict(x=555.0, y=281.5, th=1.0066),    # bar0 57.67°
    dict(x=688.0, y=387.5, th=0.0),       # bar1 水平
    dict(x=691.5, y=316.0, th=-0.7854),   # bar2 -45°
]
N0 = (-0.8438, 0.5346)          # bar0 法向（球在 -n 侧）
BASE = (628.12, 231.59)         # 实拍 t=2394 球心（此时 pen≈0）

SETUP = r"""(cfg)=>{
  clearAll(); ensureMatter(); TIME_SCALE=0; GRAV=2600;
  var out={bars:[]};
  for(var i=0;i<cfg.bars.length;i++){
    var s=cfg.bars[i],G=makeGround(s.x,s.y,260);
    G.th=s.th;
    Matter.Body.setStatic(G.mb,true);
    Matter.Body.setPosition(G.mb,{x:G.x,y:G.y});
    Matter.Body.setAngle(G.mb,s.th);
    applyParam(G,PARAM_DEFS['wbounc'],0);
    applyParam(G,PARAM_DEFS['wfrict'],0.08);
    out.bars.push({e:+G.mb.restitution.toFixed(3),mu:+G.mb.friction.toFixed(3)});
  }
  var r=70,pts=[];
  for(var k=0;k<32;k++){var a=k/32*6.2832;pts.push([cfg.bx+Math.cos(a)*r,cfg.by+Math.sin(a)*r]);}
  if(cfg.forceE1){                     // 阳性对照：把这一对强行当完全弹性
    var _oe=window.envRestFix;
    window.envRestFix=function(pairs){
      _oe.apply(this,arguments);
      var L=(pairs&&pairs.list)||[];
      for(var z=0;z<L.length;z++)if(L[z]&&L[z].collision)L[z].restitution=1;
    };
  }
  var B=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  applyParam(B,PARAM_DEFS['wbounc'],0);
  applyParam(B,PARAM_DEFS['wfrict'],0.08);
  Matter.Body.setPosition(B.mb,{x:cfg.bx,y:cfg.by});
  Matter.Body.setVelocity(B.mb,{x:cfg.bvx/60,y:cfg.bvy/60});
  Matter.Body.setAngularVelocity(B.mb,4.30/60);
  Matter.Sleeping.set(B.mb,false);
  window.__D={ball:B,minRl:1e9,maxOm:0};
  window.__samp=function(){
    var mb=window.__D.ball.mb,o={x:+mb.position.x.toFixed(2),y:+mb.position.y.toFixed(2),
      vx:+(mb.velocity.x*60).toFixed(1),vy:+(mb.velocity.y*60).toFixed(1),
      spd:+(Math.hypot(mb.velocity.x,mb.velocity.y)*60).toFixed(1),
      om:+(mb.angularVelocity*60).toFixed(2),pairs:[]};
    var pl=(MW&&MW.engine&&MW.engine.pairs&&MW.engine.pairs.list)||[];
    for(var i=0;i<pl.length;i++){
      var p=pl[i];
      if(p.bodyA!==mb&&p.bodyB!==mb)continue;
      if(!p.isActive||!p.collision)continue;
      var sp=p.collision.supports;
      if(sp&&sp.length){
        var rx=sp[0].x-mb.position.x,ry=sp[0].y-mb.position.y;
        var rl=Math.hypot(rx,ry);
        if(rl<window.__D.minRl)window.__D.minRl=rl;
        o.rl=+rl.toFixed(2);
      }
      var cpen=p.collision.penetration||{x:0,y:0};
      o.pairs.push(+Math.hypot(cpen.x,cpen.y).toFixed(2));
    }
    var aw=Math.abs(mb.angularVelocity*60);
    if(aw>window.__D.maxOm)window.__D.maxOm=aw;
    return o;
  };
  window.__step=function(n){
    var arr=[];
    for(var k=0;k<n;k++){
      var dt=1/60;
      stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
      arr.push(window.__samp());
    }
    return arr;
  };
  return out;
}"""

s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(500)
    print(" pen  ball(x,y)          peak|v|  peakω   minRl   pen_max  末|v|   出/入")
    for pen in (0, 12, 20):
        bx = BASE[0] + N0[0] * pen          # 沿 +n 是"离开"球的一侧 ⇒ 用 -n 埋深
        by = BASE[1] + N0[1] * pen
        bx = BASE[0] - N0[0] * pen
        by = BASE[1] - N0[1] * pen
        cfg = dict(bars=BARS, bx=bx, by=by, bvx=311.2, bvy=878.1, forceE1=True)
        st = pg.evaluate(SETUP, cfg)
        arr = pg.evaluate("()=>window.__step(10)")
        extra = pg.evaluate("()=>({minRl:window.__D.minRl,maxOm:window.__D.maxOm})")
        peak = max(d["spd"] for d in arr)
        print(" %3d  (%7.2f,%7.2f)  %7.1f %7.2f  %6.2f  %6.2f  %7.1f   %.3f"
              % (pen, bx, by, peak, extra["maxOm"], extra["minRl"],
                 max([max(d["pairs"] or [0]) for d in arr]), arr[-1]["spd"],
                 peak / math.hypot(311.2, 878.1)))
    print("\nPAGEERRORS:", s.pageerrors[:3])
