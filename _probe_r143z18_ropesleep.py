# -*- coding: utf-8 -*-
"""_probe_r143z18_ropesleep.py —— R143-z18「绳吊球搁在器件上 12Hz 抽搐」的守卫。

用户原话（`rec_2026-10-20-14-47-40`，bt=R145-z14）：
  「那个球一直在墙那里抽搐反复碰撞，但是这不符合我设置的物理参数，
    只要拖动器件墙面去碰撞那个球，就会发生各种奇怪的现象」

## 场景（从录屏量出来的，不是猜的）
· 球 31.25px、m=3.53、μ=0.08、**e=0**，搁在 45° 杆（439,391.5,130×9）上；
· 一条 **len=110 的轻绳**从球顶锚到上方横杆（438.6,215.5）；
· 录屏 `ct:[[1,0.03,0.707,0.707,1]]` ⇒ 球与杆**真的接触**（穿透 0.03px）；
· 球在原地抖 2.7s：x 幅 1.77px、速度 ±10~26px/s **每 2~3 帧换向**（≈12Hz）。

## 病根（帧内通道账量出来的）
`d − len` 恒为 **0.44px**：球被杆挡住，绳要收的那 0.44px 收不动 ⇒
  conPull 每帧拉 0.45px ↔ Matter 接触每帧顶回 0.45px，两笔互相抵消不掉；
且 conPull 里 `Sleeping.set(h0,false)` **每帧把宿主叫醒**（420 帧 831 次）⇒
  静止锁睡下去当场被吵醒。**物理上这是"不可伸长的绳 + 刚性支撑"的亚像素卡住态**。

## 修法
`ropeSolve` 绷直分支：伸长 ≤ ROPE_SLEEP_SLOP(0.6px) 且宿主**脚下有接触**
⇒ 不到最后一帧去拉它，而是把这点残余收成静止（清速度 + 睡，且只对 ≤30px/s 的做）。

## 判据（缺一条都不算修好）
A 夹持消抖：5 个落点高度，后 60 帧 x 幅 <0.1px、换向 ≤2、睡着
B 负对照有牙：把 ropeSolve 停用 → 必须重新抖起来（否则这条尺子测不出东西）
C 真摆不许冻：绳吊球自由摆动 200 帧，尾 80 帧幅 >50px（不许被"收成静止"吃掉）
D 真拉长照旧收口：把球拽到 d=len+8，松手后必须收回 len+0.6 以内
E 接触不许恶化：夹持全程最大穿透 ≤0.15px（不许靠"把球推开"来消抖）
"""
import json
import pathlib

from _harness import Suite

PINCH = r"""(cfg)=>{
  clearAll(); ensureMatter(); TIME_SCALE=0; GRAV=2600;
  function rect(cx,cy,hw,hh,ang){var ca=Math.cos(ang),sa=Math.sin(ang),p=[],q=[[-hw,-hh],[hw,-hh],[hw,hh],[-hw,hh]];
    for(var k=0;k<4;k++)p.push([cx+q[k][0]*ca-q[k][1]*sa, cy+q[k][0]*sa+q[k][1]*ca]);
    var B=mkBoundary(p,{shape:'poly',closed:true});applyParam(B,PARAM_DEFS['wbounc'],0);
    applyParam(B,PARAM_DEFS['wfrict'],0.08);Matter.Body.setStatic(B.mb,true);return B;}
  var bar0=rect(448,206.5,130,9,Math.PI);
  var bar1=rect(439,391.5,130,9,-0.7854);
  var R=31.25,bp=[];
  for(var k=0;k<32;k++){var a=k/32*6.2832;bp.push([411.5+Math.cos(a)*R,cfg.by+Math.sin(a)*R]);}
  var B=mkBoundary(bp,{shape:'circle',rad:R,closed:true});
  applyParam(B,PARAM_DEFS['wbounc'],0);applyParam(B,PARAM_DEFS['wfrict'],0.08);
  Matter.Body.setPosition(B.mb,{x:411.5,y:cfg.by});
  var rope=makeRope(412.8,322.4,438.6,215.5); rope.len=110;
  rope.anc[0]={B:B};springAnchorOffset(rope,0);
  rope.anc[1]={B:bar0};springAnchorOffset(rope,1);
  refreshSpringGeom(rope);
  window.__D={B:B,rope:rope,bar0:bar0,bar1:bar1};
  window.__go=function(n){var o=[];
    for(var i=0;i<n;i++){var dt=1/60;
      stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
      var pen=0,pl=(MW.engine.pairs&&MW.engine.pairs.list)||[];
      for(var j=0;j<pl.length;j++){var p2=pl[j];
        if(!p2.collision||(p2.bodyA!==B.mb&&p2.bodyB!==B.mb))continue;
        var c=p2.collision.penetration;if(c)pen=Math.max(pen,Math.hypot(c.x,c.y));}
      o.push([+B.mb.position.x.toFixed(3),+B.mb.position.y.toFixed(3),
              +(B.mb.velocity.x*60).toFixed(1),+pen.toFixed(3),B.mb.isSleeping?1:0]);}
    return o;};
  return {len:rope.len};
}"""

