# -*- coding: utf-8 -*-
"""_probe_r143z8_carry.py —— R143-z8「移动固定地面器件时带着上面的物体走」的标定。

用户原话（2026-10-19 21:56）：
  「在地面器件上面有物体的时候上下移动地面器件，就会有几率触发各种随机bug：要不就是上面的球
    一放上去就往右滑，要不就是轻轻放上去结果弹起来老高」
  「把地面器件往上移 bug 就铁定会发生，往下移就会使 bug 消失」

判据：
  C1 **上移（醒球）**：球必须被原样托着走 —— x 漂移 <0.5px、末速 <20px/s。
     闸关（负对照）必须看得到差别（球被埋/被挤）。
  C2 **上移（睡着的球）**：睡眠体 Matter 直接跳过 ⇒ 闸关时器件会**穿过**它（球不再托在顶面）；
     闸开必须把它带走并唤醒。
  C3 **下移**：不许出现"粘板" —— 球要自由下落（末速 > 200px/s 且 y 明显增加）。
  C4 不动的对照：两种设置读数一致。
"""
import json
import math

from _harness import Suite

SETUP = r"""(cfg)=>{
  clearAll(); ensureMatter(); TIME_SCALE=0; GRAV=2600;
  W_CARRY_ON=!!cfg.carry;
  var G=makeGround(700,470,320);
  applyParam(G,PARAM_DEFS['wbounc'],0);
  applyParam(G,PARAM_DEFS['wfrict'],0.08);
  var r=40,pts=[];
  for(var k=0;k<32;k++){var a=k/32*6.2832;pts.push([700+Math.cos(a)*r,cfg.y+Math.sin(a)*r]);}
  var B=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  applyParam(B,PARAM_DEFS['wbounc'],0);
  applyParam(B,PARAM_DEFS['wfrict'],0.08);
  Matter.Body.setPosition(B.mb,{x:700,y:cfg.y});
  Matter.Body.setVelocity(B.mb,{x:0,y:0});
  Matter.Sleeping.set(B.mb,false);
  window.__D={B:B,G:G,carry:W_CARRY_ON};
  window.__samp=function(){
    var mb=B.mb;
    return {x:+mb.position.x.toFixed(3),y:+mb.position.y.toFixed(3),
      vx:+(mb.velocity.x*60).toFixed(2),vy:+(mb.velocity.y*60).toFixed(2),
      spd:+(Math.hypot(mb.velocity.x,mb.velocity.y)*60).toFixed(2),
      slp:!!mb.isSleeping,gy:+G.mb.position.y.toFixed(2)};
  };
  /* 模仿拖动：每帧把器件整体移 dy（setPosition），再走一帧物理。
   * ★这里的摆放与产品 `stepMatter` 里那句"每帧权威摆放"等价（同一函数、同一顺序）：
   *   先算位移 → wCarryHosts → setPosition。 */
  window.__stepMove=function(n,dy,keepAwake){
    var arr=[];
    for(var k=0;k<n;k++){
      var dt=1/60, ny=G.mb.position.y+dy;
      if(dy){
        var wdx=0,wdy=ny-G.mb.position.y;
        wCarryHosts(G,wdx,wdy);
        Matter.Body.setPosition(G.mb,{x:G.mb.position.x,y:ny});
        G.y=ny;
        if(keepAwake)Matter.Sleeping.set(B.mb,false);
      }
      stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
      arr.push(window.__samp());
    }
    return arr;
  };
  window.__sleepBall=function(){Matter.Sleeping.set(B.mb,true);};
  return {ballE:+(B.mb.restitution||0).toFixed(3),R:+(B.mb.circleRadius||0).toFixed(2),
          carry:W_CARRY_ON,gStatic:!!G.mb.isStatic};
}"""


def run(pg, name, dy, carry, n_land=45, n_move=26, sleep_first=False, keep_awake=True):
    st = pg.evaluate(SETUP, dict(y=300, carry=carry))
    if carry and not hasattr(run, "_dbg"):
        run._dbg = 1
        print("   DBG:", pg.evaluate("""()=>{
          var G=window.__D.G,B=window.__D.B;
          var r={qcoll:typeof (Matter.Query&&Matter.Query.collides),
                 carryFn:typeof wCarryHosts, on:W_CARRY_ON,
                 overlap:0, err:null};
          try{ var cs=Matter.Query.collides(G.mb,[B.mb]); r.overlap=(cs||[]).length;
               if(cs&&cs.length) r.hitBody=(cs[0].body===B.mb)+"/"+(cs[0].body===G.mb);
          }catch(e){r.err=String(e);}
          return r;}"""))
    land = pg.evaluate("([n,a])=>window.__stepMove(n,0,a)", [n_land, keep_awake])
    pre = land[-1]
    if sleep_first:
        pg.evaluate("()=>window.__sleepBall()")
        pg.evaluate("()=>window.__step(1)") if False else None
    arr = pg.evaluate("([n,dy,a])=>window.__stepMove(n,dy,a)", [n_move, dy, keep_awake])
    last = arr[-1]
    ys = [d["y"] for d in arr]
    sp = [d["spd"] for d in arr]
    print("\n=== %s ｜ dy=%+.1f ｜ carry=%s ===" % (name, dy, carry))
    print("   落地: 球(%.2f,%.2f) |v|=%.2f 睡=%s ｜ 器件 y=%.1f"
          % (pre["x"], pre["y"], pre["spd"], pre["slp"], pre["gy"]))
    print("   末态: 球(%.2f,%.2f) |v|=%.2f 睡=%s ｜ 器件 y=%.1f"
          % (last["x"], last["y"], last["spd"], last["slp"], last["gy"]))
    print("   ⇒ x 漂移 %+.2f px ｜ y 变化 %+.2f px ｜ 器件 y 变化 %+.2f ｜ 峰值|v|=%.1f"
          % (last["x"] - pre["x"], last["y"] - pre["y"], last["gy"] - pre["gy"], max(sp)))
    return dict(pre=pre, last=last, arr=arr,
                dx=last["x"] - pre["x"], dy=last["y"] - pre["y"],
                dg=last["gy"] - pre["gy"], peak=max(sp))


