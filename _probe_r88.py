# -*- coding: utf-8 -*-
"""R88 整轮探针 —— 本轮三条需求（② 圆环折线 / ⑤ 弹簧劲度系数 / ③ 杠杆翘不动）+ R68 提交处守卫，
一次浏览器启动跑完。

需求原文（用户）：
  ② 「还有那个大圆我还是看见有很多折线」
  ⑤ 「还有这个弹簧的劲度系数是不是有问题，我调了50和50000对一个1kg的小球的拉力效果大差不大」
  ③ 「之前我做的杠杆怎么又翘不动了……右边有500kg从高处释放，左边只有1kg，竟然搞不动左边？」

────────────────────────────────────────────────────────────────────────────────
组 A/B：② 的判据是**路径命令级**证据，不是「读源码猜分支」。
  仪器：把 Proxy 挂在 `CanvasRenderingContext2D.prototype` 上（cvx 是它的实例）⇒ 无论路径来自
        drawBoundaries 的直通道还是 traceWPath 内部，都被记下来；再把「复位日志 → 调一次产品
        drawBoundaries() → 读日志」压进**同一次 evaluate**，得到这一帧这一个体的唯一路径。
  ⚠ 为什么不用 R85-C 那支仪器：它只 Proxy 了**传给 traceWPath 的 ctx**，于是 ring 改走真弧之后
    它读到的 0/0/0/0 与「环根本没被画」逐位同形 —— 证明不了任何事（本轮踩过）。
  A 组（判别力：pre 基线 ring 是 lineTo×71 / arc×0；post 是 lineTo×0 / arc×1）
  B 组 守卫承重：把环的 B.pts 单轴拉伸 6% ⇒ 必须退回 lineTo×(N−1)，且未变形时必须走真弧
        （B1 是「守卫是承重的」，B2 是「守卫不是恒假」—— 两条缺一，一个恒 false 的函数也能过）。
  C 组（R68 死代码，与 ② 同一条通道）：tub/trough 的 arcs 元数据必须自洽（弧段采样点逐点落在
        元数据圆上、端点逐位重合），且**不传 arcs** 时必须退回折线 —— 后者复现 pre 基线的行为。

组 D：⑤ 的判据是**物理律**，不是标定值。
  D1 静平衡伸长 = mg/kEff（kEff = min(ks, SPR_K_MAX)）—— 逐档比，容差 0.6px。
     判别力：pre 基线 k=5000 给 5.733px（理论 0.520）、k=50000 给 63.249px（理论 0.052）。
  D2 静置收敛（相对式）：后半窗峰峰 ≤ 前半窗×1.15+0.05 且 < 1px。pre 基线 k=5000/50000 是
     极限环（峰峰 31.3 / 139.7px）。
  ★ 2026-09-17 收尾**改判据**：D2 换成「**尾巴 40 帧**峰峰 < 1px」，E1 同（全窗→尾巴）。
    旧式量的是「这 90 帧里有没有随机瞬态」，而瞬态会随会话负载随机落进前半/后半窗 ⇒ 两次运行
    pp1/pp2 互换 ⇒ 时红时绿（16 次重复实测：15 次 pp≈0.010px = 读数的一个量化台阶，1 次是会衰减
    的突发、尾巴仍平直）。数据与推导见 _diag_r88p_sprrep.py / _diag_r88q_tailjudge.py。
  ★ D5 = 这根新尺子的**负对照**（仪器自证，不许省）：damp=0 + 把球挪开 100px ⇒ 系统永不停，
    帧预算内的滑窗最响必须 ≫ 1px（解析下界 200px；5 次实测 523.6~783.0px vs 噪声底 0.01px）。
    它红 = 尺子没牙。★ 2026-09-18 重做：旧版（挪 20px + 固定等 3000ms 再量尾巴）在 core
    回归上**假红**（8.976px vs 判据 20px）—— 它是「判据里含墙钟毫秒」的第四例，详见
    SPR_NEGCTRL 上方的长注释。
  D3 k 的可见范围：k=50 静伸长 > 30px 且 k=1e5 < 2px。pre 基线后者是 63.2px（比 k=50 还大）。
  D4 宿主账本：一个球上并联两根弹簧时总刚度封在 SPR_K_MAX（share=0.5），不许叠加到极限环。
     —— 这一条是 SPR_K_MAX 取 2000 而不是实测墙 5000 的**唯一**理由（并联 2×3000 = 极限环）。
  ⚠ 夹具状态复位四件套不能删：e1 挂在**球缘**上，圆盘无空气阻力、残余角速度永不衰减，
    球自转会把 S.cur 调制出 ±1px 的**假振铃**（同一支夹具不复位时 k=50 读到 2.3px，复位后 0.017px）。
  ⚠ 静伸长的读数是 S.cur（弹簧两端点距离），不是「球心到锚心」——后者含球半径的固定几何偏移
    （每档恒定 +10px），拿它比理论值会把「完全正确」读成「差 10px」。

组 G：③ 的判据 —— 「画出来的（动态）支点」必须能当支点，且不破坏 R51#5 老契约。
组 H：R68 的**提交处**守卫 —— 必须走**产品自己的路径**（真鼠标拖形状，让 startShapeDrag/
      finishShapeDrag 跑一遍）。C 组只覆盖到 `mkBoundary`，对「提交处漏传 `arcs:r.arcs`」
      这个原始病**没有**约束力（删掉那一行 C 组照样全绿）。
      判据两层：① 元数据（提交处有没有把 shapeOutline 的 arcs/ell/rad 传下来）
                ② canvas 命令普查（差值法）——真弧 ⇒ arc/ellipse≥1 且 lineTo 只剩直边。
      ⚠ 各路渲染元数据**不同名**（_diag_r88o_meta.py 实测）：
        ring→rad+ringIsTrueCircle（**不产 arcs**）／tub,trough→arcs／arc→ell（**对象**，非数组）／circle→rad。
        2026-09-17 修正了两条**仪器错**：旧版读 `B.ell.length`（对象没有 .length⇒恒 0）报假 FAIL；
        旧版对 ring 断言 `arcsN>0` 也是判据写错（环的渲染元数据本来就不是 arcs）。

用法： D:/python3.12.1/python.exe _probe_r88.py [index.html]
"""
import sys

from _harness import Suite

# ────────────────────────────────────────────────────────────────────────────
# 仪器：路径命令记录器（原型级，覆盖直通道与 traceWPath 两条）
# ────────────────────────────────────────────────────────────────────────────
HOOK = r"""()=>{
  if(window.__pathHooked)return true;
  var P=CanvasRenderingContext2D.prototype;
  window.__log=[];
  function wrap(name){
    var orig=P[name];
    P[name]=function(){
      var a=arguments;
      window.__log.push({m:name,a:[].slice.call(a)});
      return orig.apply(this,a);
    };
  }
  ['beginPath','moveTo','lineTo','arc','ellipse','closePath','rect',
   'bezierCurveTo','quadraticCurveTo'].forEach(wrap);
  window.__pathHooked=true;
  return true;
}"""

