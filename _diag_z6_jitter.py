# -*- coding: utf-8 -*-
"""_diag_z6_jitter.py —— 「e=0 却停不下来」：球卡在两根地面器件夹角里的自持振颤。

用户最新录屏 `rec_2026-10-19-13-11-46.json`：
  「我这里调的这个球的弹性是所有的弹性都为0，不应该撞到那个地面器件就立即停止运动吗，
    怎么还弹了几下」

录屏里量到的事实（先看清"弹"是什么）：
  · 球**位置几乎不动**（y 只在 258.51~258.67 之间抖 **0.5px**，x 抖 0.11px）；
  · 但 `mb.velocity` 每帧在 **2.7 ~ 426 px/s** 之间来回，且**方向周期性反转**；
  · 末段稳定成一个 **6~7 帧一个周期的极限环**（峰值 35→57→46→33→28… 永不衰减到 0）；
  · 正面撞击那一下：撞前 |v|=**493**，撞后 **426** 且方向**沿同一条线完全反转**
    ⇒ 回弹率 **0.864**，而用户设的是 **e=0**。
  ⇒ 所以"弹了几下"= 卡在夹角里的**自持振颤**，不是真的弹起落下（y 幅只有 0.5px）。

本探针：从录屏第 0 帧建场（loader 已修双旋转），确定性步进，量：
  ① 位置幅值（该 ≈0）、速度峰值（该 →0）；
  ② 每帧与球配对的 `pair.restitution` / `penetration` / `normal`；
  ③ 若复现成功，再逐通道定位（`envRestFix` / 求解器 / 滚动通道）。
"""
import json
import os
import sys

from _harness import Suite

HERE = os.path.dirname(os.path.abspath(__file__))
REC = "D:/111临时文件/rec_2026-10-19-13-11-46.json"
rec = json.load(open(REC, encoding="utf-8"))
frame = rec["frames"][0]

SETUP = r"""([rec,frame,gate])=>{
  window.__repro.buildFrame({meta:rec.meta,build:frame,t0:frame},frame);
  TIME_SCALE=0; GRAV=2600;
  if(typeof W_EGATE_ON!=='undefined')W_EGATE_ON=!!gate;
  var B=null;
  for(var i=0;i<bodies.length;i++)if(bodies[i]&&bodies[i].wshape==='circle'){B=bodies[i];break;}
  if(!B)return {err:'no ball'};
  window.__D={B:B};
  var out={ball:{x:+B.x.toFixed(2),y:+B.y.toFixed(2),R:+(B.mb.circleRadius||0).toFixed(2),
                 mbE:+B.mb.restitution.toFixed(3),mu:+B.mb.friction.toFixed(3),
                 wBounc:B.wBounc,wFrict:B.wFrict,effRest:(typeof effRest==='function')?effRest(B):null},
           others:[]};
  for(var j=0;j<bodies.length;j++){
    var O=bodies[j]; if(!O||O===B)continue;
    out.others.push({i:j,s:O.wshape||'poly',x:+O.mb.position.x.toFixed(1),
                     y:+O.mb.position.y.toFixed(1),ang:+O.mb.angle.toFixed(4),
                     e:+O.mb.restitution.toFixed(3),mu:+O.mb.friction.toFixed(3),
                     wB:O.wBounc,wF:O.wFrict,static:!!O.mb.isStatic});
  }
  window.__samp=function(){
    var mb=window.__D.B.mb,o={x:+mb.position.x.toFixed(3),y:+mb.position.y.toFixed(3),
      vx:+(mb.velocity.x*60).toFixed(1),vy:+(mb.velocity.y*60).toFixed(1),
      spd:+(Math.hypot(mb.velocity.x,mb.velocity.y)*60).toFixed(1),
      om:+(mb.angularVelocity*60).toFixed(2),slp:!!mb.isSleeping,pairs:[]};
    var pl=(MW&&MW.engine&&MW.engine.pairs&&MW.engine.pairs.list)||[];
    for(var i=0;i<pl.length;i++){
      var p=pl[i];
      if(p.bodyA!==mb&&p.bodyB!==mb)continue;
      if(!p.collision)continue;
      var c=p.collision,pi=-1;
      var O=(p.bodyA===mb)?p.bodyB:p.bodyA;
      for(var q=0;q<bodies.length;q++)if(bodies[q]&&bodies[q].mb===O)pi=q;
      var cp=c.penetration||{x:0,y:0};
      o.pairs.push({oi:pi,pen:+(Math.hypot(cp.x,cp.y)).toFixed(2),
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
  return out;
}"""

s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(600)
    pg.add_script_tag(path=os.path.join(HERE, "_repro_loader.js"))
    gate = (len(sys.argv) > 1 and sys.argv[1] == 'off') is False
    print("W_EGATE_ON =", gate)
    st = pg.evaluate(SETUP, [rec, frame, gate])
    print("frame t=%s" % frame["t"])
    print("ball:", json.dumps(st["ball"], ensure_ascii=False))
    for d in st["others"]:
        print("  #%d %-5s (%6.1f,%6.1f) ang=%+.4f e=%.3f mu=%.3f wB=%s wF=%s static=%s"
              % (d["i"], d["s"], d["x"], d["y"], d["ang"], d["e"], d["mu"], d["wB"], d["wF"], d["static"]))
    arr = pg.evaluate("()=>window.__step(120)")
    print("\n  f   x          y          vx      vy     |v|    ω      pairs(pen/n/rest)")
    for k, d in enumerate(arr):
        if k % 2 and k > 24:
            continue
        ps = ";".join("#%s pen=%.2f n=(%.2f,%.2f) e=%s" % (p["oi"], p["pen"], p["nx"], p["ny"], p["rest"])
                      for p in d["pairs"])
        print("  %3d %9.3f %9.3f %7.1f %7.1f %6.1f %6.2f  %s"
              % (k, d["x"], d["y"], d["vx"], d["vy"], d["spd"], d["om"], ps) + (" [sleep]" if d["slp"] else ""))
    xs = [d["x"] for d in arr]
    ys = [d["y"] for d in arr]
    sp = [d["spd"] for d in arr]
    tail = sp[60:]
    print("\n★ x 幅 %.3f px ｜ y 幅 %.3f px ｜ 速度峰 %.1f（全程）/ %.1f（后半段）｜ 后半段速度均值 %.1f"
          % (max(xs) - min(xs), max(ys) - min(ys), max(sp), max(tail), sum(tail) / len(tail)))
    print("★ 判定：静止应 x/y 幅 ≈0 且末速 ≈0；振颤则「位置幅≈0 而速度持续 >20」")
    print("PAGEERRORS:", s.pageerrors[:3])
