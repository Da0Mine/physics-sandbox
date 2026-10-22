# -*- coding: utf-8 -*-
"""R75 专属探针：一次浏览器会话覆盖本轮全部 7 条产品需求。

用户原话（逐条）：
 ① 「圆在凹槽里面越滑越低，但是我的摩擦力系数是 0，弹性我也调成 0，同类情况下，在弧
    里面滑就没问题，没有能量损失」
 ② 「弹簧的劲度系数是不是有问题，一开始显示有 180 N/m，但实际上就吊着 1kg 的物体就乱动…
    先搞成正常值，然后滑动条在正常区间调控，用输入框可以输入无上限就可以了」
 ③ 「拖动物体到弹簧不行，改成只要接触就行，并且双击弹簧与物体的连接处可以完成二者断联」
 ④ 「弹簧压缩到一定后，应该不能压缩，但是现在这里是压缩后甚至可以把弹簧反方向压缩…
    改成压缩到一定程度后就不能继续压缩」
 ⑤ 「现在的物理单位好像并没有统一，摩擦系数×重力和实际摩擦力影响物体的运动似乎不太对」
 ⑥ 「这个弧画出来后好像那个每 90 度倍数的角度吸附好像现在偏移了，修复一下」
 ⑦ 「帮我把高中模式下所有物体的弹性系数默认调为 0」

运行：D:/python3.12.1/python.exe _probe_r75.py [index.html]
判别力：指向 backups/index_20260915_R75_pre.html 应 FAIL（容错写法不抛异常）。
"""
import math
import os
import sys
from playwright.sync_api import sync_playwright

URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
VW, VH = 1400, 900
OK, FAILED = 0, []


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