# 一帧的路径命令普查（跨 2 个 rAF，只计数不判读）。配合 census() 的差值法：
# 「清空全部体」的一帧作基线，减去它得到**这个体自己**发出的命令数 —— 地面/UI 的常量
# 贡献被消掉。这是「画出来的线」唯一的一手证据（元数据存在 ≠ 渲染走了真弧）。
CENSUS = r"""()=>{
  window.__log=[];
  return new Promise(function(res){
    requestAnimationFrame(function(){requestAnimationFrame(function(){
      var c={},L=window.__log;
      for(var i=0;i<L.length;i++){c[L[i].m]=(c[L[i].m]||0)+1;}
      res({n:L.length,c:c});
    });});
  });
}"""

# 能力体检：**只**用来判定「这条基线有没有这个产品符号」，从而决定哪些组能跑。
# 为什么需要它（R88 收尾实测）：把本探针拿去跑 R88_pre 基线做「判别力检查」时，D 组夹具在
# `springKEff` 上抛 ReferenceError 被抛出成 Traceback ⇒ **G/H 两组根本没机会跑**，
# 「拿旧基线验判别力」这条纪律直接断掉。有了体检表，缺能力的组**大声 SKIP**，
# 后面的组照跑（SKIP 不计 pass，收尾整行打印，见 _harness.Suite.skip_report）。
CAPS = r"""()=>{
  function has(n){try{return (new Function('return typeof '+n))()!=='undefined';}catch(e){return false;}}
  var caps={springKEff:has('springKEff'),ringIsTrueCircle:has('ringIsTrueCircle'),
            makeRod:has('makeRod'),rodResolve:has('rodResolve'),
            finishShapeDrag:has('finishShapeDrag'),TOOL:has('TOOL'),
            arcsMeta:false,sdamp:false};
  try{var r=shapeOutline('tub',0,0,10,10);caps.arcsMeta=!!(r&&r.arcs);}catch(e){}
  try{caps.sdamp=!!(PARAM_DEFS&&PARAM_DEFS.sdamp);}catch(e){}
  return caps;
}"""

DRAW_ONE = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  var cx=700,cy=430,R=cfg.R;
  var r=shapeOutline(cfg.shape,cx-R,cy-R,cx+R,cy+R);
  var closed=r.shape!=='arc'&&!r.open;
  // 与产品同一条提交路径（index.html 的提交处，R88② 已补 arcs:r.arcs）
  var opt={shape:r.shape,rad:r.rad,closed:closed,notch:r.notch,ell:r.ell,arcs:r.arcs};
  if(cfg.oldArcs)opt.arcs=undefined;               // 负对照：复现改码前（漏传 arcs）
  var B=mkBoundary(r.pts,opt);
  if(!B)return {err:'no-body'};
  Matter.Body.setStatic(B.mb,true);
  var meta=null;
  if(B.arcs&&B.arcs.length){
    var A=B.arcs[0],k,w=0;
    for(k=A.i0;k<=A.i1;k++){
      var dx=B.pts[k][0]-A.lcx,dy=B.pts[k][1]-A.lcy;
      var e=Math.abs(Math.hypot(dx,dy)-A.r);if(e>w)w=e;
    }
    var s0=B.pts[A.i0],s1=B.pts[A.i1];
    meta={i0:A.i0,i1:A.i1,r:A.r,maxDev:w,
          endErr:Math.max(Math.abs(Math.hypot(s0[0]-A.lcx,s0[1]-A.lcy)-A.r),
                          Math.abs(Math.hypot(s1[0]-A.lcx,s1[1]-A.lcy)-A.r))};
  }
  if(cfg.deform&&B.wshape==='ring'){for(var q=0;q<B.pts.length;q++)B.pts[q][0]*=cfg.deform;}
  var guard=(typeof ringIsTrueCircle==='function')?ringIsTrueCircle(B):null;
  window.__log.length=0;
  drawBoundaries();
  var log=window.__log,cnt={},arcs=[];
  for(var z=0;z<log.length;z++){
    var L=log[z];cnt[L.m]=(cnt[L.m]||0)+1;
    if(L.m==='arc')arcs.push({r:+L.a[2].toFixed(6),a0:+L.a[3].toFixed(6),a1:+L.a[4].toFixed(6)});
  }
  var N=B.pts.length;
  return {shape:cfg.shape,wshape:B.wshape,ptsN:N,rad:B.rad||null,guard:guard,
          lineTo:cnt.lineTo||0,arcN:cnt.arc||0,ells:cnt.ellipse||0,arcs:arcs,meta:meta,
          kinkDeg:360/N,chordPx:2*Math.sin(Math.PI/N)*(B.rad||R),
          devPx:(B.rad||R)*(1/Math.cos(Math.PI/N)-1)};
}"""

# ────────────────────────────────────────────────────────────────────────────
# 夹具：锚点 + 球 + nsp 根弹簧（nsp=2 时同锚点同球并联 → 宿主刚度叠加）
# ────────────────────────────────────────────────────────────────────────────
SPR_FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var cx=700,ay=150.0,by=500.0,rb=20,ha=10,nsp=cfg.nsp||1;
  var anc=mkBoundary([[cx-ha,ay-ha],[cx+ha,ay-ha],[cx+ha,ay+ha],[cx-ha,ay+ha]],
                     {shape:'poly',closed:true});
  anc.fixed=true;Matter.Body.setStatic(anc.mb,true);
  var bp=[],k,a;
  for(k=0;k<40;k++){a=k/40*6.2832;bp.push([cx+Math.cos(a)*rb,by+Math.sin(a)*rb]);}
  var ball=mkBoundary(bp,{shape:'circle',rad:rb,closed:true});
  var S=[],i;
  for(i=0;i<nsp;i++){
    var Si=makeSpring(cx+i*0.001,ay,cx+i*0.001,by);
    Si.anc[0]={B:anc};springAnchorOffset(Si,0);
    Si.anc[1]={B:ball};springAnchorOffset(Si,1);
    applyParam(Si,PARAM_DEFS.sk,cfg.ks);
    // ★R118：默认 damp 7.1→0.8（用户点名高中 ζ=0.08 ⇒ 大学 ζ≈0.04），D 组「静置收敛」
    //   判据的观测窗（150 帧）是在旧默认 ζ_大学≈0.5 的工作点标定的。夹具把它显式钉回
    //   7.1 —— 判据一字不改，只是把一直浮在出厂值上的自由变量钉住。
    applyParam(Si,PARAM_DEFS.sdamp,7.1);
    refreshSpringGeom(Si);S.push(Si);
  }
  // 状态复位四件套（见文件头备注：不复位会读到 ±1px 的假振铃）
  Matter.Body.setVelocity(ball.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(ball.mb,0);
  Matter.Sleeping.set(ball.mb,false);
  window.__S=S[0];window.__Slist=S;window.__ball=ball;window.__anc=anc;
  var ks0=springKEff(S[0].ks);
  return {ks:S[0].ks,keff:ks0,nsp:nsp,GRAV:GRAV,dampEff:springDamp(S[0]),
          gainAcc:springAccGain(ks0),fmax:springFMax(ks0),len:S[0].len,
          kMax:SPR_K_MAX,share:springKShare(ball)};}"""

