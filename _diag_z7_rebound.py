# -*- coding: utf-8 -*-
"""_diag_z7_rebound.py —— 单一撞击的**回弹率**：e=0 的球正面撞 −45° 地面器件。

用户最新录屏 `rec_2026-10-19-13-11-46.json` 里最干净的一发（t=1912 → 1928）：
  撞前 (263.8, 416.9) |v|=**493.1**，撞后 (−227.2, −360.4) |v|=**426.0**，
  两步方向**共线反号**（263.8/416.9 = 0.633，227.2/360.4 = 0.630）⇒ 回弹率 **0.864**。
  而球/两块器件都是 **e=0**（`wBounc=0`，`effRest=0`，`rf=0`）。
  ★为什么这个数不可能是"法向投影"：
     bar2 是 −45°，法向 n=(0.707,0.707)；入射法向分量 = 263.8*0.707+416.9*0.707 = **480.9**，
     切向分量 = 109.2。e=0 时正确结果是"只剩切向" = 109.2px/s（方向沿 (−0.707,0.707)）。
     实测 426.0 —— 是**整条速度矢量反号 ×0.864**，不是任何单一接触的法向投影。

本探针把这一发单独拎出来：只有一块 −45° 地面器件 + 一个 e=0 的球，从**已接触**开始，
给 (263.8,416.9) 的初速，量：
  ① `pair.restitution`（该是 0）；
  ② 撞后 |v| 与"只保留切向"的理论值 109.2 的比；
  ③ 若回弹率仍是 0.86 ⇒ 复现成功，再逐通道消融。
"""
import json
import math
import sys

from _harness import Suite

SETUP = r"""(cfg)=>{
  clearAll(); ensureMatter(); TIME_SCALE=0; GRAV=2600;
  var G=makeGround(cfg.gx,cfg.gy,260);
  G.th=cfg.gth;
  Matter.Body.setStatic(G.mb,true);
  Matter.Body.setPosition(G.mb,{x:G.x,y:G.y});
  Matter.Body.setAngle(G.mb,cfg.gth);
  applyParam(G,PARAM_DEFS['wbounc'],0);
  applyParam(G,PARAM_DEFS['wfrict'],0.08);
  if(cfg.two){                        // ★录屏里球同时压着 bar0(57.67°) 与 bar2(−45°)
    var G0=makeGround(555,281.5,260);
    G0.th=1.0066;
    Matter.Body.setStatic(G0.mb,true);
    Matter.Body.setPosition(G0.mb,{x:G0.x,y:G0.y});
    Matter.Body.setAngle(G0.mb,1.0066);
    applyParam(G0,PARAM_DEFS['wbounc'],0);
    applyParam(G0,PARAM_DEFS['wfrict'],0.08);
  }
  var r=70,pts=[];
  for(var k=0;k<32;k++){var a=k/32*6.2832;pts.push([cfg.bx+Math.cos(a)*r,cfg.by+Math.sin(a)*r]);}
  var B=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  applyParam(B,PARAM_DEFS['wbounc'],0);
  applyParam(B,PARAM_DEFS['wfrict'],0.08);
  Matter.Body.setPosition(B.mb,{x:cfg.bx,y:cfg.by});
  Matter.Body.setVelocity(B.mb,{x:cfg.bvx/60,y:cfg.bvy/60});
  Matter.Body.setAngularVelocity(B.mb,(cfg.bom||0)/60);
  Matter.Sleeping.set(B.mb,false);
  window.__D={B:B,G:G,peak:0};
  window.__samp=function(){
    var mb=B.mb;
    var sp=Math.hypot(mb.velocity.x,mb.velocity.y)*60;
    if(sp>window.__D.peak)window.__D.peak=sp;
    var o={x:+mb.position.x.toFixed(2),y:+mb.position.y.toFixed(2),
      vx:+(mb.velocity.x*60).toFixed(1),vy:+(mb.velocity.y*60).toFixed(1),
      spd:+sp.toFixed(1),om:+(mb.angularVelocity*60).toFixed(2),pairs:[]};
    var pl=(MW&&MW.engine&&MW.engine.pairs&&MW.engine.pairs.list)||[];
    for(var i=0;i<pl.length;i++){
      var p=pl[i];
      if(p.bodyA!==mb&&p.bodyB!==mb)continue;
      if(!p.collision)continue;
      var c=p.collision,cp=c.penetration||{x:0,y:0};
      o.pairs.push({pen:+Math.hypot(cp.x,cp.y).toFixed(2),
                    nx:+(c.normal?c.normal.x:0).toFixed(3),
                    ny:+(c.normal?c.normal.y:0).toFixed(3),
                    rest:+p.restitution.toFixed(3),act:!!p.isActive});
    }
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
  return {ballE:+(B.mb.restitution||0).toFixed(3),effRest:(typeof effRest==='function')?effRest(B):null,
          R:+(B.mb.circleRadius||0).toFixed(2),G_static:!!G.mb.isStatic,
          G_e:+G.mb.restitution.toFixed(3),G_th:+(G.th||0).toFixed(4)};
}"""