# ---------------------------------------------------------------- 组 A（需求①）
A_JS = r"""()=>{
  var oRAF=requestAnimationFrame; requestAnimationFrame=function(){};
  function wipe(){
    // ⚠ 这里是**全量清场**（照抄 _probe_r74.py B_JS）：以前只清 kind==='W' 的体，
    //   残留的 T/S 体会继续参与碰撞，把球的轨迹扰动成另一条分支（实测把 gcomp=1.25 的
    //   漂移从 -0.9% 抬到 -2.1%，判别力被稀释一半）。
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}
  }
  function run(hostR,opt){
    wipe();
    if(opt.r74){
      // r74 定稿建体顺序（照抄 _probe_r74.py B_JS）：先球（40 点显式圆 @700,200）→ 再凹槽 → 再 setPosition。
      // 顺序不是无关紧要的：球在槽里的往复是**混沌**运动，Matter 的宽相/求解顺序一变轨迹就分叉
      // （实测建体顺序不同 ⇒ 旧基线给 -2.4% 而不是 -6.0%，判别力直接丢掉）。
      var kk,aa,bpts=[];
      for(kk=0;kk<40;kk++){aa=kk/40*6.2832;bpts.push([700+opt.rad*Math.cos(aa),200+opt.rad*Math.sin(aa)]);}
      var ball=mkBoundary(bpts,{shape:'circle',rad:opt.rad,closed:true});
      if(!ball)return {err:'no-ball'};
      applyParam(ball,PARAM_DEFS.wfrict,0);          // r74 只动 wfrict（μ=0 ⇒ EL_Z 会强制 pair rest=1）
      var host=mkBoundary(hostR.pts,{shape:hostR.shape,closed:true,arcs:hostR.arcs});
      if(!host)return {err:'no-host'};
      applyParam(host,PARAM_DEFS.wfrict,0);
      host.fixed=true;Matter.Body.setStatic(host.mb,true);
      Matter.Body.setPosition(ball.mb,{x:opt.abs[0],y:opt.abs[1]});
      Matter.Body.setVelocity(ball.mb,{x:0,y:0});
      Matter.Body.setAngularVelocity(ball.mb,0);
      Matter.Sleeping.set(ball.mb,false);
    } else {
    var host=mkBoundary(hostR.pts,{shape:hostR.shape,closed:(hostR.shape!=='arc'),
                                   ell:hostR.ell,arcs:hostR.arcs,notch:hostR.notch});
    if(!host)return {err:'no-host'};
    applyParam(host,PARAM_DEFS.wfrict,0);
    applyParam(host,PARAM_DEFS.wbounc,0);
    host.fixed=true;Matter.Body.setStatic(host.mb,true);
    var ballRad=opt.rad, bx, by, k, c, s, w, ys, maxy, xs, sx;
    if(opt.abs){
      bx=opt.abs[0];by=opt.abs[1];
    }else{
      // host 最低点带的中心（自归一化：与 host 落在哪无关）
      c=Math.cos(host.th||0);s=Math.sin(host.th||0);w=[];
      for(k=0;k<host.pts.length;k++)
        w.push([host.x+host.pts[k][0]*c-host.pts[k][1]*s,
                host.y+host.pts[k][0]*s+host.pts[k][1]*c]);
      ys=w.map(function(q){return q[1];});maxy=Math.max.apply(null,ys);xs=[];
      for(k=0;k<w.length;k++)if(Math.abs(w[k][1]-maxy)<=1.5)xs.push(w[k][0]);
      sx=0;for(k=0;k<xs.length;k++)sx+=xs[k];
      bx=sx/xs.length+(opt.ox||0);by=maxy-ballRad-opt.lift;
    }
    var bo=shapeOutline('circle',bx-ballRad,by-ballRad,bx+ballRad,by+ballRad);
    var ball=mkBoundary(bo.pts,{shape:'circle',rad:bo.rad,closed:true});
    if(!ball)return {err:'no-ball'};
    applyParam(ball,PARAM_DEFS.wfrict,0);
    applyParam(ball,PARAM_DEFS.wbounc,0);
    Matter.Sleeping.set(ball.mb,false);
    }
    if(opt.kick)Matter.Body.setVelocity(ball.mb,{x:opt.kick,y:0});
    perfectElasticMB();
    var inZ=(typeof EL_Z!=='undefined')&&EL_Z.indexOf(ball.mb)>=0;
    var E=[],frames=opt.secs*60;
    for(var f=0;f<frames;f++){
      for(var q=0;q<4;q++){
        var PRE={},EL=perfectElasticMB();
        if(EL.length||EL_Z.length)snapVelocities(PRE);
        Matter.Engine.update(MW.engine,1000/240);
        if(EL.length||EL_Z.length)elasticContactFix(PRE,EL);
      }
      refreshAllPairs();
      if(f%15===0||f===frames-1){
        var b=ball.mb,v=b.velocity;
        var KE=0.5*b.mass*(v.x*v.x+v.y*v.y)+0.5*b.inertia*b.angularVelocity*b.angularVelocity;
        var PE=b.mass*(GRAV/1000)*(900-b.position.y);
        E.push({t:f/60,E:KE+PE});
      }
    }
    var nsec=Math.floor(frames/60),means=[];
    for(var s2=0;s2<nsec;s2++){
      var vals=[],q2,sum=0;
      for(q2=0;q2<E.length;q2++)if(Math.floor(E[q2].t)===s2)vals.push(E[q2].E);
      if(vals.length){for(q2=0;q2<vals.length;q2++)sum+=vals[q2];means.push(sum/vals.length);}
    }
    var drift=means.length>=2?((means[means.length-1]-means[0])/Math.max(1,means[0])):0;
    var pos=ball.mb.position;
    return {inZ:inZ,drift:drift,means:means.map(function(m){return Math.round(m);}),
            end:{x:Math.round(pos.x),y:Math.round(pos.y)}};
  }
  var gcomp=(typeof ECF_Z_GCOMP!=='undefined')?ECF_Z_GCOMP:null;
  // ⚠ 本组有过一个致命夹具缺陷：`requestAnimationFrame=oRAF` 曾被写在两次 run() **之前**，
  //   于是驱动期间页面 rAF 又活了 —— 物理被「确定性 4×240Hz 循环」+「页面 rAF」**双驱动**，
  //   实测 means 被抬到 8140（r74 校准夹具是 4922）。后果是判据失去判别力：
  //   旧基线 gcomp=1.0 只给出 -1.4%（阈值 -4%）而混过去。**rAF 必须在两次 run() 之后才恢复。**
  //   第二条：PE 基线必须与 r74 定稿口径一致（900），用 1200 会把常数势能底抬高 2.8 倍，
  //   等于把相对漂移稀释 1.65 倍（-6.0% 会被稀释成 -3.6%，逼近阈值）。
  // A2 = _probe_r74.py 组 B 的**同一夹具**（640×440 凹槽、r34 球、从槽口左上落下）——
  // 这一组对 ECF_Z_GCOMP 敏感（1.25 → -0.9%，1.0 → -6.0%），是已标定过的判据。
  // 我自己的「小凹槽 + 底部起振」夹具对这条参数不敏感（两个值都给 -3.4%/-3.5%），不能当判据。
  var rTub=run(shapeOutline('tub',380,330,1020,770),{rad:34,abs:[497.5,396.9],secs:6,r74:true});
  // A3 弧碗：φ=±0.85rad 的圆弧碗（半径 140），球 r20 从碗底正上方 20px、横向偏 60px 处落下 ⇒
  // 真在碗里来回滑。口径是扫出来的（_diag_r75_arcbond.py）：落差 60px 时球会甩出碗外、
  // x 跑到 40..760（那是在地上滚，不是碗），漂移会假性变差到 -4.7%；偏 60px + 落差 20px → -0.7%。
  var rArc=run(shapeArcPts(700,560,140,140,Math.PI/2-0.85,Math.PI/2+0.85),
               {rad:20,abs:[760,660],secs:6});
  // A3：μ=0 通道的**接线**断言 —— inZ 分支的入口条件是「球或宿主在 EL_Z 名单里」。
  // 这条曾经真实地静默失效（R74-B 诊断），所以值得钉住。
  var zchk=(function(){
    wipe();
    var o=shapeOutline('tub',380,300,1020,700);
    var h=mkBoundary(o.pts,{shape:'tub',closed:true,arcs:o.arcs});
    applyParam(h,PARAM_DEFS.wfrict,0);
    h.fixed=true;Matter.Body.setStatic(h.mb,true);
    var p=[],k,a;
    for(k=0;k<40;k++){a=k/40*6.2832;p.push([689+20*Math.cos(a),460+20*Math.sin(a)]);}
    var bl=mkBoundary(p,{shape:'circle',rad:20,closed:true});
    applyParam(bl,PARAM_DEFS.wfrict,0);
    perfectElasticMB();
    return {hasZ:(typeof EL_Z!=='undefined'),
            host:hasZ2(EL_Z,h.mb),ball:hasZ2(EL_Z,bl.mb),n:EL_Z.length,
            mu:Math.round(100*wEffMu(h))/100+'/'+Math.round(100*wEffMu(bl))/100};
    function hasZ2(L,m){return (typeof L!=='undefined')&&L.indexOf(m)>=0;}
  })();
  requestAnimationFrame=oRAF;
  return {gcomp:gcomp,tub:rTub,arc:rArc,z:zchk};
}"""

