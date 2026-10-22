# -*- coding: utf-8 -*-
"""_diag_z_rollprobe.py —— 逐子步抓 `circleRollStep` 的 `pca / wt / slip / dw`。

怀疑链（来自实拍指纹，不是猜）：
  实拍 t=2427 的球速 |v|=1501、ω=-20.86（= -0.3477 rad/step），
  而 **|ω|·R = 0.3477 × 72.33 × 60 = 1509 px/s ≈ |v|** —— 球是**按纯滚动**被甩出去的。
  ⇒ 能量不是碰撞给的，是被"无滑移目标角速度" `wt` 撑大的：
      `wt = ((ov-v)·t + ow·pcb)/pca`，`pca` 本该 = 球半径 R；
      一旦 `supports[0]` 落在球心附近（球被夹在两根斜杆之间、支撑点是杆的顶点），
      `pca` 会塌成个位数 ⇒ `wt` 放大十几倍 ⇒ 下一子步摩擦把这么大的 ω 换成平动 = 弹飞。

本探针只量不改：包装 `circleRollStep` / `impAt`，把每子步的
  best(|n_y|)、rl(支撑点到球心距离)、pca、wt、slip、写进去的 dw 全打出来。
"""
import json
import os

from _harness import Suite

HERE = os.path.dirname(os.path.abspath(__file__))
REC = "D:/111临时文件/rec_2026-10-19-11-10-00.json"
rec = json.load(open(REC, encoding="utf-8"))
frame = min(rec["frames"], key=lambda f: abs(f["t"] - 2394))

SETUP = r"""([rec,frame,e0])=>{
  window.__repro.buildFrame({meta:rec.meta,build:frame,t0:frame},frame);
  TIME_SCALE=0; GRAV=2600;
  var B=null;
  for(var i=0;i<bodies.length;i++)if(bodies[i]&&bodies[i].wshape==='circle'){B=bodies[i];break;}
  if(e0)applyParam(B,PARAM_DEFS['wbounc'],0);
  window.__D={ball:B,log:[]};
  var orig=window.circleRollStep;
  window.circleRollStep=function(list,dt){
    if(list&&window.__D){
      var mb=window.__D.ball.mb;
      var pl=(MW&&MW.engine&&MW.engine.pairs&&MW.engine.pairs.list)||[];
      var rec1={vx:+(mb.velocity.x*60).toFixed(1),vy:+(mb.velocity.y*60).toFixed(1),
                om:+(mb.angularVelocity*60).toFixed(2),pairs:[]};
      for(var k=0;k<pl.length;k++){
        var p=pl[k];
        if(p.bodyA!==mb&&p.bodyB!==mb)continue;
        if(!p.isActive||!p.collision||!p.collision.supports||!p.collision.supports.length)continue;
        var P=p.collision.supports[0];
        var rx=P.x-mb.position.x,ry=P.y-mb.position.y;
        rec1.pairs.push({rl:+Math.hypot(rx,ry).toFixed(2),
                         nx:+(rx/Math.hypot(rx,ry)).toFixed(3),
                         ny:+(ry/Math.hypot(rx,ry)).toFixed(3)});
      }
      window.__D.log.push(rec1);
    }
    return orig.apply(this,arguments);
  };
  var oimp=window.impAt;
  window.__impAt=oimp;
  window.__impLog=[];
  window.impAt=function(b,dx,dy,dw){
    if(window.__D&&b===window.__D.ball.mb)
      window.__impLog.push({dx:+dx.toFixed(4),dy:+dy.toFixed(4),dw:+dw.toFixed(5)});
    return oimp.apply(this,arguments);
  };
  window.__samp=function(){
    var mb=window.__D.ball.mb;
    return {x:+mb.position.x.toFixed(2),y:+mb.position.y.toFixed(2),
            vx:+(mb.velocity.x*60).toFixed(1),vy:+(mb.velocity.y*60).toFixed(1),
            spd:+(Math.hypot(mb.velocity.x,mb.velocity.y)*60).toFixed(1),
            om:+(mb.angularVelocity*60).toFixed(2)};
  };
  window.__step=function(n){
    var arr=[];
    for(var k=0;k<n;k++){
      var dt=1/60;
      stepPhysics(dt); stepMatter(dt); stepSprings(dt); collideBodies(); stepGravity(dt);
      arr.push(window.__samp());
    }
    return arr;
  };
  return {ballE:+(B.mb.restitution||0).toFixed(3),R:+(B.mb.circleRadius||0).toFixed(2),
          wBounc:B.wBounc};
}"""

s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    for e0 in (False, True):
        pg.goto(s.url)
        pg.wait_for_timeout(550)
        pg.add_script_tag(path=os.path.join(HERE, "_repro_loader.js"))
        st = pg.evaluate(SETUP, [rec, frame, e0])
        arr = pg.evaluate("()=>window.__step(4)")
        log = pg.evaluate("()=>window.__D.log")
        imps = pg.evaluate("()=>window.__impLog")
        print("\n================ e 显式设 0 ? %s | 球 e=%s R=%s ================" %
              (e0, st["ballE"], st["R"]))
        for k, d in enumerate(arr):
            print("  f%d  (%7.2f,%7.2f) v=(%8.1f,%8.1f) |v|=%7.1f ω=%+7.2f"
                  % (k, d["x"], d["y"], d["vx"], d["vy"], d["spd"], d["om"]))
        print("  --- circleRollStep 每子步（v/ω 是调用**前**的读数）---")
        for k, r in enumerate(log[:24]):
            ps = " ".join("rl=%.1f n=(%.2f,%.2f)" % (p["rl"], p["nx"], p["ny"]) for p in r["pairs"])
            print("   s%02d v=(%7.1f,%7.1f) ω=%+7.2f | %s" % (k, r["vx"], r["vy"], r["om"], ps))
        print("  --- impAt 写入（dx,dy 是 px/子步；dw 是 rad/子步）---")
        for k, r in enumerate(imps[:16]):
            print("   i%02d d=(%+.4f,%+.4f) dw=%+.5f  ⇒ Δv=(%+.1f,%+.1f)px/s  Δω=%+.1f"
                  % (k, r["dx"], r["dy"], r["dw"], r["dx"] * 60, r["dy"] * 60, r["dw"] * 60))
    print("\nPAGEERRORS:", s.pageerrors[:3])
