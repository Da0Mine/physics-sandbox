# -*- coding: utf-8 -*-
"""_probe_r94.py —— R94 验收：**拖拽轴向约束** + **被支撑端 = 导轨刚性参考** + 高中③复核。

用户 R94 四条原话：
  ①「修改这个（被固定端拴住时，物体只能沿弹簧方向被拖，垂直方向拖不动）就按你说的做」
  ②「有一个bug，如果弹簧固定两个物体后，两个物体高度不一致，导致一个物体悬空，则会出现
     一直抖动的bug」
  ③「修改一下，首先高中不考虑力矩，所以弹簧对连接物体的力都是施加在物体的重心上的」
  ④「还有查看一下，现在的弹簧在高中模式下，是否符合高中物理定律的吗」
  澄清：「一个悬空会导致悬空物体在**垂直于弹簧的方向**不停抖动，带动另一个物体在地上**穿模**等，
        但是我不是说了高中模式下弹簧垂直方向上相对于连接点是刚体吗，怎么会抖动呢」

━━ 本探针钉住的契约 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

组 A（① 拖拽轴向约束，真鼠标）：
  A1 一端 static ⇒ 拖自由端**垂直于轴**拖动 200px：物体法向位移 ≈ 0（<6px），轴向 ≈ 0。
  A2 同夹具**沿轴**拖 200px：轴向位移 > 60px（能拖），法向仍 ≈ 0 ⇒ 「只能沿弹簧方向被拖」。
  A3 对照：两端都自由（无刚性参考）⇒ 垂直拖 200px **拖得动**（>120px）——
     旧契约「pointer owns the pose」在非拴住场景必须原样保留（否则 R66 的手感没了）。
  A4 负对照（★边界钉）：另一端只是**压地**（被支撑，但非固定）⇒ **轴锁不得触发**
     （`grab.axis === null`），垂直拖 200px 必须拖得动（>120px）——
     R65/R66 用户明确要求「拖装配体任一只都能把整体在垂直方向抬起来」。
     R94 第一版把「压地」也算刚性参考，被 `_verify_r66.py` 组3 3a/3b 当场抓红（整块抬不动），
     所以这条是**回归守卫**，不是可选对照。
  A5 松手不抛法向速度：垂直拖到底再松手，物体法向速度 ≈ 0（<30px/s）——
     位置被约束了、速度没有 = 自己打自己脸（见指针分支的 epx/epy 注释）。

组 B（② 悬空物体必须落地、不再每帧被搬 —— R95 起改为**只搬导轨、不搬宿主**）：
  B0 自证：F1 夹具起态两端都**纯悬空**（supA=supB=False）且导轨水平。
  B1 两端都落到地面（末段 y ≈ 地面静止位 ±5px）。★这是 R95 的**主判据**：
     旧基线（R93 每帧绝对对齐 / R94 钉参考）实测 **B 恒停在离地 92px 的半空**（y=662.7）。
  B2 不再每帧被搬：末段每帧 setPosition 均值 < 0.05px/帧。旧基线 B 是 **1.2625px/帧**
     （改正量与接触/重力逐帧互抵 ⇒ 永不收敛），正是用户看到的「悬空 + 抖动」。
  B3 放松有界：两端连接点仍贴在各自宿主侧面（末段 |o| ≤ 宿主半高）—— 防「放松」退化成
     「弹簧脱开物体、画在半空」。
  B4 稳位连接点不再滑动（末段 |Δo|/帧 < 0.05）—— R93 的「连接点不滑动」在**稳位上恢复**
     （两端等高时平均高度 == 各自锚点高度 ⇒ |o|≡0；只有高度不一致的瞬态里各滑一半）。
  B5 弹簧恒水平（末段 |th| < 0.5°）—— 高中规则⑥「没有斜弹簧」。
  B6/B7 F2（用户原话的直接夹具：一端压地 + 一端悬空，高差 106px）：悬空端必须落回地面。
  B8 F2 同夹具：压地端净空不被吃掉（**穿模守卫**，不是 R95 的判别力 —— 旧基线也是 -2.30）。
  B9/B10 F3 **竖直导轨**必须原样走旧路径（轴向仍能振 + |o|≈0）—— 守住 R95 的适用面收窄。
  B11 F4 **大学模式负对照**（手动固定方向 + 一端压地 + 一端悬空）：悬空端仍被导轨持有
     （Δy<20px、|o|≈0）—— R64/R65/R66 的语义一字未改，这条证明放松没有渗过去。

组 C（③ 高中弹簧力作用在重心、不产生力矩）：
  C1 高中：偏心施力（作用点在质心右侧 30px）⇒ 角速度增量 Δω === 0。
  C2 高中：同一次施力的**质心**速度增量 = f/m·dt（与作用点无关）⇒ 力全量作用在重心。
  C3 对照：大学同一偏心施力 ⇒ Δω ≠ 0（力矩通道在大学存在，证明 C1 是高中特有）。
    ⚠★2026-09-30（R131-63）**C3 是仪器时序缺陷，不是产品回归** —— 已实测定位（`_diag_r193.py`）：
      原实现是 `pg.evaluate(TORQUE,'uni')`，**在同一个 evaluate 里**改 `PHYS_MODE` 后立刻调
      `springForceOn`。而 `springForceOn` 里 `if(h._lockRot)px=null;` 读的 `_lockRot` 是
      `springSyncLocks` / `rodSyncLocks` **每帧重算的粘滞标志**，此刻它还是上一帧按 high
      算出来的 `true` ⇒ 力矩通道被误关 ⇒ Δω=0。
      三臂实测（同一页同一夹具，GRAV=0、A 在 (420,353)、偏心作用点在质心右侧 30px）：
        · 臂 1 切 uni 后**立刻**量（= 原实现）  Δω=0，        lockRot_at_call=**True** ← 复现 C3 红
        · 臂 2 切 uni 后**放帧**再量             Δω=0.001852， lockRot_at_call=False
        · 臂 3 切 uni 后**显式清标志**再量       Δω=0.001852
      ⇒ 产品在大学模式下的力矩通道**正常**（放帧后 Δω≠0）。这也解释了它为何历史上是
        **FLAKY 而非稳定红**：SETUP 到这条 evaluate 之间跑没跑过帧取决于负载 ——
        没跑 ⇒ `_lockRot` 还是初值 false ⇒ 绿；跑过 ⇒ 残留 true ⇒ 红。
      **修法 = 尺子侧**（同 §「前置条件不许用固定墙钟去凑」那一族的第六例）：
        C1/C2 仍在 high 下同一 evaluate 内量（它们的判据是「Δω===0」，粘滞 true 与
        PHYS_MODE==='high' 两条门**都**指向 px=null ⇒ 结论不受影响，判别力不损失）；
        C3 改成「先只切模式 → 放帧让派生标志按新模式重算 → 再量」。
      负对照（证明这条尺子没变成恒真）：把产品的 `if(PHYS_MODE==='high')px=null;` 删掉后
        C1 会红（高中有力矩 = 用户明令禁止的行为）；C3 在**同一次会话**里与 C1 用**同一个**
        夹具与同一个施力 ⇒ 「C1 绿而 C3 红」本身就是力矩门按模式分派的证据。

组 D（回归保护：R93 的旧路径仍成立 —— ★R95 后**改到竖直导轨**上）：
  D1 两自由体 + **竖直**导轨（GRAV=0）：给 A 打 200px/s **法向（水平）**初速 ⇒ 下一帧 A、B 的
     法向速度都 ≈ v/2（R93 纪律②的平均）——旧路径不能因为放松而被连带改掉。
  D2 同夹具：|o|（锚点相对导轨的法向偏移）峰值 < 1px —— 连接点仍不滑动（R93 契约）。
  ★为什么换夹具：D1/D2 原来钉的是「两自由体 + **水平**导轨」，而那正是 R95 有意放松的契约
    （水平导轨的法向 = 重力方向，取平均等于把下落速度摊给另一个物体）。判据换到竖直导轨后
    仍在测同一段未改动的代码，判别力不变；水平那一侧的新契约由 B1~B5 接手。

━━ 能力体检（旧基线）━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
`typeof railHostSupported!=='function'` 或 `!dragAxisLock._r94` ⇒ **大声 SKIP** A/B 组
（并照旧打印实测值），绝不 Traceback、绝不假绿。
`!springRailRelaxed._r95` ⇒ B1~B5 / B7~B8 大声 SKIP（旧基线），B9~B11 与 D 组照跑
（它们测的是**没改动的旧路径**，在旧基线上本来就必须绿）。

用法： D:/python3.12.1/python.exe _probe_r94.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("=" * 122)
print("R94/R95 验收 —— 拖拽轴向约束 / 高中+水平导轨放松法向刚性 / 高中无力矩   基线 = %s" % HTML)
print("=" * 122)

# ---------------------------------------------------------------- 夹具
# MID：通用布景。cfg 里选：
#   kind='h' 水平导轨（R 高度，X0 起点，L 长度）；A 锚点在顶面、B 锚点在底面（质心高差 = hA+hB+16）
#   kind='v' 竖直导轨（X0 竖线，Y0 上端，L 长度）
#   aFix / bFix → 右键固定；aGround → A 压地；grav → 覆盖重力
SETUP = r"""(cfg)=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE=(cfg.mode||'high');
  if(typeof ensureMatter==='function')ensureMatter();
  if(window.__g0==null)window.__g0=GRAV;
  GRAV=(cfg.grav==null)?window.__g0:cfg.grav;MW.engine.gravity.y=GRAV/1000;
  var gy=(typeof groundY!=='undefined')?groundY:800;
  var hA=cfg.hA||45,hB=cfg.hB||45,L=cfg.L||250;
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var S,A,B,X0=cfg.X0;
  if(cfg.kind==='v'){
    var Y0=cfg.Y0;
    S=makeSpring(X0,Y0,X0,Y0+L);
    if(!S)return {err:'no spring'};
    A=box(X0-hA-8,cfg.Ay,hA);B=box(X0+hB+8,Y0,hB);
  }else{
    var R=cfg.R;
    S=makeSpring(X0,R,X0+L,R);
    if(!S)return {err:'no spring'};
    // level：两端宿主与导轨**齐平**（锚点正好落在导轨上、导轨严格水平）。
    //   默认的 ±8px 落差是为了让夹具在**高中**模式下有明确的高低差；但它在**大学**模式下会让
    //   弹簧画成斜的（大学不吸附方向）⇒ B11 的负对照夹具必须是 level 的，否则「|o|≈0」证明的
    //   不是「水平导轨没被放松」而是「斜导轨本来就不在放松的适用面里」（等于白测）。
    var gA=cfg.level?0:8,gB=cfg.level?0:8;
    A=box(X0,R+hA+gA,hA);B=box(X0+L,R-hB-gB,hB);
  }
  if(!A||!B)return {err:'box null'};
  springTryAnchor(S);
  // ★R104-7 隔离（cfg.damp0）：高中模式阻尼语义已改成 ζ = damp/SPR_HIGH_ZETA_DIV（默认 ζ=0.71），
  //   自由振荡会在一个周期内被吃掉 —— 同一个竖直导轨夹具的 cur 振幅从 130.5px 掉到 8.4px。
  //   导轨机制（R64/R65/R95）与阻尼是**正交**的两件事：测导轨就得把阻尼隔离掉。产品注释明写
  //   「ζ→0（滑块拉到 0）= 完全无耗散，理想简谐振荡照旧保留」，所以 damp=0 是本产品**支持**的
  //   配置，不是为了让判据变绿。只在「只测导轨」的夹具里打开；出厂默认手感由 _probe_r104 的
  //   ζ 断言（A7/D 组）单独把关。夹具自证：SETUP 把 S.damp 回传，B9 先核对它真的是 0。
  if(cfg.damp0)S.damp=0;
  // ★R119：与 damp0 同款的「钉回标定工作点」仪器修正（先例见 _probe_r78/_probe_r88）。
  //   B9 的「cur 振幅 > 50px」是在 SPR_KS_DEF=100 的工作点上标定的；R119 把出厂默认提到
  //   150（用户点名）⇒ stiffer spring ⇒ 同一夹具振幅 36.5px，判据假红。
  //   B9 守卫的是「竖直导轨**轴向仍自由**」（不是阻尼、也不是刚度），刚度是它的无关变量
  //   ⇒ 夹具显式钉 ks=100，判据一字不改。产品默认值由 _probe_r75 组 B 单独把关。
  if(cfg.ks)S.ks=cfg.ks;
  // R95 负对照用：**手动**给导轨（大学模式不会自动加 auto 锁）。auto 缺省 ⇒ 与右键
  // 「固定方向」等价，正是 R64/R65/R66 的那条路径。
  if(cfg.lock){
    var ldx=S.e1.x-S.e0.x,ldy=S.e1.y-S.e0.y,ld=Math.hypot(ldx,ldy)||1;
    S.dirLock={mx:(S.e0.x+S.e1.x)/2,my:(S.e0.y+S.e1.y)/2,ux:ldx/ld,uy:ldy/ld};
    refreshSpringGeom(S);
  }
  var a0=!!S.anc[0],a1=!!S.anc[1];
  if(cfg.aFix){A.fixed=true;Matter.Body.setStatic(A.mb,true);}
  if(cfg.bFix){B.fixed=true;Matter.Body.setStatic(B.mb,true);}
  [A,B].forEach(function(b){if(!b.mb.isStatic){Matter.Body.setVelocity(b.mb,{x:0,y:0});
    Matter.Body.setAngularVelocity(b.mb,0);}Matter.Sleeping.set(b.mb,false);});
  window.__A=A;window.__B=B;window.__S=S;window.__gy=gy;
  window.__DRAG=cfg.dragB?B:A;
  window.__rec=[];window.__recOn=false;
  // ★recNow：在**同一个 SETUP 里**就开始录。拉锯的「按进地面」发生在生成夹具后的最初几帧，
  //   若等 SETUP 返回后再单独发一次 RECON，那一帧往返在不同负载下错过的东西不同 ——
  //   同一条旧基线三次跑出 -0.99/+0.84/+1.29 的穿透峰值。从这里开录才是确定性的。
  if(cfg.recNow)window.__recOn=true;
  if(!window.__patched){
    window.__patched=true;
    var orig=Matter.Body.setPosition;
    window.__mv={};
    Matter.Body.setPosition=function(b,pos,uv){
      if(window.__recOn){
        if(b.id===window.__idA){var m=window.__mv.A||(window.__mv.A=[0,0]);m[0]+=pos.x-b.position.x;m[1]+=pos.y-b.position.y;}
        else if(b.id===window.__idB){var n=window.__mv.B||(window.__mv.B=[0,0]);n[0]+=pos.x-b.position.x;n[1]+=pos.y-b.position.y;}
      }
      return orig.call(Matter.Body,b,pos,uv);
    };
  }
  window.__idA=A.mb.id;window.__idB=B.mb.id;
  if(!window.__loop){
    window.__loop=true;
    (function loop(){
      if(window.__recOn&&window.__S){
        var S2=window.__S,Lk=S2.dirLock,A2=window.__A,B2=window.__B;
        var mA=window.__mv.A||[0,0],mB=window.__mv.B||[0,0];
        window.__mv.A=[0,0];window.__mv.B=[0,0];
        var pA=A2.mb.position,pB=B2.mb.position;
        var o0=null,o1=null;
        if(Lk){var nx=-Lk.uy,ny=Lk.ux,w0=springAnchoredWorld(S2,0),w1=springAnchoredWorld(S2,1);
          if(w0)o0=(w0.x-Lk.mx)*nx+(w0.y-Lk.my)*ny;
          if(w1)o1=(w1.x-Lk.mx)*nx+(w1.y-Lk.my)*ny;}
        window.__rec.push([pA.x,pA.y,pB.x,pB.y,S2.cur,o0,o1,mA[0],mA[1],mB[0],mB[1],
                           pA.y-B2.hh+A2.hh*2-window.__gy]);
      }
      requestAnimationFrame(loop);
    })();
  }
  return {err:null,a0:a0,a1:a1,th:S.th*57.29578,len:S.len,gy:gy,
          damp:(S.damp==null?null:S.damp),
          A:{x:A.x,y:A.y,hw:A.hw,hh:A.hh,fixed:!!A.fixed,static:!!A.mb.isStatic},
          B:{x:B.x,y:B.y,hw:B.hw,hh:B.hh,fixed:!!B.fixed,static:!!B.mb.isStatic},
          supA:(typeof railHostSupported==='function')?railHostSupported(A):null,
          supB:(typeof railHostSupported==='function')?railHostSupported(B):null};}"""

RECON = "()=>{window.__rec=[];window.__mv={};window.__recOn=true;return true;}"
REGOFF = "()=>{window.__recOn=false;return {d:window.__rec};}"
ALIVE = ("()=>{var T=(window.MW&&MW.engine&&MW.engine.timing)?MW.engine.timing.timestamp:null;"
         "return {t:T};}")
KINEM = ("()=>{var A=window.__A,B=window.__B;"
         "return {ax:A.mb.position.x,ay:A.mb.position.y,bx:B.mb.position.x,by:B.mb.position.y,"
         "avx:A.vx,avy:A.vy,bvx:B.vx,bvy:B.vy,cur:window.__S.cur};}")
GRAB = ("()=>{var A=window.__DRAG||window.__A;return [A.mb.position.x-A.hw,A.mb.position.y];}")
# grab.axis：轴锁是否触发（null = 不约束）。A4 负对照用它证明「压地」不该触发轴锁。
GST = "()=>({axis:(typeof grab!=='undefined'&&grab)?(grab.axis||null):null})"

# 高中③：偏心施力。作用点在质心右侧 30px、竖直力 300 ⇒ 若有力矩通道 Δω≠0。
# ★2026-09-30（R131-63）：**不切模式、只施力**。C1 在 high 下用它（模式在 SETUP 里已是 high）；
#   C3 的大学臂必须先 `PHYS_MODE='uni'` + 放帧（见文件头 ⚠★ 与 TORQUE_UNI）再调它 ——
#   原因：`springForceOn` 读的 `_lockRot` 是**每帧重算的粘滞派生标志**，同一次 evaluate 里
#   改完模式立刻施力，读到的还是上一帧按 old mode 算出的值。
TORQUE = r"""()=>{
  var b,found=null;
  for(var i=0;i<bodies.length;i++){if(bodies[i].kind==='W'&&bodies[i].mb&&!bodies[i].mb.isStatic){found=bodies[i];break;}}
  if(!found)return {err:'no W body'};
  b=found;
  Matter.Sleeping.set(b.mb,false);
  Matter.Body.setVelocity(b.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(b.mb,0);
  var v0=b.mb.velocity.y,px=b.mb.position.x+30,py=b.mb.position.y;
  var lr=!!b._lockRot;                      // 记录**调用时**的粘滞标志（诊断用，不参与判定）
  springForceOn(b,0,300,1/60,px,py);
  var w1=b.mb.angularVelocity;
  var dv=(b.mb.velocity.y-v0)*60;           // 真值 px/s（MU-01：属性是「每 1/60s」）
  return {w:w1,dv:dv,m:(b.mass&&b.mass>0)?b.mass:1,exp:300*(1/60),lockRot:lr,phys:PHYS_MODE,
          dbg:{kind:b.kind,hw:b.hw,hh:b.hh,rad:b.rad,x:b.x,y:b.y,
               mbx:+b.mb.position.x.toFixed(1),mby:+b.mb.position.y.toFixed(1),
               sleep:b.mb.isSleeping,grav:(typeof GRAV!=='undefined')?GRAV:null,
               nW:bodies.filter(function(x){return x.kind==='W'&&x.mb&&!x.mb.isStatic;}).length}};}"""
# 与 TORQUE 逐字同源，只换个名字 —— C3 的大学臂用（必须在「切模式 + 放帧」之后调）。
TORQUE_UNI = TORQUE

KICKN = r"""()=>{                       // 给 A 打法向（竖直）初速
  var A=window.__A;Matter.Sleeping.set(A.mb,false);
  Matter.Body.setVelocity(A.mb,{x:A.mb.velocity.x,y:200/60});
  return {v:A.mb.velocity.y*60};}"""

NEXTN = r"""()=>{                       // 回读两体的法向速度（真值）
  var A=window.__A,B=window.__B;
  return {va:A.mb.velocity.y*60,vb:B.mb.velocity.y*60};}"""

# 竖直导轨的法向是**水平**方向（nx=-uy, ny=ux，u 竖直 ⇒ n 水平），所以 D 组用横向初速。
KICKNX = r"""()=>{                      // 给 A 打法向（水平）初速
  var A=window.__A;Matter.Sleeping.set(A.mb,false);
  Matter.Body.setVelocity(A.mb,{x:200/60,y:A.mb.velocity.y});
  return {v:A.mb.velocity.x*60};}"""

NEXTNX = r"""()=>{
  var A=window.__A,B=window.__B;
  return {va:A.mb.velocity.x*60,vb:B.mb.velocity.x*60};}"""

# 末态快照：导轨/两体的 y、两端连接点相对导轨的法向偏移 |o|、弹簧朝向 th、宿主半高。
# R95 的「连接点可以变动」是有界的 —— 端点必须仍贴在宿主侧面（|o| ≤ 宿主半高），所以判据
# 需要知道宿主自身的尺寸，不能写死 45。
STEND = r"""()=>{var S=window.__S,L=S.dirLock,A=window.__A,B=window.__B;
  var p0=springAnchoredWorld(S,0),p1=springAnchoredWorld(S,1);
  var nx=-L.uy,ny=L.ux;
  return {railY:+L.my.toFixed(2),uy:+L.uy.toFixed(6),
          ay:+A.mb.position.y.toFixed(2),by:+B.mb.position.y.toFixed(2),
          o0:+((p0.x-L.mx)*nx+(p0.y-L.my)*ny).toFixed(3),
          o1:+((p1.x-L.mx)*nx+(p1.y-L.my)*ny).toFixed(3),
          th:+(S.th*57.29578).toFixed(3),cur:+S.cur.toFixed(2),len:S.len,
          hhA:+A.hh.toFixed(2),hhB:+B.hh.toFixed(2),
          supA:railHostSupported(A),supB:railHostSupported(B)};}"""



def amp(v):
    return (max(v) - min(v)) if v else 0.0


def main():
    with Suite(viewport=(1500, 1000), html=HTML) as s:
        pg = s.page
        G = 800
        OKN = [0]
        _chk = s.chk

        def chk(name, cond, info=""):
            if cond:
                OKN[0] += 1
            _chk(name, cond, info)

        s.chk = chk

        def boot(cfg, settle=1200):
            pg.goto(s.url)
            pg.wait_for_timeout(700)
            st = pg.evaluate(SETUP, cfg)
            if st.get("err"):
                print("  !! 夹具失败 %s" % st)
                return None
            t_prev = pg.evaluate(ALIVE)["t"]
            for _ in range(30):
                pg.wait_for_timeout(100)
                t_now = pg.evaluate(ALIVE)["t"]
                if t_prev is not None and t_now is not None and t_now > t_prev:
                    break
                t_prev = t_now
            pg.wait_for_timeout(settle)
            return st

        def drag(vx, vy, ms=700, probe=False):
            # probe=True ⇒ **在 mouse.up() 之前**回读一次运动学量并返回。
            # 必须如此：松手后 k=50 的弹簧会在 500ms 内把拉伸位猛拉回去，
            # 「能拖多远」只有拖拽峰值才有意义（A2 曾因此假红 Δx=17.4px）。
            x0, y0 = pg.evaluate(GRAB)
            steps = max(6, min(30, int(ms / 16)))
            pg.mouse.move(x0, y0)
            pg.wait_for_timeout(80)
            pg.mouse.down()
            pg.wait_for_timeout(60)
            for i in range(1, steps + 1):
                t = i / steps
                pg.mouse.move(x0 + vx * t, y0 + vy * t)
                pg.wait_for_timeout(max(1, int(ms / steps)))
            pg.wait_for_timeout(120)
            peak = pg.evaluate(KINEM) if probe else None
            pg.mouse.up()
            pg.wait_for_timeout(500)
            return peak

        pg.goto(s.url)                      # ★必须先导航：Suite 只开页不导航，
        pg.wait_for_timeout(800)            #   在 about:blank 上体检会一路报「无能力」（踩过一次）
        cap = pg.evaluate("()=>({sup:typeof railHostSupported==='function',"
                          "ax:typeof dragAxisLock!=='undefined'&&dragAxisLock._r94===true,"
                          "r95:(typeof springRailRelaxed==='function')&&springRailRelaxed._r95===true})")
        has = cap["sup"] and cap["ax"]
        r95 = cap["r95"]
        print("[能力体检] railHostSupported=%s dragAxisLock._r94=%s springRailRelaxed._r95=%s"
              % (cap["sup"], cap["ax"], cap["r95"]))
        if not has:
            print("!! 本基线还没有 R94 能力（旧版）—— A/B 组 SKIP，只跑 C/D 与回归")
        if not cap["r95"]:
            print("!! 本基线还没有 R95（放松法向刚性）—— B7~B11 / D 组的竖直臂仍跑，新判据大声 SKIP")

        # ============================================================ A 拖拽轴向约束
        print("\n组 A ① 拖拽轴向约束（被**真固定**端拴住时只能沿弹簧方向拖；压地不算，见 A4）")
        R = G - 45 - 53
        st = boot({"kind": "h", "X0": 420, "R": R, "aFix": True, "dragB": True})
        if st and has:
            s.chk("A0 夹具自证：两端都吸附 + 一端 static（导轨钉死）",
                  st["a0"] and st["a1"] and st["A"]["static"], "anc0=%s anc1=%s staticA=%s"
                  % (st["a0"], st["a1"], st["A"]["static"]))
            k0 = pg.evaluate(KINEM)
            k1 = drag(0, -200, probe=True)                  # 垂直（法向）拖 200px（取拖拽峰值）
            s.chk("A1 垂直拖 200px 拖不动（法向位移 < 6px）",
                  abs(k1["by"] - k0["by"]) < 6,
                  "Δy=%.2fpx（峰值；旧版会跟随指针）" % (k1["by"] - k0["by"]))
            k2 = pg.evaluate(KINEM)
            k3 = drag(200, 0, probe=True)                   # 沿轴拖 200px（取拖拽峰值）
            s.chk("A2 沿轴拖 200px 拖得动（轴向位移 > 60px）且法向仍不动",
                  (k3["bx"] - k2["bx"]) > 60 and abs(k3["by"] - k2["by"]) < 6,
                  "Δx=%.1fpx Δy=%.2fpx cur %.0f→%.0f（松手前峰值）"
                  % (k3["bx"] - k2["bx"], k3["by"] - k2["by"], k2["cur"], k3["cur"]))
            k4 = pg.evaluate(KINEM)
            s.chk("A5 松手后法向速度 ≈ 0（不把丢掉的法向分量抛出去）",
                  abs(k4["bvy"]) < 30, "vy=%.1fpx/s" % k4["bvy"])
        elif not has:
            s.skip("A1/A2/A5 拖拽轴向约束", "本基线无 dragAxisLock._r94")

        # A3 对照：两端自由 ⇒ 垂直拖必须拖得动
        pg.goto(s.url)
        pg.wait_for_timeout(600)
        st3 = pg.evaluate(SETUP, {"kind": "h", "X0": 420, "R": 300, "grav": 0.0, "dragB": True})
        if st3 and not st3.get("err"):
            pg.wait_for_timeout(600)
            a = pg.evaluate(KINEM)
            b = drag(0, -200, probe=True)
            s.chk("A3 对照：两端自由（无刚性参考）垂直拖 200px 仍拖得动（>120px）",
                  (b["by"] - a["by"]) < -120,
                  "Δy=%.1fpx（峰值；旧契约 pointer owns the pose 保留）" % (b["by"] - a["by"]))

        # A4 负对照：另一端只是**压地** ⇒ 轴锁不得触发（见文件头 A4 说明；R66 组3 的回归守卫）
        if has:
            st4 = boot({"kind": "h", "X0": 420, "R": R, "dragB": True}, settle=1500)
            if st4:
                s.chk("A4a 自证：压地端确实被判为「被支撑」（railHostSupported === true）",
                      st4["supA"] is True, "supA=%s supB=%s" % (st4["supA"], st4["supB"]))
                a = pg.evaluate(KINEM)
                x0, y0 = pg.evaluate(GRAB)
                pg.mouse.move(x0, y0)
                pg.wait_for_timeout(80)
                pg.mouse.down()
                pg.wait_for_timeout(60)
                gax = pg.evaluate(GST)["axis"]
                for i in range(1, 13):
                    pg.mouse.move(x0, y0 - 200 * i / 12)
                    pg.wait_for_timeout(58)
                pk = pg.evaluate(KINEM)
                pg.mouse.up()
                pg.wait_for_timeout(300)
                s.chk("A4 负对照：另一端只是「压地」而非「固定」⇒ 轴锁不触发且垂直拖得动（>120px）",
                      gax is None and (pk["by"] - a["by"]) < -120,
                      "grab.axis=%s Δy=%.1fpx（R65/R66 整体抬起必须保留）" % (gax, pk["by"] - a["by"]))
        else:
            s.skip("A4 压地不触发轴锁（负对照）", "本基线无 railHostSupported")

        # ============================================================ B 悬空物体必须落地
        # R95（用户：「那个悬空抖动还是没有解决，改一个东西吧，高中模式下，如果弹簧是水平的，
        #   则两端的连接点可以变动，保证两个物体与地面接触」）：
        #   旧两轮（R93 的每帧绝对对齐、R94 的钉参考）都在**竖直方向**上给宿主上了刚性 —— 而水平
        #   导轨的法向**就是重力方向**，把宿主搬到导轨上等于用一根无形竖杆把物体吊在半空。
        #   结果就是本组 F1 夹具实测到的：A 落地、**B 停在离地 92px 的半空**，且 B 每帧被搬
        #   1.26px（改正量与接触/重力逐帧互抵 ⇒ 永不收敛）= 用户看到的「悬空 + 抖动」。
        #   R95 把这条刚性收窄到「竖直导轨 / 大学模式」，高中 + 水平改为**只搬导轨**（导轨跟随
        #   两端锚点的平均高度）、宿主一律不动 ⇒ 两个物体各自落地，连接点沿宿主侧面滑动。
        print("\n组 B ② 悬空端必须落回地面、不再每帧被搬（R95：高中 + 水平导轨 ⇒ 放松法向刚性）")
        restY = G - 45                                    # 方块 90x90 的地面静止位（夹具 hA=hB=45）
        if has:
            # F1：**两端都悬空**（= 用户「两个物体高度不一致，导致一个物体悬空」的等价夹具）。
            #   settle=0 + recNow：拉锯发生在夹具刚建好的最初几帧，等 SETUP 返回再单独发 RECON
            #   会随负载错过瞬态（见 SETUP 里 recNow 的注释）。
            stb = boot({"kind": "h", "X0": 420, "R": 460, "recNow": True}, settle=0)
            if stb:
                s.chk("B0 自证：起态两端都**纯悬空**（supA=supB=False，不靠钉参考路径）+ 弹簧水平",
                      stb["supA"] is False and stb["supB"] is False and abs(stb["th"]) < 1e-3,
                      "supA=%s supB=%s th=%.3f°" % (stb["supA"], stb["supB"], stb["th"]))
                pg.wait_for_timeout(5000)
                tr = pg.evaluate(REGOFF)["d"]
                fin = pg.evaluate(STEND)
                if tr:
                    n = len(tr)
                    k2 = 2 * n // 3
                    ya = [r[1] for r in tr]
                    yb = [r[3] for r in tr]
                    mvA = [abs(r[8]) for r in tr]
                    mvB = [abs(r[10]) for r in tr]
                    o0 = [abs(r[5] or 0) for r in tr]
                    o1 = [abs(r[6] or 0) for r in tr]

                    def tmean(v):
                        return sum(v[k2:]) / max(1, n - k2)

                    def tdstep(v):
                        return sum(abs(v[i] - v[i - 1]) for i in range(k2 + 1, n)) / max(1, n - k2 - 1)

                    if r95:
                        s.chk("B1 两端都落到地面（末段 y 都 ≈ %d±5px；旧基线 B 停在 662.7 = 离地 92px）"
                              % restY,
                              abs(ya[-1] - restY) < 5 and abs(yb[-1] - restY) < 5,
                              "A.y=%.1f B.y=%.1f（旧基线 B 恒在 662.7）" % (ya[-1], yb[-1]))
                        s.chk("B2 不再每帧被搬（末段均值 < 0.05px/帧；旧基线 B 是 1.26px/帧、永不收敛）",
                              tmean(mvA) < 0.05 and tmean(mvB) < 0.05,
                              "A %.4f ｜ B %.4f px/帧（旧基线 B 1.2625）" % (tmean(mvA), tmean(mvB)))
                        s.chk("B3 放松有界：两端连接点仍贴在各自宿主侧面（|o| ≤ 宿主半高）",
                              max(o0[k2:]) <= fin["hhA"] + 1 and max(o1[k2:]) <= fin["hhB"] + 1,
                              "|o0|≤%.2f(宿主半高 %.1f) |o1|≤%.2f(宿主半高 %.1f)"
                              % (max(o0[k2:]), fin["hhA"], max(o1[k2:]), fin["hhB"]))
                        s.chk("B4 稳位连接点不再滑动（末段 |Δo|/帧 < 0.05 —— R93 契约在稳位上恢复）",
                              tdstep(o0) < 0.05 and tdstep(o1) < 0.05,
                              "Δo0=%.4f Δo1=%.4f px/帧" % (tdstep(o0), tdstep(o1)))
                        s.chk("B5 弹簧恒水平（末段 th ≈ 0，高中规则⑥「没有斜弹簧」）",
                              abs(fin["th"]) < 0.5, "th=%.3f°（导轨 uy=%.6f）" % (fin["th"], fin["uy"]))
                    else:
                        s.skip("B1~B5 R95 放松法向刚性（悬空端必须落地）", "本基线无 springRailRelaxed")
                else:
                    s.chk("B1~B5", False, "无样本")
            else:
                s.chk("B0 夹具", False, "boot 失败")
        else:
            s.skip("B0~B5 悬空端落地", "本基线无 railHostSupported")

        # F2：用户原话的直接夹具（一端压地 + 一端悬空，高差 106px）
        if has:
            st2 = boot({"kind": "h", "X0": 420, "R": R, "recNow": True}, settle=0)
            if st2:
                s.chk("B6 自证：夹具里 A 被支撑、B 悬空（质心高差 %.0fpx）"
                      % (st2["A"]["y"] - st2["B"]["y"]),
                      st2["supA"] is True and st2["supB"] is False,
                      "supA=%s supB=%s" % (st2["supA"], st2["supB"]))
                pg.wait_for_timeout(5000)
                tr2 = pg.evaluate(REGOFF)["d"]
                if tr2:
                    n2 = len(tr2)
                    k22 = 2 * n2 // 3
                    yb2 = [r[3] for r in tr2]
                    mvB2 = [abs(r[10]) for r in tr2]
                    penA = [r[11] for r in tr2]
                    pen_mean = sum(penA[k22:]) / max(1, n2 - k22)
                    if r95:
                        s.chk("B7 悬空端 B 落回地面（末段 y ≈ %d±5px；旧基线恒在 662.7）" % restY,
                              abs(yb2[-1] - restY) < 5, "B.y=%.1f" % yb2[-1])
                        s.chk("B8 压地端 A 的净空不被吃掉（末段平均净空 < -1.5px ⇒ 没被按进地面）",
                              pen_mean < -1.5,
                              "平均净空=%.2fpx（旧基线同样 -2.30 ⇒ 这条不是 R95 的判别力，是穿模守卫）"
                              % pen_mean)
                    else:
                        s.skip("B7~B8 R95 悬空端落地", "本基线无 springRailRelaxed")
                else:
                    s.chk("B7~B8", False, "无样本")
            else:
                s.chk("B6 夹具", False, "boot 失败")

        # F3：**竖直导轨**必须原样走旧路径（R95 的适用面只到水平导轨）——
        #   竖直导轨的法向是水平向，与重力正交，不存在「吊在半空」的病；这条守住收窄边界。
        #   ★R104-7 后本夹具必须 damp0（隔离阻尼）：高中默认 ζ=0.71 会把「自由振荡」这一读数
        #     本身吃掉，量的就变成阻尼而不是导轨了（详见 SETUP 里 damp0 的注释）。
        if has:
            stv = boot({"kind": "v", "X0": 640, "Y0": 505, "Ay": G - 46, "damp0": True,
                        "ks": 100},   # ★R119：钉回 B9 的标定工作点（详见 SETUP 里 cfg.ks）
                       settle=600)
            if stv:
                pg.evaluate(RECON)
                pg.wait_for_timeout(4000)
                trv = pg.evaluate(REGOFF)["d"]
                curv = [r[4] for r in trv] if trv else []
                if trv:
                    o0v = max(abs(r[5] or 0) for r in trv)
                    o1v = max(abs(r[6] or 0) for r in trv)
                    s.chk("B9 夹具自证：竖直导轨夹具已把阻尼隔离掉（S.damp==0）",
                          stv.get("damp") == 0, "S.damp=%s" % (stv.get("damp"),))
                    s.chk("B9 竖直导轨轴向仍自由：cur 振幅 > 50px（阻尼隔离后「只会沿弹簧方向"
                          "振动」保留；出厂 ζ=0.71 下同一夹具只有 8.4px —— 那是 R104-7 的阻尼，"
                          "不是导轨被冻结）",
                          amp(curv) > 50, "cur %.1f~%.1f（振幅 %.1fpx）"
                          % (min(curv), max(curv), amp(curv)))
                    s.chk("B10 竖直导轨仍走旧路径：|o| 全程 ≈ 0（R95 只放松水平导轨，适用面收窄）",
                          o0v < 0.5 and o1v < 0.5,
                          "|o0|≤%.4f |o1|≤%.4f px（若与 B1 一起变松 ⇒ 放松面开得太宽）" % (o0v, o1v))
                else:
                    s.chk("B9/B10", False, "无样本")
            else:
                s.chk("B9 夹具", False, "boot 失败")
        else:
            s.skip("B9~B10 竖直导轨回归", "本基线无 railHostSupported")

        # F4：**大学模式负对照**。R64/R65/R66 的语义（导轨钉在静止端、另一侧刚性跟随）全部活在
        #   「大学 + 手动固定方向」这条路径上，一字未改；这条断言就是证明「放松没有渗过去」。
        #   如果哪天有人把 R95 的开关放宽到 `PHYS_MODE==='high'` 之外，这里会红。
        #   ★夹具必须 level：R=710 ⇒ A.y=755（贴地、锚点=顶边 710）、B.y=665（悬空、锚点=底边 710），
        #     导轨严格水平（uy=0）、两端锚点都精确落在导轨上。
        #   判别力看 |o|：钉住的旧路径 |o|≈0（悬空端被焊在导轨上）；若被放松，导轨会移到两端平均
        #     高度（752.7）⇒ 两个锚点各偏 45px ⇒ |o| 立刻变 45。
        st4 = boot({"kind": "h", "X0": 420, "R": 710, "level": True, "mode": "uni",
                    "lock": True, "recNow": True}, settle=600)
        if st4:
            pg.wait_for_timeout(3000)
            tr4 = pg.evaluate(REGOFF)["d"]
            fin4 = pg.evaluate(STEND)
            by0 = st4["B"]["y"]
            if tr4:
                mvB4 = [abs(r[10]) for r in tr4]
                o4 = max(max(abs(r[5] or 0), abs(r[6] or 0)) for r in tr4)
                n4 = len(mvB4)
                k42 = 2 * n4 // 3
                mv4 = sum(mvB4[k42:]) / max(1, n4 - k42)
                s.chk("B11 大学模式负对照：悬空端仍被导轨持有（y 位移 < 20px、|o| ≈ 0 ⇒ 放松没渗过去）",
                      abs(fin4["by"] - by0) < 20 and o4 < 0.5,
                      "ΔB.y=%.1fpx |o|峰值=%.4f（放松的话是 45）｜ 末段每帧=%.4f（观测：该路径自身的"
                      "接触噪声驱动，旧基线同为 1.17）" % (fin4["by"] - by0, o4, mv4))
            else:
                s.chk("B11", False, "无样本")
        else:
            s.chk("B11 夹具", False, "boot 失败")

        # ============================================================ C 高中③
        print("\n组 C ③ 高中模式：弹簧力作用在重心、不产生力矩")
        pg.goto(s.url)
        pg.wait_for_timeout(600)
        pg.evaluate(SETUP, {"kind": "h", "X0": 420, "R": 300, "grav": 0.0})
        rH = pg.evaluate(TORQUE, "high")
        # ★2026-09-30（R131-63）：C3 的大学臂**必须先切模式、放一帧、再量**（见文件头 ⚠★）。
        #   原来在同一个 evaluate 里改 PHYS_MODE 后立刻施力 ⇒ 读到上一帧按 high 算出来的
        #   粘滞 `_lockRot=true` ⇒ 力矩被误关 ⇒ Δω=0 假红（_diag_r193.py 三臂实测定位）。
        pg.evaluate("(m)=>{PHYS_MODE=m;return PHYS_MODE;}", "uni")
        pg.wait_for_timeout(400)          # 让 springSyncLocks/rodSyncLocks 按 uni 重算派生标志
        rU = pg.evaluate(TORQUE_UNI)
        if rH.get("err") or rU.get("err"):
            s.chk("C 组夹具", False, str(rH))
        else:
            s.chk("C1 高中：偏心施力 Δω === 0（弹簧不算力矩）",
                  rH["w"] == 0, "Δω=%s（作用点在质心右侧 30px）" % rH["w"])
            s.chk("C2 高中：质心速度增量 = f/m·dt（力全量作用在重心，与作用点无关）",
                  abs(rH["dv"] - rH["exp"]) < 0.5,
                  "Δv=%.3fpx/s 期望=%.3fpx/s（m=%.2f）" % (rH["dv"], rH["exp"], rH["m"]))
            # ★2026-09-30（R131-63）：切模式后放帧再量（原实现在同一 evaluate 里改模式立刻施力，
            #   读到上一帧按 high 算出的粘滞 _lockRot ⇒ 假红；定位证据 = _diag_r193.py 三臂）。
            s.chk("C3 对照：大学同一偏心施力 Δω ≠ 0（力矩通道确实存在于大学）",
                  rU["w"] != 0,
                  "Δω=%s（调用时 _lockRot=%s phys=%s）dbg=%s"
                  % (rU["w"], rU.get("lockRot"), rU.get("phys"), rU.get("dbg")))

        # ============================================================ D R93/R65 旧路径回归
        # ★R95 之后这两条**必须改到竖直导轨上**：它们原来钉的是「两自由体 + **水平**导轨 ⇒
        #   法向速度取平均 / 连接点不滑动」——那正是 R95 有意放松掉的契约（水平导轨的法向 =
        #   重力方向，取平均会把下落速度摊给另一个物体）。旧路径本身（竖直导轨、大学模式）
        #   一字未改，所以判据换个夹具就仍然有判别力；水平那一侧的新契约由组 B 接手。
        print("\n组 D 回归保护：R93 法向取平均 / 连接点不滑动（竖直导轨，避开 R95 的适用面）")
        pg.goto(s.url)
        pg.wait_for_timeout(600)
        std = pg.evaluate(SETUP, {"kind": "v", "X0": 640, "Y0": 505, "Ay": G - 46, "grav": 0.0})
        if std and not std.get("err"):
            pg.wait_for_timeout(800)
            pg.evaluate(KICKNX)                          # 竖直导轨 ⇒ 法向是水平方向
            pg.wait_for_timeout(60)                      # 一帧左右
            nv = pg.evaluate(NEXTNX)
            s.chk("D1 两自由体（竖直导轨）：给 A 打 200px/s 法向（水平）初速 ⇒ A、B 都 ≈ 100px/s",
                  abs(nv["va"] - 100) < 25 and abs(nv["vb"] - 100) < 25,
                  "va=%.1f vb=%.1f px/s" % (nv["va"], nv["vb"]))
            pg.evaluate(RECON)
            pg.wait_for_timeout(2000)
            tr = pg.evaluate(REGOFF)["d"]
            o = [max(abs(r[5] or 0), abs(r[6] or 0)) for r in tr] if tr else []
            s.chk("D2 同夹具：|o| 峰值 < 1px（R93 契约：连接点不滑动）",
                  bool(o) and max(o) < 1.0, "|o| 峰值=%.4fpx" % (max(o) if o else -1))

        print("\n[页内错误] %s" % (s.pageerrors or "无"))
        sk = s.skip_report()
        print("\n通过 %d 条，失败 %s，跳过 %s" % (OKN[0], s.failed or "无", sk))
    print("R94_ALL_OK:", not s.failed)
    print("=" * 122)


if __name__ == "__main__":
    main()