# ---------------------------------------------------------------- 组 B/C/D（需求②③④）
BCD_JS = r"""()=>{
  var out={};
  var oRAF=requestAnimationFrame; requestAnimationFrame=function(){};
  function wipe(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(B.kind==='W'||B.kind==='S'){if(B.mb)Matter.Composite.remove(MW.wLayer,B.mb);B.dead=true;}}
    bodies=bodies.filter(function(x){return !x.dead;});
  }
  function boxAt(x,y,h){var o=shapeOutline('rect',x-h,y-h,x+h,y+h);
    return mkBoundary(o.pts,{shape:'rect',closed:true});}

  // ---- B 劲度系数 ----
  wipe();
  var d=PARAM_DEFS.sk;
  var S=makeSpring(300,300,500,300);
  applyParam(S,PARAM_DEFS.sk,5000);var big=S.ks;
  applyParam(S,PARAM_DEFS.sk,1);var tiny=S.ks;
  applyParam(S,PARAM_DEFS.sk,SPR_KS_DEF);
  out.B={def:SPR_KS_DEF,min:d.min,max:d.max,step:d.step,big:big,tiny:tiny,
         unit:d.unit,ksNow:S.ks};

  // ---- C 拖物体到弹簧也能连 + 接点断联 ----
  wipe();
  var S2=makeSpring(300,300,500,300);          // len=200, e0=(300,300) e1=(500,300)
  var b2=boxAt(0,0,22);S2.anc[0]={B:b2};springAnchorOffset(S2,0);   // 先拴住左端
  var bx=500+22+BND_INK+8, b3=boxAt(bx,300,22);
  Matter.Body.setPosition(b3.mb,{x:bx,y:300});b3.x=bx;b3.y=300;
  refreshSpringGeom(S2);
  var dist=distToHost(b3,S2.e1.x,S2.e1.y);
  springTryAnchorByHost(b3);
  var anc1Before=(S2.anc[1]&&S2.anc[1].B===b3);
  var relX=S2.e1.x, relY=S2.e1.y;
  var okDisc=springDisconnectAtPoint(relX,relY);
  out.C={pad:SPR_PAD,dist:dist,anc1Before:anc1Before,okDisc:okDisc,
         anc1After:S2.anc[1],anc0Keep:(S2.anc[0]&&S2.anc[0].B===b2),
         relX:relX,relY:relY};

  // ---- D 压到极限后不能继续压 / 不能反向压缩 ----
  // 用页面自己的 stepPhysics(1/60) 同步驱动（rAF 已杀）：这样弹力/位置修正/集成都走真路径。
  // 关键：位置修正分支要求 `vrel<0`（两端在互相接近）才触发 —— 夹具必须给内收速度，
  // 否则两端静止、proj 恒等于初始值，看上去像「没压到底」，其实是夹具没在压。
  wipe();
  function springCase(off1, extra){
    wipe();
    var S=makeSpring(300,300,560,300);        // len=clamp(260,110,340)=260
    var mn=Math.max(8,S.len*0.12);
    var a=boxAt(300,300,26), b=boxAt(560,300,26);
    S.anc[0]={B:a};S.anc[1]={B:b};
    springAnchorOffset(S,0);springAnchorOffset(S,1);
    Matter.Body.setPosition(a.mb,{x:300,y:300});a.x=300;a.y=300;
    Matter.Body.setPosition(b.mb,{x:300+off1,y:300});b.x=300+off1;b.y=300;
    a.vx=extra;a.vy=0;b.vx=-extra;b.vy=0;
    a.mb.velocity.x=extra/60;a.mb.velocity.y=0;
    b.mb.velocity.x=-extra/60;b.mb.velocity.y=0;
    Matter.Sleeping.set(a.mb,false);Matter.Sleeping.set(b.mb,false);
    var tr=[],k;
    for(k=0;k<90;k++){
      stepPhysics(1/60);
      var dx=S.e1.x-S.e0.x,dy=S.e1.y-S.e0.y;
      var pr=(S._ax!=null)?(dx*S._ax+dy*S._ay):Math.hypot(dx,dy);
      tr.push(+pr.toFixed(2));
    }
    return {len:S.len,minLen:mn,first:tr[0],last:tr[tr.length-1],
            minProj:Math.min.apply(null,tr),maxProj:Math.max.apply(null,tr),
            seg:tr.filter(function(_,m){return m%15===0;})};
  }
  out.D=springCase(20,60);            // 从正常一侧压到 d=20（远小于 minLen=31.2）
  out.Dx=springCase(-20,60);          // 端点已越过对方（反向）

  requestAnimationFrame=oRAF;
  return out;
}"""

