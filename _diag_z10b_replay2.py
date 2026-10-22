# -*- coding: utf-8 -*-
"""_diag_z9b_replay.py —— 拿**用户最新的录屏场景**量 R143-z9 静止锁的效果。

录屏 `rec_2026-10-19-14-27-58.json`（442 帧 / 7.35s / 1432x751）事实：
  · 左组：bar0 (448,206.5) a=-π、bar1 (439,391.5) a=-45°、球 (411.6,353.9)；
  · 右上：1022.2,468.5 / 977.8,331.7(+,135°)、球 (1021.1,423.4)。
  ★左侧三件**整整 7.35s 一动没动**，而那枚球 x 一直在 411.3~412.6 之间来回、
    角度在 -0.178~+0.036 rad 之间翻——正是「位置不动而速度一直有」。
  ⇒ 用户说的「往上移就又开始弹」很可能只是**把已有的抖动看成"弹"**，器件移动不是因。

四臂（逐字抄第 0 帧建场）：
  S 锁开 · 谁都不动      —— 期望：尾窗 x 幅 ≈0、球睡着
  S' 锁关 · 谁都不动     —— 负对照：抖动必须留着（否则这把尺子量不到锁）
  U 锁开 · bar1 上移 2px/帧 x 60，再静置 60
  D 锁开 · bar1 下移 2px/帧 x 60，再静置 60
量：球相对 host 的偏移、峰值 |v|、尾窗 |v|、是否睡着、x 尾窗幅。
"""
import json
import os

from _harness import Suite

HERE = os.path.dirname(os.path.abspath(__file__))
REC = "D:/111临时文件/rec_2026-10-20-12-13-47.json"
rec = json.load(open(REC, encoding="utf-8"))
frame = rec["frames"][0]

SETUP = r"""([rec,frame,cfg])=>{
  window.__repro.buildFrame({meta:rec.meta,build:frame,t0:frame},frame);
  TIME_SCALE=0; GRAV=2600;
  W_STILL_ON=!!cfg.lock;
  var B=null,G=null;
  for(var i=0;i<bodies.length;i++){
    var O=bodies[i];
    if(!O||!O.mb)continue;
    if(O.wshape==='circle'&&Math.abs(O.x-411.7)<8)B=O;           // 左组那枚卡住的球
    else if(Math.abs(O.x-439)<5&&Math.abs(O.y-391.5)<40)G=O;     // bar1（45°）
  }
  if(!B||!G)return {err:'no ball/host'};
  /* ★录屏首帧 `sl:1` = 那个球是**睡着**的；不还原这一步，重建场面里它会立刻顺着 45° 杆滑走
   *   （实测滑到 x=33 掉地），与录屏「7.35s 一直待在 411~412」完全相反 ⇒ 夹具失效。 */
  var rb=null,q;
  for(q=0;q<frame.bs.length;q++)if(Math.abs(frame.bs[q].x-411.61)<1&&frame.bs[q].s==='circle')rb=frame.bs[q];
  if(rb&&rb.sl&&Matter.Sleeping&&Matter.Sleeping.set)Matter.Sleeping.set(B.mb,true);
  window.__D={B:B,G:G};
  window.__off=function(){
    return {dx:+(B.mb.position.x-G.mb.position.x).toFixed(3),
            dy:+(B.mb.position.y-G.mb.position.y).toFixed(3)};
  };
  window.__samp=function(){
    var mb=B.mb;
    return {x:+mb.position.x.toFixed(3),y:+mb.position.y.toFixed(3),
      vx:+(mb.velocity.x*60).toFixed(2),vy:+(mb.velocity.y*60).toFixed(2),
      spd:+(Math.hypot(mb.velocity.x,mb.velocity.y)*60).toFixed(2),
      om:+((mb.angularVelocity||0)*60).toFixed(2),slp:!!mb.isSleeping,
      gy:+G.mb.position.y.toFixed(2)};
  };
  window.__step=function(n,dy){
    var arr=[];
    for(var k=0;k<n;k++){
      var dt=1/60;
      stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
      arr.push(window.__samp());
      if(dy){
        /* 与产品拖拽路径同序：先 carry（按 目标-当前 的位移），再 setPosition 到目标 */
        if(!G.mb.isStatic)Matter.Body.setStatic(G.mb,true);
        wCarryHosts(G,0,dy);
        Matter.Body.setPosition(G.mb,{x:G.mb.position.x,y:G.mb.position.y+dy});
        G.y=G.mb.position.y;
      }
    }
    return arr;
  };
  return {ball:{x:+B.x.toFixed(2),y:+B.y.toFixed(2),R:+(B.mb.circleRadius||0).toFixed(2),
                e:+(B.mb.restitution||0).toFixed(3)},
          host:{x:+G.x.toFixed(1),y:+G.y.toFixed(1),th:+(G.th||0).toFixed(3),
                static:!!G.mb.isStatic},
          off:window.__off(), lock:W_STILL_ON};
}"""


