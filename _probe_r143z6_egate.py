# -*- coding: utf-8 -*-
"""_probe_r143z6_egate.py —— R143-z6「非弹性接触增能闸」的三面标定。

用户原话（2026-10-19 11:10 录屏）：
  「我觉得是那个**地面器件**的问题，你看弹性明明调成了0，从上面松手却会被弹飞出去」

判据（五条，缺一条都不算数）：
  G1 **阳性**：e=0 的球稳稳压在地面器件上，在**求解器内部**灌一个 1500px/s 的速度
     （等价于实拍那一帧凭空多出来的量），闸必须在 1 个子步内把它压回
     「子步前 + 重力增量」量级，且 `W_EGATE_STAT.n` 递增。→ 证明闸真的拦得住"弹飞"。
  G1' **负对照**：同一注入、`W_EGATE_ON=false` ⇒ 速度必须原样留在 >1000px/s。
  G2a **阴性**：e=0 的正常落地，闸开/关末态必须逐位一致（闸不许改正常行为）。
  G2c **阴性**：e=1 的反弹，闸开/关回升高度必须一致（闸对它整条跳过）。
  G3 **阴性**：μ=0 且**没设过弹性**（`wMuIdeal` 的"理想光滑面 = 无耗散"）不许被压平
     —— 这一条是回归抓出来的：判"非弹性"必须用 `effRest`（面板/地面上生效的那个数），
     用 `wEffE` 会把这类体误判成 e=0（`_verify_r143k_envrest.py` E2 当场红）。

全部走产品真实入口（`makeGround` / `mkBoundary(circle)` / `applyParam`），
`TIME_SCALE=0` + 确定性步进（同一套管线、顺序与 `frame()` 的 TIME_SCALE>0 段逐字相同）。
"""
import json
import math

from _harness import Suite

SETUP = r"""(cfg)=>{
  clearAll(); ensureMatter(); TIME_SCALE=0; GRAV=2600;
  W_EGATE_ON=!!cfg.gate;
  var G=makeGround(700,470,320);
  /* ★G3 用：地面器件**不设**弹性（保持 wBounc=null）—— 只有这种"谁都没声明弹性"的场景
     才走 `wMuIdeal` 的「理想光滑面 = 无耗散」；一旦任一侧显式声明（哪怕是 0），
     `envRestFix` 就按声明值兑现（R143-z2 的语义），那不是误伤。 */
  if(cfg.groundE!==null)applyParam(G,PARAM_DEFS['wbounc'],0);
  applyParam(G,PARAM_DEFS['wfrict'],0.08);
  var r=70,pts=[];
  for(var k=0;k<32;k++){var a=k/32*6.2832;pts.push([700+Math.cos(a)*r,cfg.y+Math.sin(a)*r]);}
  var B=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  if(cfg.e!=null)applyParam(B,PARAM_DEFS['wbounc'],cfg.e);   // null ⇒ **不碰**弹性旋钮
  applyParam(B,PARAM_DEFS['wfrict'],(cfg.mu!=null)?cfg.mu:0.08);
  Matter.Body.setPosition(B.mb,{x:700,y:cfg.y});
  Matter.Body.setVelocity(B.mb,{x:0,y:(cfg.vy||0)/60});
  Matter.Sleeping.set(B.mb,false);
  window.__D={B:B};
  window.__samp=function(){
    var mb=window.__D.B.mb;
    return {x:+mb.position.x.toFixed(2),y:+mb.position.y.toFixed(2),
            vy:+(mb.velocity.y*60).toFixed(1),
            spd:+(Math.hypot(mb.velocity.x,mb.velocity.y)*60).toFixed(1),
            om:+(mb.angularVelocity*60).toFixed(2),
            n:MW.engine.pairs.list.filter(function(p){
              return (p.bodyA===mb||p.bodyB===mb)&&p.isActive&&p.collision;}).length};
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
  /* 模拟"求解器凭空多给的速度"必须发生在**求解器内部**（Pairs.update 之后、闸检查之前）。
     第一版在外部 `Matter.Body.setVelocity` 灌 —— 下一子步一开始就分离了，
     `Pairs.update` 根本不再报接触，闸自然一个都看不到（实测 n=0、npairs=0，白跑）。 */
  if(!window.__svWrap){
    var osv=Matter.Resolver.solveVelocity;
    Matter.Resolver.solveVelocity=function(){
      var r0=osv.apply(this,arguments);
      if(window.__kickPending){
        var kk=window.__kickPending; window.__kickPending=null;
        Matter.Body.setVelocity(window.__D.B.mb,{x:kk[0]/60,y:kk[1]/60});
        Matter.Body.setAngularVelocity(window.__D.B.mb,0);
      }
      return r0;
    };
    window.__svWrap=1;
  }
  window.__kick=function(vx,vy){ window.__kickPending=[vx,vy]; };
  if(!window.__gmWrap){
    var ogm=window.wGateMark;
    window.wGateMark=function(pairs){
      try{
        var B=window.__D&&window.__D.B;
        if(B&&B.mb&&pairs&&pairs.list){
          for(var i=0;i<pairs.list.length;i++){
            var p=pairs.list[i];
            if(!p||!p.collision)continue;
            if(p.bodyA!==B.mb&&p.bodyB!==B.mb)continue;
            var A=p.collision.parentA,C=p.collision.parentB;
            var stA=!!(A&&(A.isStatic||A.isSleeping)),stC=!!(C&&(C.isStatic||C.isSleeping));
            var n=p.collision.normal||{x:0,y:0},sg=(stA?1:-1);
            var eg=B._eg||{x:0,y:0};
            (window.__gt=window.__gt||[]).push({stA:stA,stC:stC,
              out:[+(sg*n.x).toFixed(2),+(sg*n.y).toFixed(2)],
              n:[+n.x.toFixed(2),+n.y.toFixed(2)],
              eg:[+eg.x.toFixed(2),+eg.y.toFixed(2)],
              relN:+((eg.x*sg*n.x)+(eg.y*sg*n.y)).toFixed(2)});
          }
        }
      }catch(e){}
      return ogm.apply(this,arguments);
    };
    window.__gmWrap=1;
  }
  return {ballE:+(B.mb.restitution||0).toFixed(3),R:+(B.mb.circleRadius||0).toFixed(2),
          gate:W_EGATE_ON,statn:W_EGATE_STAT.n};
}"""