# ---------------------------------------------------------------- 组 E（需求⑤）
E_JS = r"""()=>{
  var out={};
  var oRAF=requestAnimationFrame; requestAnimationFrame=function(){};
  function wipe(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(B.kind==='W'&&!B.dead){if(B.mb)Matter.Composite.remove(MW.wLayer,B.mb);B.dead=true;}}
    bodies=bodies.filter(function(x){return !x.dead;});
  }
  // E1 自由落体：孤立体（碰撞掩码 0），跑 240 次 Engine.update(1000/240) = 1s 仿真时间，
  //   用**落体距离**反推 a = 2d/t²。注意别用「Δv/子步 × 240²」—— Matter 每子步只按
  //   deltaTime/_baseDelta 推进位置，velocity 的单位不是 px/s（那样算出来正好大 4 倍）。
  wipe();
  var so=shapeOutline('circle',300,300,340,340);
  var P=mkBoundary(so.pts,{shape:'circle',rad:so.rad,closed:true});
  Matter.Body.setStatic(P.mb,false);
  P.mb.collisionFilter.mask=0;
  P.mb.frictionAir=0;
  Matter.Body.setPosition(P.mb,{x:-6000,y:0});
  Matter.Body.setVelocity(P.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(P.mb,0);
  Matter.Sleeping.set(P.mb,false);
  var y0=P.mb.position.y,N=240;
  for(var i=0;i<N;i++)Matter.Engine.update(MW.engine,1000/240);
  var dy=P.mb.position.y-y0;
  out.a=2*dy/((N/240)*(N/240));                   // px/s²
  out.GRAV=GRAV;
  out.gy=MW.engine.gravity.y;out.gs=MW.engine.gravity.scale;
  out.subGd=substepGravityDelta();
  out.fall=dy;

  // E2 μ 贯通：体 → Matter parts / wEffMu
  wipe();
  var o2=shapeOutline('circle',400,300,448,348);
  var B2=mkBoundary(o2.pts,{shape:'circle',rad:o2.rad,closed:true});
  applyParam(B2,PARAM_DEFS.wfrict,0.5);
  out.mu={eff:wEffMu(B2),body:B2.mb.friction,
          parts:(B2.mb.parts||[]).map(function(p){return p.friction;})};

  // E3 平面滑动：用**方块**（球会很快滑动→滚动，滚动后不再减速，μ 再大读数也一样）。
  //   判据用「停下来的滑行距离」——永不饱和、随 μ 单调减，就是用户说的「摩擦越大越难滑」。
  function slideStop(mu,steps){
    wipe();
    var fo=shapeOutline('rect',150,600,1250,640);
    var F=mkBoundary(fo.pts,{shape:'rect',closed:true});
    applyParam(F,PARAM_DEFS.wfrict,mu);
    F.fixed=true;Matter.Body.setStatic(F.mb,true);
    var bo=shapeOutline('rect',360,470,500,560);           // 140x90 方块
    var B=mkBoundary(bo.pts,{shape:'rect',closed:true});
    applyParam(B,PARAM_DEFS.wfrict,mu);
    applyParam(B,PARAM_DEFS.wbounc,0);
    Matter.Sleeping.set(B.mb,false);
    var f;
    for(f=0;f<60;f++){Matter.Engine.update(MW.engine,1000/240);refreshAllPairs();}
    Matter.Body.setVelocity(B.mb,{x:6,y:0});
    var x0=B.mb.position.x;
    for(f=0;f<steps;f++){Matter.Engine.update(MW.engine,1000/240);refreshAllPairs();}
    return {dx:B.mb.position.x-x0,vx:B.mb.velocity.x};
  }
  out.s0=slideStop(0,240);out.s1=slideStop(0.1,240);
  out.s2=slideStop(0.25,240);out.s3=slideStop(0.5,240);
  requestAnimationFrame=oRAF;
  return out;
}"""

# ---------------------------------------------------------------- 组 F（需求⑥）
F_DET_JS = r"""()=>{
  // 弧端点手柄的**几何不变性** —— 这是需求⑥的真身，也是本组唯一可用来判别的量。
  // 旧版两处叠加：(a) arcResample 用「圆心 + cos(a)*rx」建点却没把半径矢量按 th 旋转；
  // (b) buildMatterBody 重定原点时把**世界**位移补进了**本地**坐标（只有 th=0 才相等）。
  // 结果：弧自转过 th 后，端点手柄跑到弧外 82.8px、编辑一次圆心漂 74.9px。
  // 新版：arcResample 直接在本地下建点 + 世界→本地 R(−th) 补偿。
  var o=shapeArcPts(600,300,120,120,Math.PI*0.5-0.8,Math.PI*0.5+0.8);
  var A=mkBoundary(o.pts,{shape:'arc',closed:false,ell:o.ell});
  if(!A)return {err:'no-arc'};
  function distToPts(pt){
    var c=Math.cos(A.th||0),s=Math.sin(A.th||0),best=1e9,i;
    for(i=0;i<A.pts.length;i++){var p=A.pts[i];
      var wx=A.x+p[0]*c-p[1]*s,wy=A.y+p[0]*s+p[1]*c;
      var d=Math.hypot(pt.x-wx,pt.y-wy);if(d<best)best=d;}
    return best;
  }
  function caseAt(th){
    A.th=th;A.ell.a0=Math.PI*0.5-0.8;A.ell.a1=Math.PI*0.5+0.8;
    if(A.mb)Matter.Body.setAngle(A.mb,th);
    arcResample(A);
    var c0=arcWorldCenter(A),e0a=arcEndWorld(A,0),e1a=arcEndWorld(A,1);
    var offBefore=distToPts(e1a);
    arcSetAngle(A,1,arcParamFromWorldAng(A,snapAngle90(Math.PI)));
    var c1=arcWorldCenter(A),e0b=arcEndWorld(A,0),e1b=arcEndWorld(A,1);
    var man=(typeof arcParamFromWorldAng==='function');
    return {th:th,offBefore:offBefore,offAfter:distToPts(e1b),
            cdrift:Math.hypot(c1.x-c0.x,c1.y-c0.y),
            e0drift:Math.hypot(e0b.x-e0a.x,e0b.y-e0a.y)};
  }
  var TH=[0,Math.PI/6,Math.PI/2,217*Math.PI/180],rows=[];
  for(var i=0;i<TH.length;i++)rows.push(caseAt(TH[i]));
  var worstOff=0,worstC=0,worstE0=0;
  for(i=0;i<rows.length;i++){
    if(rows[i].offBefore>worstOff)worstOff=rows[i].offBefore;
    if(rows[i].offAfter>worstOff)worstOff=rows[i].offAfter;
    if(rows[i].cdrift>worstC)worstC=rows[i].cdrift;
    if(rows[i].e0drift>worstE0)worstE0=rows[i].e0drift;
  }
  // 世界系吸附口径的确定性检查（纯函数互逆）
  var worstNew=0,worstOld=0;
  for(i=0;i<TH.length;i++){
    A.th=TH[i];
    for(var j=0;j<3;j++){
      var want=[90,180,270][j]*Math.PI/180;
      var pa=arcParamFromWorldAng(A,snapAngle90(want));
      A.ell.a0=pa;
      var got=arcEndWorldAng(A,0);
      var e1=Math.abs(Math.atan2(Math.sin(got-want),Math.cos(got-want)));
      if(e1>worstNew)worstNew=e1;
      // 旧口径：在**本体参数角**上吸（= 世界角先减 th 造成的口径错位）
      var paOld=Math.atan2(Math.sin(want-(A.th||0))/A.ell.ry,Math.cos(want-(A.th||0))/A.ell.rx);
      var oldA=snapAngle90(paOld);
      var oldWorld=Math.atan2(Math.sin(oldA)*A.ell.ry,Math.cos(oldA)*A.ell.rx)+(A.th||0);
      var e2=Math.abs(Math.atan2(Math.sin(oldWorld-want),Math.cos(oldWorld-want)));
      if(e2>worstOld)worstOld=e2;
    }
  }
  return {rows:rows,worstOff:worstOff,worstC:worstC,worstE0:worstE0,
          worstNew:worstNew,worstOld:worstOld,snapDeg:SNAP_DEG};
}"""

