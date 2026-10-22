# -*- coding: utf-8 -*-
"""_diag_z_bounce.py —— Z6/Z7 诊断：圆球在 W 杆上「e=0 仍弹跳」「静置却抽搐」的真因。

思路（先量后改）：
  ① 用 `_repro_loader.js` 把**录屏那一帧**原样重建（产品自己的构造函数，几何/质量/摩擦都走真源）；
  ② 放开物理跑 1.2s，每 20ms 采一次：球的 y / vy、以及 Matter 里**和球配对的那个体**
     （kind、双方 restitution、penetration、isActive、支撑法线）；
  ③ 再把「球实际接触到的那个体」的几何、e、μ 全打出来 —— 判断弹跳到底走的是
     Matter 的 restitution，还是别的东西（约束/位移修正/两个接触同时顶）。

用法：python _diag_z_bounce.py <rec.json> [帧序号]
"""
import json
import os
import sys

from _harness import Suite

HERE = os.path.dirname(os.path.abspath(__file__))
REC = sys.argv[1] if len(sys.argv) > 1 else "D:/111临时文件/rec_2026-10-18-15-30-44.json"
FI = int(sys.argv[2]) if len(sys.argv) > 2 else 0

rec = json.load(open(REC, encoding="utf-8"))
frames = rec["frames"]
frame = frames[min(FI, len(frames) - 1)]
# 球的录屏下标：wshape==='circle'
ball_i = None
for b in frame["bs"]:
    if b.get("s") == "circle":
        ball_i = b["i"]
        break
print("rec=%s frame#%d t=%s ball_i=%s" % (os.path.basename(REC), FI, frame["t"], ball_i))

SETUP = r"""([rec, frame, ballI])=>{
  window.__D={log:[],err:[]};
  var out={};
  try{
    var SB=window.__repro;
    var sc={meta:rec.meta, build:frame, t0:frame};
    SB.buildFrame(sc, frame);
    TIME_SCALE=1;
    var B=null;
    for(var i=0;i<bodies.length;i++){
      if(bodies[i]&&bodies[i].wshape==='circle'){B=bodies[i];break;}
    }
    if(!B)return {err:'no ball'};
    window.__D.ball=B;
    out.n=bodies.length;
    out.ball={x:B.x,y:B.y,rad:B.rad,hw:B.hw,wBounc:B.wBounc,
              mbE:B.mb?B.mb.restitution:null, mbMu:B.mb?B.mb.friction:null,
              wEffE:(typeof wEffE==='function')?wEffE(B):null,
              group:B.mb?B.mb.collisionFilter.group:null};
    out.others=[];
    for(var j=0;j<bodies.length;j++){
      var O=bodies[j]; if(!O||O===B)continue;
      out.others.push({i:j,k:O.kind,s:O.wshape,x:O.x,y:O.y,th:O.th,hw:O.hw,hh:O.hh,
                       wBounc:O.wBounc,mbE:O.mb?O.mb.restitution:null,
                       mbStatic:O.mb?O.mb.isStatic:null,fixed:!!O.fixed,
                       group:O.mb?O.mb.collisionFilter.group:null});
    }
  }catch(e){window.__D.err.push(String(e));out.err=String(e);}
  return out;
}"""

SAMPLE = r"""()=>{
  var B=window.__D.ball;
  if(!B||!B.mb)return {dead:true};
  var MW=window.MW, out={y:+B.mb.position.y.toFixed(2), x:+B.mb.position.x.toFixed(2),
            vy:+(B.mb.velocity.y*60).toFixed(2), vx:+(B.mb.velocity.x*60).toFixed(2),
            w:+(B.mb.angularVelocity*60).toFixed(2), sleep:!!B.mb.isSleeping, pairs:[]};
  if(MW&&MW.engine&&MW.engine.pairs){
    var pl=MW.engine.pairs.list||[];
    for(var i=0;i<pl.length;i++){
      var p=pl[i];
      var isA=(p.bodyA===B.mb), isB=(p.bodyB===B.mb);
      if(!isA&&!isB)continue;
      var O=isA?p.bodyB:p.bodyA;
      var cnt=(O&&O.__BRef)?O.__BRef:(function(){for(var k=0;k<bodies.length;k++){if(bodies[k]&&bodies[k].mb===O)return bodies[k];}return null;})();
      var c=p.collision||{};
      out.pairs.push({ok:cnt?(cnt.kind+'/'+(cnt.wshape||'')):'?',
                      eA:+(p.bodyA.restitution||0).toFixed(3), eB:+(p.bodyB.restitution||0).toFixed(3),
                      pen:c.penetration?+Math.hypot(c.penetration.x,c.penetration.y).toFixed(2):null,
                      n:c.normal?(+c.normal.x.toFixed(2)+','+ +c.normal.y.toFixed(2)):null,
                      active:!!p.isActive, sep:p.separation!=null?+p.separation.toFixed(2):null});
    }
  }
  return out;
}"""

s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(600)
    pg.add_script_tag(path=os.path.join(HERE, "_repro_loader.js"))
    r = pg.evaluate(SETUP, [rec, frame, ball_i])
    print("SETUP:", json.dumps(r, ensure_ascii=False)[:1800])

    print("\n  t(ms)   x        y        vx       vy      w      sleep  contacts")
    rows = []
    for k in range(60):
        d = pg.evaluate(SAMPLE)
        rows.append(d)
        cp = ";".join("%s e=%s/%s pen=%s n=%s act=%s" % (p["ok"], p["eA"], p["eB"], p["pen"], p["n"], p["active"])
                      for p in d.get("pairs", []))
        print("  %6d  %8.2f %8.2f %8.2f %9.2f %7.2f  %-5s  %s"
              % (k * 20, d.get("x", 0), d.get("y", 0), d.get("vx", 0), d.get("vy", 0),
                 d.get("w", 0), d.get("sleep"), cp[:90]))
        pg.wait_for_timeout(20)

    ys = [d["y"] for d in rows if "y" in d]
    vys = [d["vy"] for d in rows if "vy" in d]
    print("\nY range %.2f..%.2f (幅 %.2f)；vy range %.2f..%.2f" % (min(ys), max(ys), max(ys) - min(ys), min(vys), max(vys)))
    print("PAGEERRORS:", s.pageerrors[:3])