def run(pg, name, lock, dy, n1, n2=0):
    pg.goto(s.url)
    pg.wait_for_timeout(450)
    pg.add_script_tag(path=os.path.join(HERE, "_repro_loader.js"))
    st = pg.evaluate(SETUP, [rec, frame, {"lock": lock, "dy": dy}])
    if st.get("err"):
        print(name, "ERR", st["err"])
        return None
    a1 = pg.evaluate("([n,dy])=>window.__step(n,dy)", [n1, dy])
    a2 = pg.evaluate("([n,dy])=>window.__step(n,dy)", [n2, 0]) if n2 else []
    arr = a1 + a2
    off1 = pg.evaluate("()=>window.__off()")
    n_tail = 40
    tail = arr[-n_tail:]
    xs = [d["x"] for d in tail]
    spd = [d["spd"] for d in arr]
    print("\n=== %s ｜ lock=%s dy=%+.1f 帧数 %d+%d ===" % (name, lock, dy, n1, n2))
    print("   基线 off=%s  host=%s" % (json.dumps(st["off"]), json.dumps(st["host"])))
    print("   末态 off=%s  x=%.2f y=%.2f |v|=%.1f 睡=%s"
          % (json.dumps(off1), arr[-1]["x"], arr[-1]["y"], arr[-1]["spd"], arr[-1]["slp"]))
    print("   峰值|v|=%.1f ｜ 尾40帧 x 幅=%.3f ｜ 尾40帧 |v|max=%.1f ｜ y 范围 %.1f..%.1f"
          % (max(spd), max(xs) - min(xs), max(d["spd"] for d in tail),
             min(d["y"] for d in arr), max(d["y"] for d in arr)))
    print("   逐帧抽样：")
    for k, d in enumerate(arr):
        if k % 20 and k < len(arr) - 8:
            continue
        print("     %3d  x=%8.2f y=%8.2f vx=%7.2f vy=%7.2f |v|=%6.2f gy=%7.1f 睡=%s"
              % (k, d["x"], d["y"], d["vx"], d["vy"], d["spd"], d["gy"], d["slp"]))
    return dict(st=st, arr=arr, off1=off1, tail=xs, xspan=max(xs) - min(xs),
                peak=max(spd), tailv=max(d["spd"] for d in tail),
                sleep=arr[-1]["slp"])


s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(500)

    S = run(pg, "S  锁开 · 谁都不动（基线）", True, 0, 180)
    Sn = run(pg, "S' 锁关 · 谁都不动（负对照）", False, 0, 180)
    U = run(pg, "U  锁开 · bar1 上移 2px/帧", True, -2, 60, 60)
    D = run(pg, "D  锁开 · bar1 下移 2px/帧", True, +2, 60, 60)

    print("\n==== 汇总 ====")
    for nm, r in (("S 锁开", S), ("S' 锁关", Sn), ("U 上移", U), ("D 下移", D)):
        if not r:
            continue
        print("  %-8s 尾40帧 x 幅 %6.3f ｜ 峰值|v| %7.1f ｜ 尾 |v|max %6.1f ｜ 睡=%s ｜ 末 off=%s"
              % (nm, r["xspan"], r["peak"], r["tailv"], r["sleep"], json.dumps(r["off1"])))
    print("\n  偏移变化（相对 host 的球位）：")
    for nm, r in (("U 上移", U), ("D 下移", D)):
        if not r:
            continue
        b = r["st"]["off"]
        print("    %-6s dx %+7.3f → %+7.3f ｜ dy %+7.3f → %+7.3f"
              % (nm, b["dx"], r["off1"]["dx"], b["dy"], r["off1"]["dy"]))
    print("\nPAGEERRORS:", s.pageerrors[:3])
