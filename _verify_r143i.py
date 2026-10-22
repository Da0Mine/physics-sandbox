# -*- coding: utf-8 -*-
"""R143-i 验收：① 存档列表**拖动柄重排**（丝滑补位）；② 「覆盖」按钮**先弹确认**再落地。

用户逐字（2026-10-15）：
> 「在那个存档列表增加一个拖动按钮，可以拖动改变其排列顺序的，采取丝滑补位的动画」
> 「还有那个覆盖按钮，点击后要有一个弹窗，确认用户是否要覆盖此存档」

两条需求各自最容易做成「看着有、其实没牙」的形态，所以判据都钉**中间态**而不只钉末态：

A 组（拖动重排）
  A1 每行的**第一个子元素**就是拖动柄（不是只「存在一个柄」——柄跑到行尾也能过这种弱判据）
  A2 拖动**进行中**：被拖那行跟指针（`translateY(dy)`）、被跨过那行**已经让位**
     （`translateY(-step)`），**且此时 `SCN` 顺序一个字都没动**
     ★★这一条是「跟手 / 提交」分离的**唯一证据**：如果实现成「每帧重排 + 重渲染」，
        A2 的「顺序未动」会在拖动中断言失败（DOM 已被重建、`translateY` 也读不到）。
  A3 松手后 `SCN` 顺序真的换了，且**落盘**（`readStore()` 读回来的顺序一致）
  A4 拖出去再**拖回原位**松手 ⇒ 顺序不变（`to===idx` 早退，不写盘）
  A5 松手后没有残留：无 `transform`、无 `.scnmoving`、`.scnit` 行数 == `SCN` 长度

B 组（覆盖确认）
  B1 点「覆盖」⇒ 弹窗出现，**且这一下没有落地**（`sig` 未变）—— 这是「先弹确认」的本体
  B2 点「取消」⇒ 弹窗关，`sig` 仍未变
  B3 点 ✕ ⇒ 同上（另一个取消出口）
  B4 点「确定覆盖」⇒ 弹窗关，`sig` **变成当前帧**、名字与 id **不变**（延续命名）、落盘同步
  B5 弹窗开着点遮罩 ⇒ **只收弹窗、不收存档面板**（否则用户想反悔一下连面板一起没了）

前置：A/B 组共用的三条存档用 `__scn.save` 现造（每次 `unshift` ⇒ 列表顺序 = 丙,乙,甲）。

★★两条测量纪律（都是本脚本第一版踩过的假绿/假红，别退回去）：
  ① `Suite(html=HTML)` 必须显式传 —— 默认是 "index.html"，漏传的话**负对照跑的还是产品本体**
     ⇒ 全绿假象。
  ② 本脚本**绝不许抛异常**（项目纪律）。改前基线没有「拖动柄」和确认弹窗，任何
     `null.click()` 都会把探针打断、后面的组全跑不到 ⇒ 每个可能缺失的元素都带守卫，
     缺了就**如实计 FAIL**（不是 SKIP —— 那是「这一版真的没有这个能力」）。
  ③ B4 要断言「覆盖后的 sig == 当前帧 sig」。世界只要还在动（哪怕只是落体），两次读数之间
     帧就变了 ⇒ 这个等式永远量不准（第一版就是这么假红的：661… vs 662…）。所以 B 组前置
     把 `TIME_SCALE` 冻结，并且新加的方块设成 static。

末行：`R143I_ALL_OK: True/False`
"""
import io
import json
import os
import sys
import time as _time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# E 组夹具：按录屏 init 逐字重建 + **在 render() 那一刻**采样（用户看到的就是那一帧）
RPLAY_FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  PHYS_MODE='uni';
  function rect(cx,cy,hw,hh){
    return mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                      {shape:'poly',closed:true});
  }
  function circ(cx,cy,R,n){
    var a=[];n=n||32;
    for(var i=0;i<n;i++){var t=i*2*Math.PI/n;a.push([cx+R*Math.cos(t),cy+R*Math.sin(t)]);}
    return mkBoundary(a,{shape:'circle',closed:true});
  }
  var WALL=rect(707,263.5,130,9);
  if(!WALL)return {err:'wall'};
  WALL.th=Math.PI;try{Matter.Body.setAngle(WALL.mb,Math.PI);}catch(e){}
  WALL.fixed=true;try{Matter.Body.setStatic(WALL.mb,true);}catch(e){}
  var GND=rect(620.75,436.5,128.25,9);
  if(GND){GND.fixed=true;try{Matter.Body.setStatic(GND.mb,true);}catch(e){}}
  var BALL=circ(587.01,390.76,32.25,32);
  if(!BALL)return {err:'ball'};
  BALL.wshape='circle';BALL.rad=32.25;
  var T=makeRod(647.01,331.63,0,0);
  if(!T)return {err:'rod'};
  T.len=170;
  try{Matter.Body.setAngle(T.mb,-0.7782);}catch(e){}
  T.th=-0.7782;
  /* ★anc 偏移逐字照抄录屏：`ox:[0,0]` / `oy:[-9,0]` ⇒ anc[0].oy=−9、anc[1].oy=0 */
  T.anc[0]={B:WALL,ox:0,oy:-9,_noRot:false};
  T.anc[1]={B:BALL,ox:0,oy:0,_noRot:false};
  if(typeof rodSyncAnchors==='function')rodSyncAnchors(T,1/240);
  if(typeof refreshAllPairs==='function')refreshAllPairs();

  window.__SMP=[];
  function endW(I,i){          /* 与产品 rodEndWorld 同款：s=(i?-1:1) */
    var hl=(I.len||170)/2,c=Math.cos(I.th||0),s=Math.sin(I.th||0),sg=(i?-1:1);
    return {x:I.x+c*hl*sg,y:I.y+s*hl*sg};
  }
  function record(){
    try{
      var sep=[];
      for(var i=0;i<2;i++){
        var a=T.anc[i];
        if(!a||!a.B){sep.push(-1);continue;}
        var e=endW(T,i),p=springAnchoredWorld(T,i);
        sep.push((e&&p)?+Math.hypot(e.x-p.x,e.y-p.y).toFixed(3):-1);
      }
      window.__SMP.push({sep:sep,who:((window.grab&&grab.obj===BALL)?'BALL'
                                     :((window.grab&&grab.obj===T)?'ROD':'other'))});
    }catch(e){}
  }
  if(typeof render==='function'){
    var _or=render;
    window.render=function(){record();return _or();};
  }else{
    (function loop(){record();requestAnimationFrame(loop);})();
  }
  return {ok:true,len:T.len};
}"""

# 只读观测面：全部从 DOM / 存档数组现读，不复制产品的内部算法（尺子不能照抄产品口径）
READ = r"""()=>{
  window.__T={
    ids:function(){return SCN.map(function(x){return x.id;});},
    names:function(){return SCN.map(function(x){return x.name;});},
    sigs:function(){return SCN.map(function(x){return x.sig;});},
    store:function(){return scnReadStore().map(function(x){return x.id;});},
    storeSigs:function(){return scnReadStore().map(function(x){return x.sig;});},
    curSig:function(){return scnSig(scnFrame());},
    rows:function(){
      var a=[].slice.call(document.querySelectorAll('#scnlist .scnit'));
      return a.map(function(r){
        var b=r.getBoundingClientRect();
        return {id:r.getAttribute('data-id'),
                c0:(r.children[0]?(r.children[0].className||''):''),
                t0:(r.children[0]?r.children[0].tagName:''),
                t1:(r.children[1]?r.children[1].tagName:''),
                tf:(r.style.transform||''),
                cls:(r.className||''),
                h:b.height,top:b.top};
      });
    },
    handle:function(i){
      var a=[].slice.call(document.querySelectorAll('#scnlist .scnit'));
      if(!a[i])return null;
      var b=a[i].querySelector('.scndrag');if(!b)return null;
      var r=b.getBoundingClientRect();
      if(!r.height&&!r.width)return null;
      return {x:r.left+r.width/2,y:r.top+r.height/2};
    },
    clickRole:function(i,role){
      var a=[].slice.call(document.querySelectorAll('#scnlist .scnit'));
      if(!a[i])return false;
      var b=a[i].querySelector('[data-role="'+role+'"]');
      if(!b)return false;
      b.click();return true;
    },
    clickId:function(id){
      var b=document.getElementById(id);
      if(!b)return false;
      b.click();return true;
    },
    cfmOn:function(){var x=document.getElementById('scncfm');return !!(x&&x.classList.contains('on'));},
    cfmText:function(){var x=document.getElementById('scncfmbody');return x?x.textContent:'';},
    boxOn:function(){var x=document.getElementById('scnbox');return !!(x&&x.classList.contains('on'));},
    topAt:function(x,y){var e=document.elementFromPoint(x,y);return e?(e.id||e.className||e.tagName):'';},
    addBox:function(ox){
      var b=mkBoundary([[900+ox,150],[950+ox,150],[950+ox,210],[900+ox,210]],
                       {shape:'poly',closed:true});
      /* ★必须**静止**：不加这句它会自由下落 ⇒ 每帧的 `scnFrame()` 都不一样
         ⇒ B4 的「覆盖后的 sig == 当前帧 sig」永远量不准。 */
      if(b){b.fixed=true;try{if(b.mb)Matter.Body.setStatic(b.mb,true);}catch(e){}}
      if(typeof refreshAllPairs==='function')refreshAllPairs();
      return (scnFrame().bs||[]).length;
    }
  };
  return true;
}"""


def tf_of(row):
    """`translateY(24.2px)` -> 24.2；读不出返回 None（不抛）。"""
    t = row.get("tf") or ""
    if "translateY" not in t:
        return None
    try:
        return float(t.split("(")[1].split("px")[0])
    except Exception:
        return None


# ================= F 组夹具：存档「对象级状态」完整性 =================
# 三个夹具串成一条链：SCNFIX（造场景→存→读→取快照）→ SCNPUSH（把锚定宿主垂直推 60px）
# → SCNMEAS（量端点偏离导轨多少）。★中间**不 reload**，`window.__R` 才活着。
SCNFIX = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof freeL!=='undefined'&&freeL)freeL.length=0;
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=1;GRAV=2600;
  PHYS_MODE='uni';      /* 生产默认；`high` 那批分支在 'uni' 下是不可达死路径（见源码注释） */

  function rect(cx,cy,hw,hh){
    return mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                      {shape:'poly',closed:true});
  }
  var HA=rect(540,300,40,30),HB=rect(1000,300,40,30);
  var S1=makeSpring(600,300,940,300);     /* 手动方向锁（右键菜单那条路：**无** auto） */
  var S2=makeSpring(760,560,900,560);     /* 自动方向锁（高中模式 makeSpring 的产物：带 auto） */
  var RD=makeRod(1150,300,0,0);
  if(!HA||!HB||!S1||!S2||!RD)return {ok:false,err:'build'};
  HA._nm='HOST-A';HB._nm='HOST-B';S1._nm='SPR-1';S2._nm='SPR-2';RD._nm='ROD-1';
  HA.fixed=true;HB.fixed=true;
  try{Matter.Body.setStatic(HA.mb,true);Matter.Body.setStatic(HB.mb,true);}catch(e){}
  /* 用户动作：右键弹簧 → 固定方向（把此刻的中点与方向冻结成导轨） */
  S1.dirLock={mx:770,my:300,ux:1,uy:0};
  /* ★★**两端都要锚**：单端锚定会落进 `springRailFollow` 的「导轨整体跟随锚端」分支，
     那一支**有没有 dirLock 都会让端点跟着宿主跑** ⇒ 下面的行为判据会假绿（实测踩过）。 */
  S1.anc[0]={B:HA};S1.anc[1]={B:HB};
  try{springAnchorOffset(S1,0);springAnchorOffset(S1,1);}catch(e){}
  try{refreshSpringGeom(S1);}catch(e){}
  /* 自动锁：照 `makeSpring` 高中模式那一支写（导轨沿弹簧自己的轴） */
  var d=Math.hypot(S2.e1.x-S2.e0.x,S2.e1.y-S2.e0.y)||1;
  S2.dirLock={mx:S2.x,my:S2.y,ux:(S2.e1.x-S2.e0.x)/d,uy:(S2.e1.y-S2.e0.y)/d,auto:true};
  try{refreshSpringGeom(S2);}catch(e){}
  RD._rodAngleLock=true;                  /* 用户动作：右键杆 → 固定角度 */
  /* ★负对照：瞬态交互态**存前显式置成非默认值**（`wedit` 的默认是"键根本不存在"，
     置 `false` 是量不出东西的），读回必须是"没有这个键 / 假值"。 */
  HA.wedit=true;HA.editLock=true;
  if(typeof refreshAllPairs==='function')refreshAllPairs();

  /* ★★`snap()` **必须按 `_nm` 现查活体**，绝不能闭包捕获建体时的变量！
     踩过（本脚本第一版就是这么假绿的）：`scnLoadScene` 是「清场 + 重建」，
     建体时的 `HA/S1/...` 引用在加载后**依然指向那批已死的旧对象**（值原样保留）
     ⇒ D1 与 D2 比的是同一个对象 ⇒ F2~F5 全部恒真、零信息量。 */
  function find(nm){
    for(var i=0;i<bodies.length;i++){var B=bodies[i];if(B&&B._nm===nm)return B;}
    return null;
  }
  function snap(){
    var h=find('HOST-A'),S_a=find('SPR-1'),S_b=find('SPR-2'),Rd=find('ROD-1');
    return {
      found:!!(h&&S_a&&S_b&&Rd),
      s1:{has:!!(S_a&&S_a.dirLock),
          mx:(S_a&&S_a.dirLock)?+S_a.dirLock.mx.toFixed(4):null,
          my:(S_a&&S_a.dirLock)?+S_a.dirLock.my.toFixed(4):null,
          ux:(S_a&&S_a.dirLock)?+S_a.dirLock.ux.toFixed(6):null,
          uy:(S_a&&S_a.dirLock)?+S_a.dirLock.uy.toFixed(6):null,
          auto:(S_a&&S_a.dirLock&&S_a.dirLock.auto)?1:0},
      s2:{has:!!(S_b&&S_b.dirLock),
          auto:(S_b&&S_b.dirLock&&S_b.dirLock.auto)?1:0,
          ux:(S_b&&S_b.dirLock)?+S_b.dirLock.ux.toFixed(6):null},
      rod:Rd?!!Rd._rodAngleLock:null,
      weditV:h?(h.wedit?1:0):-1,editLockV:h?(h.editLock?1:0):-1
    };
  }
  var D1=snap();
  /* ---- 往返：★整段在同一个 evaluate 里 ⇒ 中间**零帧物理**，
          差异只可能来自「存档漏了 / 还原漏了」 ---- */
  try{localStorage.removeItem(window.__scn.key);}catch(e){}
  SCN=[];window.openScenes();
  window.__scn.save('F');
  window.openScenes();
  var lst=window.__scn.list();
  var id=(lst&&lst.length)?lst[0].id:null;
  var r=id?window.__scn.loadScene(id):null;
  var D2=snap();
  return {ok:true,loadOk:!!(r&&r.ok),D1:D1,D2:D2};
}"""