# 录屏那一发的实测值
VX, VY = 263.8, 416.9
VIN = math.hypot(VX, VY)
N = (math.cos(-0.7854 + math.pi / 2), math.sin(-0.7854 + math.pi / 2))   # −45° 杆的法向
T = (-N[1], N[0])
vn = VX * N[0] + VY * N[1]
vt = VX * T[0] + VY * T[1]
print("入射 |v|=%.1f ｜ 法向分量 %.1f ｜ 切向分量 %.1f" % (VIN, vn, vt))
print("e=0 理论：只剩切向 ⇒ |v|' = %.1f（方向 (%.2f,%.2f)）" % (abs(vt), T[0] * (1 if vt > 0 else -1), T[1] * (1 if vt > 0 else -1)))

s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(500)
    TWO = ('two' in sys.argv)
    # ★起点必须用**撞击前一帧的实拍值**（t=1912: (635.05,251.59) v=(263.8,416.9)）：
    #   上一版从"已经静止在夹角里的位置"起步 ⇒ 两个接触都已满足 ⇒ 求解器直接把速度清零，
    #   测出来"停住"是**夹具把问题绕过去了**，不是产品行为。
    START = ('start' in sys.argv)
    bx, by = (635.05, 251.59) if START else (639.54, 258.67)
    cfg = dict(gx=690, gy=326.5, gth=-0.7854, bx=bx, by=by,
               bvx=VX, bvy=VY, bom=0, two=TWO)
    print("two bars =", TWO, "｜ 起点 =", (round(bx, 2), round(by, 2)))
    st = pg.evaluate(SETUP, cfg)
    print("setup:", json.dumps(st, ensure_ascii=False))
    arr = pg.evaluate("()=>window.__step(8)")
    print("\n  f   x        y        vx      vy     |v|    ω     pairs")
    for k, d in enumerate(arr):
        ps = ";".join("pen=%.2f n=(%.2f,%.2f) e=%s" % (p["pen"], p["nx"], p["ny"], p["rest"])
                      for p in d["pairs"])
        dot = (d["vx"] * VX + d["vy"] * VY) / (math.hypot(d["vx"], d["vy"]) * VIN or 1)
        print("  %d %8.2f %8.2f %7.1f %7.1f %6.1f %6.2f  %-40s  vs入射 cos=%+.2f 比=%.3f"
              % (k, d["x"], d["y"], d["vx"], d["vy"], d["spd"], d["om"], ps, dot,
                 d["spd"] / VIN))
    print("\n★ 录屏实拍：撞后 |v|=426.0 ⇒ 比 0.864、与入射 cos=−1.000（完全反号）")
    print("PAGEERRORS:", s.pageerrors[:3])
