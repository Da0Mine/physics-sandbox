# -*- coding: utf-8 -*-
"""_diag_z10_s6.py —— 用录屏里**真实的抖动速度序列**喂给静止锁，验证锁接得住。

背景：rec_2026-10-19-16-00-30 左球抖动模式 = 突发 ±27px/s、中间夹 0，**12 帧净位移
经常超过 1px**（实测最大 ±1.39px）。z9 锁的第一道门是「净位移<1px」——如果这种模式
每个窗口的净位移都 >1px，锁就永远不触发。本诊断把录屏逐帧速度序列（186 帧）原样
注入平地上的球（与 S1 同法：只在醒着时注入），量锁多少帧内把它钉住。

判定：
  · 锁开 ⇒ 186 帧内 W_STILL_STAT.n>0 且末帧睡着、后 24 帧 x 幅 <0.05px；
  · 锁关 ⇒ 同样注入，抖动必须留着（末速 >10px/s 或未睡）——尺子有牙。
若「锁开」失败 ⇒ 净位移判据不够，需要加「窗内振幅带」判据（改产品）。
"""
import json
import os

from _harness import Suite

HERE = os.path.dirname(os.path.abspath(__file__))
RV = json.load(open(os.path.join(HERE, "_diag_z10_rv.js").replace("_diag_z10_rv.js", "_diag_z10_rv.js"),
                    encoding="utf-8")) if False else None

with open(os.path.join(HERE, "_diag_z10_rv.js"), encoding="utf-8") as f:
    js = f.read()  # "var RV=[[vx,vy],...];"
RV = json.loads(js[js.index("=") + 1:js.rindex(";")])

SETUP = r"""(cfg)=>{
  clearAll(); ensureMatter(); TIME_SCALE=0; GRAV=2600;
  W_STILL_ON=!!cfg.lock;
  var G=makeGround(700,470,400);
  applyParam(G,PARAM_DEFS['wbounc'],0);
  applyParam(G,PARAM_DEFS['wfrict'],0.08);
  var r=31.25,pts=[],k;
  for(k=0;k<32;k++){var a=k/32*6.2832;pts.push([700+Math.cos(a)*r,300+Math.sin(a)*r]);}
  var B=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  applyParam(B,PARAM_DEFS['wbounc'],0);
  applyParam(B,PARAM_DEFS['wfrict'],0.08);
  Matter.Body.setPosition(B.mb,{x:700,y:300});
  window.__D={B:B};
  window.__settle=function(n){           /* ★先落地再注入：不落地的话注入每帧覆写速度、重力积不起来，
                                            球全程在半空飘（实测 186 帧 y 300→382 没碰到地）⇒ 夹具失效 */
    for(var k=0;k<n;k++){
      var dt=1/60;
      stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
    }
    return +B.mb.position.y.toFixed(2);
  };
  window.__step=function(rv){
    var arr=[],k;
    for(k=0;k<rv.length;k++){
      if(k===0)Matter.Sleeping.set(B.mb,false);   /* ★落定期里它自然睡了 ⇒ 开局唤醒一次
                                                     （与 S1 同款：真实场景里抖动源一直喂能量，不会睡） */
      if(!B.mb.isSleeping)Matter.Body.setVelocity(B.mb,{x:rv[k][0]/60,y:rv[k][1]/60});
      var dt=1/60;
      stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
      wStillLock(B);
      arr.push({x:+B.mb.position.x.toFixed(3),y:+B.mb.position.y.toFixed(3),
        vx:+(B.mb.velocity.x*60).toFixed(1),vy:+(B.mb.velocity.y*60).toFixed(1),
        spd:+(Math.hypot(B.mb.velocity.x,B.mb.velocity.y)*60).toFixed(1),
        slp:!!B.mb.isSleeping,n:W_STILL_STAT.n});
    }
    return arr;
  };
  return {ok:1};
}"""

s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url); pg.wait_for_timeout(500)

    def run(lock):
        pg.goto(s.url); pg.wait_for_timeout(400)
        pg.evaluate(SETUP, {"lock": lock})
        y0 = pg.evaluate("(n)=>window.__settle(n)", 45)
        arr = pg.evaluate("(rv)=>window.__step(rv)", RV)
        stat = pg.evaluate("()=>W_STILL_STAT")
        tail = arr[-24:]
        print("\n=== lock=%s ｜ 落定期末 y=%s ===" % (lock, y0))
        print("  STAT=%s ｜ 末帧 睡=%s |v|=%.1f ｜ 后24帧 x 幅 %.3f"
              % (json.dumps(stat), arr[-1]["slp"], arr[-1]["spd"],
                 max(d["x"] for d in tail) - min(d["x"] for d in tail)))
        first_fire = next((k for k, d in enumerate(arr) if d["n"] > 0), None)
        print("  锁首次触发帧：", first_fire)
        for k, d in enumerate(arr):
            if k % 20 and k > 12:
                continue
            print("    %3d x=%8.2f vx=%7.1f |v|=%6.1f 睡=%s n=%d"
                  % (k, d["x"], d["vx"], d["spd"], d["slp"], d["n"]))
        return dict(arr=arr, stat=stat, first=first_fire,
                    tailspan=max(d["x"] for d in tail) - min(d["x"] for d in tail))

    a = run(True)
    b = run(False)
    print("\n---- 判定 ----")
    ok1 = a["stat"]["n"] > 0 and a["arr"][-1]["slp"] and a["tailspan"] < 0.05
    ok2 = b["stat"]["n"] == 0 and (b["arr"][-1]["spd"] > 10 or not b["arr"][-1]["slp"])
    print("  %s  锁开：录屏速度序列被钉住（186 帧内触发 + 末睡 + 尾幅<0.05）首触发帧=%s"
          % ("OK  " if ok1 else "FAIL", a["first"]))
    print("  %s  锁关：抖动留着（负对照有牙）" % ("OK  " if ok2 else "FAIL"))
    print("R143Z10_S6_ALL_OK: %s" % (ok1 and ok2))
    print("PAGEERRORS:", s.pageerrors[:3])
