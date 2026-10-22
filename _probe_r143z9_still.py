# -*- coding: utf-8 -*-
"""_probe_r143z9_still.py —— R143-z9「位置不动而速度一直有 ⇒ 按 0 处理」的标定。

用户原话（2026-10-19 22:29）：
  「往上移，这个球还是会自己又开始弹动，只有往下移才能恢复；往下移后也会弹两下再停止，
    而不是遵循我调节的弹性系数为0 碰撞到地面后直接停下来了」

实拍（`rec_2026-10-19-14-27-58.json`，e=0 的球卡在 45° 杆上）：
  位置只在 **0.5px** 里来回，`vx` 却在 −23~+33 之间**7 帧一周期逐位重复**，7 秒不停；
  ★而且那段时间**两块器件一动没动** ⇒ 与拖动无关，是独立的自持极限环。
  速度 × 时间早该走几十像素，实际净位移 0.5px ⇒ 两条独立来源**互相矛盾**。

判据：
  S1 **阳性**：静置球被人为灌"交替 ±20px/s"的假速度（净位移≈0）⇒ 锁必须把它清 0，
     `W_STILL_STAT.n` 递增；关锁时假速度必须一直留着。
  S2 **阴性**：真横向运动（200px/s）不许被误杀 —— 开/关锁滑行距离一致。
  S3 **阴性**：自由落体落点一致。
  S4 **阴性**：斜面滚动的位移一致。
  S5 **阴性（R129-A2b 的同源独立尺子）**：**真自转**不许被这把锁睡掉 ——
     球悬空（GRAV=0、不接触任何件）+ 灌 S1 那种交替假 vx（净位移≈0）+ ω=5rad/s
     ⇒ 60 帧后 ω 仍 >3、且**没睡着**、且走的是 `W_STILL_STAT.spin` 分支。
     ★这条守的是"睡眠 = 整个跳过更新"的副作用：z9 第一版连 ω 一起清并强制睡眠，
       校里"原位高速自转的圆"被冻死（`_verify_r129.py` A2b θ 卡在 234.0°、ω末=0）。
  S6 **阳性（R143-z10 振幅带）**：把录屏 `rec_2026-10-19-16-00-30` 左球**逐帧速度序列**
     （186 帧，爆发式 ±27px/s、中间夹 0）原样注入落地静止的球 ——
     ★这条模式 12 帧净位移最大 ±1.39px，**纯净位移判据一个窗口都够不着**（实测 n=0）；
     必须靠「窗内 x、y 振幅都 <2px」的第二条判据在若干帧内钉住（末睡 + 尾幅<0.05）。
     锁关时抖动必须留着（负对照有牙）。
"""
import json
import math

from _harness import Suite

