# -*- coding: utf-8 -*-
"""_diag_z_deeppen.py —— 「弹性=0 却被弹飞」的真因（用户点名：**地面器件**）。

用户原话（2026-10-19 11:10 录屏）：
  「我觉得是那个地面器件的问题，你看弹性明明调成了0，从上面松手却会被弹飞出去，
    你自己尝试用夹具复现，复现不出来说明你夹具有问题，继续修」

★上一版夹具错在哪（先记下来，别再犯）：我按 `a` 字段当**角度**读，把 bar0 当成水平板，
  摆了「V 形」去试 —— 球稳稳停住、复现不出。`a` 就是 `mb.angle`（**弧度**，见 recSnap 20990），
  bar0 实际是 **57.67°** 的斜杆。夹具抄错一个数，整轮白跑。

录屏真实场景（`rec_2026-10-19-11-10-00.json`，全部从 `bs[]` 逐字抄）：
  bar0 (555 , 281.5) a=+1.0066 (=57.67°) 260×18 fixed
  bar1 (688 , 387.5) a= 0        260×18 fixed
  bar2 (691.5,316  ) a=-0.7854 (=-45°)  260×18 fixed
  ball (628.12,231.59) r=70  v=(311.2,878.1)px/s  ω=4.30  rf=0  e=0  μ=0.08
  真实现象（t=2410 → 2427，**一帧之内**）：
      v (311.2, 878.1) → (**-802.6, -1268.4**)   |v| 931.7 → **1501.0**（+61%）
      ω +4.30 → **-20.86**
  ⇒ 碰撞把球**沿 bar0 轴向反着**以 1.6 倍速度甩出去。法向投影（e=0）完全解释不了。

本探针：① 用产品真实入口重建这一幕；② 逐通道消融（circleRollStep / collideBodies /
elasticContactFix / envRestFix），看哪一条是那个 1.6 倍的来源。
"""
import json
import math

from _harness import Suite

BARS = [
    dict(x=555.0, y=281.5, th=1.0066),
    dict(x=688.0, y=387.5, th=0.0),
    dict(x=691.5, y=316.0, th=-0.7854),
]

SETUP = r"""(cfg)=>{
  clearAll(); ensureMatter(); TIME_SCALE=0; GRAV=2600;
  var out={bars:[],ablate:cfg.ablate||'none'};
  /* ---- 通道开关（用全局函数重绑定实现；产品里是顶层函数声明 ⇒ 调用点每次按名字查全局）---- */
  if(!window.__orig){
    window.__orig={crs:window.circleRollStep,cb:window.collideBodies,
                   ecf:window.elasticContactFix};
  }else{
    window.circleRollStep=window.__orig.crs; window.collideBodies=window.__orig.cb;
    window.elasticContactFix=window.__orig.ecf;
  }
  if(cfg.ablate==='noroll')window.circleRollStep=function(){};
  if(cfg.ablate==='nocollide')window.collideBodies=function(){};
  if(cfg.ablate==='noelastic')window.elasticContactFix=function(){};
  var bars=[];
  for(var i=0;i<cfg.bars.length;i++){
    var s=cfg.bars[i];
    var G=makeGround(s.x,s.y,260);
    if(!G){out.err='makeGround null';return out;}
    G.th=s.th;
    Matter.Body.setStatic(G.mb,true);
    Matter.Body.setPosition(G.mb,{x:G.x,y:G.y});
    Matter.Body.setAngle(G.mb,s.th);
    applyParam(G,PARAM_DEFS['wbounc'],0);
    applyParam(G,PARAM_DEFS['wfrict'],0.08);
    bars.push(G);
  }
  var r=70, pts=[];
  for(var k=0;k<32;k++){var a=k/32*6.2832;pts.push([cfg.bx+Math.cos(a)*r,cfg.by+Math.sin(a)*r]);}
  var B=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  applyParam(B,PARAM_DEFS['wbounc'],0);
  applyParam(B,PARAM_DEFS['wfrict'],0.08);
  Matter.Body.setPosition(B.mb,{x:cfg.bx,y:cfg.by});
  Matter.Body.setVelocity(B.mb,{x:cfg.bvx/60,y:cfg.bvy/60});
  Matter.Body.setAngularVelocity(B.mb,cfg.bom/60);
  Matter.Sleeping.set(B.mb,false);
  window.__D={ball:B,bars:bars};
  out.ball={mbE:+B.mb.restitution.toFixed(3),wBounc:B.wBounc,mu:+B.mb.friction.toFixed(3),
            R:+ (B.mb.circleRadius||0).toFixed(2),m:+B.mb.mass.toFixed(2),
            vx:+(B.mb.velocity.x*60).toFixed(1),vy:+(B.mb.velocity.y*60).toFixed(1),
            om:+(B.mb.angularVelocity*60).toFixed(2)};
  for(var j=0;j<bars.length;j++){
    var G=bars[j];
    out.bars.push({e:+G.mb.restitution.toFixed(3),mu:+G.mb.friction.toFixed(3),
                   th:+(G.th||0).toFixed(4),static:!!G.mb.isStatic,
                   partE:+(G.mb.parts&&G.mb.parts[0]?G.mb.parts[0].restitution:0).toFixed(3)});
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
  window.__step=function(n){
    var arr=[];
    for(var k=0;k<n;k++){
      var dt=1/60;
      stepPhysics(dt); stepMatter(dt); stepSprings(dt); collideBodies(); stepGravity(dt);
      arr.push(window.__samp());
    }
    return arr;
  };
  return out;
}"""

SCENE = dict(bars=BARS, bx=628.12, by=231.59, bvx=311.2, bvy=878.1, bom=4.30)


def run(pg, name, ablation, n=10, verbose=True):
    cfg = dict(SCENE)
    cfg["ablate"] = ablation
    st = pg.evaluate(SETUP, cfg)
    if st.get("err"):
        print("%-14s SETUP FAIL %s" % (name, st["err"]))
        return None
    arr = pg.evaluate("(n)=>window.__step(n)", n)
    peak = max(d["spd"] for d in arr)
    print("%-14s 入 v=(%7.1f,%7.1f) ω=%+6.2f → 峰值 |v|=%7.1f ω=%+7.2f  (×%.3f)"
          % (name, arr[0]["vx"], arr[0]["vy"], arr[0]["om"], peak,
             arr[arr.index(max(arr, key=lambda d: d["spd"]))]["om"],
             peak / max(1e-9, math.hypot(311.2, 878.1))))
    if verbose:
        for k, d in enumerate(arr):
            if not d["pairs"] and k > 2:
                continue
            print("     f%02d v=(%8.1f,%8.1f) |v|=%7.1f ω=%+7.2f pen=%5.2f n=(%s,%s) e=%s"
                  % (k, d["vx"], d["vy"], d["spd"], d["om"],
                     max([p["pen"] for p in d["pairs"]] or [0]),
                     ",".join(str(p["nx"]) for p in d["pairs"]),
                     ",".join(str(p["ny"]) for p in d["pairs"]),
                     ",".join(str(p["rest"]) for p in d["pairs"])))
    return arr


s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(500)
    st = pg.evaluate(SETUP, dict(SCENE, ablate="none"))
    print("SETUP:", json.dumps(st, ensure_ascii=False))
    pg.goto(s.url)
    pg.wait_for_timeout(400)
    print()
    run(pg, "A0 全开", "none", verbose=True)
    run(pg, "A1 关滚阻/滚动", "noroll")
    run(pg, "A2 关 collideBodies", "nocollide")
    run(pg, "A3 关 elasticFix", "noelastic")
    print("\nPAGEERRORS:", s.pageerrors[:3])
