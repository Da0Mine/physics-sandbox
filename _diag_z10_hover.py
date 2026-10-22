# -*- coding: utf-8 -*-
"""_diag_z10_hover.py —— 逐字照抄 rec_2026-10-19-16-00-30.json 左组几何，在**当前构建**上量抽搐。

录屏事实（16:00:30，构建 ≈ z4/z5，**早于 z8 携带与 z9 静止锁**）：
  bar1 (439,391.5) a=-0.7854 hw=130 hh=9 ｜ 球 (411.99,353.9) r=31.25 e=0 μ=0.08 vx=-10.8
  · 两件器件 3.1s 一动不动；球 x 在 410.93..412.60 抖（幅 1.67px）、角度 -0.158..0.003 rad
    翻个不停；帧间峰值速度 ~30px/s；**sl=None（醒着）**。
  · 几何上球心到 bar1 表面垂距 = 45.68 - 9 = 36.68 ⇒ 与球半径 31.25 差 5.4px
    —— 醒着却不掉 ⇒ 一定有东西在托/在抖它。

本夹具用产品自己的 API（makeGround/mkBoundary）建同样的场，看当前构建（含 z9b 静止锁）：
  A 谁都不动 240 帧：球掉不掉？抖不抖？W_STILL_STAT 动没动？
  B 若复现抖动 ⇒ 锁为什么没接住（窗口净位移 12 帧 >1px 的比例）。
"""
import json

from _harness import Suite

SETUP = r"""(cfg)=>{
  clearAll(); ensureMatter(); TIME_SCALE=0; GRAV=2600;
  W_STILL_ON=!!cfg.lock;
  /* bar1：中心(439,391.5)、a=-45°、130x18 —— 把角度烘进世界点（与产品存档/回放同口径） */
  var ca=Math.cos(-0.7854),sa=Math.sin(-0.7854),cx=439,cy=391.5;
  function w(lx,ly){return [cx+lx*ca-ly*sa, cy+lx*sa+ly*ca];}
  var pts=[w(-130,-9),w(130,-9),w(130,9),w(-130,9)];
  var G=mkBoundary(pts,{shape:'poly',closed:true});
  applyParam(G,PARAM_DEFS['wbounc'],0);
  applyParam(G,PARAM_DEFS['wfrict'],0.08);
  Matter.Body.setStatic(G.mb,true);
  /* 球：与录屏同位姿同参数，醒着 */
  var r=31.25,bp=[],k;
  for(k=0;k<32;k++){var a=k/32*6.2832;bp.push([cfg.bx+Math.cos(a)*r,cfg.by+Math.sin(a)*r]);}
  var B=mkBoundary(bp,{shape:'circle',rad:r,closed:true});
  applyParam(B,PARAM_DEFS['wbounc'],0);
  applyParam(B,PARAM_DEFS['wfrict'],0.08);
  Matter.Body.setPosition(B.mb,{x:cfg.bx,y:cfg.by});
  Matter.Body.setVelocity(B.mb,{x:(cfg.bvx||0)/60,y:0});
  Matter.Sleeping.set(B.mb,false);
  window.__D={B:B,G:G};
  window.__samp=function(){
    var mb=B.mb;
    return {bx:+B.x.toFixed(3),by:+B.y.toFixed(3),
      mx:+mb.position.x.toFixed(3),my:+mb.position.y.toFixed(3),
      vx:+(mb.velocity.x*60).toFixed(2),vy:+(mb.velocity.y*60).toFixed(2),
      spd:+(Math.hypot(mb.velocity.x,mb.velocity.y)*60).toFixed(2),
      om:+((mb.angularVelocity||0)*60).toFixed(2),
      th:+mb.angle.toFixed(3),slp:!!mb.isSleeping};
  };
  window.__step=function(n){
    var arr=[];
    for(var k=0;k<n;k++){
      var dt=1/60;
      stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
      wStillLock(B);
      arr.push(window.__samp());
    }
    return arr;
  };
  return {R:+(B.mb.circleRadius||0).toFixed(2),e:+(B.mb.restitution||0).toFixed(3),lock:W_STILL_ON};
}"""

def run(pg, name, lock, n=240, bx=411.99, by=353.9, bvx=-10.8):
    pg.goto(s.url); pg.wait_for_timeout(450)
    st = pg.evaluate(SETUP, {"lock": lock, "bx": bx, "by": by, "bvx": bvx})
    arr = pg.evaluate("(n)=>window.__step(n)", n)
    stat = pg.evaluate("()=>W_STILL_STAT")
    xs = [d["bx"] for d in arr]
    ys = [d["by"] for d in arr]
    print("\n=== %s ｜ lock=%s ｜ %s ===" % (name, lock, json.dumps(st)))
    print("   B.x %.2f..%.2f（幅 %.2f）｜ B.y %.2f..%.2f ｜ mb==B? %s"
          % (min(xs), max(xs), max(xs) - min(xs), min(ys), max(ys),
             all(abs(d["bx"] - d["mx"]) < 1e-6 for d in arr)))
    tail = arr[-60:]
    print("   后60帧：x 幅 %.3f ｜ |v|max %.2f ｜ 末帧 睡=%s |v|=%.2f ω=%.2f"
          % (max(d["bx"] for d in tail) - min(d["bx"] for d in tail),
             max(d["spd"] for d in tail), arr[-1]["slp"], arr[-1]["spd"], arr[-1]["om"]))
    print("   W_STILL_STAT = %s" % json.dumps(stat))
    print("   抽样（每 20 帧）：")
    for k, d in enumerate(arr):
        if k % 20 and k < len(arr) - 6:
            continue
        print("     %3d B.x=%8.2f B.y=%7.2f vx=%7.2f vy=%7.2f |v|=%6.2f ω=%6.2f th=%7.3f 睡=%s"
              % (k, d["bx"], d["by"], d["vx"], d["vy"], d["spd"], d["om"], d["th"], d["slp"]))
    return dict(arr=arr, xspan=max(xs) - min(xs), stat=stat, sleep=arr[-1]["slp"],
                tailspan=max(d["bx"] for d in tail) - min(d["bx"] for d in tail))


s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url); pg.wait_for_timeout(500)
    a = run(pg, "A 当前构建 · 录屏原位（悬空3px）· 谁都不动 240 帧", True, 240, 411.7, 353.8, -21.2)
    # ★真接触臂：球心放到 斜面法向 9+R_eff(33.58) 处 ⇒ 与斜面正好相切（用户看到的"贴着"）
    c = run(pg, "C 当前构建 · 真接触（贴着斜面）", True, 240, 408.89, 361.39, 0)
    b = run(pg, "A' 锁关（对照）", False)
    print("\n==== 汇总 ====")
    for nm, r in (("锁开·悬空位", a), ("锁开·真接触", c), ("锁关·悬空位", b)):
        print("  %-10s 全程 x 幅 %6.3f ｜ 后60帧 x 幅 %6.3f ｜ 末睡=%s ｜ STAT=%s"
              % (nm, r["xspan"], r["tailspan"], r["sleep"], json.dumps(r["stat"])))
    print("\nPAGEERRORS:", s.pageerrors[:3])