SCNPUSH = r"""()=>{
  var HA=null,S1=null;
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(B&&B._nm==='HOST-A')HA=B;
    if(B&&B._nm==='SPR-1')S1=B;
  }
  if(!HA||!S1)return {ok:false};
  /* ★**没有 dirLock 也要照推、照样记基准** —— 负对照要读到的正是「丢了导轨之后弹簧被拽斜多少」。
     参考方向：有导轨就用导轨，没有就用弹簧**自己的轴**（两者在有导轨时本来就重合）。 */
  var ux,uy;
  if(S1.dirLock){ux=S1.dirLock.ux;uy=S1.dirLock.uy;}
  else{
    var dd=Math.hypot(S1.e1.x-S1.e0.x,S1.e1.y-S1.e0.y)||1;
    ux=(S1.e1.x-S1.e0.x)/dd;uy=(S1.e1.y-S1.e0.y)/dd;
  }
  /* 两端锚定时 `springRailFollow` 会微调 `Lk.my`（静止端钉导轨 / 各滑一半的公共区间夹取），
     所以基准要现取，不能用存前那个 300。 */
  window.__R={rail:S1.dirLock?{mx:S1.dirLock.mx,my:S1.dirLock.my,ux:ux,uy:uy}:null,
              ux:ux,uy:uy,y0:S1.e0.y,th0:S1.th};
  var nx=-uy,ny=ux;                           /* 法向：x 轴弹簧 ⇒ (0,1) = 往下 */
  HA.x+=nx*PUSH_PX;HA.y+=ny*PUSH_PX;
  try{if(HA.mb)Matter.Body.setPosition(HA.mb,{x:HA.x,y:HA.y});}catch(e){}
  return {ok:true,hasDL:!!S1.dirLock};
}"""