SPR_SAMPLE = r"""()=>{
  var S=window.__S,ns=(window.__Slist||[]).length,i;
  var ksum=0;for(i=0;i<ns;i++)ksum+=springKEff(window.__Slist[i].ks);
  var d=[],nf=0;
  return new Promise(function(res){
    function loop(){
      d.push(S.cur-S.len);nf++;
      // R88 收尾：窗 90 → 150 帧，判据改看**最后 40 帧**（ppTail）。理由见 D2 判据处的长注释。
      if(nf<150)requestAnimationFrame(loop);else{
        function ppOf(a){var lo=1e9,hi=-1e9;for(var q=0;q<a.length;q++){if(a[q]<lo)lo=a[q];if(a[q]>hi)hi=a[q];}return hi-lo;}
        var mn=1e9,mx=-1e9,sum=0,prev=null,cross=0,j;
        for(j=0;j<d.length;j++){
          if(d[j]<mn)mn=d[j];if(d[j]>mx)mx=d[j];sum+=d[j];
          if(prev!==null&&((prev<0&&d[j]>=0)||(prev>=0&&d[j]<0)))cross++;
          prev=d[j];
        }
        var h=Math.floor(d.length/2),tail=d.slice(d.length-40);
        res({min:mn,max:mx,mean:sum/d.length,pp:mx-mn,cross:cross,
             pp1:ppOf(d.slice(0,h)),pp2:ppOf(d.slice(h)),
             ppTail:ppOf(tail),meanTail:(function(){var s=0;for(j=0;j<tail.length;j++)s+=tail[j];return s/tail.length;})(),
             kSum:ksum,kTot:Math.min(ksum,SPR_K_MAX),nsp:ns,
             share:springKShare(window.__ball),keff:springKEff(S.ks)});
      }
    }
    requestAnimationFrame(loop);
  });
}"""

# ── 尾巴判据的**负对照**（仪器自证）：阻尼 0 + 把球从平衡点挪开 ⇒ 系统永不停。
# 出厂 air=0，只有阻尼会耗能，所以 damp=0 时弹簧会一直振 —— 这一组不是产品 bug（那正是 damp=0
# 的物理语义），而是拿来证明「ppTail 这根尺子有牙」：若某天它退化成恒过断言，这条会红。
#
# ★ 2026-09-18 重做（原因：core 回归 mVj3zW 上这条**假红**，读数 8.976px vs 判据 >20）。
#   旧版 = 「固定 wait 3000ms 之后量一次尾巴」。先量后改（_diag_r88r_negctrl.py）：
#     ① 这套夹具在 damp=0 下是**数值不稳定**的：25s 内振幅 90 → 587px 单调增长，
#        球速真值到 1.9e4 px/s。于是「某一时刻的振幅」不是常数，而是**时间的函数**；
#     ② 而物理时长由 stepMatter 的墙钟累加器决定（MW.acc+=dt，每帧最多补 4 个 1/60）
#        ⇒ 负载重时物理走慢动作 ⇒ 「固定毫秒后量一次」= 量到增长曲线的哪个点全看负载；
#     ③ 同一时序连测 10 次：9 次落在 24~595px，1 次 8.976px。旧注释写的「实测 431.6/94.2，
#        离最低 94 有 4.7 倍余量」是**两次抽样得出的散布**，真实散布是 12 倍 —— 判据离最低值
#        只有 1.2 倍余量，所以时红时绿。
#   重做后（同一时序 5 次）：滑窗最响 523.6~783.0px，**散布 1.5 倍**，离判据 26 倍余量。
#   两条改动：
#     · 夹具：位移 20 → 100px，且挪完**显式清零速度**（Matter.Body.setVelocity 会把
#       positionPrev 一并摆正）⇒ 初态是「离平衡 100px、速度 0」，振幅有解析**下界** pp ≥ 200px，
#       与负载无关（旧版裸调 setPosition 不更新 positionPrev，Matter 把这一跳读成
#       「瞬时速度 = 位移/该帧delta」⇒ 踢入的能量本身就是载荷相关的，实测球速散布 4.9 倍）；
#     · 判据：从「第 N 帧那一刻有多响」改成「帧预算 420 内**有没有响过**」（滑窗 40 帧取最大）。
#       负载重只会让同一帧预算覆盖的物理时间变短，而最响的头 40 帧就在预算开头 ⇒ 与负载无关。
#       40 帧窗在 60fps 下 = 0.667s ≈ 2.3 个振荡周期（实测周期 0.289s）⇒ pp 取到全振幅。
SPR_NEGCTRL = r"""(dx)=>{
  var S=window.__S,ball=window.__ball,i;
  for(i=0;i<(window.__Slist||[]).length;i++){
    if(typeof applyParam==='function'&&PARAM_DEFS.sdamp)applyParam(window.__Slist[i],PARAM_DEFS.sdamp,0);
    window.__Slist[i].damp=0;
  }
  var d0=S.cur-S.len;
  ball.y-=(dx||100);
  if(ball.mb&&Matter.Body.setPosition)Matter.Body.setPosition(ball.mb,{x:ball.x,y:ball.y});
  if(ball.mb&&Matter.Body.setVelocity)Matter.Body.setVelocity(ball.mb,{x:0,y:0});
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  return {dampEff:springDamp(S),d0:d0,d1:S.cur-S.len,dx:dx||100};}"""

# 帧预算内的**滑窗最响**：不碰墙钟、不碰固定帧号（判据形状见上面 D5 处的长注释）。
LOUDSCAN = r"""(budget)=>{
  var S=window.__S,d=[],t=[],nf=0;
  return new Promise(function(res){
    function loop(ts){
      d.push(S.cur-S.len);t.push(ts);nf++;
      if(nf<(budget||420))requestAnimationFrame(loop);else{
        function pp(a){var lo=1e9,hi=-1e9;for(var q=0;q<a.length;q++){if(a[q]<lo)lo=a[q];if(a[q]>hi)hi=a[q];}return hi-lo;}
        var W=40,best=-1,at=-1,i;
        for(i=0;i+W<=d.length;i++){var v=pp(d.slice(i,i+W));if(v>best){best=v;at=i;}}
        res({maxPP40:best,argmax:at,ppFirst40:pp(d.slice(0,W)),
             ppTail:pp(d.slice(d.length-W)),n:d.length,
             wallMs:(t.length>1)?(t[t.length-1]-t[0]):0});}
    }
    requestAnimationFrame(loop);
  });
}"""