SETUP = r"""(cfg)=>{
  clearAll(); ensureMatter(); TIME_SCALE=0; GRAV=(cfg.nograv?0:2600);
  W_STILL_ON=!!cfg.lock;
  var G=makeGround(cfg.gx,cfg.gy,400);
  G.th=cfg.gth;
  Matter.Body.setStatic(G.mb,true);
  Matter.Body.setPosition(G.mb,{x:G.x,y:G.y});
  Matter.Body.setAngle(G.mb,cfg.gth);
  applyParam(G,PARAM_DEFS['wbounc'],0);
  applyParam(G,PARAM_DEFS['wfrict'],0.08);
  var r=31.25,pts=[];
  for(var k=0;k<32;k++){var a=k/32*6.2832;pts.push([cfg.bx+Math.cos(a)*r,cfg.by+Math.sin(a)*r]);}
  var B=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  applyParam(B,PARAM_DEFS['wbounc'],0);
  applyParam(B,PARAM_DEFS['wfrict'],0.08);
  Matter.Body.setPosition(B.mb,{x:cfg.bx,y:cfg.by});
  Matter.Body.setVelocity(B.mb,{x:(cfg.bvx||0)/60,y:(cfg.bvy||0)/60});
  Matter.Sleeping.set(B.mb,false);
  if(cfg.spin)Matter.Body.setAngularVelocity(B.mb,cfg.spin/60);   // S5：真实自转（rad/s）
  window.__D={B:B,G:G};
  window.__samp=function(){
    var mb=B.mb;
    return {x:+mb.position.x.toFixed(3),y:+mb.position.y.toFixed(3),
      vx:+(mb.velocity.x*60).toFixed(2),vy:+(mb.velocity.y*60).toFixed(2),
      spd:+(Math.hypot(mb.velocity.x,mb.velocity.y)*60).toFixed(2),
      om:+((mb.angularVelocity||0)*60).toFixed(2),th:+mb.angle.toFixed(3),
      slp:!!mb.isSleeping};
  };
  /* fake>0 ⇒ 每帧交替灌 ±fake px/s 的"假速度"（净位移≈0，正是极限环的样子） */
  window.__step=function(n,fake){
    var arr=[];
    for(var k=0;k<n;k++){
      if(fake){
        /* ★不唤醒：真实场景里求解器不会"唤醒+注入"，它只是让一个醒着的体在抖。
         *   如果锁把它弄睡了，后续注入就该**失效**（对睡着的体 setVelocity 本来就不生效）——
         *   这正是我们要的判据：锁关 ⇒ 一直醒着一直抖；锁开 ⇒ 睡着、注入无效、彻底停。 */
        /* ★只在**醒着**时注入：真实场景里"注入"来自求解器对醒着的体的积分，
         *   一旦锁把它弄睡，求解器就不再有输入 ⇒ 它会一直睡。
         *   第一版每帧强制唤醒 + 注入，把"睡着"的效果整个抹掉了（测出来 n=0、假绿）。 */
        if(k===0)Matter.Sleeping.set(B.mb,false);   // 只在**开局**唤醒一次（它落地后自然睡了）
        if(!B.mb.isSleeping){
          var s=(k%2?1:-1)*fake/60;
          Matter.Body.setVelocity(B.mb,{x:s,y:0});
        }
      }
      var dt=1/60;
      stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
      wStillLock(B);                 // ★产品里这句在 stepMatter 的回写循环里；探针直调等价
      arr.push(window.__samp());
    }
    return arr;
  };
  return {ballE:+(B.mb.restitution||0).toFixed(3),R:+(B.mb.circleRadius||0).toFixed(2),
          lock:W_STILL_ON};
}"""

SETUP_S6 = r"""(cfg)=>{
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
  window.__settle=function(n){
    for(var q=0;q<n;q++){var dt=1/60;
      stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);}
    return +B.mb.position.y.toFixed(2);
  };
  window.__replay=function(rv){            /* 逐帧灌录屏速度（S6）：只在醒着时灌，开局唤醒一次 */
    var arr=[];
    for(var k=0;k<rv.length;k++){
      if(k===0)Matter.Sleeping.set(B.mb,false);
      if(!B.mb.isSleeping)Matter.Body.setVelocity(B.mb,{x:rv[k][0]/60,y:rv[k][1]/60});
      var dt=1/60;
      stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
      wStillLock(B);
      arr.push({x:+B.mb.position.x.toFixed(3),y:+B.mb.position.y.toFixed(3),
        vx:+(B.mb.velocity.x*60).toFixed(1),
        spd:+(Math.hypot(B.mb.velocity.x,B.mb.velocity.y)*60).toFixed(1),
        slp:!!B.mb.isSleeping,n:W_STILL_STAT.n});
    }
    return arr;
  };
  return {ok:1};
}"""


def run(pg, name, cfg, n=60, fake=0):
    st = pg.evaluate(SETUP, cfg)
    # ★必须先落地：第一版一上来就注入假速度，球还在自由落体（y 走了 26px）⇒ 净位移远大于 1px
    #   ⇒ 静止锁正确地**不**触发，测出来是"锁没生效"，其实是夹具没让它静下来。
    pg.evaluate("([n,f])=>window.__step(n,f)", [45, 0])
    arr = pg.evaluate("([n,f])=>window.__step(n,f)", [n, fake])
    sp = [d["spd"] for d in arr]
    xs = [d["x"] for d in arr]
    ys = [d["y"] for d in arr]
    tail = sp[-24:]
    print("\n=== %s ｜ lock=%s fake=%s ===" % (name, cfg["lock"], fake))
    print("   末态 (%8.2f,%8.2f) |v|=%.2f 睡=%s ｜ 后 24 帧 |v| max=%.1f 均值=%.1f"
          % (arr[-1]["x"], arr[-1]["y"], arr[-1]["spd"], arr[-1]["slp"],
             max(tail), sum(tail) / len(tail)))
    print("   x 范围 %.2f..%.2f（幅 %.2f）｜ y 范围 %.2f..%.2f（幅 %.2f）"
          % (min(xs), max(xs), max(xs) - min(xs), min(ys), max(ys), max(ys) - min(ys)))
    xs_t=xs[-24:]
    return dict(st=st, arr=arr, tailmax=max(tail), xspan_tail=max(xs_t)-min(xs_t),
                dx=xs[-1] - xs[0], dy=ys[-1] - ys[0],
                xspan=max(xs) - min(xs))


