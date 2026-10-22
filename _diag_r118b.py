# -*- coding: utf-8 -*-
"""_diag_r118b.py —— R118 急刹根因判别实验（两件套）

★ RETIRED（2026-09-23 / R119）：本文件的「机制」结论段已被源码证伪（详见
INVARIANTS §47.2 —— `postSolvePosition` 的 positionPrev 是同步走的，位置修正不改速度）。
真机制是 `Resolver.solveVelocity` 静置累加分支无分离判定 ⇒ 反弹被冲量追回（§47.3）。
未进 QUICK/CORE，留档只为保留量测口径与踩坑记录；不要再用它下结论。
（以下为 R118 原始文档，仅作留档，未经更正）

## 背景（_diag_r118a 第三轮已确认的事实）
- S2b（悬空固定框）：球 80px/s 匀速滚动撞框侧壁/底角 → 单子步 vx 80.02→0.63 px/s，
  ω 只从 6.50→6.32 缓慢衰减（随后靠地面摩擦把 ω 转回 6~12px/s 爬行再逐接触偷走）。
- 撞击子步 pair：rest=0.52 存在、ni=-0.161、sep=0.005、depth=0.291。
- 量级矛盾：e=0.52 的反弹应给 ~40px/s、|ni|≈0.97（mass 0.477）；实测两者都差一个量级。

## 源码解码（内联 Matter 0.20 Resolver.solveVelocity，webpack 块 @~85900）
- l = delta/baseDelta = 0.25（240Hz 子步）；u = -_restingThresh·l = -0.5 px/子步 = 120px/s 阈值。
- 快分支（U<u）：normalImpulse=0，Z=(1+e)·U·Y 全量反弹；
  慢分支：normalImpulse 累加、钳≤0（无独立反弹语义）。
- solvePosition/postSolvePosition 把穿透修正**只加在 position 上不动 positionPrev**
  ⇒ approach 速度先被位置解算吃掉，solveVelocity 看到的 U 已缩水。
- 80px/s = 0.333 px/子步 < 0.5 ⇒ 慢分支 + 位置修正吃速度 ⇒ 无反弹缓慢蠕入（假说）。

## 判别实验
  A（产品页，S2b）：包一层 Matter.Resolver.solveVelocity / postSolvePosition，
     逐子步记录球相关 pair 的 sep/depth/contactCount/normalImpulse 前后值 + 球速度前后值。
     若 solveVelocity 内部 Δv 与 pair 冲量对得上（而不是被外部改写）⇒ 凶手在求解器内部。
  B（原版 Matter 对照）：同一内联引擎，纯 Matter 世界（地面+悬空框+球），同参数同 240Hz
     子步时序，80/120/200px/s 三档撞击 × 悬空框/落地高墙两种障碍 + 一组 60Hz 无子步对照。
     若原版同样急刹 ⇒ 是 Matter 慢速撞击的固有行为（位置解算+静置分支吞反弹），
     不是产品通道写的。

末行 `R118B_ALL_OK: True`（实验完成即 True；结论看打印）。
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900
FLOOR_Y = 720

# ---------- A: 产品页 S2b + Resolver 钩子 ----------
SETUP = r"""(arg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  window.__L={sol:[],trace:false};
  if(!window.__solPatched&&typeof MW!=='undefined'&&MW){
    window.__solPatched=true;
    var R=Matter.Resolver;
    function ballFind(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(B.kind==='W'&&B.wshape==='circle')return B;}return null;}
    function snapPairs(pairs,mb){
      var out=[];
      for(var i=0;i<pairs.length;i++){var m=pairs[i];
        if(!m.isActive)continue;
        var a=m.collision.bodyA&&m.collision.bodyA.parent||m.collision.bodyA,
            b=m.collision.bodyB&&m.collision.bodyB.parent||m.collision.bodyB;
        if(a===mb||b===mb){
          var ob=(a===mb)?b:a;
          var isGround=(ob===MW.ground||ob===MW.wl||ob===MW.wr);
          var nis=[];for(var k=0;k<m.contacts.length;k++)nis.push(+(m.contacts[k].normalImpulse||0).toFixed(4));
          out.push({sep:+m.separation.toFixed(3),dep:+m.collision.depth.toFixed(3),
                    cc:m.contactCount,rest:+m.restitution.toFixed(2),nis:nis,
                    other:isGround?'ground':('st'+(ob.isStatic?1:0))});}}
      return out;}
    var oSv=R.solveVelocity,oPp=R.postSolvePosition;
    R.postSolvePosition=function(bds){
      var L=window.__L;
      if(L&&L.trace){var b=ballFind();
        if(b&&b.mb){
          var mb=b.mb;
          // positionImpulse 即将加到 position 上（positionPrev 不动）——把前后几何都记下来，
          // 速度真值 = (pos-posPrev)*240 px/s，可反推位置解算吃掉了多少接近速度。
          L.sol.push({ph:'pos',
            pi:[+(mb.positionImpulse.x||0).toFixed(3),+(mb.positionImpulse.y||0).toFixed(3)],
            px:+mb.position.x.toFixed(3),ppx:+mb.positionPrev.x.toFixed(3),
            py:+mb.position.y.toFixed(3),ppy:+mb.positionPrev.y.toFixed(3)});
          if(L.sol.length>6000)L.sol.shift();
        }}
      return oPp.apply(this,arguments);};
    R.solveVelocity=function(pairs,delta){
      var L=window.__L,b=L?ballFind():null;
      if(!L||!L.trace||!b||!b.mb)return oSv.apply(this,arguments);
      var mb=b.mb;
      var pre=snapPairs(pairs,mb);
      var v0=[+(mb.velocity.x*60).toFixed(2),+(mb.velocity.y*60).toFixed(2)];
      var r=oSv.apply(this,arguments);
      var v1=[+(mb.velocity.x*60).toFixed(2),+(mb.velocity.y*60).toFixed(2)];
      var post=snapPairs(pairs,mb);
      // 只留：有「非地面静体」接触，或单子步速度变化 >15px/s
      var hit=pre.some(function(p){return p.other==='st1';});
      var dv=Math.abs(v1[0]-v0[0])+Math.abs(v1[1]-v0[1]);
      if(hit||dv>15){
        L.sol.push({ph:'sv',v0:v0,v1:v1,pre:pre,post:post});
        if(L.sol.length>3000)L.sol.shift();
        if(Math.abs(v0[0])>60&&Math.abs(v1[0])<10)L.trace=false;  // 急刹已捕获，冻结缓冲
      }
      return r;};
  }
  // S2b：悬空固定框（底边 706，与 _diag_r118a 完全一致）
  var bx=mkBoundary([[700,650],[820,650],[820,706],[700,706]],{shape:'rect',closed:true});
  if(bx&&bx.mb)Matter.Body.setStatic(bx.mb,true);
  return {scn:'S2b',mode:PHYS_MODE,mw:!!MW,patched:!!window.__solPatched};
}"""

KICK = r"""(arg)=>{
  var B=null,i;
  for(i=bodies.length-1;i>=0;i--){
    if(bodies[i].kind==='W'&&bodies[i].wshape==='circle')B=bodies[i];
  }
  if(!B)return {err:'no-ball'};
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setVelocity(B.mb,{x:arg.vx/60,y:0});
  window.__L.trace=true;
  return {kicked:true,pos:[+B.mb.position.x.toFixed(1),+B.mb.position.y.toFixed(1)],
          rest:+(B.mb.restitution||0).toFixed(3),fric:+(B.mb.friction||0).toFixed(3),
          fricStatic:+(B.mb.frictionStatic||0).toFixed(3),
          r:+(B.mb.circleRadius||B.rad||0).toFixed(2)};
}"""


def analyze_a(sol):
    n_pos = sum(1 for r in sol if r["ph"] == "pos")
    n_sv = sum(1 for r in sol if r["ph"] == "sv")
    print("  [A] 记录 %d 条（pos=%d, sv=%d）" % (len(sol), n_pos, n_sv))
    # 定位第一次显著位置推挤（|pi.x|>0.05px ⇒ 该子步位置解算吃掉 ≥12px/s）
    j0 = None
    for i, r in enumerate(sol):
        if r["ph"] == "pos" and abs(r["pi"][0]) > 0.05:
            j0 = i
            break
    if j0 is None:
        print("  !! 未捕获显著位置推挤")
        return False
    lo, hi = max(0, j0 - 4), min(len(sol), j0 + 26)
    for i in range(lo, hi):
        r = sol[i]
        if r["ph"] == "pos":
            vx0 = (r["px"] - r["ppx"]) * 240.0
            vx1 = (r["px"] + r["pi"][0] - r["ppx"]) * 240.0
            print("   #%4d [pos] 推挤前vx=%7.2f  pi=(%+.3f,%+.3f)  推挤后vx=%7.2f"
                  % (i, vx0, r["pi"][0], r["pi"][1], vx1))
        else:
            mark = ""
            if abs(r["v0"][0]) > 20 and abs(r["v1"][0]) < 0.5 * abs(r["v0"][0]):
                mark = "  <<<大跳水"
            print("   #%4d [sv ] vx %7.2f → %7.2f%s" % (i, r["v0"][0], r["v1"][0], mark))
            for pp, tag in ((r.get("pre"), "前"), (r.get("post"), "后")):
                for p in pp:
                    print("         %s pair rest=%s sep=%s depth=%s cc=%s other=%s ni=%s"
                          % (tag, p["rest"], p["sep"], p["dep"], p["cc"], p["other"], p["nis"]))
    return True


# ---------- B: 原版 Matter 对照 ----------
CONTROL = r"""()=>{
  // 纯 Matter 世界：与产品同参数（r=12.32, rest .52, fric .08, GRAV=2600, 240Hz×4 子步）
  // 撞击定位 = 球-障碍 pair 首次 isActive（不靠 vx 推断）。
  function run(cfg){
    var e=Matter.Engine.create();
    e.gravity.y=2.6;
    var ground=Matter.Bodies.rectangle(0,50,8000,100,{isStatic:true});   // 顶面 y=0
    var box;
    if(cfg.wall){
      box=Matter.Bodies.rectangle(120,-200,20,400,{isStatic:true});      // 落地高墙，左面 x=110
    }else{
      box=Matter.Bodies.rectangle(120,-42,120,56,{isStatic:true});       // 悬空框，左面 x=60，底边 -14
    }
    Matter.Composite.add(e.world,[ground,box]);
    var ball=Matter.Bodies.circle(-80,-12.32,12.32,
      {restitution:0.52,friction:0.08,density:0.001,frictionAir:0.01});
    Matter.Composite.add(e.world,ball);
    // ★先空跑一步让 body.deltaTime 收敛到实际 delta（否则 _timeCorrection 把初速吃掉 3/4）
    Matter.Engine.update(e,1000/240);
    Matter.Body.setVelocity(ball,{x:cfg.v/60,y:0});
    var n=Math.round(cfg.ms*240);
    var ci=-1, vx=[], act=[];
    for(var s=0;s<n;s++){
      Matter.Engine.update(e,1000/240);
      vx.push(+(ball.velocity.x*60).toFixed(2));
      var on=false,pl=e.pairs.list;
      for(var q=0;q<pl.length;q++){
        if(!pl[q].isActive)continue;
        var a=pl[q].collision.bodyA&&pl[q].collision.bodyA.parent||pl[q].collision.bodyA,
            b=pl[q].collision.bodyB&&pl[q].collision.bodyB.parent||pl[q].collision.bodyB;
        if((a===ball&&b===box)||(a===box&&b===ball)){on=true;break;}}
      act.push(on);
      if(ci<0&&on&&s>0&&!act[s-1]&&vx[s-1]>0.5*cfg.v)ci=s;   // 首次激活且球还在接近
    }
    var out={cfg:cfg.label,v0:cfg.v};
    if(ci<0){
      // 诊断：到底撞没撞/停在哪
      var everOn=false;for(var q9=0;q9<act.length;q9++)if(act[q9]){everOn=true;break;}
      out.note='pair从未激活='+(!everOn)+'  末x='+ball.position.x.toFixed(1)+
               '（障碍左面='+(cfg.wall?110:60)+'）  末vx='+vx[vx.length-1]+
               '  vx样本='+[vx[0],vx[60],vx[120],vx[240],vx[480],vx[720]];
      out.finalVx=vx[vx.length-1];return out;}
    out.hitVx=vx[Math.max(0,ci-1)];out.afterVx=vx[ci];
    out.win=[];
    for(var k=Math.max(0,ci-2);k<Math.min(vx.length,ci+14);k++)out.win.push(vx[k]);
    out.vxPlus1s=vx[Math.min(vx.length-1,ci+240)];
    out.finalVx=vx[vx.length-1];
    return out;
  }
  var cfgs=[
    {label:'B1 悬空框 80px/s',  v:80,  wall:false, ms:5000},
    {label:'B2 悬空框 200px/s', v:200, wall:false, ms:5000},
    {label:'B3 落地高墙 80px/s',v:80,  wall:true,  ms:5000},
    {label:'B4 落地高墙 200px/s',v:200, wall:true,  ms:5000},
  ];
  var res=[];
  for(var i=0;i<cfgs.length;i++)res.push(run(cfgs[i]));
  // B5：60Hz 无子步对照（悬空框 80px/s）
  (function(){
    var e=Matter.Engine.create();e.gravity.y=2.6;
    var ground=Matter.Bodies.rectangle(0,50,8000,100,{isStatic:true});
    var box=Matter.Bodies.rectangle(120,-42,120,56,{isStatic:true});
    Matter.Composite.add(e.world,[ground,box]);
    var ball=Matter.Bodies.circle(-40,-12.32,12.32,
      {restitution:0.52,friction:0.08,density:0.001,frictionAir:0});
    Matter.Composite.add(e.world,ball);
    Matter.Engine.update(e,1000/60);   // 先空跑一步收敛 body.deltaTime
    Matter.Body.setVelocity(ball,{x:80/60,y:0});
    var n=5000*60,ci=-1,vx=[],act=[];
    for(var s=0;s<n;s++){
      Matter.Engine.update(e,1000/60);
      vx.push(+(ball.velocity.x*60).toFixed(2));
      var on=false,pl=e.pairs.list;
      for(var q=0;q<pl.length;q++){
        if(!pl[q].isActive)continue;
        var a=pl[q].collision.bodyA&&pl[q].collision.bodyA.parent||pl[q].collision.bodyA,
            b=pl[q].collision.bodyB&&pl[q].collision.bodyB.parent||pl[q].collision.bodyB;
        if((a===ball&&b===box)||(a===box&&b===ball)){on=true;break;}}
      act.push(on);
      if(ci<0&&on&&s>0&&!act[s-1]&&vx[s-1]>40)ci=s;
    }
    var out={cfg:'B5 悬空框 80px/s 60Hz无子步',v0:80};
    if(ci<0){
      var everOn=false;for(var q9=0;q9<act.length;q9++)if(act[q9]){everOn=true;break;}
      out.note='pair从未激活='+(!everOn)+'  末x='+ball.position.x.toFixed(1)+'  末vx='+vx[vx.length-1]+
               '  vx样本='+[vx[0],vx[10],vx[20],vx[40],vx[80],vx[160]];
      out.finalVx=vx[vx.length-1];
    }
    else{out.hitVx=vx[Math.max(0,ci-1)];out.afterVx=vx[ci];
      out.win=[];for(var k=Math.max(0,ci-2);k<Math.min(vx.length,ci+14);k++)out.win.push(vx[k]);
      out.vxPlus1s=vx[Math.min(vx.length-1,ci+60)];out.finalVx=vx[vx.length-1];}
    res.push(out);
  })();
  return res;
}"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(1000)

        print("== A: 产品页 S2b + Resolver 钩子 ==")
        info = pg.evaluate(SETUP, {})
        print("  setup:", info)
        # 画球：真工具路径（click = 默认圆）
        pg.evaluate("()=>{TOOL.mode='shape';TOOL.shape='circle';TOOL.armedKey='shape:circle';}")
        pg.mouse.move(300, FLOOR_Y - 42)
        pg.mouse.down()
        pg.mouse.move(300, FLOOR_Y - 18, steps=6)
        pg.mouse.up()
        pg.wait_for_timeout(1200)
        k = pg.evaluate(KICK, {"vx": 240})
        print("  kick:", k)
        pg.wait_for_timeout(6500)
        sol = pg.evaluate("()=>window.__L.sol")
        ok_a = analyze_a(sol)

        print("\n== B: 原版 Matter 对照 ==")
        res = pg.evaluate(CONTROL)
        for r in res:
            print("  %-28s 峰值vx=%s" % (r["cfg"], r.get("vmax")))
            if r.get("hitVx") is not None:
                print("      撞击帧：vx %s → %s   邻域=%s" % (r["hitVx"], r["afterVx"], r.get("win")))
            else:
                print("      %s" % r.get("note"))
            print("      末态 vx=%s" % r.get("finalVx"))
        br.close()

    print("\n== 页面异常 ==")
    print(errs[:5] if errs else "无")
    ok = ok_a and not errs
    print("\nR118B_ALL_OK: %s" % ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