SCNMEAS = r"""()=>{
  var S1=null;
  for(var i=0;i<bodies.length;i++)if(bodies[i]&&bodies[i]._nm==='SPR-1')S1=bodies[i];
  var R=window.__R;
  if(!S1||!R)return {ok:false,hasDL:false};
  /* ★**没有 dirLock 也要照报 `th`** —— 负对照要读到的正是「丢了导轨之后弹簧被拽斜了多少」。
     探针因为缺东西就啥也不给，等于把最该量的那个数藏起来（本项目的探针纪律）。 */
  var out={ok:true,hasDL:!!S1.dirLock,pushed:PUSH_PX,th:+(S1.th||0).toFixed(5),
           e0y:+S1.e0.y.toFixed(2),y0:+R.y0.toFixed(2)};
  if(!S1.dirLock){ out.du=null;out.p0=-1;out.p1=-1;out.railMy=null; return out; }
  /* ① 方向不变：直接比导轨数据本身（与 `th` 是两条独立来源）。
     ★注意：两端锚定里有一端是**静止体**时，产品会把导轨**整体平移**跟着它走
     （`springRailFollow` 的 `pin=d` 分支，R94 语义「静止端：导轨钉在它身上」）
     ⇒ 所以「不许动」的是**方向 ux/uy**，`mx/my` 本来就该跟着固定端平移。 */
  out.du=S1.dirLock?+Math.hypot(S1.dirLock.ux-R.ux,S1.dirLock.uy-R.uy).toFixed(8):null;
  /* ② R93 不变量：端点相对**当前**导轨的垂直残余（拿旧导轨量会把这 60px 平移误判成"脱开"） */
  var L=S1.dirLock,nx=-L.uy,ny=L.ux;
  function perp(e){return Math.abs((e.x-L.mx)*nx+(e.y-L.my)*ny);}
  out.p0=+perp(S1.e0).toFixed(4);out.p1=+perp(S1.e1).toFixed(4);
  out.railMy=+L.my.toFixed(2);
  return out;
}"""

PUSH_PX = 60