s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url); pg.wait_for_timeout(500)

    print("############ S1 阳性：净位移≈0 的假速度必须被清 0 ############")
    flat = dict(gx=700, gy=470, gth=0.0, bx=700, by=300, bvx=0, bvy=0)
    pg.goto(s.url); pg.wait_for_timeout(400)
    s1a = run(pg, "S1 锁开", dict(flat, lock=True), 60, fake=20)
    stat = pg.evaluate("()=>({n:W_STILL_STAT.n})")
    print("   W_STILL_STAT =", json.dumps(stat))
    pg.goto(s.url); pg.wait_for_timeout(400)
    s1b = run(pg, "S1 锁关（负对照）", dict(flat, lock=False), 60, fake=20)
    stat_b = pg.evaluate("()=>({n:W_STILL_STAT.n})")
    print("   W_STILL_STAT(锁关) =", json.dumps(stat_b))

    print("\n############ S2 阴性：真运动不许被误杀 ############")
    move = dict(gx=700, gy=470, gth=0.0, bx=460, by=300, bvx=200, bvy=0)
    pg.goto(s.url); pg.wait_for_timeout(400)
    s2a = run(pg, "S2 锁开 · 200px/s 横滑", dict(move, lock=True), 90)
    pg.goto(s.url); pg.wait_for_timeout(400)
    s2b = run(pg, "S2 锁关 · 200px/s 横滑", dict(move, lock=False), 90)

    print("\n############ S3 阴性：自由落体 ############")
    drop = dict(gx=700, gy=470, gth=0.0, bx=700, by=80, bvx=0, bvy=0)
    pg.goto(s.url); pg.wait_for_timeout(400)
    s3a = run(pg, "S3 锁开 · 落体", dict(drop, lock=True), 90)
    pg.goto(s.url); pg.wait_for_timeout(400)
    s3b = run(pg, "S3 锁关 · 落体", dict(drop, lock=False), 90)

    print("\n############ S4 阴性：30° 斜面滚动 ############")
    slope = dict(gx=700, gy=470, gth=-0.5236, bx=640, by=390, bvx=0, bvy=0)
    pg.goto(s.url); pg.wait_for_timeout(400)
    s4a = run(pg, "S4 锁开 · 斜面", dict(slope, lock=True), 60)
    pg.goto(s.url); pg.wait_for_timeout(400)
    s4b = run(pg, "S4 锁关 · 斜面", dict(slope, lock=False), 60)

    print("\n############ S5 阴性：真自转不许被睡掉 ############")
    # 悬空（不接触任何地面件）⇒ 没有求解器位置修正那套"假速度"来源；交替灌 vx 只为
    # 让**平移矛盾**这条前提成立，从而逼锁进入"要不要连 ω 一起清"的分支。
    spin = dict(gx=700, gy=470, gth=0.0, bx=700, by=300, bvx=0, bvy=0,
                nograv=1, spin=5)
    pg.goto(s.url); pg.wait_for_timeout(400)
    s5 = run(pg, "S5 锁开 · 悬空自转", dict(spin, lock=True), 60, fake=20)
    st5 = pg.evaluate("()=>W_STILL_STAT")
    print("   W_STILL_STAT =", json.dumps(st5))

    print("\n############ S6 阳性：录屏逐帧速度序列（R143-z10 振幅带） ############")
    # 录屏 rec_2026-10-19-16-00-30 左球 187 帧位置的逐帧差分（px/s）；真实爆发式抖动模式。
    xs = [411.99, 411.99, 411.96, 411.51, 411.51, 411.06, 411.06, 411.07, 411.52, 411.52, 411.97, 412.2, 412, 412, 411.77, 411.34, 411.06, 410.93, 410.96, 411.13, 411.46, 411.93, 411.93, 412.27, 412.08, 412.08, 411.94, 411.54, 411.54, 411.22, 411.22, 411.28, 411.78, 411.36, 411.09, 410.97, 411, 411.17, 411.48, 411.92, 411.92, 412.21, 412.01, 411.94, 412, 412.2, 412.46, 412.36, 412.39, 412.39, 412.16, 411.89, 411.77, 411.79, 411.97, 411.97, 412.12, 412.12, 411.82, 411.69, 411.85, 412.16, 412.6, 412.51, 412.51, 412.17, 412.17, 411.7, 411.7, 411.85, 412.15, 412.58, 412.49, 412.52, 412.35, 412.32, 412.44, 412.53, 412.45, 412.26, 412.21, 412.3, 412.49, 412.39, 412.39, 412.43, 412.21, 411.99, 411.99, 411.88, 411.42, 411.42, 410.97, 410.97, 411.12, 411.42, 411.86, 411.86, 412.17, 411.96, 411.9, 411.98, 412.19, 412.19, 412.19, 412.19, 411.96, 411.86, 411.4, 411.1, 410.94, 410.94, 410.94, 411.39, 411.82, 411.82, 412.15, 411.95, 411.95, 411.79, 411.79, 411.38, 411.01, 411.05, 411.25, 411.59, 412.08, 412.08, 412.53, 412.07, 412.07, 411.55, 411.52, 411.64, 411.91, 412.32, 412.32, 412.41, 412.24, 412.24, 412.04, 411.69, 411.69, 411.46, 411.57, 411.83, 412.24, 412.56, 412.56, 412.12, 411.82, 411.68, 411.68, 411.84, 412.14, 412.55, 412.48, 412.52, 412.36, 412.35, 412.35, 412.14, 411.87, 411.87, 411.78, 411.95, 411.95, 412.13, 411.83, 411.68, 411.69, 411.85, 412.16, 412.59, 412.51, 412.53, 412.36, 412.34, 412.45, 412.33, 412.34, 412.34, 412.13, 411.85, 411.85, 411.76, 411.93]
    ys = [353.9, 353.9, 353.86, 353.77, 353.77, 353.74, 353.74, 353.82, 354.05, 354.05, 354.17, 354.21, 354.17, 354.17, 354.12, 354, 353.91, 353.85, 353.83, 353.86, 353.93, 354.05, 354.05, 354.13, 354.06, 354.06, 353.99, 353.88, 353.88, 353.79, 353.79, 353.84, 354.04, 353.97, 353.93, 353.93, 353.96, 354.01, 354.07, 354.15, 354.15, 354.2, 354.17, 354.16, 354.17, 354.21, 354.25, 354.21, 354.2, 354.2, 354.11, 354.02, 353.96, 353.94, 353.98, 353.98, 354.01, 354.01, 353.87, 353.74, 353.8, 353.92, 354.08, 354.1, 354.1, 354.02, 354.02, 353.77, 353.76, 353.82, 353.93, 354.1, 354.11, 354.16, 354.14, 354.16, 354.21, 354.24, 354.22, 354.16, 354.14, 354.16, 354.2, 354.17, 354.17, 354.19, 354.14, 354.06, 354.06, 353.99, 353.88, 353.88, 353.78, 353.82, 353.9, 354.01, 354.14, 354.14, 354.21, 354.16, 354.14, 354.14, 354.17, 354.17, 354.14, 354.14, 354.06, 353.99, 353.87, 353.8, 353.79, 353.82, 353.82, 354, 354.12, 354.12, 354.2, 354.15, 354.15, 354.08, 354.08, 353.96, 353.82, 353.82, 353.88, 353.98, 354.11, 354.11, 354.24, 354.13, 354.13, 353.91, 353.87, 353.88, 353.95, 354.07, 354.07, 354.09, 354.02, 354.02, 353.95, 353.83, 353.83, 353.75, 353.83, 353.95, 354.11, 354.22, 354.22, 354.09, 353.98, 353.9, 353.88, 353.92, 354.01, 354.14, 354.14, 354.17, 354.14, 354.16, 354.16, 354.1, 354, 354, 353.9, 353.95, 353.95, 353.98, 353.85, 353.77, 353.75, 353.81, 353.92, 354.09, 354.1, 354.16, 354.14, 354.15, 354.21, 354.19, 354.2, 354.2, 354.14, 354.05, 354.05, 353.95, 353.99]
    # ★数据来源：rec_2026-10-19-16-00-30.json 左球（bs[2]）187 帧原值，由脚本提取嵌入（不许手抄）。
    #   x 轴是抖动模式所在；y 是旧构建滚动吸附造成的缓降（注入平地后由地面接管）。
    RV = []
    for k in range(len(xs) - 1):
        RV.append([round((xs[k + 1] - xs[k]) * 60.0, 1), round((ys[k + 1] - ys[k]) * 60.0, 1)])

    pg.goto(s.url); pg.wait_for_timeout(400)
    pg.evaluate(SETUP_S6, {"lock": True})
    y_settle = pg.evaluate("(n)=>window.__settle(n)", 45)
    arr6 = pg.evaluate("(rv)=>window.__replay(rv)", RV)
    st6 = pg.evaluate("()=>W_STILL_STAT")
    tail6 = arr6[-24:]
    print("   落定期末 y=%s ｜ 锁首次触发帧=%s ｜ 末帧 睡=%s ｜ 尾24帧 x 幅=%.3f"
          % (y_settle, next((k for k, d in enumerate(arr6) if d["n"] > 0), None),
             arr6[-1]["slp"], max(d["x"] for d in tail6) - min(d["x"] for d in tail6)))
    print("   W_STILL_STAT =", json.dumps(st6))

    pg.goto(s.url); pg.wait_for_timeout(400)
    pg.evaluate(SETUP_S6, {"lock": False})
    pg.evaluate("(n)=>window.__settle(n)", 45)
    arr6b = pg.evaluate("(rv)=>window.__replay(rv)", RV)
    st6b = pg.evaluate("()=>W_STILL_STAT")
    tail6b = arr6b[-24:]
    print("   锁关：末帧 睡=%s |v|=%.1f ｜ 尾24帧 x 幅=%.3f ｜ STAT=%s"
          % (arr6b[-1]["slp"], arr6b[-1]["spd"],
             max(d["x"] for d in tail6b) - min(d["x"] for d in tail6b), json.dumps(st6b)))

    print("\n---- 判定 ----")
    ok = []
    # ★判据看**位置**和**睡眠**，不看速度读数：探针为了模拟极限环每帧都在灌速度，
    #   对已睡的体 `setVelocity` 仍会改 velocity 字段（但 Matter 不积分）⇒ 读数不代表运动。
    # 判"钉住"看**后 24 帧**的 x 幅：前 12 帧是锁的观察窗，抖是应该的。
    ok.append(("S1 阳性：锁开后球被钉住（后 24 帧 x 幅 <0.05px 且 睡着）",
               s1a["xspan_tail"] < 0.05 and s1a["arr"][-1]["slp"]))
    ok.append(("S1' 负对照：锁关时锁**没有**介入（W_STILL_STAT.n == 0）", stat_b["n"] == 0))
    ok.append(("S1'' 锁确实触发过（锁开时 W_STILL_STAT.n > 0）", stat["n"] > 0))
    ok.append(("S2 真横滑不被误杀（Δx 差 <5px）", abs(s2a["dx"] - s2b["dx"]) < 5))
    ok.append(("S3 自由落体落点一致（Δy 差 <0.5px）", abs(s3a["dy"] - s3b["dy"]) < 0.5))
    ok.append(("S4 斜面滚动位移一致（Δx 差 <3px）", abs(s4a["dx"] - s4b["dx"]) < 3))
    ok.append(("S5 ★真自转不许被睡掉（60 帧后 ω>3、没睡着、走 spin 分支）",
               abs(s5["arr"][-1]["om"]) > 3.0 and not s5["arr"][-1]["slp"]
               and st5["spin"] > 0 and st5["n"] == 0))
    ok.append(("S6 ★录屏速度序列被钉住（触发 + 末睡 + 尾幅<0.05）",
               st6["n"] > 0 and arr6[-1]["slp"]
               and max(d["x"] for d in tail6) - min(d["x"] for d in tail6) < 0.05))
    ok.append(("S6' 锁关时录屏抖动留着（负对照：未睡 或 尾幅>0.3px）",
               st6b["n"] == 0 and (not arr6b[-1]["slp"]
                                   or max(d["x"] for d in tail6b) - min(d["x"] for d in tail6b) > 0.3)))
    for nm, v in ok:
        print("  %s  %s" % ("OK  " if v else "FAIL", nm))
    print("R143Z9_STILL_ALL_OK: %s" % all(v for _, v in ok))
    print("\nPAGEERRORS:", s.pageerrors[:3])