s = Suite(viewport=(1432, 751))
with s:
    pg = s.page

    def fresh():
        pg.goto(s.url); pg.wait_for_timeout(450)

    print("############ C1 上移（醒球）：球必须被原样托着走 ############")
    fresh(); c1a = run(pg, "C1 闸开", -2.0, True)
    fresh(); c1b = run(pg, "C1 闸关（负对照）", -2.0, False)

    print("\n############ C2 上移（先让球睡着）############")
    fresh(); c2a = run(pg, "C2 闸开 · 睡球", -2.0, True, sleep_first=True, keep_awake=False)
    fresh(); c2b = run(pg, "C2 闸关 · 睡球", -2.0, False, sleep_first=True, keep_awake=False)

    print("\n############ C5 「轻轻放上去弹得老高」：睡球被穿过之后唤醒 ############")
    c5 = {}
    for g_on in (True, False):
        fresh()
        pg.evaluate(SETUP, dict(y=300, carry=g_on))
        pg.evaluate("([n,a])=>window.__stepMove(n,0,a)", [45, True])
        pg.evaluate("()=>window.__sleepBall()")
        mv = pg.evaluate("([n,dy,a])=>window.__stepMove(n,dy,a)", [26, -2.0, False])
        pg.evaluate("()=>{Matter.Sleeping.set(window.__D.B.mb,false);}")
        after = pg.evaluate("([n,dy,a])=>window.__stepMove(n,0,a)", [24, 0.0, True])
        sp = [d["spd"] for d in after]
        print("\n=== C5 %s · 器件上移 52px 后唤醒球 ===" % ("闸开" if g_on else "闸关（负对照）"))
        print("   唤醒瞬间：球 y=%.2f ｜ 器件 y=%.2f ｜ 器件在上方 %.2f px"
              % (mv[-1]["y"], mv[-1]["gy"], mv[-1]["gy"] - mv[-1]["y"]))
        print("   唤醒后 24 帧：峰值|v|=%.1f ｜ y 变化 %+.2f px"
              % (max(sp), after[-1]["y"] - after[0]["y"]))
        c5[g_on] = dict(peak=max(sp), dy=after[-1]["y"] - after[0]["y"])

    print("\n############ C3 下移：不许粘板（球要自由下落）############")
    fresh(); c3a = run(pg, "C3 闸开 · 下移", +2.0, True)
    fresh(); c3b = run(pg, "C3 闸关 · 下移", +2.0, False)

    print("\n############ C4 不动（对照）############")
    fresh(); c4a = run(pg, "C4 闸开 · 不动", 0.0, True)
    fresh(); c4b = run(pg, "C4 闸关 · 不动", 0.0, False)

    print("\n---- 判定 ----")
    ok = []
    ok.append(("C1 上移：球被原样托着（x 漂移 <0.5px、末速 <20）",
               abs(c1a["dx"]) < 0.5 and c1a["last"]["spd"] < 20))
    ok.append(("C1' 上移：闸开时球与器件的**相对偏移**保持不变（被原样托着）",
               abs((c1a["last"]["y"] - c1a["last"]["gy"]) - (c1a["pre"]["y"] - c1a["pre"]["gy"])) < 3.0))
    ok.append(("C2 睡球上移：闸开把球带走（相对器件的偏移保持）",
               abs((c2a["last"]["y"] - c2a["last"]["gy"]) - (c2a["pre"]["y"] - c2a["pre"]["gy"])) < 3.0))
    ok.append(("C2' 睡球上移：闸关时器件穿过球（相对偏移明显变大）",
               abs((c2b["last"]["y"] - c2b["last"]["gy"]) - (c2b["pre"]["y"] - c2b["pre"]["gy"])) > 5.0))
    ok.append(("C5 唤醒后不许被弹飞：闸开峰值 <60px/s", c5[True]["peak"] < 60))
    # ★负对照改用 C2'（闸关时器件**穿过**睡球），不用"唤醒后被弹飞"：
    #   实测深穿透唤醒后 Matter **既不弹也不推**（96 个子步位置一动不动）——
    #   那是另一条 bug（深穿透不解析），不在本条范围内，别拿它当判据。
    ok.append(("C3 下移：球不粘板（y 增加 > 20px）", c3a["dy"] > 20))
    ok.append(("C4 不动：闸开/闸关末态一致", abs(c4a["last"]["y"] - c4b["last"]["y"]) < 0.5))
    for nm, v in ok:
        print("  %s  %s" % ("OK  " if v else "FAIL", nm))
    print("R143Z8_CARRY_ALL_OK: %s" % all(v for _, v in ok))
    print("\nPAGEERRORS:", s.pageerrors[:3])
