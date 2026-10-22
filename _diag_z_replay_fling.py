# -*- coding: utf-8 -*-
"""_diag_z_replay_fling.py —— 修好夹具后**重放**「弹性=0 一帧被甩出去 1501px/s」。

背景（这是本轮最贵的一条）：
  `_repro_loader.js` 的 `alignTo()` 把 W 体的角度**转了两次**（`mkBoundaryFromRec` 已把 a 烘进
  世界点，紧接着又 `setAngle(mb, a)`）⇒ 回放里所有转过角的地面器件，**看到的图形 ≠ 撞到的碰撞箱**。
  实测 bbox：bar0 要求 77.1×114.7、实际 66.9×124.4（=115.34°）；bar2 要求 98.3×98.3、实际
  11.3×132.3（=−90°，整根杆立起来）。这就是「夹具复现不出来」的真因（用户一眼看穿的那句）。
  已修：W 体一律 `setAngle(mb,0)`（几何在 pts 里）。

本探针：
  ① 用录屏 t≈2394 那一帧建场（球正在 (628.12,231.59) 以 (311.2,878.1) 下落，bar0 在 57.67°）；
  ② `TIME_SCALE=0` + 确定性步进，逐帧对比**录屏实拍**的 t=2410 / 2427；
  ③ 打印每一对的 pen / normal / restitution，锁定「一帧 +61% 能量」来自哪一条通道。
"""
import json
import os
import sys

from _harness import Suite

HERE = os.path.dirname(os.path.abspath(__file__))
REC = "D:/111临时文件/rec_2026-10-19-11-10-00.json"
rec = json.load(open(REC, encoding="utf-8"))
frame = min(rec["frames"], key=lambda f: abs(f["t"] - 2394))

SETUP = r"""([rec,frame])=>{
  window.__repro.buildFrame({meta:rec.meta,build:frame,t0:frame},frame);
  TIME_SCALE=0; GRAV=2600;
  var B=null;
  for(var i=0;i<bodies.length;i++)if(bodies[i]&&bodies[i].wshape==='circle'){B=bodies[i];break;}
  window.__D={ball:B};
  var out={n:bodies.length,ball:null,others:[]};
  out.ball={R:+(B.mb.circleRadius||0).toFixed(2),mbE:+B.mb.restitution.toFixed(3),
            wBounc:B.wBounc,wFrict:B.wFrict,mu:+B.mb.friction.toFixed(3),
            x:+B.mb.position.x.toFixed(2),y:+B.mb.position.y.toFixed(2),
            vx:+(B.mb.velocity.x*60).toFixed(1),vy:+(B.mb.velocity.y*60).toFixed(1),
            om:+(B.mb.angularVelocity*60).toFixed(2)};
  for(var j=0;j<bodies.length;j++){
    var O=bodies[j]; if(!O||O===B)continue;
    out.others.push({i:j,s:O.wshape||'poly',th:+(O.th||0).toFixed(3),
                     mbAng:+O.mb.angle.toFixed(3),e:+O.mb.restitution.toFixed(3),
                     mu:+O.mb.friction.toFixed(3),wF:O.wFrict,wB:O.wBounc,
                     static:!!O.mb.isStatic,fixed:!!O.fixed});
  }
  window.__samp=function(){
    var B=window.__D.ball,o={x:+B.mb.position.x.toFixed(2),y:+B.mb.position.y.toFixed(2),
      vx:+(B.mb.velocity.x*60).toFixed(2),vy:+(B.mb.velocity.y*60).toFixed(2),
      spd:+(Math.hypot(B.mb.velocity.x,B.mb.velocity.y)*60).toFixed(2),
      om:+(B.mb.angularVelocity*60).toFixed(2),pairs:[]};
    var pl=(MW&&MW.engine&&MW.engine.pairs&&MW.engine.pairs.list)||[];
    for(var i=0;i<pl.length;i++){
      var p=pl[i];
      if(p.bodyA!==B.mb&&p.bodyB!==B.mb)continue;
      var c=p.collision||{},pi=-1;
      var O=(p.bodyA===B.mb)?p.bodyB:p.bodyA;
      for(var q=0;q<bodies.length;q++)if(bodies[q]&&bodies[q].mb===O)pi=q;
      o.pairs.push({oi:pi,pen:+(Math.hypot(c.penetration?c.penetration.x:0,
                                             c.penetration?c.penetration.y:0)).toFixed(2),
                    nx:+(c.normal?c.normal.x:0).toFixed(3),ny:+(c.normal?c.normal.y:0).toFixed(3),
                    rest:+p.restitution.toFixed(3),act:!!p.isActive});
    }
    return o;
  };
  window.__step=function(n,dtIn){
    var arr=[];
    for(var k=0;k<n;k++){
      var dt=dtIn||(1/60);
      stepPhysics(dt); stepMatter(dt); stepSprings(dt); collideBodies(); stepGravity(dt);
      arr.push(window.__samp());
    }
    return arr;
  };
  return out;
}"""

DT = float(sys.argv[1]) if len(sys.argv) > 1 else 1 / 60.0
print("dt = %.5f s (%.0f fps)" % (DT, 1 / DT))

s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(600)
    pg.add_script_tag(path=os.path.join(HERE, "_repro_loader.js"))
    st = pg.evaluate(SETUP, [rec, frame])
    print("frame t=%s" % frame["t"])
    print("ball:", json.dumps(st["ball"], ensure_ascii=False))
    for d in st["others"]:
        print("  bar#%d %-5s th=%+.3f mbAng=%+.3f e=%.3f mu=%.3f wF=%s wB=%s static=%s fixed=%s"
              % (d["i"], d["s"], d["th"], d["mbAng"], d["e"], d["mu"], d["wF"], d["wB"],
                 d["static"], d["fixed"]))
    arr = pg.evaluate("(d)=>window.__step(8,d)", DT)
    print("\n  f  x        y        vx       vy      |v|     ω       pen  n / e")
    for k, d in enumerate(arr):
        ps = ";".join("#%s pen=%.2f n=(%.3f,%.3f) e=%s" % (p["oi"], p["pen"], p["nx"], p["ny"], p["rest"])
                      for p in d["pairs"])
        star = ""
        if k and d["spd"] > arr[k - 1]["spd"] * 1.2:
            star = "  <<< +%.0f%%" % ((d["spd"] / arr[k - 1]["spd"] - 1) * 100)
        print("  %d  %8.2f %8.2f %8.2f %8.2f %7.1f %7.2f  %s%s"
              % (k, d["x"], d["y"], d["vx"], d["vy"], d["spd"], d["om"], ps, star))
    print("\n【实拍对照】t=2410 (628.12,231.59) v=(311.2,878.1) ω=+4.30")
    print("            t=2427 (629.33,242.55) v=(-802.6,-1268.4) ω=-20.86  |v|=1501.0")
    print("PAGEERRORS:", s.pageerrors[:3])