# ================= G 组夹具：弹簧碰撞箱 vs 画出来的线圈 =================
# 用户逐字（第四批后半）：
#   「弹簧的虚空吸附还是没有解决，有一个原因就是，把物体靠近弹簧本身就靠近不了，隔着一段距离，
#     两者的碰撞箱就撞上了，松手就连上了，就导致了这种虚空吸附」
# 实测（`_diag_r143j_cap.py`）：
#   · 镜像薄板法向半厚 4.00px < 线圈墨迹半厚 9.20px ⇒ 它不背锅；
#   · 端帽旧值（宽 40、厚 10、以端点为心）⇒ 轴向**多探** 5px、横向**多宽** 10.8px，且**看不见**
#     ⇒ 物体在离线圈墨迹 7.3 / 13.1px 处就被挡停，而 `springTryAnchor` 的 `SPR_PAD=15` 仍命中
#     ⇒「隔空粘住」。
# 判据因此全部换成**墨迹口径**（用户看得见的那个量），其中 G4/G5 走 **canvas 像素**这条
# 独立来源 —— 不然就是「仪器照抄产品口径」（本项目明文禁止的假绿形态）。
GCAP = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof freeL!=='undefined'&&freeL)freeL.length=0;
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  GRAV=0;TIME_SCALE=1;PHYS_MODE='uni';        /* 关重力：把「接近」这件事孤立出来 */
  var S=makeSpring(600,300,800,300);          /* 两端都自由；自由端 e1 在 (800,300) */
  if(!S)return {ok:false,err:'no-spring'};
  var BOX=mkBoundary([[870,270],[930,270],[930,330],[870,330]],{shape:'poly',closed:true});
  if(!BOX)return {ok:false,err:'no-box'};
  window.__G={S:S,BOX:BOX};
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  try{springMirror(S);}catch(e){}
  /* 端帽阈值：每步把 `_capCmp` 归零 ⇒ 读到的是**纯几何**，不是上一帧的衰减残值 */
  window.__at=function(bx,by){
    S._capCmp=0;S._capEIdx=null;
    BOX.x=bx;BOX.y=by;BOX.vx=0;BOX.vy=0;
    try{Matter.Body.setPosition(BOX.mb,{x:bx,y:by});}catch(e){}
    try{Matter.Body.setVelocity(BOX.mb,{x:0,y:0});}catch(e){}
    try{springMirror(S);}catch(e){}
    return S._capCmp||0;
  };
  /* ★像素量尺①：区间内**墨迹**离弹簧轴线的最大垂距（不读任何弹簧常量） */
  window.__maxPerp=function(B,x0f,x1f,band){
    var th=B.th||0,nx=-Math.sin(th),ny=Math.cos(th);
    var ax=B.e0.x+(B.e1.x-B.e0.x)*x0f, ay=B.e0.y+(B.e1.y-B.e0.y)*x0f;
    var bx2=B.e0.x+(B.e1.x-B.e0.x)*x1f, by2=B.e0.y+(B.e1.y-B.e0.y)*x1f;
    var g=cvx.getImageData(0,0,cv.width,cv.height),W=cv.width,HH=cv.height;
    var x0=Math.max(0,Math.floor(Math.min(ax,bx2)-band)),x1=Math.min(W-1,Math.ceil(Math.max(ax,bx2)+band));
    var y0=Math.max(0,Math.floor(Math.min(ay,by2)-band)),y1=Math.min(HH-1,Math.ceil(Math.max(ay,by2)+band));
    var far=0,cnt=0;
    for(var y=y0;y<=y1;y++)for(var x=x0;x<=x1;x++){
      var o=(y*W+x)*4;
      if(g.data[o+3]<=40)continue;                                  /* canvas 是**透明底** */
      if((g.data[o]*0.299+g.data[o+1]*0.587+g.data[o+2]*0.114)>=170)continue;
      var rx=x-B.x,ry=y-B.y,pn=Math.abs(rx*nx+ry*ny);
      if(pn>far)far=pn; cnt++;
    }
    return {far:+far.toFixed(2),cnt:cnt};
  };
  /* ★像素量尺②：某条横线上**最长的白缝**（px）—— 直接就是用户看到的缝。
     ★为什么不是「找弹簧那段墨的最右端再减方块墨迹面」：修好之后两者只差 1px，
       在像素栅格里会**并成一段墨**，那么量法就会把弹簧那段漏掉、报出一个假的大缝
       （本组第一版就是这么假红的）。数白缝则天然对「并上了」这种情形给出 0。 */
  window.__maxWhiteRun=function(y,x0,x1){
    var g=cvx.getImageData(0,0,cv.width,cv.height),W=cv.width,HH=cv.height;
    var yy=Math.round(y);
    if(yy<0||yy>=HH)return -1;
    var best=0,cur=0;
    for(var x=Math.max(0,Math.round(x0));x<=Math.min(W-1,Math.round(x1));x++){
      var o=(yy*W+x)*4;
      var ink=(g.data[o+3]>40)&&((g.data[o]*0.299+g.data[o+1]*0.587+g.data[o+2]*0.114)<170);
      if(ink){ if(cur>best)best=cur; cur=0; } else cur++;
    }
    if(cur>best)best=cur;
    return best;
  };
  /* ★像素量尺③：某条横线上的**墨迹游程**（绝对 x），诊断用 */
  window.__runsX=function(y,x0,x1){
    var g=cvx.getImageData(0,0,cv.width,cv.height),W=cv.width,HH=cv.height;
    var yy=Math.round(y),out=[],cur=null;
    for(var x=Math.max(0,Math.round(x0));x<=Math.min(W-1,Math.round(x1));x++){
      if(yy<0||yy>=HH)break;
      var o=(yy*W+x)*4;
      var ink=(g.data[o+3]>40)&&((g.data[o]*0.299+g.data[o+1]*0.587+g.data[o+2]*0.114)<170);
      if(ink){ if(!cur)cur=[x,x]; else cur[1]=x; }
      else if(cur){ out.push(cur); cur=null; }
    }
    if(cur)out.push(cur);
    return out;
  };
  /* ★改前基线**没有** SPR_INK_HW / SPR_AMP / SPR_LINE —— 本组必须能在基线上跑完并**报红**，
     不能因为读不到就抛异常（抛异常 = 负对照拿不到读数，本项目的探针纪律）。用当时的字面值兜底。 */
  return {ok:true,hasMb:!!S.mb,
          SPR_CAP_W:SPR_CAP_W,SPR_CAP_T:SPR_CAP_T,
          SPR_INK_HW:(typeof SPR_INK_HW==='number')?SPR_INK_HW:(8+2.4/2),
          SPR_AMP:(typeof SPR_AMP==='number')?SPR_AMP:8,
          SPR_LINE:(typeof SPR_LINE==='number')?SPR_LINE:2.4,
          boxOut:+((BOX.mb.bounds.max.x-BOX.mb.bounds.min.x)/2-BOX.hw).toFixed(3),
          e1x:+S.e1.x.toFixed(2),e1y:+S.e1.y.toFixed(2),cur:+S.cur.toFixed(2)};
}"""

# ★★★R143-x：自由端「横向挡面」这个需求已被用户撤掉（`SPR_CAP_FREE_END=false`）。
#   ⇒ 旧的「二分找端帽阈值」失去意义（阈值恒为 null）。判据改成**行为判据**：
#   把方块摆到「旧挡面刚好会吃到」的距离（墨迹面离端点 6px），**放开物理** 0.5s，
#   它**不应该被推开** —— 这才直接对应用户看到的「隔着一段距离就推开」。
GCAP_PLACE = r"""()=>{
  var o=window.__G; if(!o) return {ok:false};
  var S=o.S,BOX=o.BOX;
  /* ★点位由实测地图定（`_diag_r143x_capzone.py`）：把方块**中心**放在自由端正**下方 40px**
     —— 那里与弹簧的镜像薄板/墨迹**完全没有接触**，却是旧端帽的"幻影推动区"
     （改前实测 +86.23px、改后 0.00px）。这才能把「隔空推开」与「真的撞到弹簧」分开。 */
  var tx=S.e1.x, ty=S.e1.y+40;
  window.__at(tx,ty);
  window.__G.face=tx-BOX.hw;
  window.__G.boxX0=BOX.x;
  window.__G.cap0=(S._capCmp||0);
  TIME_SCALE=1;                       /* 放开：此时只有"挡面"能推动它 */
  return {ok:true,cap0:window.__G.cap0,
          e1x:+S.e1.x.toFixed(2),e1y:+S.e1.y.toFixed(2)};
}"""

GCAP_MOVE = r"""()=>{
  var o=window.__G; if(!o) return {ok:false};
  return {ok:true,dx:+(o.BOX.x-window.__G.boxX0).toFixed(2),cap:(o.S._capCmp||0),
          gap:+(o.e1dummy||0)};
}"""

GCAP_FREEZE = r"""()=>{
  var o=window.__G; if(!o) return {ok:false};
  var S=o.S,BOX=o.BOX;
  TIME_SCALE=0;
  var tx=S.e1.x+BOX.hw+1.0;           /* 墨迹面离端点 1px：用户能贴到的位置 */
  window.__at(tx,S.e1.y);
  window.__G.face=tx-BOX.hw;
  TIME_SCALE=0;
  return {ok:true,face:window.__G.face};
}"""

GCAP_PIX = r"""()=>{
  var o=window.__G; if(!o) return {ok:false};
  var S=o.S;
  var mp=window.__maxPerp(S,0.25,0.75,40);          /* 线圈中段：墨迹离轴线的最大垂距 */
  var y=S.e1.y, e1=S.e1.x, face=window.__G.face;
  /* 缝的观察窗：从左端端点稍内侧（保证落在弹簧的墨里）到方块墨迹里面一点 */
  var x0=e1-3, x1=(face==null)?(e1+12):(face+3);
  var wr=window.__maxWhiteRun(y,x0,x1);
  return {ok:true,coilMaxPerp:mp.far,coilPix:mp.cnt,
          win:[+x0.toFixed(1),+x1.toFixed(1)],face:face,
          maxWhiteRun:wr,drawnGap:wr};
}"""


def main():
    # ★★`html=HTML` 必须显式传：`Suite` 的默认是 "index.html"，
    #    漏传的话「负对照」跑的还是产品本体 ⇒ 假绿（本脚本第一版就是这么假绿的）。
    with Suite(html=HTML, viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(READ)

        # ---------- 前置：清库 + 造三条存档 ----------
        K = pg.evaluate("()=>window.__scn.key")
        pg.evaluate("(k)=>{try{localStorage.removeItem(k);}catch(e){}}", K)
        pg.evaluate("()=>window.openScenes()")
        for nm in ("甲", "乙", "丙"):
            pg.evaluate("(n)=>window.__scn.save(n)", nm)
        pg.evaluate("()=>window.openScenes()")
        names0 = pg.evaluate("()=>window.__T.names()")
        s.chk("A0 前置：三条存档按 unshift 顺序进列表", names0 == ["丙", "乙", "甲"], str(names0))

        rows0 = pg.evaluate("()=>window.__T.rows()")
        ids0 = [r["id"] for r in rows0]
        # ★「一格」= 行距（相邻两行 top 之差），不是行高：末行没有 border-bottom，矮 1px
        step = (rows0[1]["top"] - rows0[0]["top"]) if len(rows0) > 1 else 0
        pitch2 = (rows0[2]["top"] - rows0[1]["top"]) if len(rows0) > 2 else step
        s.chk("A0b 前置：三行行距一致（让位位移量 = 行距才有意义）",
              len(rows0) == 3 and abs(step - pitch2) < 0.6,
              "pitch=%.2f/%.2f h=%s" % (step, pitch2, [round(r["h"], 2) for r in rows0]))

        # ---------- A1 拖动柄位置 ----------
        s.chk("A1 每行第一个子元素就是拖动柄（柄在勾选框左侧）",
              all(("scndrag" in r["c0"]) and r["t1"] == "INPUT" for r in rows0),
              str([(r["c0"], r["t1"]) for r in rows0]))

        # ---------- A2/A3 往下拖一格 ----------
        # 组内判据名先列全：前置缺失时逐条如实计 FAIL（不是 SKIP），一条都不许少。
        A2A3 = [
            "A2b 拖动中：被拖那行跟着指针（translateY ≈ dy）",
            "A2c 拖动中：被跨过的那行已经让位（translateY ≈ -step）",
            "A2d ★拖动进行中 SCN 顺序一个字都没动（跟手与提交分离）",
            "A2e ★拖动进行中也没有写盘（不每帧重建 DOM / 不每帧落盘）",
            "A2f 拖动中只有被拖那行带 .scnmoving（旁行也在动的话过渡会互相打架）",
            "A3a 松手后 SCN 顺序真的换了（丙 挪到 乙 后面）",
            "A3b 松手后落盘同步（readStore 顺序一致）",
            "A3c 松手后无残留：没有 transform、没有 .scnmoving、行数 == SCN 长度",
        ]
        h0 = pg.evaluate("()=>window.__T.handle(0)")
        ok_a = bool(h0) and h0.get("y", -1) > 0
        s.chk("A2a 取到第 0 行的拖动柄坐标", ok_a, str(h0))
        if not ok_a:
            for nm in A2A3:
                s.chk(nm, False, "前置缺失：这一版没有拖动柄（A2a 失败）")
        else:
            pg.mouse.move(h0["x"], h0["y"])
            pg.mouse.down()
            pg.mouse.move(h0["x"], h0["y"] + step * 0.55, steps=6)
            mid = pg.evaluate(
                "()=>({rows:window.__T.rows(),order:window.__T.ids(),store:window.__T.store()})")
            mrows = mid["rows"]
            dy = step * 0.55
            d0 = tf_of(mrows[0]) if mrows else None
            d1 = tf_of(mrows[1]) if len(mrows) > 1 else None
            s.chk(A2A3[0], d0 is not None and abs(d0 - dy) < 2.0,
                  "tf0=%r 期望≈%.2f" % ((mrows[0]["tf"] if mrows else ""), dy))
            s.chk(A2A3[1], d1 is not None and abs(d1 + step) < 2.0,
                  "tf1=%r 期望≈%.2f" % ((mrows[1]["tf"] if len(mrows) > 1 else ""), -step))
            s.chk(A2A3[2], mid["order"] == ids0,
                  "拖动中=%s 初始=%s" % (mid["order"], ids0))
            s.chk(A2A3[3], mid["store"] == ids0, "拖动中盘上=%s" % (mid["store"],))
            s.chk(A2A3[4], sum(1 for r in mrows if "scnmoving" in r["cls"]) == 1,
                  str([r["cls"] for r in mrows]))

            pg.mouse.move(h0["x"], h0["y"] + step * 1.02, steps=6)
            pg.mouse.up()
            pg.wait_for_timeout(60)
            after = pg.evaluate(
                "()=>({order:window.__T.ids(),store:window.__T.store(),rows:window.__T.rows()})")
            arows = after["rows"]
            s.chk(A2A3[5], after["order"] == [ids0[1], ids0[0], ids0[2]],
                  "松手后=%s" % (after["order"],))
            s.chk(A2A3[6], after["store"] == after["order"],
                  "盘上=%s 内存=%s" % (after["store"], after["order"]))
            s.chk(A2A3[7],
                  len(arows) == 3 and all(r["tf"] == "" for r in arows)
                  and all("scnmoving" not in r["cls"] for r in arows),
                  str([(r["tf"], r["cls"]) for r in arows]))

            # ---------- A4 拖出去再拖回来 ----------
            ids1 = after["order"]
            h0b = pg.evaluate("()=>window.__T.handle(0)")
            if h0b:
                pg.mouse.move(h0b["x"], h0b["y"])
                pg.mouse.down()
                pg.mouse.move(h0b["x"], h0b["y"] + step * 0.9, steps=6)
                pg.mouse.move(h0b["x"], h0b["y"], steps=6)
                pg.mouse.up()
                pg.wait_for_timeout(60)
                back = pg.evaluate("()=>({order:window.__T.ids(),store:window.__T.store()})")
                s.chk("A4 拖出去再拖回原位松手 ⇒ 顺序不变", back["order"] == ids1,
                      "回到=%s 拖动前=%s" % (back["order"], ids1))
            else:
                s.chk("A4 拖出去再拖回原位松手 ⇒ 顺序不变", False, "前置缺失：没有拖动柄")

        # ---------- B 组前置：把世界冻住 ----------
        # B4 要断言「覆盖后的 sig == 当前帧 sig」。世界只要还在跑（哪怕只是落体），
        # 两次读数之间帧就变了 ⇒ 这个等式永远量不准。第一版就是这样假红的（661… vs 662…）。
        pg.evaluate("()=>{if(typeof TIME_SCALE!=='undefined')TIME_SCALE=0;}")
        pg.wait_for_timeout(100)
        st = pg.evaluate("()=>({a:window.__T.curSig(),b:window.__T.curSig()})")
        s.chk("B0 前置：世界已冻结（连读两次帧签名完全相同）", st["a"] == st["b"], str(st))

        sigs0 = pg.evaluate("()=>window.__T.sigs()")

        # ---------- B1 点「覆盖」先弹确认 ----------
        clicked = pg.evaluate("()=>window.__T.clickRole(0,'ovr')")
        pg.wait_for_timeout(40)
        cfm = pg.evaluate("()=>({on:window.__T.cfmOn(),txt:window.__T.cfmText(),"
                          "sigs:window.__T.sigs()})")
        s.chk("B1a 点「覆盖」⇒ 确认弹窗出现",
              clicked is True and cfm["on"] is True, "clicked=%s on=%s" % (clicked, cfm["on"]))
        s.chk("B1b ★弹窗里带上了这条存档的名字（不是通用文案）",
              any(nm in cfm["txt"] for nm in ("甲", "乙", "丙")), cfm["txt"][:60])
        s.chk("B1c ★★点「覆盖」这一下没有落地（sig 未变）", cfm["sigs"] == sigs0,
              "点后=%s 点前=%s" % (cfm["sigs"], sigs0))

        # ---------- B2 取消 ----------
        no = pg.evaluate("()=>window.__T.clickId('scncfmno')")
        pg.wait_for_timeout(40)
        c2 = pg.evaluate("()=>({on:window.__T.cfmOn(),sigs:window.__T.sigs(),box:window.__T.boxOn()})")
        s.chk("B2 点「取消」⇒ 弹窗关、sig 仍未变、存档面板还开着",
              no is True and c2["on"] is False and c2["sigs"] == sigs0 and c2["box"] is True,
              "clicked=%s %s" % (no, c2))

        # ---------- B3 ✕ ----------
        pg.evaluate("()=>window.__T.clickRole(0,'ovr')")
        pg.wait_for_timeout(30)
        on3 = pg.evaluate("()=>window.__T.cfmOn()")
        x3 = pg.evaluate("()=>window.__T.clickId('scncfmx')")
        pg.wait_for_timeout(30)
        c3 = pg.evaluate("()=>({on:window.__T.cfmOn(),sigs:window.__T.sigs()})")
        s.chk("B3 点 ✕ ⇒ 弹窗关、sig 仍未变",
              on3 is True and x3 is True and c3["on"] is False and c3["sigs"] == sigs0, str(c3))

        # ---------- B4 确定覆盖（先改世界，让当前帧与存档内容不同） ----------
        pg.evaluate("()=>window.__T.addBox(0)")
        st2 = pg.evaluate("()=>({a:window.__T.curSig(),b:window.__T.curSig()})")
        cur = st2["a"]
        s.chk("B4a0 前置：加了（静止的）方块后世界仍然稳定", st2["a"] == st2["b"], str(st2))
        pre = pg.evaluate("()=>({sigs:window.__T.sigs(),names:window.__T.names(),"
                          "order:window.__T.ids()})")
        s.chk("B4a 前置：世界已改动，当前帧 sig 与第 0 条存档不同",
              cur != pre["sigs"][0], "cur=%s row0=%s" % (cur, pre["sigs"][0]))
        pg.evaluate("()=>window.__T.clickRole(0,'ovr')")
        pg.wait_for_timeout(30)
        yes = pg.evaluate("()=>window.__T.clickId('scncfmyes')")
        pg.wait_for_timeout(60)
        c4 = pg.evaluate("()=>({on:window.__T.cfmOn(),sigs:window.__T.sigs(),"
                         "names:window.__T.names(),order:window.__T.ids(),"
                         "store:window.__T.storeSigs(),cur:window.__T.curSig(),"
                         "rows:window.__T.rows().length})")
        s.chk("B4b 点「确定覆盖」⇒ 弹窗关、内容落地（sig == 当前帧）",
              yes is True and c4["on"] is False and c4["sigs"][0] == c4["cur"],
              "clicked=%s row0=%s cur=%s" % (yes, c4["sigs"][0], c4["cur"]))
        s.chk("B4c ★覆盖**不新增条目**（3 条还是 3 条）、id 与名字都不变（延续命名）",
              c4["rows"] == 3 and c4["order"] == pre["order"] and c4["names"] == pre["names"],
              "rows=%s order=%s names=%s" % (c4["rows"], c4["order"], c4["names"]))
        s.chk("B4d 覆盖**落盘**（readStore 里第 0 条的 sig 也变成新值）",
              bool(c4["store"]) and c4["store"][0] == c4["cur"],
              "盘上=%s cur=%s" % (c4["store"][:1], c4["cur"]))
        s.chk("B4e 覆盖只动这一条（其余两条 sig 不变）",
              c4["sigs"][1] == pre["sigs"][1] and c4["sigs"][2] == pre["sigs"][2],
              str(c4["sigs"]))

        # ---------- B5 弹窗开着点遮罩 ----------
        pg.evaluate("()=>window.__T.addBox(80)")
        pg.evaluate("()=>window.__T.clickRole(0,'ovr')")
        pg.wait_for_timeout(30)
        on5 = pg.evaluate("()=>window.__T.cfmOn()")
        probe = pg.evaluate("()=>({t:window.__T.topAt(30,30),t2:window.__T.topAt(30,375),"
                            "box:window.__T.boxOn()})")
        s.chk("B5a 前置：遮罩上确实点得到（该点最上层元素是 #scnmask）",
              probe["t"] == "scnmask" or probe["t2"] == "scnmask", str(probe))
        px, py = (30, 30) if probe["t"] == "scnmask" else (30, 375)
        pg.mouse.click(px, py)
        pg.wait_for_timeout(60)
        c5 = pg.evaluate("()=>({on:window.__T.cfmOn(),box:window.__T.boxOn(),"
                         "sigs:window.__T.sigs()})")
        s.chk("B5b ★弹窗开着时点遮罩 ⇒ 只收弹窗、存档面板还开着",
              on5 is True and c5["on"] is False and c5["box"] is True, str(c5))

        # ---------- D 组：弹簧锚点必须落在宿主表面上（用户截图那条）----------
        # 复现（`_diag_r143i_shortdrag.py`）：宿主与起点间距 **小于弹簧最小自然长度 110** 时，
        # `makeSpring` 的 `len=clamp(d,110,340)` 会把远端沿轴**推出去**，正好插进宿主内部；
        # R143-h 的 `_keepIn`（端点在内部就不搬到表面）随后拒绝把它收回来 ⇒ 锚点圆点停在
        # 离宿主表面 **7~8px** 处。用户截图量出来是 **7.5px**（缩放标定 = 锚点圆点绘制半径 4.4px）。
        # ★这条钉的是「**吸附后的落点必须在宿主表面上**」——R61 的本义，也是用户说的
        #   「固定到物体上」。它不是 R143-h 的翻案：深过 SPR_PAD 的塞入仍豁免（A2/A4 那条线）。
        print("-" * 100)
        print("D 组 弹簧锚点落点（间距 < 最小自然长度 110 的短场景）")
        print("-" * 100)
        SHORT = r"""(gap)=>{
          for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
          if(typeof refreshAllPairs==='function')refreshAllPairs();
          TIME_SCALE=0;
          function rect(cx,cy,hw,hh){
            return mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                              {shape:'poly',closed:true});
          }
          var wsurf=410, boxL=wsurf+gap;
          var WALL=rect(400,400,10,150), BOX=rect(boxL+39,400,39,25);
          if(!WALL||!BOX)return {err:'no-body'};
          WALL.fixed=true;BOX.fixed=true;
          try{Matter.Body.setStatic(WALL.mb,true);Matter.Body.setStatic(BOX.mb,true);}catch(e){}
          /* 用户动作：从墙表面拖到箱子左轮廓处松手（拖拽距离 = gap） */
          var S=makeSpring(wsurf,400, boxL, 400);
          if(!S)return {err:'no-spring'};
          var rawLen=Math.abs(S.e1.x-S.e0.x);
          if(typeof springTryAnchor==='function')springTryAnchor(S);
          var q=null;try{q=hostClosestPoint(BOX,S.e1.x,S.e1.y);}catch(e){}
          window.__SH={S:S,BOX:BOX,WALL:WALL};
          return {ok:true,gap:gap,len:S.len,rawLen:+rawLen.toFixed(2),
                  e1x:+S.e1.x.toFixed(2),boxL:+boxL.toFixed(2),
                  onSurface:q?+Math.hypot(S.e1.x-q.x,S.e1.y-q.y).toFixed(3):-1,
                  anc1IsBox:!!(S.anc[1]&&S.anc[1].B===BOX)};
        }"""
        # ★用例都取在**吸附命中范围之内**：`len` 被抬到 110 时，端点插进宿主的深度 =
        #   110 − gap。`distToHost` 命中要求 `dd < SPR_PAD`（15）⇒ 取 gap ≥ 96。
        #   （gap < 95 ⇒ 深度 >15 ⇒ 产品**压根不吸附**（这一端保持自由），那是既有的
        #     吸附半径边界，不是本轮的落点问题，故意不在这里当判据。）
        for gap in (110.0, 103.0, 97.8, 96.0, 130.0):
            d = pg.evaluate(SHORT, gap)
            s.chk("D 间距 %.1f ⇒ 锚点落在宿主表面上（<110 时 `len` 被抬到 110）"
                  % gap,
                  d.get("ok") and d["anc1IsBox"] and d["onSurface"] <= 0.05,
                  "len=%s 出生长度=%s e1.x=%s 箱左轮廓=%s 距表面=%s 锚在箱上=%s"
                  % (d.get("len"), d.get("rawLen"), d.get("e1x"),
                     d.get("boxL"), d.get("onSurface"), d.get("anc1IsBox")))

        # ---------- E 组：★★真回放用户第三批录屏（杆「拖钩/错位」）----------
        # 纪律（§四①）：录屏判据以**「真回放」**算数。R143-h2 用的是「照抄 init + 合成大拖动」，
        # 那是代理 —— 而用户的操作是「**抓球**」（真回放实测 298/522 帧 `grab.obj===BALL`），
        # 压根不走 R143-h2 改的那条「抓杆」通道，所以那次修复没治到他的病。
        # 采样点必须是**真正渲染的那一刻**（用户看到的那一帧）：拖动期的权威摆放与碰撞解算
        # 都在 frame() 内部，帧间（rAF）读到的是「还没被钳回约束」的中间态。
        print("-" * 100)
        print("E 组 ★真回放 rec_2026-10-15-09-15-11.json（用户抓球拖杆，渲染时刻量分离量）")
        print("-" * 100)
        rec = json.load(io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                             "_recs", "r143i_rod_ball_drag.json"), encoding="utf-8"))
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        fr = pg.evaluate(RPLAY_FIX)
        s.chk("E0 前提：按录屏 init 逐字重建场景成功", fr.get("ok") is True, str(fr))
        pg.evaluate("()=>{window.__SMP=[];}")
        _t0 = None
        _down = False
        for e in rec["events"]:
            ty = e.get("ty")
            if ty == "start":
                continue
            t = e.get("t", 0) / 1000.0
            if _t0 is None:
                _t0 = _time.time() + t
            _dt = _t0 + t - _time.time()
            if _dt > 0:
                _time.sleep(_dt)
            x, y = e.get("x"), e.get("y")
            if x is None:
                continue
            try:
                if ty == "move":
                    pg.mouse.move(x, y)
                elif ty == "down":
                    pg.mouse.move(x, y); pg.mouse.down(); _down = True
                elif ty == "up":
                    pg.mouse.up(); _down = False
            except Exception:
                pass
        if _down:
            try:
                pg.mouse.up()
            except Exception:
                pass
        pg.wait_for_timeout(300)
        smp = pg.evaluate("()=>window.__SMP")
        w = [r for r in smp if r["sep"][0] >= 0 and r["sep"][1] >= 0]
        sp = [max(r["sep"]) for r in w]
        mx = max(sp) if sp else -1
        over1 = sum(1 for v in sp if v > 1.0)
        # ★用户录屏里 **298 帧抓的是球**（断言这个前提，否则说明夹具抓错东西了）
        s.chk("E1 前提：真回放确实抓到了球（用户的操作）",
              sum(1 for r in w if r["who"] == "BALL") > 100,
              "抓球帧 %d / %d" % (sum(1 for r in w if r["who"] == "BALL"), len(w)))
        s.chk("E2 ★★真回放全窗：杆端↔锚点分离 ≤1px（改前 172 帧 >1px、最大 21.4px）",
              bool(w) and mx <= 1.0,
              "最大 %.2f px，>1px 的帧 %d/%d" % (mx, over1, len(w)))
        s.chk("E3 松手后两端仍贴在锚点上（≤1px）",
              bool(w) and max(w[-1]["sep"]) <= 1.0, str(w[-1]["sep"]) if w else "空")

        # ---------- F 组：★★存档「对象级状态」的完整性（用户第四批第①条）----------
        # 用户逐字：
        #   「这个存档还是少记了一个，就是**弹簧的固定方向**，没有被正确保存，
        #     并且**找一下有没有其他同类问题**」
        #
        # 真因（实测，见 `_diag_r143i_scn_roundtrip.py` 的往返逐字段 diff）：
        #   `SCN_BLK`（通用捕获的黑名单）里明写 `dirLock:1`，把它当「由建体分支专门处理」挡掉 ——
        #   而**还原侧根本没有对应的专门通道** ⇒ 存档里零引用、读档后固定方向静默丢失。
        #   同族第二条：`B._rodAngleLock`（杆「固定角度」）被**下划线前缀规则**挡掉，
        #   同样是"真状态被判成了内部瞬态"。
        #   ★判据：黑名单里每个键都必须能在还原侧指出一处专门写回；下划线字段只有
        #     ①用户能主动置上 且 ②产品没有别处能推回来 的才该破例进白名单。
        #
        # 夹具：手动方向锁弹簧（锚在 HOST-A 与 HOST-B 两端）+ 自动方向锁弹簧 +
        #       开了「固定角度」的杆 + 一个带瞬态 `wedit`/`editLock` 的宿主。
        # ★★为什么两端都要锚：单端锚定会走 `springRailFollow` 的「导轨整体跟随锚端」分支，
        #   那一支**有没有 dirLock 都会让端点跟着宿主跑** ⇒ 行为判据会假绿（这条踩过一次）。
        print("-" * 100)
        print("F 组 ★存档对象级状态完整性（弹簧固定方向 / 杆固定角度 / 瞬时态负对照 / 行为面）")
        print("-" * 100)
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        FD = pg.evaluate(SCNFIX)
        s.chk("F1 前提：场景建成 + 存档往返成功",
              bool(FD.get("ok")) and FD.get("loadOk") is True, str(FD)[:200])
        d1, d2 = FD.get("D1") or {}, FD.get("D2") or {}
        s.chk("F1b 前提：读档后四个体都按 `_nm` 找得到（否则下面全是空比对）",
              d1.get("found") is True and d2.get("found") is True,
              "存前 found=%s 读回 found=%s" % (d1.get("found"), d2.get("found")))
        s1a = d1.get("s1") or {}
        s1b = d2.get("s1") or {}
        s.chk("F2 ★★弹簧的「固定方向」读档后逐位保真（mx/my/ux/uy）",
              s1a.get("has") is True and s1b.get("has") is True
              and all(s1a.get(k) is not None and s1b.get(k) == s1a.get(k)
                      for k in ("mx", "my", "ux", "uy")),
              "存前 %s → 读回 %s" % (s1a, s1b))
        s.chk("F3 ★手动锁不许被建体分支塞上 `auto`（auto 是高中自动锁的专属标记）",
              s1a.get("auto") == 0 and s1b.get("auto") == 0,
              "存前 auto=%s 读回 auto=%s" % (s1a.get("auto"), s1b.get("auto")))
        s2a = d1.get("s2") or {}
        s2b = d2.get("s2") or {}
        s.chk("F4 ★自动锁的 `auto:true` 也一样保真（丢了它 ⇒ springSyncLocks 会去冻结宿主自转）",
              s2a.get("auto") == 1 and s2a.get("has") is True
              and s2b.get("auto") == 1 and s2b.get("has") is True,
              "存前 %s → 读回 %s" % (s2a, s2b))
        s.chk("F5 ★★杆的「固定角度」读档后还在（同族第二条：被下划线规则误挡）",
              d1.get("rod") is True and d2.get("rod") is True,
              "存前 %s → 读回 %s" % (d1.get("rod"), d2.get("rod")))
        s.chk("F6 ★负对照：瞬态 `wedit`/`editLock` 存前**显式置成 1**、读回必须是 0"
              "（钉住「没有靠放松规则来过关」）",
              d1.get("weditV") == 1 and d1.get("editLockV") == 1
              and d2.get("weditV") == 0 and d2.get("editLockV") == 0,
              "存前 %s/%s → 读回 %s/%s" % (d1.get("weditV"), d1.get("editLockV"),
                                          d2.get("weditV"), d2.get("editLockV")))
        # ---- 行为面：读档后「固定方向」必须真的还在管着几何 ----
        # 修前（dirLock 丢失）：F7a 直接红；即便硬塞一个 dirLock，两端宿主被垂直推开后
        # 没有导轨收束 ⇒ `th` 会跟着斜掉（实测基线 ≈0.175 rad）⇒ F7b 也红。
        push = pg.evaluate(SCNPUSH.replace("PUSH_PX", str(PUSH_PX)))
        pg.wait_for_timeout(140)
        meas = pg.evaluate(SCNMEAS.replace("PUSH_PX", str(PUSH_PX)))
        s.chk("F7a 前提：读档后弹簧仍然带着方向锁，且推得动宿主（修前这一步就红）",
              push.get("ok") is True and meas.get("ok") is True and meas.get("hasDL") is True,
              str(meas)[:160])
        s.chk("F7b ★★把锚定宿主**垂直**推 60px 后弹簧**方向不变**：`th` 与导轨 (ux,uy) 都纹丝不动"
              "（修前无导轨 ⇒ 两端被各自宿主拽斜，负对照实测 th≈0.175 rad）",
              meas.get("ok") is True and meas.get("hasDL") is True
              and abs(meas.get("th", 9)) <= 0.02 and meas.get("du", 9) <= 1e-6,
              "th=%.5f rad、导轨方向漂移 %s（推了 %s px，端点 y=%s 起点 %s，导轨 my=%s）"
              % (meas.get("th", 9), meas.get("du"), meas.get("pushed", -1),
                 meas.get("e0y", -1), meas.get("y0", -1), meas.get("railMy", -1)))
        s.chk("F7c ★两端相对**当前导轨**的垂直残余 ≤1px"
              "（R93 不变量：弹簧端点不许在宿主表面上爬）",
              meas.get("ok") is True and meas.get("hasDL") is True
              and max(meas.get("p0", 9e9), meas.get("p1", 9e9)) <= 1.0,
              "残余 %s / %s px" % (meas.get("p0", -1), meas.get("p1", -1)))

        # ---------- G 组：弹簧碰撞箱 vs 画出来的线圈（用户第四批后半）----------
        # 用户逐字：「把物体靠近弹簧本身就靠近不了，隔着一段距离，两者的碰撞箱就撞上了」
        # 实测口径全部换成**墨迹**（用户看得见的东西），其中 G4/G5 走 canvas 像素这条独立来源。
        print("-" * 100)
        print("G 组 ★弹簧「碰撞箱」不许超出画出来的线圈（端帽 = 看不见的幻影挡面）")
        print("-" * 100)
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        gc = pg.evaluate(GCAP)
        s.chk("G1 前提：弹簧（两端自由）+ 探针方块 + Matter 镜像板都建起来了",
              gc.get("ok") is True and gc.get("hasMb") is True, str(gc)[:200])
        if gc.get("ok") is True:
            gt = pg.evaluate(GCAP_PLACE)
            pg.wait_for_timeout(500)                  # 放开物理，看有没有被"挡面"推开
            gm = pg.evaluate(GCAP_MOVE)
            gz = pg.evaluate(GCAP_FREEZE)
            pg.wait_for_timeout(160)                  # 等 render（已冻住，几何不动）
            gp = pg.evaluate(GCAP_PIX)
            s.chk("G2 ★★自由端**不再隔空推开**物体（方块中心在端点正下方 40px、放开 0.5s，位移 ≤1.5px）"
                  "（R143-x 撤掉挡面；改前这里会被推到几~几十 px）",
                  gt.get("ok") is True and abs(gm.get("dx", 9e9)) <= 1.5,
                  "位移 %s px（改前实测 +86.23）" % gm.get("dx"))
            s.chk("G3 ★★不再有「压缩板」状态：`_capCmp` 恒 0",
                  gt.get("cap0") == 0 and gm.get("cap") == 0,
                  "cap0=%s cap=%s" % (gt.get("cap0"), gm.get("cap")))
            s.chk("G4 ★端帽半宽与**画出来的**线圈同源（`SPR_CAP_W === 2×(SPR_AMP+SPR_LINE/2)`）",
                  abs(gc["SPR_INK_HW"] - (gc["SPR_AMP"] + gc["SPR_LINE"] / 2.0)) < 1e-6
                  and abs(gc["SPR_CAP_W"] - 2 * gc["SPR_INK_HW"]) < 1e-6,
                  "CAP_W=%s INK_HW=%s AMP=%s LINE=%s"
                  % (gc["SPR_CAP_W"], gc["SPR_INK_HW"], gc["SPR_AMP"], gc["SPR_LINE"]))
            # ★★独立来源：canvas 像素量出来的线圈半厚必须与那个常量吻合（1px 容差）
            s.chk("G5 ★★像素独立来源：量出来的线圈墨迹半厚 ≈ `SPR_INK_HW`（差 ≤1px）",
                  gp.get("ok") is True and gp.get("coilMaxPerp") is not None
                  and abs(gp["coilMaxPerp"] - gc["SPR_INK_HW"]) <= 1.0,
                  "像素量得 %.2f px（采样 %s 个墨点） vs 常量 %.2f px"
                  % (gp.get("coilMaxPerp", -1), gp.get("coilPix", -1), gc["SPR_INK_HW"]))
            s.chk("G6 ★★用户看得见的缝：拖到「再也靠不近」的位置时，画面横线上**最长白缝** ≤2px"
                  "（改前 ≈4~6px）",
                  gp.get("maxWhiteRun") is not None and 0 <= gp["maxWhiteRun"] <= 2,
                  "最长白缝 %s px（窗 %s，方块墨迹左面 x=%s）"
                  % (gp.get("maxWhiteRun"), gp.get("win"), gp.get("face")))

        # ---------- 收尾 ----------
        s.chk("C1 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:3]))

    print("R143I_ALL_OK:", not s.failed)


if __name__ == "__main__":
    main()
