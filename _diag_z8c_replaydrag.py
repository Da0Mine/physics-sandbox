# -*- coding: utf-8 -*-
"""_diag_z8c_replaydrag.py —— 用**录屏自己的场景**复现「上下移动地面器件」的差别。

为什么换成录屏场景：我自己搭的 45° 夹具球会顺着斜面滑下去（那是正确物理），
测不到"被器件带着走/弹飞"。而 `rec_2026-10-19-13-47-39.json` 里球是**卡住的**
（位置 412.5/354.1、抖动 0.5px、7 帧一周期），拿它当基线最干净。

场景（逐字抄录制第 0 帧）：
  bar0 (448,206.5) a=−π 水平 fixed ｜ bar1 (439,391.5) a=−45° fixed ｜ ball r=31.25 (412.54,354.2)
对照三臂：
  S 谁都不动（基线）｜U 每帧把 bar1 上移 2px ｜D 每帧把 bar1 下移 2px
判据：球心 x 漂移 / 速度峰值。用户说 U 必炸、D 没事。
"""
import json
import os
import sys

from _harness import Suite

HERE = os.path.dirname(os.path.abspath(__file__))
REC = "D:/111临时文件/rec_2026-10-19-13-47-39.json"
rec = json.load(open(REC, encoding="utf-8"))
frame = rec["frames"][0]

SETUP = r"""([rec,frame,target])=>{
  window.__repro.buildFrame({meta:rec.meta,build:frame,t0:frame},frame);
  TIME_SCALE=0; GRAV=2600;
  var B=null,G=null;
  for(var i=0;i<bodies.length;i++){
    var O=bodies[i];
    if(!O||!O.mb)continue;
    if(O.wshape==='circle'&&Math.abs(O.x-412.54)<6){B=O;}  // ★场景里有两个圆，要左边卡住那个
    else if(Math.abs(O.x-439)<4&&Math.abs(O.y-391.5)<40){G=O;}  // bar1
  }
  if(!B)return {err:'no ball'};
  window.__D={B:B,G:G};
  window.__samp=function(){
    var mb=B.mb,o={x:+mb.position.x.toFixed(3),y:+mb.position.y.toFixed(3),
      vx:+(mb.velocity.x*60).toFixed(2),vy:+(mb.velocity.y*60).toFixed(2),
      spd:+(Math.hypot(mb.velocity.x,mb.velocity.y)*60).toFixed(2),
      om:+(mb.angularVelocity*60).toFixed(2),slp:!!mb.isSleeping,
      gy:G?+G.mb.position.y.toFixed(2):null,pairs:[]};
    var pl=(MW&&MW.engine&&MW.engine.pairs&&MW.engine.pairs.list)||[];
    for(var k=0;k<pl.length;k++){
      var p=pl[k];
      if(p.bodyA!==mb&&p.bodyB!==mb)continue;
      if(!p.collision)continue;
      var c=p.collision,cp=c.penetration||{x:0,y:0};
      o.pairs.push({pen:+Math.hypot(cp.x,cp.y).toFixed(2),
                    rest:+p.restitution.toFixed(2),act:!!p.isActive});
    }
    return o;
  };
  window.__stepMove=function(n,dy){
    var arr=[];
    for(var k=0;k<n;k++){
      if(G&&dy){
        Matter.Body.setPosition(G.mb,{x:G.mb.position.x,y:G.mb.position.y+dy});
        G.y=G.mb.position.y;
        B.mb.isSleeping=false;               // 球醒着（用户刚放上去的状态）
      }
      var dt=1/60;
      stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
      arr.push(window.__samp());
    }
    return arr;
  };
  return {ball:{x:+B.x.toFixed(2),y:+B.y.toFixed(2),R:+(B.mb.circleRadius||0).toFixed(2),
                e:+(B.mb.restitution||0).toFixed(3),wB:B.wBounc},
          gnd:G?{x:+G.x.toFixed(1),y:+G.y.toFixed(1),th:+(G.th||0).toFixed(3),
                 static:!!G.mb.isStatic,e:+(G.mb.restitution||0).toFixed(3)}:null,
          idx:target};
}"""


def run(pg, name, dy, target=1, n=60):
    st = pg.evaluate(SETUP, [rec, frame, target])
    if st.get("err"):
        print(name, "ERR", st["err"]); return None
    arr = pg.evaluate("([n,dy])=>window.__stepMove(n,dy)", [n, dy])
    xs = [d["x"] for d in arr]
    ys = [d["y"] for d in arr]
    sp = [d["spd"] for d in arr]
    print("\n=== %s ｜ dy=%+.1f ===" % (name, dy))
    print("   基线 ball=%s  gnd=%s" % (json.dumps(st["ball"], ensure_ascii=False),
                                        json.dumps(st["gnd"], ensure_ascii=False)))
    print("   帧   球x      球y      vx      vy     |v|    ω    接触(pen/e)")
    for k, d in enumerate(arr):
        if k % 6 and k > 12:
            continue
        ps = ";".join("pen=%.2f e=%s" % (p["pen"], p["rest"]) for p in d["pairs"])
        print("  %3d %8.2f %8.2f %7.1f %7.1f %6.1f %6.2f  %s"
              % (k, d["x"], d["y"], d["vx"], d["vy"], d["spd"], d["om"], ps))
    print("  ⇒ x 漂移 %+.2f px ｜ y 范围 %.2f..%.2f ｜ 峰值|v|=%.1f ｜ vx 范围 %+.1f..%+.1f"
          % (xs[-1] - xs[0], min(ys), max(ys), max(sp),
             min(d["vx"] for d in arr), max(d["vx"] for d in arr)))
    return dict(arr=arr, dx=xs[-1] - xs[0], dy=ys[-1] - ys[0], peak=max(sp),
                vxmin=min(d["vx"] for d in arr), vxmax=max(d["vx"] for d in arr))


s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url); pg.wait_for_timeout(550)
    pg.add_script_tag(path=os.path.join(HERE, "_repro_loader.js"))
    base = run(pg, "S 不动（基线）", 0.0)
    pg.goto(s.url); pg.wait_for_timeout(450)
    pg.add_script_tag(path=os.path.join(HERE, "_repro_loader.js"))
    up = run(pg, "U bar1 上移 2px/帧", -2.0)
    pg.goto(s.url); pg.wait_for_timeout(450)
    pg.add_script_tag(path=os.path.join(HERE, "_repro_loader.js"))
    dn = run(pg, "D bar1 下移 2px/帧", +2.0)
    print("\n==== 汇总 ====")
    for nm, r in (("不动", base), ("上移", up), ("下移", dn)):
        if r: print("  %-4s x 漂移 %+7.2f ｜ y 漂移 %+7.2f ｜ 峰值|v| %6.1f ｜ vx %+.1f..%+.1f"
                    % (nm, r["dx"], r["dy"], r["peak"], r["vxmin"], r["vxmax"]))
    print("\nPAGEERRORS:", s.pageerrors[:3])
