# -*- coding: utf-8 -*-
"""_diag_z13c_rope.py —— 复现 13-03-51 的真场景：**球被轻绳吊着**（`rp:1`，不是弹簧）。

前几轮复现失败的原因（本轮查明的）：我只看了 `bs`，**没看 `sp`**。
录屏 `init.sp` 有 1 条弹簧：e0=(412.8,322.4) 锚在**球顶面**、e1=(438.6,215.5) 锚在**上方横杆**，
len=110；球心 (411.5,353.6) 正好在锚点下方 31px（=球半径）⇒ 球是**吊着的**。
而且球挂在弹簧上时，`wStillConstrained` 会**豁免**静止锁（R58-E1 的既定口径）——
所以那把锁对这条现象从设计上就管不着。

本夹具手搭同一构型（makeSpring + anc[i]={B:host}，与产品锚定路径同源），
量：球是否悬停、抖动幅度/频率、弹簧 cur 与 len、以及静止锁有没有介入（应为 0）。
"""
import json

from _harness import Suite

SETUP = r"""(cfg)=>{ var cfgNoInject=!!cfg.noinject;
  clearAll(); ensureMatter(); TIME_SCALE=0; GRAV=2600;
  W_STILL_ON=!!cfg.lock;
  function rect(cx,cy,hw,hh,ang){
    var ca=Math.cos(ang),sa=Math.sin(ang),p=[];
    var pts=[[-hw,-hh],[hw,-hh],[hw,hh],[-hw,hh]];
    for(var k=0;k<4;k++)p.push([cx+pts[k][0]*ca-pts[k][1]*sa, cy+pts[k][0]*sa+pts[k][1]*ca]);
    var B=mkBoundary(p,{shape:'poly',closed:true});
    applyParam(B,PARAM_DEFS['wbounc'],0);
    applyParam(B,PARAM_DEFS['wfrict'],0.08);
    Matter.Body.setStatic(B.mb,true);
    return B;
  }
  var bar0=rect(448,206.5,130,9,Math.PI);
  var bar1=rect(439,391.5,130,9,-0.7854);
  var r=31.25,bp=[],k;
  for(k=0;k<32;k++){var a=k/32*6.2832;bp.push([411.5+Math.cos(a)*r,353.6+Math.sin(a)*r]);}
  var B=mkBoundary(bp,{shape:'circle',rad:r,closed:true});
  applyParam(B,PARAM_DEFS['wbounc'],0);
  applyParam(B,PARAM_DEFS['wfrict'],0.08);
  Matter.Body.setPosition(B.mb,{x:411.5,y:353.6});
  /* ★弹簧：与录屏同端点（球顶面 → 横杆下表面），锚定走产品同一条路径 */
  var S=makeRope(412.8,322.4,438.6,215.5);
  if(cfg.attach){
    S.anc[0]={B:B};springAnchorOffset(S,0);
    S.anc[1]={B:bar0};springAnchorOffset(S,1);
  }
  if(cfg.ks){S.ks=cfg.ks;}
  if(cfg.damp!=null){S.damp=cfg.damp;}
  refreshSpringGeom(S);
  window.__D={B:B,S:S,bar0:bar0,bar1:bar1};
  window.__samp=function(){
    var mb=B.mb;
    return {x:+mb.position.x.toFixed(3),y:+mb.position.y.toFixed(3),
      vx:+(mb.velocity.x*60).toFixed(2),vy:+(mb.velocity.y*60).toFixed(2),
      th:+mb.angle.toFixed(3),slp:!!mb.isSleeping,
      cur:+((S&&S.cur)||0).toFixed(2),len:S?S.len:null,
      e0:S&&S.e0?[+S.e0.x.toFixed(1),+S.e0.y.toFixed(1)]:null,
      e1:S&&S.e1?[+S.e1.x.toFixed(1),+S.e1.y.toFixed(1)]:null,
      a0:S&&S.anc&&S.anc[0]&&S.anc[0].B?'Y':'-',
      a1:S&&S.anc&&S.anc[1]&&S.anc[1].B?'Y':'-'};
  };
  window.__step=function(n){
    var arr=[];
    for(var k=0;k<n;k++){
      var dt=1/60;
      stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
      if(cfg.noSpin)Matter.Body.setAngularVelocity(B.mb,0);   /* 判定实验：掐掉自转 */
      arr.push(window.__samp());
    }
    return arr;
  };
  window.__replay=function(rv){
    var arr=[];
    for(var k=0;k<rv.length;k++){
      if(k===0)Matter.Sleeping.set(B.mb,false);
      if(!B.mb.isSleeping&&!cfgNoInject)Matter.Body.setVelocity(B.mb,{x:rv[k][0]/60,y:rv[k][1]/60});
      var dt=1/60;
      stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
      wStillLock(B);
      arr.push(window.__samp());
    }
    return arr;
  };
  return {ks:S.ks,len:S.len,damp:(typeof SPR_DAMP!=='undefined'?SPR_DAMP:null),
          anc:[!!(S.anc[0]&&S.anc[0].B),!!(S.anc[1]&&S.anc[1].B)],ballE:+(B.mb.restitution||0).toFixed(3)};
}"""