# ────────────────────────────────────────────────────────────────────────────
# 组 G：③ 杠杆支点夹具。fulcrum=False 时杆是**悬空**的 —— 此时必须把 rod.grav=0 把它挂住，
# 否则杆自己有重力会掉到地上，量到的就不是「被落体压穿」了。
# （每体重力覆盖 `B.grav=0` 是**产品特性**，不是测试后门 —— 见 makeRod/stepPhysics 的重力筛。）
# ⚠ 落体在守卫用例里是 60×6px 的细条（半高 3）：mkBoundary 的周长必须 ≥ BND_MIN_LEN=50，
#   6×6 的方块周长只有 24，会返回 null —— 「笔画」必须够长才成体。
# ────────────────────────────────────────────────────────────────────────────
LEVER_FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var gY=groundY;
  function blk(x,y,hw,hh,mass){
    var B=mkBoundary([[x-hw,y-hh],[x+hw,y-hh],[x+hw,y+hh],[x-hw,y+hh]],{shape:'poly',closed:true});
    if(!B)return null;
    if(mass!=null){if(typeof applyParam==='function'&&PARAM_DEFS.wmass)applyParam(B,PARAM_DEFS.wmass,mass);B.mass=mass;}
    return B;
  }
  var fh=20,fx=700,fy=gY-fh,ful=null,ry;
  if(cfg.fulcrum){
    ful=blk(fx,fy,fh,fh,null);
    if(!ful)return {err:'no-fulcrum'};
    if(cfg.fixedFul){ful.fixed=true;Matter.Body.setStatic(ful.mb,true);}
    ry=fy-fh-2;
  }else{ry=gY-160;}
  var rod=makeRod(fx,ry,0,0);
  if(!rod)return {err:'no-rod'};
  if(!cfg.fulcrum)rod.grav=0;
  var rodTop=ry-(typeof BND_INK!=='undefined'?BND_INK:2.325);
  var L=null;
  if(cfg.fulcrum){L=blk(fx-90,rodTop-16,15,15,1);if(!L)return {err:'no-left'};}
  var R=blk(fx+90,rodTop-cfg.dropH,30,3,cfg.rm);
  if(!R)return {err:'no-right'};
  if(L)Matter.Sleeping.set(L.mb,false);
  Matter.Sleeping.set(R.mb,false);
  Matter.Body.setVelocity(R.mb,{x:0,y:0});
  window.__g={ful:ful,rod:rod,L:L,R:R,fx:fx,fy:fy,ry:ry};
  var rec={on:true,n:0,ry0:ry,Ly0:(L?L.y:0),LyMin:(L?1e9:0),Ry0:R.y,RyMax:-1e9,
           rodYMax:-1e9,omMax:0,hingeN:0};
  window.__rec=rec;
  (function loop(){
    var Q=window.__rec;if(!Q||!Q.on)return;
    var g=window.__g;
    if(g.L&&g.L.y<Q.LyMin)Q.LyMin=g.L.y;
    if(g.rod.y>Q.rodYMax)Q.rodYMax=g.rod.y;
    var o=Math.abs(g.rod.om||0);if(o>Q.omMax)Q.omMax=o;
    if(g.R.y>Q.RyMax)Q.RyMax=g.R.y;
    if(g.rod._hinge)Q.hingeN++;
    Q.n++;
    if(Q.n<420)requestAnimationFrame(loop);else Q.on=false;
  })();
  return {rodLen:rod.len,rodMass:rodMassOf(rod),rm:cfg.rm,gY:gY,fulcrum:!!cfg.fulcrum};}"""

LEVER_READ = r"""()=>{
  var Q=window.__rec;
  return {hingeN:Q.hingeN,左块上升px:(Q.Ly0-Q.LyMin),杆y下沉px:(Q.rodYMax-Q.ry0),
          杆om峰值:Q.omMax,右块下落px:(Q.RyMax-Q.Ry0),frames:Q.n,
          rodMb:(window.__g&&window.__g.rod&&window.__g.rod.mb)?'有':null};}"""

# ────────────────────────────────────────────────────────────────────────────
# 组 H：读「产品路径」拖出来的那个体（不构造、不干预，只读）
# ────────────────────────────────────────────────────────────────────────────
UI_BODY = r"""()=>{
  var B=null,i;
  for(i=bodies.length-1;i>=0;i--){if(bodies[i].kind==='W'){B=bodies[i];break;}}
  if(!B)return {err:'no-W',n:bodies.length};
  // ⚠ 仪器坑（2026-09-17 修正，_diag_r88o_meta.py 坐实）：B.ell 是**对象**
  //   {lcx,lcy,rx,ry,a0,a1}（见 mkBoundary 8300 行），不是数组 —— 旧版写 `B.ell.length`
  //   恒为 undefined ⇒ ellN 恒 0 ⇒ 组 H 对 arc 报**假 FAIL**。判「有没有」只能看 rx。
  //   同一条纪律：ring 的渲染元数据是 rad + ringIsTrueCircle（drawBoundaries 8920 行的真弧
  //   分支），**不是** arcs —— 旧版对 ring 断言 arcsN>0 也是判据写错（环本来就不产 arcs）。
  return {wshape:B.wshape,ptsN:B.pts?B.pts.length:0,
          arcsN:(B.arcs&&B.arcs.length)?B.arcs.length:0,
          ellOK:!!(B.ell&&B.ell.rx>0),
          rad:B.rad||0,
          guard:(B.wshape==='ring'&&typeof ringIsTrueCircle==='function')?ringIsTrueCircle(B):null};
}"""


def census(pg):
    """差值法：返回「场景里当前那个 W 体」在两帧里发出的路径命令数（已扣掉地面/UI 的常量贡献）。
    用法：先把体建好，再调它。返回 dict，如 {'lineTo':10,'arc':2,'moveTo':2,'closePath':2}。"""
    pg.evaluate("()=>{window.__saved=[];for(var i=bodies.length-1;i>=0;i--)"
                "{window.__saved.push(bodies[i]);bodies.splice(i,1);}return window.__saved.length;}")
    base = pg.evaluate(CENSUS)["c"]
    pg.evaluate("()=>{for(var i=0;i<window.__saved.length;i++)bodies.push(window.__saved[i]);"
                "return bodies.length;}")
    withb = pg.evaluate(CENSUS)["c"]
    return {k: withb.get(k, 0) - base.get(k, 0) for k in set(list(base) + list(withb))}


def brief(d):
    ks = ('lineTo', 'arc', 'ellipse', 'moveTo', 'closePath')
    return " ".join("%s=%d" % (k, d.get(k, 0)) for k in ks if d.get(k, 0))


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 108)
        print("R88 整轮探针  基线 = %s" % html)
        print("=" * 108)

        # ── 能力体检：先问这条基线有哪些产品符号，决定哪些组能跑（缺的**大声 SKIP**）──
        pg.goto(s.url); pg.wait_for_timeout(600)
        caps = pg.evaluate(CAPS)
        print("能力体检：%s" % "  ".join("%s=%s" % (k, caps[k]) for k in sorted(caps)))
        sys.stdout.flush()

        # ────────────────────────── 组 A：渲染通道 ──────────────────────────
        print("\n【A】② 圆环/圆族的渲染通道（路径命令级证据）")
        pg.goto(s.url); pg.wait_for_timeout(500)
        pg.evaluate(HOOK)
        q = pg.evaluate(DRAW_ONE, {"shape": "poly", "R": 300, "oldArcs": False, "deform": 0})
        print("  poly     lineTo=%d arc=%d（正对照：折线通道活着）" % (q["lineTo"], q["arcN"]))
        s.chk("A1 正对照 poly 走折线通道（lineTo≥3 / arc=0）",
              q["lineTo"] >= 3 and q["arcN"] == 0, "lineTo=%d arc=%d" % (q["lineTo"], q["arcN"]))

        pg.goto(s.url); pg.wait_for_timeout(450)
        pg.evaluate(HOOK)
        qc = pg.evaluate(DRAW_ONE, {"shape": "circle", "R": 300, "oldArcs": False, "deform": 0})
        s.chk("A2 正对照 circle 走真弧（arc=1 / lineTo=0）",
              qc["arcN"] == 1 and qc["lineTo"] == 0,
              "arc=%d lineTo=%d" % (qc["arcN"], qc["lineTo"]))

        for R in [80, 300, 1000]:
            pg.goto(s.url); pg.wait_for_timeout(450)
            pg.evaluate(HOOK)
            q = pg.evaluate(DRAW_ONE, {"shape": "ring", "R": R, "oldArcs": False, "deform": 0})
            print("  ring@%-4d lineTo=%-3d arc=%d r=%.4f rad=%.4f guard=%s"
                  "   （折线本该 %d 段 / 转角 %.2f° / 弦长 %.1fpx）"
                  % (R, q["lineTo"], q["arcN"],
                     q["arcs"][0]["r"] if q["arcs"] else -1, q["rad"], q["guard"],
                     q["ptsN"], q["kinkDeg"], q["chordPx"]))
            s.chk("A3 ring@%-4d 走真弧：arc=1 / lineTo=0 / 半径逐位等于 B.rad" % R,
                  q["arcN"] == 1 and q["lineTo"] == 0 and q["arcs"]
                  and abs(q["arcs"][0]["r"] - q["rad"]) < 1e-9 and q["guard"] is True,
                  "arc=%d lineTo=%d" % (q["arcN"], q["lineTo"]))
            s.chk("A4 ring@%-4d 整圈（a0=0, a1=2π）" % R,
                  q["arcs"] and abs(q["arcs"][0]["a0"]) < 1e-9
                  and abs(q["arcs"][0]["a1"] - 6.2832) < 1e-3, str(q["arcs"][:1]))
            sys.stdout.flush()

        # ────────────────────────── 组 B：守卫承重 ──────────────────────────
        print("\n【B】② 守卫（万一是真圆）必须承重、且不是恒假")
        pg.goto(s.url); pg.wait_for_timeout(450)
        pg.evaluate(HOOK)
        qb = pg.evaluate(DRAW_ONE, {"shape": "ring", "R": 300, "oldArcs": False, "deform": 1.06})
        s.chk("B1 变形环被守卫拦下并退回折线（arc=0 / lineTo=N−1）",
              qb["guard"] is False and qb["arcN"] == 0 and qb["lineTo"] == qb["ptsN"] - 1,
              "guard=%s lineTo=%d ptsN=%d" % (qb["guard"], qb["lineTo"], qb["ptsN"]))
        pg.goto(s.url); pg.wait_for_timeout(450)
        pg.evaluate(HOOK)
        qb2 = pg.evaluate(DRAW_ONE, {"shape": "ring", "R": 300, "oldArcs": False, "deform": 1.0005})
        s.chk("B2 守卫不是恒假 / 也不是玻璃心：0.15px 扰动仍走真弧",
              qb2["guard"] is True and qb2["arcN"] == 1,
              "guard=%s arc=%d" % (qb2["guard"], qb2["arcN"]))

        # ──────────────────── 组 C：R68 死代码（arcs 元数据） ────────────────────
        print("\n【C】② tub/trough 的 arcs 元数据：自洽 + 改码前对照")
        for sh in ["tub", "trough"]:
            pg.goto(s.url); pg.wait_for_timeout(450)
            pg.evaluate(HOOK)
            q = pg.evaluate(DRAW_ONE, {"shape": sh, "R": 300, "oldArcs": False, "deform": 0})
            m = q["meta"]
            print("  %-7s 改码后 lineTo=%-3d arc=%d  元数据 i0=%s i1=%s r=%.1f "
                  "max|d−r|=%.2e 端点误差=%.2e"
                  % (sh, q["lineTo"], q["arcN"], m["i0"], m["i1"], m["r"], m["maxDev"], m["endErr"]))
            s.chk("C1 %s 走真弧且元数据自洽（maxDev/endErr < 0.01px）" % sh,
                  q["arcN"] == 1 and m["maxDev"] < 0.01 and m["endErr"] < 0.01 and m["r"] > 1,
                  "arc=%d maxDev=%.2e" % (q["arcN"], m["maxDev"]))
            pg.goto(s.url); pg.wait_for_timeout(450)
            pg.evaluate(HOOK)
            qold = pg.evaluate(DRAW_ONE, {"shape": sh, "R": 300, "oldArcs": True, "deform": 0})
            s.chk("C2 %s **不传 arcs** 时退回折线（复现 R68 死代码的旧行为）" % sh,
                  qold["arcN"] == 0 and qold["lineTo"] >= 10,
                  "arc=%d lineTo=%d" % (qold["arcN"], qold["lineTo"]))
            sys.stdout.flush()

        # ────────────────────────── 组 D：弹簧 k ──────────────────────────
        print("\n【D】⑤ 弹簧劲度系数：静平衡伸长 = mg/kEff（kEff = min(ks, SPR_K_MAX)）")
        print("  %8s %8s %10s %9s %9s %9s %9s %9s  %s"
              % ("ks", "kEff", "理论Δ", "min", "mean", "峰峰", "**尾峰**", "后半峰峰", "判定"))
        rows = {}
        if not caps.get("springKEff"):
            s.skip("【D】【E】⑤ 弹簧劲度系数 / 宿主刚度账本",
                   "该基线还没有 springKEff（R88 才引入）⇒ 夹具建不起来，这是先决能力缺失，不是产品红")
        for ks in ([50, 500, 2000, 5000, 50000, 100000] if caps.get("springKEff") else []):
            pg.goto(s.url); pg.wait_for_timeout(600)
            st = pg.evaluate(SPR_FIX, {"ks": ks, "nsp": 1})
            if "err" in st:
                print("  %8d 夹具失败 %s" % (ks, st)); continue
            pg.wait_for_timeout(3000)
            q = pg.evaluate(SPR_SAMPLE)
            rows[ks] = q
            v = "稳" if q["ppTail"] < 1.0 else "**未收敛**"
            print("  %8d %8d %10.3f %9.3f %9.3f %9.3f %9.3f %9.3f  %s"
                  % (ks, q["keff"], 2600.0 / q["kTot"], q["min"], q["mean"], q["pp"],
                     q["ppTail"], q["pp2"], v))
            sys.stdout.flush()

        if rows:
            s.chk("D0 出厂默认 k=SPR_KS_DEF=50（探针口径与产品同源）",
                  50 in rows and rows[50]["keff"] == 50, "keff=%s" % (rows.get(50, {}).get("keff")))
        for ks, q in rows.items():
            s.chk("D1 ks=%-7d 静伸长 = mg/kEff（|实测−理论| < 0.6px）" % ks,
                  abs(q["mean"] - 2600.0 / q["kTot"]) < 0.6,
                  "实测 %.3f 理论 %.3f" % (q["mean"], 2600.0 / q["kTot"]))
            # R88 收尾：判据从「后半窗峰峰 < 1px 且不增长」改成「**尾巴 40 帧**峰峰 < 1px」。
            # 为什么改（16 次重复实测撑腰，见 _diag_r88p_sprrep.py / _diag_r88q_tailjudge.py）：
            #   ① 空载重复 16 次，15 次 pp≈0.009~0.012px —— 那正好是 S.cur 的**一个量化台阶**
            #      （邻域读数形如 1.3027/1.2959，差 6.8e-3），也就是噪声底本身；
            #   ② 唯一的 1 次异常是**一段会衰减的突发**（第 15~30 帧，序列 1.34 1.30 1.30 1.03
            #      1.30 0.68 1.34…），之后尾巴平直回到 1.30 —— 是瞬态，**不是极限环**；
            #   ③ 探针整个会话更重（截图 + 大量 evaluate 往返）时，同一段瞬态会随机落进**后半窗**
            #      ⇒ 旧判据在两次运行间 pp1/pp2 互换，D2 时红时绿 —— 拿载荷当结论。
            # 旧判据量的是「这 90 帧里有没有随机瞬态」，不是「系统稳定在平衡点」—— 名实不符。
            # 新判据只问「最后 40 帧安不安静」，与瞬态落在哪一帧无关（_diag_r88q 实测 6/6 次
            # ppTail=0.008~0.011px，含那次 pp 全窗=1.516 的运行）。**它有牙** 由下面的 D5 负对照守。
            s.chk("D2 ks=%-7d 静置收敛（尾巴 40 帧峰峰 < 1px）" % ks,
                  q["ppTail"] < 1.0,
                  "ppTail=%.3f（全窗 %.3f / 前半 %.3f / 后半 %.3f）"
                  % (q["ppTail"], q["pp"], q["pp1"], q["pp2"]))
        if 50 in rows and 100000 in rows:
            s.chk("D3 k 的可见范围成立（k=50 伸长 > 30px 且 k=1e5 < 2px）",
                  rows[50]["mean"] > 30 and rows[100000]["mean"] < 2.0,
                  "k=50 → %.2fpx  k=1e5 → %.3fpx" % (rows[50]["mean"], rows[100000]["mean"]))
        if 5000 in rows and 50000 in rows:
            s.chk("D4 上端截断生效：k=5000 与 k=50000 的有效刚度相同（= SPR_K_MAX）",
                  rows[5000]["kTot"] == rows[50000]["kTot"] == 2000,
                  "kTot=%.0f / %.0f" % (rows[5000]["kTot"], rows[50000]["kTot"]))

        # D5 = **judge 的自证**：D2/E1 的「尾巴安静」这根尺子必须真有牙，否则它会退化成恒过断言
        #   （本项目已有先例：`mkBoundary` 对短开链返回 null 时，旧夹具读到的「自由落体」被当成了
        #    物理事实；哨兵值选 0 让「没生成」假通过）。
        # 做法是**产品参数级**的负对照，不碰任何内部状态：damp=0 + 把球挪开 100px。
        #   ⚠ 判据的形状是「帧预算 420 内的滑窗最响」（不是「固定毫秒之后量一次」）—— 2026-09-18
        #     重做，原因与实测数据见 SPR_NEGCTRL 上方的长注释（旧形状在 core 回归上假红过）。
        #   解析下界：离平衡 100px、速度 0 ⇒ pp ≥ 2×100 = 200px，与负载无关；
        #   实测 5 次滑窗最响 523.6~783.0px（含不稳定增长），判据取 > 20px ⇒ 26 倍余量，
        #   而静置工况的尾巴是 0.008~0.011px ⇒ 判据离噪声底 3 个量级。
        pg.goto(s.url); pg.wait_for_timeout(600)
        st = pg.evaluate(SPR_FIX, {"ks": 5000, "nsp": 1}) if caps.get("springKEff") else {"err": "缺 springKEff"}
        if st.get("err"):
            s.skip("D5 尾巴判据的负对照", str(st["err"]))
        else:
            n = pg.evaluate(SPR_NEGCTRL, 100)
            sc = pg.evaluate(LOUDSCAN, 420)
            print("  D5 负对照：damp=%s 球挪开 %dpx → 滑窗最响 %.1fpx（首40帧 %.1fpx / 末40帧 %.1fpx，"
                  "%d 帧 %.1fs）；静置工况尾巴 %.3fpx"
                  % (n.get("dampEff"), n.get("dx"), sc["maxPP40"], sc["ppFirst40"], sc["ppTail"],
                     sc["n"], sc["wallMs"] / 1000.0, rows.get(5000, {}).get("ppTail", -1)))
            s.chk("D5 尾巴判据有牙（负对照：阻尼 0 + 挪开 100px ⇒ 滑窗最响 ≫ 1px）",
                  sc["maxPP40"] > 20.0,
                  "滑窗最响 %.1fpx vs 静置 0.01px（判据 >20px = 解析下界 200px 的 1/10）"
                  % sc["maxPP40"])
        sys.stdout.flush()

        if caps.get("springKEff"):
            print("\n【E】⑤ 宿主刚度账本：一个球上并联两根弹簧，总刚度必须封顶而不是叠加")
            print("  %8s %8s %10s %9s %9s %9s  %s"
                  % ("ks", "总kEff", "理论Δ", "mean", "**尾峰**", "share", "判定"))
        for ks in ([50, 5000, 50000] if caps.get("springKEff") else []):
            pg.goto(s.url); pg.wait_for_timeout(600)
            st = pg.evaluate(SPR_FIX, {"ks": ks, "nsp": 2})
            if "err" in st:
                print("  %8d 夹具失败 %s" % (ks, st)); continue
            pg.wait_for_timeout(3000)
            q = pg.evaluate(SPR_SAMPLE)
            v = "稳" if q["ppTail"] < 2.0 else "**极限环**"
            print("  %8d %8d %10.3f %9.3f %9.3f %9.3f  %s"
                  % (ks, q["kTot"], 2600.0 / q["kTot"], q["mean"], q["ppTail"], q["share"], v))
            # R88 收尾：同 D2 —— 稳定性判据从「全窗峰峰 < 2px」改成「尾巴 40 帧峰峰 < 2px」，
            # 理由与实测数据见 D2 处的长注释（全窗会把随机落点的一次瞬态当成极限环）。
            s.chk("E1 ks=%-7d 并联两根：总刚度封顶（kTot=min(2·kEff, SPR_K_MAX)）且静置稳定"
                  % ks,
                  q["ppTail"] < 2.0 and q["kTot"] == min(2 * q["keff"], 2000)
                  and abs(q["share"] - min(1.0, 2000.0 / q["kSum"])) < 1e-9,
                  "kSum=%d kTot=%d share=%.3f ppTail=%.3f（ks=50 时 2k=100 未超预算 ⇒ share=1 正确）"
                  % (q["kSum"], q["kTot"], q["share"], q["ppTail"]))
            s.chk("E2 ks=%-7d 并联两根静伸长 = mg/kTot（|实测−理论| < 0.6px）" % ks,
                  abs(q["mean"] - 2600.0 / q["kTot"]) < 0.6,
                  "实测 %.3f 理论 %.3f" % (q["mean"], 2600.0 / q["kTot"]))
            sys.stdout.flush()

        print("\n【F】无 JS 异常")
        s.chk("F1 全程无 pageerror", not s.pageerrors, str(s.pageerrors[:2]))

        # ────────── 组 H：R68 的**提交处**守卫（必须走产品路径；C 组只测到 mkBoundary）──────────
        # ⚠ 为什么单开一组：C 组是**直接调 mkBoundary(r.pts,{...,arcs:r.arcs})** —— 它证明的是
        #   「mkBoundary + drawBoundaries 这条链是对的」，**没有**覆盖产品的提交处那一行。
        #   若将来有人把提交处的 `arcs:r.arcs` 删掉（R68 的原病），C 组会**照样全绿**。
        #   所以这里用真鼠标拖出形状，让 product 的 startShapeDrag / finishShapeDrag 跑一遍。
        # 每条判据分两层（缺一层就能被绕过）：
        #   ① 元数据层：提交处有没有把 shapeOutline 给的 arcs/ell/rad 传下来；
        #   ② 渲染层：canvas 命令普查（差值法）——真弧 = arc/ellipse≥1 **且 lineTo 只剩直边**。
        #      只测①会被「元数据在但渲染不认」骗过；只测②会被「凑巧画对」骗过。两层一起才叫证据。
        # ⚠ 各路渲染元数据不同名（_diag_r88o_meta.py 实测，不是推测）：
        #     ring   → rad + ringIsTrueCircle（drawBoundaries 8920 行真弧分支）；**不产 arcs**
        #     tub/trough → arcs（R68 的病就在这条）
        #     arc    → ell（**对象** {lcx,lcy,rx,ry,a0,a1}，不是数组）
        #     circle → rad
        #   判据按各自的口径写，不能一把尺子量到头。
        print("\n【H】R68 提交处守卫（走产品真路径：TOOL.mode='shape' + 真鼠标拖拽）")
        print("  判据两层：① 元数据 ② canvas 命令普查（真弧 ⇒ arc/ellipse≥1 且 lineTo 只剩直边）")
        print("  基线对照：跑 R88_pre 时 tub/trough 的 arcsN=0 且 lineTo≈92/64（整条弧退化成折线）。")
        # 直边段的 lineTo 上限（普查跨 2 帧，故 ×2 + 余量）。
        # 若 arcs/ell 丢了，tub 会变 46/帧（41 个弧采样点 + 5 条直边）⇒ 92，远超上限 —— 判别力很大。
        H_SPEC = [("ring",   "ring", 0,  0),      # 环应 0 个 lineTo（整圈真弧）
                   ("tub",    "arcs", 0, 20),     # 5 直边×2 帧 = 10，留到 20
                   ("trough", "arcs", 0, 12),     # 2 直边×2 帧 = 4，留到 12
                   ("arc",    "ell",  0,  0),     # 整条弧 = 0 个 lineTo
                   ("circle", "rad",  0,  0)]     # 真圆弧
        for sh, key, lo_arc, hi_line in H_SPEC:
            pg.goto(s.url); pg.wait_for_timeout(600)
            pg.evaluate(HOOK)                    # 每次 goto 都换页，钩子要重挂
            pg.evaluate("()=>{for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];"
                        "removeMatterBody(b);bodies.splice(i,1);}TOOL.mode='shape';"
                        "TOOL.shape=%r;return TOOL.shape;}" % sh)
            pg.wait_for_timeout(150)
            pg.mouse.move(400, 190)
            pg.mouse.down()
            for _k in range(1, 11):
                pg.mouse.move(400 + 30 * _k, 190 + 30 * _k)
            pg.mouse.up()
            pg.wait_for_timeout(650)
            q = pg.evaluate(UI_BODY)
            d = census(pg)
            print("  %-7s → wshape=%-7s ptsN=%-4s arcsN=%s ellOK=%-5s rad=%-4s guard=%s"
                  % (sh, q.get("wshape"), q.get("ptsN"), q.get("arcsN"),
                     q.get("ellOK"), q.get("rad"), q.get("guard")))
            print("            体贡献 Δ: %s" % brief(d))

            if key == "arcs":
                # ① 元数据：交付处没再漏传 arcs
                s.chk("H-%s ① 提交处把 arcs 传给了 mkBoundary（R68 的病没回来）" % sh,
                      q.get("wshape") == sh and (q.get("arcsN") or 0) > 0,
                      "wshape=%s arcsN=%s" % (q.get("wshape"), q.get("arcsN")))
                # ② 渲染：真弧 ≥1 且 lineTo 只剩直边（折线化会瞬间冲到上限之上）
                n_arc = (d.get("arc", 0) or 0) + (d.get("ellipse", 0) or 0)
                n_line = d.get("lineTo", 0) or 0
                s.chk("H-%s ② 渲染走真弧（arc+ellipse≥1 且 lineTo≤%d）" % (sh, hi_line),
                      n_arc >= 1 and n_line <= hi_line,
                      "arc=%d lineTo=%d (上限 %d)" % (n_arc, n_line, hi_line))
            elif key == "ell":
                s.chk("H-arc ① 提交处把 ell 传给了 mkBoundary（B.ell 为对象、rx>0）",
                      q.get("wshape") == "arc" and q.get("ellOK") is True,
                      "wshape=%s ellOK=%s" % (q.get("wshape"), q.get("ellOK")))
                n_ell = d.get("ellipse", 0) or 0
                n_line = d.get("lineTo", 0) or 0
                s.chk("H-arc ② 渲染走真椭圆弧（ellipse≥1 且 lineTo=0）",
                      n_ell >= 1 and n_line == 0,
                      "ellipse=%d lineTo=%d" % (n_ell, n_line))
            else:   # 两条 rad 口径的（ring / circle），元数据与渲染各一条
                s.chk("H-%s ① 提交处把 rad 传给了 mkBoundary%s"
                      % (sh, "（环还须 ringIsTrueCircle=true 才走真弧）" if sh == "ring" else ""),
                      (q.get("rad") or 0) > 0 and (q.get("guard") is True if sh == "ring" else True),
                      "rad=%s guard=%s" % (q.get("rad"), q.get("guard")))
                n_arc = (d.get("arc", 0) or 0) + (d.get("ellipse", 0) or 0)
                n_line = d.get("lineTo", 0) or 0
                s.chk("H-%s ② 渲染走真弧（arc≥1 且 lineTo=0）" % sh,
                      n_arc >= 1 and n_line <= hi_line,
                      "arc=%d lineTo=%d" % (n_arc, n_line))
            sys.stdout.flush()

        # ──────────────── 组 G：③ 杠杆支点（本轮改了 rodResolve 的支撑门） ────────────────
        print("\n【G】③ 杠杆：画出来的（动态）支点必须能当支点 + R51#5 老契约守卫")
        print("  ★★★R131-63c 语义变更登记（用户拍板 R131-21）：「杆有碰撞箱 / 物品能搁杆上 /")
        print("     支点能撬动杆」这一整条需求**已被用户拍板删除**。产品 `rebuildRodMirror`")
        print("     （index.html:918-929）首行即 `removeMatterBody(B); return;`，注释逐字写")
        print("     「杆没有碰撞箱，只是对物体起约束作用」「物品不能再搁杆上（用户已拍板）」。")
        print("     后果：杆 B.mb 恒 null ⇒ `rodResolve` 第二行 `if(B.dead||!B.mb)return;` **恒早退**")
        print("     （实测 4 秒 956 次调用、进函数体 0 次，_diag_r192.py）⇒ `_hinge` 恒 false。")
        print("     所以原 G1a「动态支点成立铰接」/ G1b「左块被抬起」两条判据的**语义载体已不存在**；")
        print("     按 §43.12 登记后改写为**新语义的守卫**（并把判别力用「整体撤销 R131-21」的")
        print("     变异体证明，而不是靠指向老版本看它红不红）。")
        for label, cfg, want in [
            ("G1 画出来的支点（动态）", {"fulcrum": True, "fixedFul": False, "dropH": 220, "rm": 500}, "lever"),
            ("G2 悬空杆 + 笔画落上（R51#5 守卫）",
             {"fulcrum": False, "fixedFul": False, "dropH": 240, "rm": 0.06}, "guard"),
        ]:
            pg.goto(s.url); pg.wait_for_timeout(600)
            st = pg.evaluate(LEVER_FIX, cfg)
            if "err" in st:
                print("  %s → 夹具失败: %s" % (label, st)); continue
            pg.wait_for_timeout(7000)
            q = pg.evaluate(LEVER_READ)
            print("  【%s】" % label)
            print("    夹具自证：杆长 %.0f 杆质量 %.2fkg  右块 %.3fkg  右块实际下落 %.1fpx"
                  % (st["rodLen"], st["rodMass"], st["rm"], q["右块下落px"]))
            print("    铰接帧数 %d/420   左块上升 %.1fpx   杆 y 下沉 %.1fpx   杆 |ω| 峰值 %.2f rad/s"
                  % (q["hingeN"], q["左块上升px"], q["杆y下沉px"], q["杆om峰值"]))
            sys.stdout.flush()
            if want == "lever":
                # ★改写：杠杆通道已退役 ⇒ 断言「它确实退役了」，而不是断言「它还能撬」
                s.chk("G1a〔★R131-21 新语义〕杠杆通道已退役：`_hinge` 恒 false（旧判据要求 >0，"
                      "该语义已被用户拍板删除）",
                      q["hingeN"] == 0, "铰接帧 %d/420（应 0）" % q["hingeN"])
                s.chk("G1b〔★R131-21 新语义〕杆**没有** Matter 镜面板 ⇒ 支点与杆无碰撞交互，"
                      "「重物撬起左块」不再是产品行为（左块上升 %.1fpx 仅作观测）"
                      % q["左块上升px"],
                      q.get("rodMb") is None, "rod.mb=%s（None = 无板，符合 R131-21）" % q.get("rodMb"))
            else:
                s.chk("G2a 夹具自证：落体确实砸下来了（下落 > 150px）", q["右块下落px"] > 150,
                      "下落 %.1fpx" % q["右块下落px"])
                s.chk("G2b R51#5 老契约：悬空的杆不许被压穿（杆 y 下沉 < 3px）",
                      q["杆y下沉px"] < 3.0, "下沉 %.2fpx" % q["杆y下沉px"])
                s.chk("G2c R51#5 老契约：悬空的杆不许被砸出转动（|ω| < 0.5 rad/s）",
                      q["杆om峰值"] < 0.5, "|ω|=%.3f" % q["杆om峰值"])

        # ────── 变异体：**整体撤销 R131-21**（替换 rebuildRodMirror 为它自己的原建板逻辑）
        #   为什么要这条：G1a/G1b 是「判它退役」。若变异后 `_hinge` 仍恒 false，说明
        #   ① 变异没生效 或 ② 尺子没牙 —— 两种情况下 G1a 的绿都毫无意义，必须打红才能入册。
        #   （本变异体的写法在 `_probe_r80.py` C5 上验证过：直接替换重建函数，别在别处塞 mb，
        #     因为产品自己的 rebuildRodMirror 下一帧就把塞进去的体删掉。）
        print("\n  MUT 变异体：整体撤销 R131-21（复活杆镜面板）⇒ G1a 的「_hinge 恒 false」必须被打破")
        pg.goto(s.url); pg.wait_for_timeout(600)
        pg.evaluate("()=>{window.__RRM=window.rebuildRodMirror;}")
        pg.evaluate(r"""()=>{
          if(window.__revOn)return true;
          window.__revOn=true;
          window.rebuildRodMirror=function(B){
            if(!MW)return;
            var in0=(B.anc[0]?ROD_MIRROR_INSET:0),in1=(B.anc[1]?ROD_MIRROR_INSET:0);
            var ml=Math.max(8,(B.len||170)-in0-in1);
            var tht=B.th||0,ux=Math.cos(tht),uy=Math.sin(tht);
            var mx=B.x+ux*(in1-in0)/2,my=B.y+uy*(in1-in0)/2;
            B.mb=Matter.Bodies.rectangle(mx,my,ml,ROD_HH*2,
                  {isStatic:true,friction:0.4,restitution:0,slop:0.02,
                   collisionFilter:{group:ROD_HOST_CGROUP}});
            B.mb._rodRef=B;
            Matter.Body.setAngle(B.mb,tht);
            Matter.Composite.add(MW.wLayer,B.mb);
            B._mlen=B.len||170;
            B._manc=((B.anc[0]?1:0)|(B.anc[1]?2:0));
          };
          return true;}""")
        st2 = pg.evaluate(LEVER_FIX, {"fulcrum": True, "fixedFul": True, "dropH": 220, "rm": 500})
        pg.wait_for_timeout(7000)
        q2 = pg.evaluate(LEVER_READ)
        pg.evaluate("()=>{window.rebuildRodMirror=window.__RRM;window.__revOn=false;}")
        s.chk("MUT 撤销 R131-21 后 `_hinge` 必须出现 ≥1 帧（打不红 = 变异没生效或 G1a 没牙）",
              q2["hingeN"] > 0,
              "变异后铰接帧 %d/420（撤销前 0；rod.mb=%s）" % (q2["hingeN"], q2.get("rodMb")))

    skipnote = s.skip_report()
    print("本次 SKIP：%s" % skipnote)
    print("R88_ALL_OK:", not s.failed)


if __name__ == "__main__":
    main()