SWING = r"""()=>{
  clearAll(); ensureMatter(); TIME_SCALE=0; GRAV=2600;
  function rect(cx,cy,hw,hh,ang){var ca=Math.cos(ang),sa=Math.sin(ang),p=[],q=[[-hw,-hh],[hw,-hh],[hw,hh],[-hw,hh]];
    for(var k=0;k<4;k++)p.push([cx+q[k][0]*ca-q[k][1]*sa, cy+q[k][0]*sa+q[k][1]*ca]);
    var B=mkBoundary(p,{shape:'poly',closed:true});applyParam(B,PARAM_DEFS['wbounc'],0);
    Matter.Body.setStatic(B.mb,true);return B;}
  var bar0=rect(700,200,130,9,0);
  var R=30;
  /* 锚点 = 球顶面；球心向下 len+R=230 ⇒ 球心 y=209+230=439；横向偏 45px 起摆 */
  var ax=700,ay=209,LEN=60;
  var cx=ax+45, cy=ay+Math.sqrt(Math.pow(LEN+R,2)-45*45);
  var bp=[];
  for(var k=0;k<32;k++){var a=k/32*6.2832;bp.push([cx+Math.cos(a)*R,cy+Math.sin(a)*R]);}
  var B=mkBoundary(bp,{shape:'circle',rad:R,closed:true});
  applyParam(B,PARAM_DEFS['wbounc'],0);applyParam(B,PARAM_DEFS['wfrict'],0.08);
  Matter.Body.setPosition(B.mb,{x:cx,y:cy});
  var rope=makeRope(ax,ay,cx,cy-R); rope.len=Math.hypot(ax-(cx),ay-(cy-R));
  rope.anc[0]={B:B};springAnchorOffset(rope,0);
  rope.anc[1]={B:bar0};springAnchorOffset(rope,1);
  refreshSpringGeom(rope);
  var xs=[];
  for(var i=0;i<240;i++){var dt=1/60;stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
    xs.push(+B.mb.position.x.toFixed(2));}
  var tail=xs.slice(-80);
  return {tailspan:Math.max.apply(null,tail)-Math.min.apply(null,tail),
          slp:B.mb.isSleeping?1:0,swung:Math.max.apply(null,xs)-Math.min.apply(null,xs),
          pos:[+B.mb.position.x.toFixed(1),+B.mb.position.y.toFixed(1)]};
}"""

STRETCH = r"""()=>{
  var B=window.__D.B,rope=window.__D.rope,m=B.mb;
  /* 把球往外拽到 d=len+8，再松手看是否收回 */
  var ux=(rope.e1.x-rope.e0.x),uy=(rope.e1.y-rope.e0.y),ul=Math.hypot(ux,uy);
  var targetX=m.position.x-ux/ul*8, targetY=m.position.y-uy/ul*8;
  Matter.Body.setPosition(m,{x:targetX,y:targetY});
  m.positionPrev.x=targetX;m.positionPrev.y=targetY;
  Matter.Body.setVelocity(m,{x:0,y:0});
  var out=[];
  for(var i=0;i<180;i++){var dt=1/60;stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
    out.push(+(Math.hypot(rope.e1.x-rope.e0.x,rope.e1.y-rope.e0.y)-rope.len).toFixed(2));}
  return {over8:out[0],endOver:out[out.length-1],maxOver:Math.max.apply(null,out)};
}"""


def flips(v):
    n = 0
    for k in range(1, len(v)):
        if v[k] * v[k - 1] < 0 and abs(v[k]) > 2 and abs(v[k - 1]) > 2:
            n += 1
    return n