def run(pg, name, cfg, n_land, kick=None, n_after=1):
    st = pg.evaluate(SETUP, cfg)
    arr = pg.evaluate("(n)=>window.__step(n)", n_land) if n_land > 0 else []
    if kick and n_land <= 0:
        pre = pg.evaluate("()=>window.__samp()")
    elif kick:
        # 落地后球会睡着 ⇒ 接触对变 inactive。先唤醒再走 2 帧，让接触对重新 active。
        pg.evaluate("()=>{Matter.Sleeping.set(window.__D.B.mb,false);}")
        pg.evaluate("(n)=>window.__step(n)", 2)
        pre = pg.evaluate("()=>window.__samp()")
    else:
        pre = arr[-1]
    out = {"setup": st, "pre": pre, "arr": arr or [pre], "y0": cfg["y"]}
    if kick:
        pg.evaluate("([vx,vy])=>window.__kick(vx,vy)", list(kick))
        arr2 = pg.evaluate("(n)=>window.__step(n)", n_after)
        out["post"] = arr2[0]
        out["stat"] = pg.evaluate("()=>({n:W_EGATE_STAT.n,max:W_EGATE_STAT.max})")
    print("")
    print("=== %s ===" % name)
    print("   setup:", json.dumps(st, ensure_ascii=False))
    print("   landed: y=%.2f vy=%+.1f |v|=%.1f contacts=%d"
          % (pre["y"], pre["vy"], pre["spd"], pre["n"]))
    if kick:
        p = out["post"]
        print("   kick (%+.0f,%+.0f) → 一帧后 vy=%+.1f |v|=%.1f  ⇒ 拦掉 %.1f px/s"
              % (kick[0], kick[1], p["vy"], p["spd"], math.hypot(*kick) - p["spd"]))
        print("   W_EGATE_STAT:", out["stat"])
    return out