F_MOUSE_FREEZE = r"""(th)=>{
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(B.kind==='W'&&B.ell&&!B.dead){
      B.fixed=true;B.vx=0;B.vy=0;B.om=0;
      if(B.mb)Matter.Body.setStatic(B.mb,true);
      B.ell.a0=0;B.ell.a1=Math.PI/2;
      var bc=arcWorldCenter(B);
      B.th=th;if(B.mb)Matter.Body.setAngle(B.mb,th);
      var ac=arcWorldCenter(B);
      B.x+=bc.x-ac.x;B.y+=bc.y-ac.y;
      if(B.mb)Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});
      arcResample(B);
      return true;
    }
  }
  return false;
}"""

F_MOUSE_ARC = r"""()=>{
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(B.kind==='W'&&B.ell&&!B.dead){
      var e=B.ell;
      var mk=function(a){var ex=e.lcx+Math.cos(a)*e.rx,ey=e.lcy+Math.sin(a)*e.ry;
        var c=Math.cos(B.th||0),s=Math.sin(B.th||0);
        return {a:a,wx:B.x+ex*c-ey*s,wy:B.y+ex*s+ey*c};};
      var wc=arcWorldCenter(B);
      return {bx:B.x,by:B.y,th:B.th||0,rx:e.rx,ry:e.ry,a0:e.a0,a1:e.a1,
              wcx:wc.x,wcy:wc.y,p1:mk(e.a1),endAng:arcEndWorldAng(B,1)};
    }
  }
  return null;
}"""

