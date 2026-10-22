# -*- coding: utf-8 -*-
"""_diag_z8b_slidedrag.py —— 复现用户的规律：**45° 地面器件上放着球，上下移动器件**。

用户原话：
  「在地面器件上面有物体的时候上下移动地面器件，就会有几率触发各种随机bug，
    要不就是上面的球一放上去就往右滑，要不就是轻轻放上去，结果弹起来老高」
  「把地面器件往上移 bug 就铁定会发生，往下移就会使bug消失」

场景逐字抄录制 `rec_2026-10-19-13-47-39.json`：
  · bar1 = 地面器件 (439, 391.5)、`a = −0.7854`（−45°）、260×18、fixed；
  · ball = r 31.25（体半径 33.58 含墨）在 (412.54, 354.23) —— **坐在 bar1 的上表面**；
  · 拖动路径用产品自己的那一条：`Matter.Body.setPosition(mb,{x,y})`（不传 updateVelocity）。

对照：
  U 上移（每帧 −2px）／D 下移（每帧 +2px）／S 不动（基线）
判据：
  · **位置**：器件只上下动，球心 x 应当**一点不变**（被平台原样托着）；
  · **速度**：球应当读 ~0；若读到几十 px/s 且 x 单向漂移 ⇒ 就是用户说的"往右滑"。
"""
import json
import math

from _harness import Suite

SETUP = r"""(cfg)=>{
  clearAll(); ensureMatter(); TIME_SCALE=0; GRAV=2600;
  W_EGATE_ON=!!cfg.gate;
  var G=makeGround(cfg.gx,cfg.gy,260);
  G.th=cfg.gth;
  Matter.Body.setStatic(G.mb,true);
  Matter.Body.setPosition(G.mb,{x:G.x,y:G.y});
  Matter.Body.setAngle(G.mb,cfg.gth);
  applyParam(G,PARAM_DEFS['wbounc'],0);
  applyParam(G,PARAM_DEFS['wfrict'],0.08);
  var r=31.25,pts=[];
  for(var k=0;k<32;k++){var a=k/32*6.2832;pts.push([cfg.bx+Math.cos(a)*r,cfg.by+Math.sin(a)*r]);}
  var B=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  applyParam(B,PARAM_DEFS['wbounc'],0);
  applyParam(B,PARAM_DEFS['wfrict'],0.08);
  Matter.Body.setPosition(B.mb,{x:cfg.bx,y:cfg.by});
  Matter.Body.setVelocity(B.mb,{x:0,y:0});
  Matter.Sleeping.set(B.mb,false);
  window.__D={B:B,G:G,x0:0};
  window.__samp=function(){
    var mb=B.mb;
    return {x:+mb.position.x.toFixed(3),y:+mb.position.y.toFixed(3),
      vx:+(mb.velocity.x*60).toFixed(2),vy:+(mb.velocity.y*60).toFixed(2),
      spd:+(Math.hypot(mb.velocity.x,mb.velocity.y)*60).toFixed(2),
      om:+(mb.angularVelocity*60).toFixed(2),
      gy:+G.mb.position.y.toFixed(2),gvy:+(G.mb.velocity.y*60).toFixed(2),
      n:MW.engine.pairs.list.filter(function(p){
        return (p.bodyA===mb||p.bodyB===mb)&&p.isActive&&p.collision;}).length};
  };
  window.__stepMove=function(n,dy){
    var arr=[];
    for(var k=0;k<n;k++){
      var dt=1/60, ny=G.mb.position.y+dy;
      Matter.Body.setPosition(G.mb,{x:G.mb.position.x,y:ny});
      Matter.Sleeping.set(B.mb,false);      // 球必须醒着（用户"刚放上去"时就是醒的）
      stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
      arr.push(window.__samp());
    }
    return arr;
  };
  return {ballE:+(B.mb.restitution||0).toFixed(3),R:+(B.mb.circleRadius||0).toFixed(2),
          gate:W_EGATE_ON,gStatic:!!G.mb.isStatic};
}"""

SCENE = dict(gx=439, gy=391.5, gth=-0.7854, bx=412.54, by=340.0)


def run(pg, name, dy, gate=True, n_land=45, n_move=30):
    cfg = dict(SCENE); cfg["gate"] = gate
    st = pg.evaluate(SETUP, cfg)
    land = pg.evaluate("(n)=>window.__stepMove(n,0)", n_land)
    pre = land[-1]
    arr = pg.evaluate("([n,dy])=>window.__stepMove(n,dy)", [n_move, dy])
    xs = [d["x"] for d in arr]
    sp = [d["spd"] for d in arr]
    print("\n=== %s ｜ 每帧 dy=%+.1f ｜ 闸=%s ===" % (name, dy, "开" if gate else "关"))
    print("  落定时: 球(%.2f,%.2f) |v|=%.2f 接触=%d ｜ 器件 vy=%+.2f"
          % (pre["x"], pre["y"], pre["spd"], pre["n"], pre["gvy"]))
    print("   帧   球x      球y      球vx     球vy    |v|      ω     接触  器件y")
    for k, d in enumerate(arr):
        if k % 3 and k > 9:
            continue
        print("  %3d %8.2f %8.2f %8.2f %8.2f %7.2f %7.2f %4d %8.1f"
              % (k, d["x"], d["y"], d["vx"], d["vy"], d["spd"], d["om"], d["n"], d["gy"]))
    print("  ⇒ 球心 x 漂移 %+.3f px ｜ 峰值|v|=%.1f ｜ vx 范围 %+.1f..%+.1f"
          % (xs[-1] - pre["x"], max(sp), min(d["vx"] for d in arr), max(d["vx"] for d in arr)))
    return dict(pre=pre, arr=arr, dx=xs[-1] - pre["x"], peak=max(sp))


s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url); pg.wait_for_timeout(500)
    base = run(pg, "S 不动（基线）", 0.0)
    pg.goto(s.url); pg.wait_for_timeout(400)
    up = run(pg, "U 上移 2px/帧", -2.0)
    pg.goto(s.url); pg.wait_for_timeout(400)
    dn = run(pg, "D 下移 2px/帧", +2.0)
    pg.goto(s.url); pg.wait_for_timeout(400)
    up8 = run(pg, "U 上移 8px/帧（更快的拖）", -8.0)
    print("\n==== 汇总 ====")
    for nm, r in (("不动", base), ("上移2", up), ("下移2", dn), ("上移8", up8)):
        print("  %-6s x 漂移 %+7.3f px ｜ 峰值 |v| %6.1f" % (nm, r["dx"], r["peak"]))
    print("\nPAGEERRORS:", s.pageerrors[:3])
