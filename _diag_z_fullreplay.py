# -*- coding: utf-8 -*-
"""_diag_z_fullreplay.py —— 从录屏**第 0 帧**重建，整段跑 2.4s，与实拍逐帧对表。

为什么必须整段跑：前几个探针都是「从冲击前一帧建场再步进」，结果与实拍完全不符
（实拍一帧内 |v| 931→1501，回放却把球死死停住）。原因可能是 mid-flight 建场丢了状态，
也可能是夹具还有别的错。**唯一能证明夹具可信的办法：从第 0 帧跑过去，轨迹能对上实拍。**

判据：逐帧比 (x,y) 残差。到冲击帧（t≈2410）残差仍 < 2px ⇒ 夹具可信，冲击那一刻的分歧就是真 bug。
"""
import json
import os

from _harness import Suite

HERE = os.path.dirname(os.path.abspath(__file__))
REC = "D:/111临时文件/rec_2026-10-19-11-10-00.json"
rec = json.load(open(REC, encoding="utf-8"))
frames = rec["frames"]
f0 = frames[0]
print("start frame t=%s nb=%d" % (f0["t"], len(f0["bs"])))
ball0 = [b for b in f0["bs"] if b.get("s") == "circle"]
print("ball@0:", json.dumps(ball0[0], ensure_ascii=False)[:300] if ball0 else "NONE")

SETUP = r"""([rec,frame])=>{
  window.__repro.buildFrame({meta:rec.meta,build:frame,t0:frame},frame);
  TIME_SCALE=0; GRAV=2600;
  var B=null;
  for(var i=0;i<bodies.length;i++)if(bodies[i]&&bodies[i].wshape==='circle'){B=bodies[i];break;}
  if(!B)return {err:'no ball'};
  window.__D={ball:B};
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
          n:bodies.length};
}"""

s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(550)
    pg.add_script_tag(path=os.path.join(HERE, "_repro_loader.js"))
    st = pg.evaluate(SETUP, [rec, f0])
    print("setup:", st)
    if st.get("err"):
        raise SystemExit(st["err"])
    print("\n   f   t_rec   rec(x,y)            sim(x,y)           Δ      rec|v|   sim|v|  recω   simω")
    for chunk in range(0, 160, 20):
        arr = pg.evaluate("(n)=>window.__step(n)", 20)
        for k, d in enumerate(arr):
            fi = chunk + k + 1
            if fi >= len(frames):
                break
            rf = frames[fi]
            rb = [b for b in rf["bs"] if b.get("s") == "circle"]
            if not rb:
                continue
            rb = rb[0]
            dx = d["x"] - rb["x"]
            dy = d["y"] - rb["y"]
            dd = (dx * dx + dy * dy) ** 0.5
            flag = "  <<< 分歧" if dd > 8 else ""
            print("  %3d %6.0f  (%7.2f,%7.2f)  (%7.2f,%7.2f) %6.2f  %7.1f %7.1f %6.2f %6.2f%s"
                  % (fi, rf["t"], rb["x"], rb["y"], d["x"], d["y"], dd,
                     (rb["vx"] ** 2 + rb["vy"] ** 2) ** 0.5, d["spd"], rb.get("om", 0), d["om"], flag))
    print("\nPAGEERRORS:", s.pageerrors[:3])