# ---------------------------------------------------------------- 组 G（需求⑦）
G_JS = r"""()=>{
  var out={};
  var mode0=(typeof PHYS_MODE!=='undefined')?PHYS_MODE:null;
  function wipe(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(B.kind==='W'&&!B.dead){if(B.mb)Matter.Composite.remove(MW.wLayer,B.mb);B.dead=true;}}
    bodies=bodies.filter(function(x){return !x.dead;});
  }
  wipe();
  var so=shapeOutline('circle',300,300,360,360);
  var C=mkBoundary(so.pts,{shape:'circle',rad:so.rad,closed:true});
  var ro=shapeOutline('rect',420,300,520,360);
  var R=mkBoundary(ro.pts,{shape:'rect',closed:true});
  PHYS_MODE='high';
  out.highCircle=wEffE(C);out.highRect=wEffE(R);
  out.highCircleRest=effRest(C);out.highRectRest=effRest(R);
  C.wBounc=0.8;applyWBounc(C);
  out.highExplicitE=wEffE(C);out.highExplicitRest=effRest(C);
  out.mbRest=C.mb.restitution;
  PHYS_MODE='uni';
  out.uniExplicitE=wEffE(C);
  out.uniRectDefault=wEffE(R);
  var so2=shapeOutline('circle',600,300,660,360);
  var C2=mkBoundary(so2.pts,{shape:'circle',rad:so2.rad,closed:true});
  out.uniCircleDefault=wEffE(C2);
  out.BALL_REST=(typeof BALL_REST!=='undefined')?BALL_REST:null;
  PHYS_MODE=mode0;
  out.mode0=mode0;
  return out;
}"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        # ------------------------------------------------------------ A
        # 组 A 的定位（重要，别误读）：它**不是**需求①的用户可见判据。
        # 用户①（「圆在凹槽里越滑越低」）目前**仍未解决**，端到端复现见下方 [留档] 那段。
        # 组 A 只负责守住两件事：① ECF_Z_GCOMP 不许被改回 1.0（R74 校准金丝雀）；
        # ② μ=0 的 inZ 补偿通道不许断线。真正的用户可见验收要用 _diag_r75_live.py。
        print("组 A（需求①）ECF_Z_GCOMP 金丝雀 + μ=0 通道接线（注：需求①本身仍未解决，见留档）")
        pg.goto(URL); pg.wait_for_timeout(900)
        ra = pg.evaluate(A_JS)
        chk("A1 结构：ECF_Z_GCOMP = 1.25（R74 定稿值；1.0 会把漂移打到 -6.0%）",
            ra["gcomp"] == 1.25, "gcomp=%s" % (ra["gcomp"],))
        chk("A2 凹槽(tub)：6s 每秒平均能量漂移 > -4%［对 ECF_Z_GCOMP 有判别力：1.25→-0.9%，1.0→-6.0%］",
            ra["tub"].get("inZ") and ra["tub"]["drift"] > -0.04,
            "inZ=%s drift=%+.1f%% means=%s" % (ra["tub"].get("inZ"),
                                               100 * ra["tub"]["drift"], ra["tub"]["means"]))
        # A3 阈值故意放到 -8%：**它不是判别器**。弧碗里的球在 41 段折线上做混沌微跳，
        # 实测旧基线(gcomp=1.0) 反而给 -0.8%、新版给 -3.1% —— 反判别力。钉住它只会制造 FLAKY。
        # 它在这里的作用仅剩「没有灾难性漏能」（比如 μ=0 通道整个断掉、球陷在碗底）。
        # 这条参数的权威判别器是 _probe_r74.py 组 B2（已进 QUICK+CORE，校准值 -0.9% / -6.0%）。
        chk("A3 μ=0 通道接线：μ=0 的球与宿主都进 EL_Z（inZ 补偿分支的入口条件）",
            ra["z"]["hasZ"] and ra["z"]["host"] and ra["z"]["ball"],
            "host=%s ball=%s EL_Z.n=%s 双方 wEffMu=%s"
            % (ra["z"]["host"], ra["z"]["ball"], ra["z"]["n"], ra["z"]["mu"]))
        chk("A4 守卫：没有注能过补把球抛出世界",
            abs(ra["tub"]["end"]["x"]) < 6000 and abs(ra["arc"]["end"]["x"]) < 6000
            and abs(ra["tub"]["end"]["y"]) < 6000 and abs(ra["arc"]["end"]["y"]) < 6000,
            "tub=%s arc=%s" % (ra["tub"]["end"], ra["arc"]["end"]))
        print("   [留档·需求①未解决] 端到端复现（页面真实循环 + 只读采样，非断言）：")
        print("       python _diag_r75_live.py index.html 440 320")
        print("       实测：新版 12s 能量 -9.42%、旧基线(1.0) -8.72% —— ECF_Z_GCOMP 治不了这条；")
        print("             高点包络 359→431px 逐次变低 = 用户说的「越滑越低」。")
        print("       夹具要点：必须用 tub(380,300,1020,700)（整体在 groundY=720 之上，")
        print("             mkBoundary 的「不生于地面线以下」规则才不会把整槽上抬 50px）。")
        print("       真因与正解方向见 index.html 里 ECF inZ 分支的 R75-A 注释")
        print("             （恢复目标应为切向速度，凹面上重力有切向分量 ⇒ 过度补偿抵消损耗）。")

        # ------------------------------------------------------------ B/C/D
        print("组 B/C/D（需求②③④）弹簧刚度 / 接触即连+双击断联 / 压到极限")
        pg.goto(URL); pg.wait_for_timeout(700)
        rb = pg.evaluate(BCD_JS)
        B = rb["B"]
        # ★R119：出厂默认 k 由用户点名改成 150（原 100）⇒ 这两条写死 100 的判据假红。
        #   判据语义保留（① 不再是历史那个「180 太硬」的值；② 滑块区间正常），
        #   并**新增**一条本轮差点踩进去的真不变式：**默认值必须落在滑块量程内**
        #   （旧判据 max==100 顺带守着它，改成 300 后这条得显式写出来 —— 否则一拉滑块
        #   就把 k 拽回 100，重演 R61「默认值没改」那类 bug）。
        chk("B1 劲度系数默认值正常（20..300 之间，不再是 180）",
            20 <= B["def"] <= 300 and B["def"] != 180,
            "SPR_KS_DEF=%s unit=%s" % (B["def"], B["unit"]))
        chk("B2 滑块在正常区间（min=2，上界 sane，且**默认值落在量程内** max≥def）",
            B["min"] == 2 and B["max"] >= B["def"] and B["max"] <= 1000,
            "min=%s max=%s step=%s def=%s" % (B["min"], B["max"], B["step"], B["def"]))
        chk("B3 输入框无上限：applyParam(5000) 原样落地，不被滑块上限夹",
            B["big"] == 5000 and B["tiny"] == 1, "ks(5000)=%s ks(1)=%s" % (B["big"], B["tiny"]))
        C = rb["C"]
        chk("C1 拖物体到弹簧自由端附近 ⇒ 自动锚定（物体侧不必先拴）",
            C["dist"] < C["pad"] and C["anc1Before"] is True,
            "dist=%.2f < SPR_PAD=%s anc1=%s" % (C["dist"], C["pad"], C["anc1Before"]))
        chk("C2 在连接处断联：springDisconnectAtPoint 返回 True 且 anc[1] 清空、另一端保留",
            C["okDisc"] is True and C["anc1After"] is None and C["anc0Keep"] is True,
            "ok=%s anc1=%s anc0keep=%s" % (C["okDisc"], C["anc1After"], C["anc0Keep"]))
        D = rb["D"]
        chk("D1 压到极限：投影被推回 minLen（不再随 d→0 继续压）",
            D["last"] >= D["minLen"] * 0.9 and D["minProj"] >= -0.01,
            "minLen=%.2f 首=%.2f 末=%.2f min=%.2f seg=%s"
            % (D["minLen"], D["first"], D["last"], D["minProj"], D["seg"]))
        DX = rb["Dx"]
        chk("D2 反向压缩：已越过时只被弹回、投影不继续变负（不反向越压越远）",
            DX["minProj"] >= -21.0 and DX["last"] >= -0.01,
            "首=%.2f 末=%.2f min=%.2f seg=%s"
            % (DX["first"], DX["last"], DX["minProj"], DX["seg"]))

        # ------------------------------------------------------------ E
        print("组 E（需求⑤）单位/换算链一致性")
        pg.goto(URL); pg.wait_for_timeout(700)
        re_ = pg.evaluate(E_JS)
        rel = abs(re_["a"] - re_["GRAV"]) / re_["GRAV"]
        chk("E1 自由落体 a == 页面重力常数 GRAV（换算链第一段对）",
            rel < 0.02,
            "1s 落 %.1fpx ⇒ a=%.1f px/s²  GRAV=%s  rel=%.2f%%  gy=%s gs=%s subGd=%.6f"
            % (re_["fall"], re_["a"], re_["GRAV"], 100 * rel, re_["gy"], re_["gs"], re_["subGd"]))
        mu = re_["mu"]
        # ★R132-9v 判据**显式更新**（不是放宽）：显式调过 μ 的 W 体现在走**自算库仑摩擦**
        #   （`wfSelfFriction`，挂在引擎 `afterUpdate`），Matter 自己的摩擦通道被**关掉**
        #   （`mb.friction = 0`，配对 min ⇒ pair.friction = 0）—— 否则两路摩擦叠加，而且
        #   Matter 的「每接触点各按 friction×N」会让平躺方块拿到 ≈2 倍摩擦、μ 调不出差别。
        #   本判据的**意图**是「μ 从面板贯通到物理」：现在 μ 的落点是 `wEffMu` + 自算通道，
        #   `B.wFrict` 才是权威值；Matter 侧必须是 0（= 通道已关）。摩擦是否真的生效由
        #   `_probe_r75.py` E3（滑行距离随 μ 单调减）+ `_diag_r365_fricown.py`（a == μ·g）守。
        chk("E2 μ 贯通：wEffMu = 0.5、权威值 wFrict = 0.5，且 **Matter 摩擦通道已关**（body/parts = 0）",
            abs(mu["eff"] - 0.5) < 1e-9 and abs(mu["body"]) < 1e-9
            and all(abs(v) < 1e-9 for v in mu["parts"]),
            "eff=%s body=%s parts=%s" % (mu["eff"], mu["body"], mu["parts"]))
        d0 = re_["s0"]["dx"]; d1 = re_["s1"]["dx"]; d2 = re_["s2"]["dx"]; d3 = re_["s3"]["dx"]
        chk("E3 方块平面滑行距离随 μ 单调减（μ=0 不减速）",
            d0 > 170 and d1 > d2 > d3 > 0,
            "滑行 Δx: μ=0 → %.1f, 0.1 → %.1f, 0.25 → %.1f, 0.5 → %.1f"
            % (d0, d1, d2, d3))
        print("       （留档，非断言）平移加速度反推 a_slide=2·(v/2)²/Δx …μ=0.1 约 %.0f px/s²，"
              "而 μ·g=260 px/s² —— 量级偏大且不与 μ 成正比（Matter 0.20 滑动冲量不含法向项）"
              % (2 * (180.0 ** 2) / max(1e-6, d1) / 2,))

        # ------------------------------------------------------------ F
        print("组 F（需求⑥）弧每 90° 倍数的吸附回到精确")
        pg.goto(URL); pg.wait_for_timeout(700)
        rf = pg.evaluate(F_DET_JS)
        chk("F1 世界系吸附口径：th=0/30/90/217° 吸 90/180/270° 全部逐位精确（< 1e-9 rad）",
            rf.get("worstNew", 9) < 1e-9,
            "最大残差=%.3e rad  snapDeg=%s" % (rf.get("worstNew", -1), rf.get("snapDeg")))
        chk("F2 几何不变性（需求⑥真身，对旧版有判别力：旧版端点离弧 82.8px / 圆心漂 74.9px）",
            rf.get("worstOff", 9) < 0.01 and rf.get("worstC", 9) < 0.01
            and rf.get("worstE0", 9) < 0.01,
            "端点离弧 max=%.4fpx 圆心漂 max=%.4fpx 另一端漂 max=%.4fpx  (%s)"
            % (rf.get("worstOff", -1), rf.get("worstC", -1), rf.get("worstE0", -1),
               ["th=%d° off=%.3f c=%.3f" % (r["th"] * 180 / math.pi, r["offBefore"], r["cdrift"])
                for r in rf.get("rows", [])]))
        # 真鼠标：先清场（F_DET_JS 造过一个程序化弧，不清场会抓到那个弧的手柄 ⇒ 抓不到）
        pg.evaluate("""()=>{for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
          if(B.kind==='W'&&!B.dead){if(B.mb)Matter.Composite.remove(MW.wLayer,B.mb);B.dead=true;}}
          bodies=bodies.filter(function(x){return !x.dead;});return true;}""")
        pg.wait_for_timeout(200)
        if not pg.evaluate("()=>!!TOOL.open"):
            pg.click('#ttoggle'); pg.wait_for_timeout(250)
        pg.click('[data-tool="shape"]'); pg.wait_for_timeout(300)
        pg.click('[data-shape="arc"]'); pg.wait_for_timeout(300)
        cx, cy, R = 520.0, 430.0, 160.0
        pg.mouse.move(cx, cy); pg.mouse.down()
        pg.mouse.move(cx + R * 0.5, cy, steps=6)
        pg.mouse.move(cx + R, cy, steps=6)
        pg.wait_for_timeout(80); pg.mouse.up(); pg.wait_for_timeout(300)

        def signed_off_deg(a, b):
            return (a - b + 180.0) % 360.0 - 180.0

        # ★★★规格变更（R143-p，2026-10-16 第十批）：用户逐字「还有这个弧的调节弧长的吸附效果
        #   修改一下，**不是达到水平什么的吸附**，而是那个**显示的角度**也就是那个**夹角达到
        #   90 度的整数倍时吸附**」⇒ F3 从「吸到**世界方向**的 90° 倍数」改成
        #   「吸到**张角 `a1−a0`** 的 90° 倍数」。
        #   ★F1/F2 量的是 `arcParamFromWorldAng`/`arcEndWorldAng` 这对**纯函数**的互逆与几何
        #     不变性（探针自己调用它们），与「吸什么」无关 ⇒ 一个字没动、今天照样绿。
        #   ★判据做成**两侧**：带内（±3°，产品容差 6°）必须**逐位精确**吸到整数倍；
        #     带外（±20°）**不许**吸（残差必须 > 5°）。只测带内的话，「永远吸」也能过。
        def one_drag_sweep(th_rad, want_deg, offset_deg):
            """把**张角**拖到 want_deg（指针世界方向角 = a0 + (want+offset) + th 反解）。
            返回**实际落下来的张角**（度）。"""
            pg.evaluate(F_MOUSE_FREEZE, th_rad)
            # ★★夹具修正（第一次跑 F3 时的一支假红，如实交代）：`arcSetAngle` 里 a1 的可行域是
            #   `[a0+MIN, a0+MAX]`（MIN=0.15rad≈8.6°），而且它按 `shortAng(na−cur)` 展开 ——
            #   `F_MOUSE_FREEZE` 把 a1 定在 90°，要拖到 273° 得**反着走** 183°（shortAng 折成 −177°）
            #   ⇒ a1 落到 −87°，被 clamp 回 **8.59°**。那是**目标不可达**，不是产品没吸。
            #   ⇒ 先把自己摆到「目标 −10°」再拖（顺带也更像真实操作：从一个近处拖过去）。
            pg.evaluate("(deg)=>{for(var i=0;i<bodies.length;i++){var B=bodies[i];"
                        "if(B.kind==='W'&&B.ell&&!B.dead){B.ell.a1=B.ell.a0+deg*Math.PI/180;"
                        "arcResample(B);return true;}}return false;}", want_deg - 10.0)
            pg.wait_for_timeout(160)
            rec = pg.evaluate(F_MOUSE_ARC)
            if rec is None:
                return None
            pg.mouse.move((rec["wcx"] + rec["bx"]) / 2, (rec["wcy"] + rec["by"]) / 2)
            pg.wait_for_timeout(60)
            pg.mouse.move(rec["p1"]["wx"], rec["p1"]["wy"])
            pg.wait_for_timeout(120)
            rec = pg.evaluate(F_MOUSE_ARC)
            rr = (rec["rx"] + rec["ry"]) / 2.0
            # 圆口径下 arcParamFromWorldAng(B, β) = β − th ⇒ 要张角 = want+offset，
            # 指针方向就得取 β = a0 + (want+offset) + th。
            beta = rec["a0"] + math.radians(want_deg + offset_deg) + th_rad
            tx = rec["wcx"] + math.cos(beta) * rr
            ty = rec["wcy"] + math.sin(beta) * rr
            h = pg.evaluate("(i)=>{var e=document.getElementById('ark'+i);"
                            "if(!e)return null;var r=e.getBoundingClientRect();"
                            "return {x:r.x+r.width/2,y:r.y+r.height/2,on:e.classList.contains('on')};}", 1)
            if h is None or not h["on"]:
                return None
            pg.mouse.move(h["x"], h["y"]); pg.wait_for_timeout(70)
            pg.mouse.down(); pg.wait_for_timeout(70)
            pg.mouse.move((h["x"] + tx) / 2, (h["y"] + ty) / 2, steps=8)
            pg.mouse.move(tx, ty, steps=8)
            pg.wait_for_timeout(90); pg.mouse.up(); pg.wait_for_timeout(200)
            rec2 = pg.evaluate(F_MOUSE_ARC)
            sw = math.degrees(rec2["a1"] - rec2["a0"])
            while sw <= 0:
                sw += 360.0
            return sw

        TH = math.radians(30.0)
        inn, out = [], []
        for want in (90.0, 180.0, 270.0):
            for off in (3.0, -3.0):
                inn.append((want, off, one_drag_sweep(TH, want, off)))
            for off in (20.0, -20.0):
                out.append((want, off, one_drag_sweep(TH, want, off)))
        print("       带内（±3°）落点张角: %s"
              % ", ".join("%g%+g→%s" % (w, o, ("%.4f" % v) if v is not None else "抓不到")
                          for w, o, v in inn))
        print("       带外（±20°）落点张角: %s"
              % ", ".join("%g%+g→%s" % (w, o, ("%.4f" % v) if v is not None else "抓不到")
                          for w, o, v in out))
        g_in = [(w, v) for w, _, v in inn if v is not None]
        g_out = [(w, v) for w, _, v in out if v is not None]
        chk("F3 ★真鼠标（th=30°）：**张角**离 90° 整数倍 3° 以内 ⇒ 逐位精确吸到该整数倍"
            "（残差 < 0.01°，共 6 支）",
            len(g_in) >= 5 and all(abs(v - w) < 0.01 for w, v in g_in),
            "带内偏差=%s" % (["%g:%.4f" % (w, v - w) for w, v in g_in],))
        chk("F4 ★**翻面**（防止把吸附做成「永远吸」）：张角离整数倍 20° ⇒ **不许**吸过去"
            "（残差 > 5°，共 6 支）",
            len(g_out) >= 5 and all(abs(v - w) > 5.0 for w, v in g_out),
            "带外偏差=%s" % (["%g:%.4f" % (w, v - w) for w, v in g_out],))

        # ------------------------------------------------------------ G
        print("组 G（需求⑦）高中模式所有物体弹性默认 0")
        pg.goto(URL); pg.wait_for_timeout(700)
        rg = pg.evaluate(G_JS)
        chk("G1 高中模式：圆 / 矩形 默认生效弹性都是 0（effRest 也是 0）",
            rg["highCircle"] == 0 and rg["highRect"] == 0
            and rg["highCircleRest"] == 0 and rg["highRectRest"] == 0,
            "circle=%s rect=%s rest(circle)=%s rest(rect)=%s"
            % (rg["highCircle"], rg["highRect"], rg["highCircleRest"], rg["highRectRest"]))
        chk("G2 显式调过弹性的体不受影响（0.8 保留，且写进 Matter body.restitution）",
            rg["highExplicitE"] == 0.8 and rg["highExplicitRest"] == 0.8
            and abs((rg["mbRest"] or 0) - 0.8) < 1e-9,
            "E=%s rest=%s mb.restitution=%s"
            % (rg["highExplicitE"], rg["highExplicitRest"], rg["mbRest"]))
        chk("G3 切回大学模式：圆回到 BALL_REST，矩形仍默认 0",
            abs((rg["uniCircleDefault"] or 0) - (rg["BALL_REST"] or 0)) < 1e-9
            and rg["uniRectDefault"] == 0,
            "circle=%s BALL_REST=%s rect=%s"
            % (rg["uniCircleDefault"], rg["BALL_REST"], rg["uniRectDefault"]))

        print("\nPAGEERRORS:", errs)
        print("R75_ALL_OK: %s" % (len(FAILED) == 0))
        print("通过 %d 条，失败 %s" % (OK, FAILED))
        br.close()


if __name__ == "__main__":
    main()
