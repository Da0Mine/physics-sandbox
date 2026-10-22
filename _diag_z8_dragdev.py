# -*- coding: utf-8 -*-
"""_diag_z8_dragdev.py —— 用户给的规律：**地面器件往上移必炸、往下移就没事**。

用户原话（2026-10-19 21:56）：
  「我发现在地面器件上面有物体的时候上下移动地面器件，就会有几率触发各种随机bug，
    要不就是上面的球一放上去就往右滑，要不就是轻轻放上去，结果弹起来老高」
  「还有一个规律，把地面器件往上移 bug 就铁定会发生，往下移就会使bug消失」

录屏里量到的事实：
  · `rec_2026-10-19-13-47-39.json` 第 0 帧：bar0 (448,206.5) 的 `vy = **−30.33**`（正在往上移）；
    同一份 `rec_2026-10-19-13-55-23.json`：bar4 (1023.25,436.5) `vy = **−29.79**`（也在往上移）。
  · 而 47-39 里球 (412,354) 卡在 bar1(−45°) 上：**位置只抖 0.5px，`vx` 却在 −15.7 ↔ +18.9
    之间以 7 帧为周期逐位重复**，平均 +1.5px/帧 ⇒ 视觉上就是"原地颤 + 慢慢往右滑"。

假设（要验的就是它）：
  **静态体被"瞬移"时，Matter 会把它读成一个巨大的速度** —— `Body.updateVelocities` 用
  `position − positionPrev` 算速度，`setPosition` 若不搬 `positionPrev`，静态体就有了假速度；
  求解器的**相对速度**里就带上了这个假速度 ⇒ 球被"正在移动的墙"顶出去。
  往上移 ⇒ 假速度向上 ⇒ 相对接近 ⇒ 给球一个向上的冲量（弹得老高）；
  往下移 ⇒ 假速度向下 ⇒ 相对分离 ⇒ 求解器不给冲量（bug 消失）。

本探针把三种"移动方式"分开量（球压在器件上，器件每帧移 2px）：
  A `Matter.Body.setPosition(mb,pos)`            —— 产品 `setGroundEnds` 用的就是这个
  B `Matter.Body.setPosition(mb,pos,true)`       —— 显式更新速度（对照组）
  C 直接写 `mb.position.x/y += d`                —— 裸字段（另一条可能路径）
每种都试「上移 / 下移」，并打印**静态体自己的 `mb.velocity` 读数**。
"""
import json
import math

from _harness import Suite

SETUP = r"""(cfg)=>{
  clearAll(); ensureMatter(); TIME_SCALE=0; GRAV=2600;
  W_EGATE_ON=false;                       // ★先关掉上两轮加的闸，量"裸产品"的行为
  var G=makeGround(700,470,320);
  applyParam(G,PARAM_DEFS['wbounc'],0);
  applyParam(G,PARAM_DEFS['wfrict'],0.08);
  var r=70,pts=[];
  for(var k=0;k<32;k++){var a=k/32*6.2832;pts.push([700+Math.cos(a)*r,cfg.y+Math.sin(a)*r]);}
  var B=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  applyParam(B,PARAM_DEFS['wbounc'],0);
  applyParam(B,PARAM_DEFS['wfrict'],0.08);
  Matter.Body.setPosition(B.mb,{x:700,y:cfg.y});
  Matter.Body.setVelocity(B.mb,{x:0,y:0});
  Matter.Sleeping.set(B.mb,false);
  window.__D={B:B,G:G};
  window.__samp=function(){
    var mb=B.mb,gm=G.mb;
    return {x:+mb.position.x.toFixed(3),y:+mb.position.y.toFixed(3),
      vx:+(mb.velocity.x*60).toFixed(2),vy:+(mb.velocity.y*60).toFixed(2),
      spd:+(Math.hypot(mb.velocity.x,mb.velocity.y)*60).toFixed(2),
      om:+(mb.angularVelocity*60).toFixed(2),
      gy:+gm.position.y.toFixed(2),
      gvx:+(gm.velocity.x*60).toFixed(2),gvy:+(gm.velocity.y*60).toFixed(2),
      gpx:+gm.positionPrev.y.toFixed(2),
      n:MW.engine.pairs.list.filter(function(p){
        return (p.bodyA===mb||p.bodyB===mb)&&p.isActive&&p.collision;}).length};
  };
  /* 每帧：先把器件移 dy，再走一帧物理 */
  var cfgWake=true;
  window.__wakeAll=function(){cfgWake=true;};
  window.__stepMove=function(n,dy,mode){
    var arr=[],gm=G.mb;
    for(var k=0;k<n;k++){
      var dt=1/60, ny=gm.position.y+dy;
      if(mode==='A')Matter.Body.setPosition(gm,{x:700,y:ny});
      else if(mode==='B')Matter.Body.setPosition(gm,{x:700,y:ny},true);
      else {gm.position.y=ny;gm.positionPrev.y=ny;}
      if(cfgWake)Matter.Sleeping.set(B.mb,false);   // ★球必须是醒的：用户"刚放上去"时它就是醒的。
                                                    //   睡了 Matter 直接跳过它，量出来的是"穿透"，不是 bug。
      stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
      arr.push(window.__samp());
    }
    return arr;
  };
  return {ballE:+(B.mb.restitution||0).toFixed(3),R:+(B.mb.circleRadius||0).toFixed(2),
          gStatic:!!G.mb.isStatic};
}"""


def run(pg, name, dy, mode, n_land=40, n_move=24):
    st = pg.evaluate(SETUP, dict(y=300))
    land = pg.evaluate("(n)=>window.__stepMove(n,0,'A')", n_land)
    pre = land[-1]
    arr = pg.evaluate("([n,dy,mode])=>window.__stepMove(n,dy,mode)", [n_move, dy, mode])
    sp = [d["spd"] for d in arr]
    vx = [d["vx"] for d in arr]
    print("\n=== %s ｜ 每帧 dy=%+.1f ｜ mode=%s ===" % (name, dy, mode))
    print("  静止时: 球 y=%.2f |v|=%.2f 接触=%d ｜ 器件 mb.velocity=(%+.2f,%+.2f)"
          % (pre["y"], pre["spd"], pre["n"], pre["gvx"], pre["gvy"]))
    print("   帧  球y      球vx     球vy     |v|     球x      ω     器件y    器件vy   器件pPrevY")
    for k, d in enumerate(arr):
        if k % 2 and k > 10:
            continue
        print("  %3d %8.2f %8.2f %8.2f %7.1f %8.2f %7.2f %8.2f %8.2f %9.2f"
              % (k, d["y"], d["vx"], d["vy"], d["spd"], d["x"], d["om"],
                 d["gy"], d["gvy"], d["gpx"]))
    print("  ⇒ 峰值|v|=%.1f ｜ vx 范围 %+.1f..%+.1f ｜ 末速 %.1f"
          % (max(sp), min(vx), max(vx), sp[-1]))
    return dict(pre=pre, arr=arr, peak=max(sp))


s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(500)
    up_A = run(pg, "A 上移（setPosition 不更新速度）", -2.0, "A")
    dn_A = run(pg, "A 下移（同一条路径）", +2.0, "A")
    up_B = run(pg, "B 上移（setPosition 显式更新速度）", -2.0, "B")
    up_C = run(pg, "C 上移（裸写 position 字段）", -2.0, "C")
    print("\nPAGEERRORS:", s.pageerrors[:3])