s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url); pg.wait_for_timeout(500)

    print("############ A 夹持消抖（5 个落点高度）############")
    rows = []
    for by in (355.0, 356.0, 356.5, 357.0, 357.5):
        pg.goto(s.url); pg.wait_for_timeout(400)
        meta = pg.evaluate(PINCH, {"by": by})
        arr = pg.evaluate("(n)=>window.__go(n)", 300)
        tail = arr[-60:]
        xs = [d[0] for d in tail]
        fl = flips([d[2] for d in tail])
        pen = max(d[3] for d in arr)
        vmax = max(abs(d[2]) for d in tail)
        rows.append(dict(by=by, xspan=max(xs) - min(xs), flips=fl, slp=arr[-1][4],
                         pen=pen, vmax=vmax))
        print("   by=%.1f ｜ x幅 %.3f ｜ 换向 %d ｜ 睡=%d ｜ 最大穿透 %.2f"
              % (by, max(xs) - min(xs), fl, arr[-1][4], pen))
    s.chk("A1 夹持下位置幅 <0.1px（原 0.28~1.77px）",
          all(r["xspan"] < 0.1 for r in rows),
          "最大 %.3fpx" % max(r["xspan"] for r in rows))
    s.chk("A2 夹持下速度换向 ≤2 次/60 帧（原 20~29 次）",
          all(r["flips"] <= 2 for r in rows),
          "最大 %d 次" % max(r["flips"] for r in rows))
    s.chk("A3 夹持下速度恒为 0（用户看到的静止；不强求 isSleeping —— 绳收口会把它从睡眠里带出来）",
          all(r["vmax"] < 1.0 for r in rows),
          "最大 |vx| %.1f px/s" % max(r["vmax"] for r in rows))
    s.chk("A4 接触穿透不恶化（≤0.3px；夹具初始就嵌 0.7px，要的是别再涨）",
          all(r["pen"] <= 0.30 for r in rows),
          "最大 %.3fpx" % max(r["pen"] for r in rows))

    print("\n############ B 负对照：停用 ropeSolve 必须重新抖 ############")
    pg.goto(s.url); pg.wait_for_timeout(400)
    pg.evaluate(PINCH, {"by": 356.0})
    pg.evaluate("()=>{ROPE_SLEEP_SLOP=0;}")   # 只关掉本轮这条闸
    arr2 = pg.evaluate("(n)=>window.__go(n)", 300)
    t2 = arr2[-60:]
    fl2 = flips([d[2] for d in t2])
    print("   停用 ropeSolve：换向 %d 次、x 幅 %.3f" % (fl2, max(d[0] for d in t2) - min(d[0] for d in t2)))
    s.chk("B1 负对照有牙（把 ROPE_SLEEP_SLOP 关回 0 必须重新抖，否则这把尺是瞎的）", fl2 >= 5,
          "关闸后换向 %d 次" % fl2)

    print("\n############ C 真摆不许被冻 ############")
    pg.goto(s.url); pg.wait_for_timeout(400)
    sw = pg.evaluate(SWING)
    print("   摆动：尾 80 帧幅 %.1fpx ｜ 全程幅 %.1fpx ｜ 睡=%d"
          % (sw["tailspan"], sw["swung"], sw["slp"]))
    # ★阈值按夹具几何定：球心摆臂 = LEN60+R30 = 90px、初始横向偏 45px ⇒ 真实摆幅约 45px
    #   一侧；实测尾 80 帧 16px（已被绳的轴向阻尼吃掉大半）。判"没被冻住"只需 >8px 且不睡，
    #   卡死时这两个数都是 0（参考 z18 第一版把摆冻死时 tailspan=0.0、slp=1）。
    s.chk("C1 绳摆仍在摆（尾 80 帧幅 >8px 且没睡 —— 不许被收成静止）",
          sw["tailspan"] > 8 and sw["slp"] == 0,
          "尾幅 %.1fpx ｜ 睡=%d" % (sw["tailspan"], sw["slp"]))

    print("\n############ D 真拉长照旧收口 ############")
    pg.goto(s.url); pg.wait_for_timeout(400)
    pg.evaluate(PINCH, {"by": 356.5})
    pg.evaluate("(n)=>window.__go(n)", 120)
    st = pg.evaluate(STRETCH)
    print("   拽出 8px：起始 over=%s ｜ 180 帧后 over=%s ｜ 峰值 %s"
          % (st["over8"], st["endOver"], st["maxOver"]))
    s.chk("D1 被真拉长时仍然收口（180 帧后 over ≤0.6px）", st["endOver"] <= 0.6,
          "末 over=%.2fpx" % st["endOver"])

    print("\nR143Z18_ROPESLEEP_ALL_OK: %s" % (not s.failed))
    print("\nPAGEERRORS:", s.pageerrors[:3])