def run(pg, name, cfg, n=240):
    pg.goto(s.url); pg.wait_for_timeout(450)
    st = pg.evaluate(SETUP, cfg)
    print("\n=== %s ｜ %s ===" % (name, json.dumps(st, ensure_ascii=False)))
    arr = pg.evaluate("(n)=>window.__step(n)", n)
    xs = [d["x"] for d in arr]; ys = [d["y"] for d in arr]
    vx = [d["vx"] for d in arr]
    tail = arr[-60:]
    def flips(seg):
        n = 0
        for k in range(1, len(seg)):
            if seg[k] * seg[k - 1] < 0 and abs(seg[k]) > 2 and abs(seg[k - 1]) > 2:
                n += 1
        return n
    print("   x %.2f..%.2f（幅 %.2f）｜ y %.2f..%.2f（幅 %.2f）"
          % (min(xs), max(xs), max(xs) - min(xs), min(ys), max(ys), max(ys) - min(ys)))
    print("   后60帧：x 幅 %.3f ｜ 换向 %d 次 ｜ 末帧 睡=%s cur=%.1f/len=%s anc=%s%s"
          % (max(d["x"] for d in tail) - min(d["x"] for d in tail), flips(vx[-61:]),
             arr[-1]["slp"], arr[-1]["cur"], arr[-1]["len"], arr[-1]["a0"], arr[-1]["a1"]))
    print("   抽样：")
    for k, d in enumerate(arr):
        if k % 20 and k < n - 6:
            continue
        print("     %3d (%8.2f,%7.2f) v=(%7.2f,%7.2f) th=%7.3f cur=%6.1f 睡=%s"
              % (k, d["x"], d["y"], d["vx"], d["vy"], d["th"], d["cur"], d["slp"]))
    return dict(arr=arr, xspan=max(xs) - min(xs), yspan=max(ys) - min(ys),
                tailx=max(d["x"] for d in tail) - min(d["x"] for d in tail),
                flips=flips(vx[-61:]), sleep=arr[-1]["slp"])


s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url); pg.wait_for_timeout(500)
    a = run(pg, "A 吊在弹簧上 · 锁开", {"lock": True, "attach": True}, 240)
    b = run(pg, "B 吊在弹簧上 · 锁关（对照）", {"lock": False, "attach": True}, 240)
    rs = []
    for ks, dp in ((250,0),(1000,0),(2000,0),(2000,6.8)):
        rs.append(((ks,dp), run(pg, "ks=%d damp=%s" % (ks,dp),
                           {"lock": True, "attach": True, "ks": ks, "damp": dp}, 240)))
    print("\n==== 汇总（劲度扫描）====")
    for ks, r in rs:
        print("  ks=%-5d damp=%-4s x幅 %6.2f ｜ y幅 %6.2f ｜ 后60帧 x幅 %5.3f ｜ 换向 %d"
              % (ks[0], ks[1], r["xspan"], r["yspan"], r["tailx"], r["flips"]))
    print("\nPAGEERRORS:", s.pageerrors[:3])
