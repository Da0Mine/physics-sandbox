# -*- coding: utf-8 -*-
"""_diag_z13_scnbuild.py —— 用**产品自己的建场函数** `scnBuild()` 还原录屏场景，查"球悬空却不下落"。

背景：用户 13-03-51 的录屏 `env.bt = R145-z11`（= 当前构建），同一场景里左球
y 卡在 353.6~354.2 抖了 2.7s、**vy 反复取负**（−6.8/−5.3/−7.2）⇒ 每帧都有支撑力抵掉重力。
我自己用 mkBoundary 搭的夹具里球会直接掉下去（已错两次）⇒ 换产品自己的 `scnBuild` 建场。

量：
  · 球与各体的 Matter 接触对（法向、penetration、是否 active）
  · 球是否在 `circleRollBodies()` 名单里
  · 球心到每件器件"墨迹面"的距离（distToHost）
"""
import json
import os

from _harness import Suite

REC = "D:/111临时文件/rec_2026-10-20-13-03-51.json"
rec = json.load(open(REC, encoding="utf-8"))
init = rec["init"]

SETUP = r"""([init])=>{
  TIME_SCALE=0; GRAV=2600;
  try{ scnBuild(init); }catch(e){ return {err:String(e)}; }
  var B=null,i;
  for(i=0;i<bodies.length;i++){
    var O=bodies[i];
    if(O&&O.kind==='W'&&O.wshape==='circle'&&Math.abs(O.x-411.5)<8){B=O;break;}
  }
  if(!B)return {err:'no ball'};
  window.__D={B:B};
  window.__samp=function(){
    var mb=B.mb,out={x:+mb.position.x.toFixed(3),y:+mb.position.y.toFixed(3),
      vx:+(mb.velocity.x*60).toFixed(2),vy:+(mb.velocity.y*60).toFixed(2),
      th:+(mb.angle).toFixed(3),slp:!!mb.isSleeping,pairs:[]};
    var pl=(MW&&MW.engine&&MW.engine.pairs&&MW.engine.pairs.list)||[];
    for(var k=0;k<pl.length;k++){
      var p=pl[k];
      if(p.bodyA!==mb&&p.bodyB!==mb)continue;
      if(!p.collision)continue;
      var c=p.collision,cp=c.penetration||{x:0,y:0};
      var other=(p.bodyA===mb)?p.bodyB:p.bodyA;
      out.pairs.push({pen:+Math.hypot(cp.x,cp.y).toFixed(3),
                      nx:+(c.normal?c.normal.x:0).toFixed(3),
                      ny:+(c.normal?c.normal.y:0).toFixed(3),
                      act:!!p.isActive,
                      st:+((p.restitution||0)).toFixed(3),
                      otherStatic:!!(other&&(other.isStatic||other.isSleeping))});
    }
    return out;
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
  window.__info=function(){
    var out={bodies:[],roll:[],dist:{}};
    for(var i=0;i<bodies.length;i++){
      var O=bodies[i];
      if(!O||!O.mb)continue;
      out.bodies.push({i:O.i,k:O.kind,s:O.wshape,x:+O.x.toFixed(1),y:+O.y.toFixed(1),
                       th:+(O.th||0).toFixed(3),rad:+(O.rad||0).toFixed(2),
                       static:!!O.mb.isStatic,fixed:!!O.fixed,dead:!!O.dead});
      if(O!==B){try{out.dist[O.i]=+ (distToHost(O,B.x,B.y)).toFixed(2);}catch(e){}}
    }
    out.springs=[];
    for(var q=0;q<bodies.length;q++){
      var S=bodies[q];
      if(!S||S.kind!=='S')continue;
      out.springs.push({i:S.i,rope:!!S.rope,hinge:!!S.hinge,ks:S.ks,len:S.len,cur:S.cur,
        e0:S.e0?[+S.e0.x.toFixed(1),+S.e0.y.toFixed(1)]:null,
        e1:S.e1?[+S.e1.x.toFixed(1),+S.e1.y.toFixed(1)]:null,
        ancB:(S.anc||[]).map(function(a){return a&&a.B?a.B.i:null;}),
        dead:!!S.dead});
    }
    out.ballAnc=(B.anc||[]).map(function(a){return a&&a.B?a.B.i:null;});
    var rl=(typeof circleRollBodies==='function')?circleRollBodies():null;
    if(rl)for(var j=0;j<rl.length;j++)out.roll.push(rl[j].i);
    out.inRoll = !!(rl&&rl.indexOf(B)>=0);
    out.ball={i:B.i,x:+B.x.toFixed(2),y:+B.y.toFixed(2),th:+(B.th||0).toFixed(3),
              rad:+(B.rad||0).toFixed(2),R:+(B.mb.circleRadius||0).toFixed(2),
              fixed:!!B.fixed,static:!!B.mb.isStatic,
              e:+(B.mb.restitution||0).toFixed(3),mu:+(B.mb.friction||0).toFixed(3)};
    return out;
  };
  return {ok:1};
}"""

s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url); pg.wait_for_timeout(600)
    st = pg.evaluate(SETUP, [init])
    print("SETUP:", json.dumps(st, ensure_ascii=False))
    if "err" not in st:
        info = pg.evaluate("()=>window.__info()")
        print("\n=== 建场结果 ===")
        print("ball:", json.dumps(info["ball"], ensure_ascii=False))
        print("inRoll:", info["inRoll"], " roll:", info["roll"])
        print("springs:", json.dumps(info.get("springs"), ensure_ascii=False))
        print("ballAnc:", info.get("ballAnc"))
        for b in info["bodies"]:
            print("  body", json.dumps(b, ensure_ascii=False),
                  " distToBall=%.2f" % info["dist"].get(b["i"], -1))
        arr = pg.evaluate("()=>window.__step(60)")
        print("\n=== 步进 60 帧 ===")
        for k, d in enumerate(arr):
            if k % 5 and k < 57:
                continue
            ps = ";".join("pen=%.2f n=(%.2f,%.2f) act=%s st=%.2f" %
                          (p["pen"], p["nx"], p["ny"], p["act"], p["st"]) for p in d["pairs"])
            print("  %2d (%7.2f,%7.2f) v=(%6.2f,%6.2f) 睡=%s 对[%s]"
                  % (k, d["x"], d["y"], d["vx"], d["vy"], d["slp"], ps))
        ys = [d["y"] for d in arr]
        print("\n  y 范围 %.2f..%.2f（幅 %.2f）｜ 末态 vy=%.2f" %
              (min(ys), max(ys), max(ys) - min(ys), arr[-1]["vy"]))
    print("\nPAGEERRORS:", s.pageerrors[:3])