def rise(o):
    return o["y0"] - min(d["y"] for d in o["arr"])


s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    base = dict(y=250, vy=0, e=0.0)

    print("")
    print("############ G1 阳性：e=0 压在地面器件上，求解器内部灌 1500px/s ############")
    pg.goto(s.url); pg.wait_for_timeout(450)
    g1a = run(pg, "G1a 闸开 · 灌 (−803,−1268)", dict(base, gate=True), 45, (-803, -1268), 2)
    pg.goto(s.url); pg.wait_for_timeout(450)
    g1b = run(pg, "G1b 闸关（负对照）· 同样灌", dict(base, gate=False), 45, (-803, -1268), 2)
    g1a_spd = g1a["post"]["spd"]
    g1b_spd = g1b["post"]["spd"]
    g1_stat = g1a["stat"]

    print("")
    print("############ G2 阴性：不许误伤 e=0 的正常落地 / e=1 的正常反弹 ############")
    pg.goto(s.url); pg.wait_for_timeout(450)
    a = run(pg, "G2a e=0 正常落地 · 闸开", dict(base, gate=True, vy=800), 60)
    pg.goto(s.url); pg.wait_for_timeout(450)
    b = run(pg, "G2b e=0 正常落地 · 闸关", dict(base, gate=False, vy=800), 60)
    print("   ⇒ 末态差：Δy=%.2f Δ|v|=%.2f（应 ≈0）"
          % (a["pre"]["y"] - b["pre"]["y"], a["pre"]["spd"] - b["pre"]["spd"]))

    pg.goto(s.url); pg.wait_for_timeout(450)
    c = run(pg, "G2c e=1 反弹 · 闸开", dict(base, gate=True, y=180, vy=900, e=1.0), 70)
    pg.goto(s.url); pg.wait_for_timeout(450)
    d = run(pg, "G2d e=1 反弹 · 闸关", dict(base, gate=False, y=180, vy=900, e=1.0), 70)
    print("   ⇒ e=1 回升：闸开 %.1fpx / 闸关 %.1fpx（应一致）" % (rise(c), rise(d)))

    print("")
    print("############ G3 阴性：μ=0 且**没设过弹性**（理想光滑面）不许被压平 ############")
    pg.goto(s.url); pg.wait_for_timeout(450)
    g3 = run(pg, "G3 μ=0 未设 e · 闸开（地面也不设 e）",
             dict(base, gate=True, y=180, vy=900, e=None, mu=0.0, groundE=None), 70)
    g3_rise = rise(g3)
    print("   ⇒ 回升 %.1fpx" % g3_rise)

    print("")
    print("############ G4 阳性（R143-z7 分离闸）：e=0 正撞，求解器内部灌 500px/s **向外** ############")
    # 流程必须是「先正常落地（让检测器/成对缓存建立）→ 再摆成"正在往里撞"的态 → 在求解器内部灌」。
    # ★第一版直接从 y=388.4 起步：`Pairs.update` 一个对都没报（`W_EGATE_STAT.m=0`），
    #   闸根本没被喂到接触 —— 夹具少跑了几帧，检测器还没建好对。
    g4res = {}
    for g_on in (True, False):
        pg.goto(s.url); pg.wait_for_timeout(450)
        run(pg, "G4 预落地 %s" % ("闸开" if g_on else "闸关"), dict(base, gate=g_on), 45, None)
        pg.evaluate("""()=>{
          var mb=window.__D.B.mb;
          Matter.Sleeping.set(mb,false);
          Matter.Body.setPosition(mb,{x:700,y:388.4});          // 比静止位再压深 2px
          Matter.Body.setVelocity(mb,{x:0,y:500/60});           // 500px/s 正在往里撞
        }""")
        pg.evaluate("()=>{window.__EGDBG=[];}")
        pg.evaluate("()=>window.__step(2)")          # 让接触对重新建立
        # ★必须在**灌之前**重新把"正在往里撞"的速度装回去：上一步的 2 帧已经把它吃掉，
        #   否则 `relN0` 只剩静置的 −10.8px/s，测到的就只是"总速度限幅"而不是"分离闸"。
        pg.evaluate("""()=>{var mb=window.__D.B.mb;Matter.Sleeping.set(mb,false);
                            Matter.Body.setVelocity(mb,{x:0,y:500/60});}""")
        pre4 = pg.evaluate("()=>window.__samp()")
        pg.evaluate("([vx,vy])=>window.__kick(vx,vy)", [0, -500])
        post4 = pg.evaluate("()=>window.__step(1)")[0]
        stat4 = pg.evaluate("()=>({n:W_EGATE_STAT.n,m:W_EGATE_STAT.m,max:W_EGATE_STAT.max})")
        dbg4 = pg.evaluate("""()=>{
          var B=window.__D.B, mb=B.mb, pl=(MW.engine.pairs.list||[]), out=[];
          for(var i=0;i<pl.length;i++){
            var p=pl[i];
            if(p.bodyA!==mb&&p.bodyB!==mb)continue;
            var c=p.collision||{};
            out.push({nA:(c.parentA===mb.parent), nB:(c.parentB===mb.parent),
                      nx:c.normal?+c.normal.x.toFixed(3):null,
                      ny:c.normal?+c.normal.y.toFixed(3):null});
          }
          return {eg:B._eg?[+B._eg.x.toFixed(3),+B._eg.y.toFixed(3)]:null, sep:B._egSep,
                  N:(B._egN||[]).map(function(q){return [+q.x.toFixed(2),+q.y.toFixed(2)];}),
                  hit:B._egHit, pairs:out};
        }""")
        print("   DBG:", json.dumps(dbg4, ensure_ascii=False))
        pk = pg.evaluate("()=>({keys:Object.keys(MW.engine.pairs), nab:(MW.engine.pairs.collisionActive||[]).length})")
        print("   pairs keys:", json.dumps(pk, ensure_ascii=False))
        eg = pg.evaluate("()=>(window.__EGDBG||[]).slice(-10)")
        for g in eg:
            print("     EG: relN=%s eg=%s out=%s stA=%s er=%s" % (g["relN"], g["eg"], g["out"], g["stA"], g["er"]))
        gt = pg.evaluate("()=>(window.__gt||[]).slice(0,8)")
        for g in gt:
            print("     mark: stA=%s stC=%s out=%s n=%s eg=%s relN=%s"
                  % (g["stA"], g["stC"], g["out"], g["n"], g["eg"], g["relN"]))
        print("")
        print("=== G4 %s · 正撞(vy=%+.0f) + 求解器内部灌 (0,−500) ==="
              % ("闸开" if g_on else "闸关（负对照）", pre4["vy"]))
        print("   灌前 |v|=%.1f contacts=%d ｜ 一帧后 vy=%+.1f |v|=%.1f ｜ STAT=%s"
              % (pre4["spd"], pre4["n"], post4["vy"], post4["spd"],
                 json.dumps(stat4, ensure_ascii=False)))
        g4res[g_on] = post4

    print("")
    print("PAGEERRORS:", s.pageerrors[:3])

    ok = []
    ok.append(("G1 阳性：1500px/s 注入被压到 <100px/s", g1a_spd < 100 and g1_stat["n"] > 0))
    ok.append(("G1' 负对照：闸关时同样的注入仍在（>1000px/s）", g1b_spd > 1000))
    ok.append(("G2a e=0 正常落地：闸开/关末态一致", abs(a["pre"]["y"] - b["pre"]["y"]) < 0.05))
    ok.append(("G2c e=1 照旧弹（闸开/关回升一致）", abs(rise(c) - rise(d)) < 2.0))
    ok.append(("G3 μ=0 未设弹性（理想光滑面）不许被压平", g3_rise > 120))
    ok.append(("G4 分离闸：e=0 正撞后的外向 500px/s 被削到 <60", g4res[True]["spd"] < 60))
    ok.append(("G4' 负对照：闸关时那 500px/s 仍在（>400）", g4res[False]["spd"] > 400))
    print("")
    print("---- 判定 ----")
    for nm, v in ok:
        print("  %s  %s" % ("OK  " if v else "FAIL", nm))
    print("R143Z6_EGATE_ALL_OK: %s" % all(v for _, v in ok))
