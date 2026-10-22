# -*- coding: utf-8 -*-
"""_diag_z7_replay1.py —— 决定性一测：从**撞击前一帧（t≈1912）**回放，只步进 1 帧，
对比实拍 t=1928 的 (−227.2,−360.4)。

为什么这一步必须先做：
  · 合成夹具（`_diag_z7_rebound.py`，两块地面器件 + e=0 的球，起点/初速逐字抄实拍）
    跑出来是 **v ≡ 0（撞上就停）**，与用户看到的「弹了几下」相反；
  · 那就只剩两种可能：① 夹具又不忠实（还有状态没还原）；② 用户那一发发生在别的状态上。
  ⇒ 用产品自己的 `_repro_loader` 从实拍帧重建，是最接近真值的一步。
    同时打印 `pair.restitution` —— 实拍录屏里 `rf=0`（体级），若回放里读到 0.52，
    说明**loader 没有按产品路径调 `applyEffRest`**，那个差本身就是答案。
"""
import json
import os
import sys

from _harness import Suite

HERE = os.path.dirname(os.path.abspath(__file__))
REC = "D:/111临时文件/rec_2026-10-19-13-11-46.json"
rec = json.load(open(REC, encoding="utf-8"))

# t≈1912 的那一帧（撞击前）
frame = min(rec["frames"], key=lambda f: abs(f["t"] - 1912))
nxt = min(rec["frames"], key=lambda f: abs(f["t"] - 1928))
b0 = [b for b in frame["bs"] if b.get("s") == "circle"][0]
b1 = [b for b in nxt["bs"] if b.get("s") == "circle"][0]
print("撞前帧 t=%.0f (%.2f,%.2f) v=(%.1f,%.1f)" % (frame["t"], b0["x"], b0["y"], b0["vx"], b0["vy"]))
print("实拍撞后 t=%.0f (%.2f,%.2f) v=(%.1f,%.1f) |v|=%.1f"
      % (nxt["t"], b1["x"], b1["y"], b1["vx"], b1["vy"], (b1["vx"] ** 2 + b1["vy"] ** 2) ** 0.5))

SETUP = r"""([rec,frame,fixed])=>{
  window.__repro.buildFrame({meta:rec.meta,build:frame,t0:frame},frame);
  TIME_SCALE=0; GRAV=2600;
  var B=null;
  for(var i=0;i<bodies.length;i++)if(bodies[i]&&bodies[i].wshape==='circle'){B=bodies[i];break;}
  if(!B)return {err:'no ball'};
  var before={mbE:+(B.mb.restitution||0).toFixed(3),wBounc:B.wBounc,
              effRest:(typeof effRest==='function')?effRest(B):null,sth:B.mb.sleepThreshold,
              mass:+B.mb.mass.toFixed(3),R:+(B.mb.circleRadius||0).toFixed(2)};
  /* fixed=true ⇒ 按产品路径把弹性旋钮重放一遍（录屏 rf=0 的那个世界） */
  if(fixed){
    applyParam(B,PARAM_DEFS['wbounc'],0);
    for(var j=0;j<bodies.length;j++){
      var O=bodies[j];
      if(!O||O===B||O.dead||!O.mb)continue;
      applyParam(O,PARAM_DEFS['wbounc'],0);
    }
  }
  window.__D={B:B};
  window.__samp=function(){
    var mb=B.mb,o={x:+mb.position.x.toFixed(2),y:+mb.position.y.toFixed(2),
      vx:+(mb.velocity.x*60).toFixed(1),vy:+(mb.velocity.y*60).toFixed(1),
      spd:+(Math.hypot(mb.velocity.x,mb.velocity.y)*60).toFixed(1),
      om:+(mb.angularVelocity*60).toFixed(2),slp:!!mb.isSleeping,pairs:[]};
    var pl=(MW&&MW.engine&&MW.engine.pairs&&MW.engine.pairs.list)||[];
    for(var i=0;i<pl.length;i++){
      var p=pl[i];
      if(p.bodyA!==mb&&p.bodyB!==mb)continue;
      if(!p.collision)continue;
      var c=p.collision,cp=c.penetration||{x:0,y:0};
      o.pairs.push({pen:+Math.hypot(cp.x,cp.y).toFixed(2),
                    nx:+(c.normal?c.normal.x:0).toFixed(3),
                    ny:+(c.normal?c.normal.y:0).toFixed(3),
                    rest:+p.restitution.toFixed(3)});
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
  return {before:before,after:{mbE:+(B.mb.restitution||0).toFixed(3),
          effRest:(typeof effRest==='function')?effRest(B):null}};
}"""

s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    for fixed in (False, True):
        pg.goto(s.url)
        pg.wait_for_timeout(550)
        pg.add_script_tag(path=os.path.join(HERE, "_repro_loader.js"))
        st = pg.evaluate(SETUP, [rec, frame, fixed])
        if st.get("err"):
            print("ERR", st["err"]); continue
        arr = pg.evaluate("()=>window.__step(4)")
        print("\n=== %s ===" % ("按产品路径重放弹性（applyParam wbounc=0）" if fixed else "loader 原样（不调 applyEffRest）"))
        print("  before:", json.dumps(st["before"], ensure_ascii=False))
        print("  after :", json.dumps(st["after"], ensure_ascii=False))
        for k, d in enumerate(arr):
            ps = ";".join("pen=%.2f n=(%.2f,%.2f) e=%s" % (p["pen"], p["nx"], p["ny"], p["rest"])
                          for p in d["pairs"])
            print("   f%d (%7.2f,%7.2f) v=(%7.1f,%7.1f) |v|=%6.1f ω=%6.2f %-42s%s"
                  % (k, d["x"], d["y"], d["vx"], d["vy"], d["spd"], d["om"], ps,
                     " [sleep]" if d["slp"] else ""))
    print("\n★ 实拍 t=1928: v=(−227.2,−360.4) |v|=426.0")
    print("PAGEERRORS:", s.pageerrors[:3])
