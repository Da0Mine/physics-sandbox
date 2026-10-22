# -*- coding: utf-8 -*-
"""_verify_r143e_sizeedit.py —— R143-e「形状尺寸编辑」的守卫（**新功能，已入册**）。

被测：`index.html` —— 参数面板里的「编辑尺寸」区块（用户 bug `1791344698852`）。
用户原话：「在圆的参数里面增加编辑半径大小的控制项，是一个**像运动轨迹的那个开启按钮一样的按钮**，
  打开后进入**调试模式**（下面出现半径大小输入框，并且此时**圆固定住**，鼠标放到圆边缘处显示
  那个**拉动改变半径大小的按钮**）」。

## 覆盖 7 种形状：圆 / 矩形 / 三角形 / 圆环 / 弧 / 凹槽 / 半凹槽（用户列表已走完）
## ★凹槽/半凹槽按用户口径「**这两个没有参数调节框**」⇒ 只有**包围盒的角手柄**，
##   拖动 = 以**对角为不动点**的轴向仿射缩放（开口朝向与宽高比无关，见 `wSetTubCorner` 注释）。

## ★★核心判据是 E5 / E6 —— 它们才是「bug 被修掉」的证据
这个 bug 的根因不是「半径改不了」，而是**圆的几何有两套**：
  · `B.pts`（32 点）：渲染描边 / 命中判定；
  · 物理体：`buildMatterBody` 里**另建**的 `polygon(CIRCLE_SIDES)` 实心圆盘（半径 `B.rad+BND_INK`）。
只改前者 ⇒「看着变大了、碰撞还是旧尺寸」= 用户说的「连接后物理碰撞错乱」。
⇒ E5/E6 **必须量物理体的顶点外接半径**（`B.mb.vertices` 到 `mb.position` 的最大距离），
  而**不是**只量 `B.rad` —— 只量 `B.rad` 的话，改前那份「只改 pts」的实现也能全绿（尺子空转）。
  ★同时钉住 `B.rad + BND_INK`（解析值）与实测外接半径（几何值）两者相等。

判据：
  E1 前提：造一个圆 + 打开参数面板，面板里有「编辑尺寸」行
  E2 初始**关**（胶囊 `data-sizesw` 不带 `on`）、且**没有**尺寸输入框（打开前不该出现）
  E3 点胶囊 ⇒ `B.wedit` / `B.editLock` 都为真 ∧ 体变 **static** ∧ **没有速度**（「此时圆固定住」）
  E4 打开后**出现半径输入框**，初值 == `B.rad / PX_PER_M`（★国际单位制口径）
  E5 ★★输入新半径 ⇒ `B.rad` 变 **∧ 物理体顶点外接半径同步**（= bug 的修复证据）
  E6 ★★真鼠标拖 `#wres` 手柄 ⇒ 半径跟着指针走 **∧ 物理体同步**
  E7 手柄**只在**编辑模式下出现（关掉后悬停圆边缘 ⇒ 手柄不出现）
  E8 再点胶囊 ⇒ `wedit`/`editLock` 清掉 ∧ 体**恢复动态**（原本自由 ⇒ 现在还自由）
  E9 全程无 JS 异常
  E10 ★「运动轨迹」行在编辑模式下**仍在**（临时固定不算用户固定，`trailFrozen` 的例外）
  E11 右键落在 `#wres` 手柄上仍能弹出菜单（用户实测的 bug；手柄族是 `cv` 的兄弟节点）
  E12 ★编辑态拖本体 ⇒ 角度**不变**（固定 = 只平移不旋转）
  E13/E14 矩形：宽高两框 + 拖右边只改宽（物理体同步）
  E15/E16 三角形：三个角框（另两角按比例缩放）+ 拖顶点近 90° 自动吸附到 90°
  E17/E18 圆轨：**一个半径**框 + 拖圆线改半径（★R143-k 规格变更：用户澄清「没有内外半径之分」）
  E19/E20 弧：圆弧角度 / 圆弧周长两框（弧长 = 角度×半径）
  E21/E21b/E21c/E22/E23 凹槽·半凹槽：**没有输入框** + 角手柄 + 对角不动 + 物理体同步
                          + 拉伸后弧改走 `ellipse`（`rx/ry`）
  E24 ★★转过角度（40°）之后再改尺寸 ⇒ 物理体分段与渲染仍**逐段重合**
      （`trough/tub/ring` 走 `segCompound`，建体前必须把 `B.th` 归零，否则被转两遍）

用法：`/d/python3.12.1/python.exe -u _verify_r143e_sizeedit.py [其它.html]`
末行：`R143ESIZE_ALL_OK: True/False`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# 造圆：与 `_verify_r128_tub.py` 同一套内部入口（shapeOutline -> mkBoundary），
# ★不合成指针事件 —— 几何/交互都以产品真源为准。
JS_SETUP = r"""
()=>{
  clearAll(); GRAV=2600;
  var o=shapeOutline('circle',500,300,700,500);
  var B=mkBoundary(o.pts,{shape:'circle',rad:o.rad});
  if(!B||!B.mb)return {err:'no-body'};
  window.__B=B;
  openParams(B,null);
  return {rad:B.rad, hw:B.hw, npts:B.pts.length,
          on:pbox.classList.contains('on'),
          mbR:(function(){var m=B.mb,c=m.position,v=m.vertices||[],mx=0,i;
                for(i=0;i<v.length;i++){var d=Math.hypot(v[i].x-c.x,v[i].y-c.y);if(d>mx)mx=d;}
                return mx;})()};
}
"""

JS_STATE = r"""
()=>({
  on:pbox.classList.contains('on'),
  hasRow:!!document.getElementById('psize'),
  hasTrail:!!document.getElementById('ptrail'),
  swCls:(function(){var e=document.querySelector('#psize [data-sizesw]');return e?e.className:null;})(),
  swBox:(function(){var e=document.querySelector('#psize [data-sizesw]');if(!e)return null;
          var q=e.getBoundingClientRect();return [q.left+q.width/2,q.top+q.height/2];})(),
  inp:(function(){var e=document.querySelector('#psize [data-sizein]');return e?parseFloat(e.value):null;})(),
  inpBox:(function(){var e=document.querySelector('#psize [data-sizein]');if(!e)return null;
          var q=e.getBoundingClientRect();return [q.left+q.width/2,q.top+q.height/2];})(),
  rad:__B.rad, wedit:!!__B.wedit, editLock:!!__B.editLock, fixed:!!__B.fixed,
  isStatic:!!(__B.mb&&__B.mb.isStatic),
  spd:(__B.mb?Math.hypot(__B.mb.velocity.x,__B.mb.velocity.y):null),
  mbR:(function(){var m=__B.mb;if(!m)return null;var c=m.position,v=m.vertices||[],mx=0,i;
        for(i=0;i<v.length;i++){var d=Math.hypot(v[i].x-c.x,v[i].y-c.y);if(d>mx)mx=d;}
        return mx;})(),
  circleR:(__B.mb&&__B.mb._circleR)||null,
  ink:(typeof BND_INK!=='undefined')?BND_INK:null,
  pm:(typeof PX_PER_M!=='undefined')?PX_PER_M:null,
  resOn:(function(){var e=document.getElementById('wres');return e?e.classList.contains('on'):null;})(),
  errs:0
})
"""

JS_SET_R = r"""(v)=>{
  var e=document.querySelector('#psize [data-sizein]');
  e.value=String(v);
  e.dispatchEvent(new Event('input',{bubbles:true}));
  return true;
}"""

# ★★E11 用：往指定元素派发 contextmenu（合成事件 —— 要测的正是「事件能否到达画布」这件事本身，
#   真鼠标在这里反而测不到：Playwright 的 `mouse.click(button='right')` 不会派发 contextmenu）。
JS_CTX = r"""(sel)=>{
  var el=document.querySelector(sel);
  if(!el)return {err:'no-el'};
  var B=__B;
  el.dispatchEvent(new MouseEvent('contextmenu',
    {bubbles:true,cancelable:true,clientX:B.x+B.rad,clientY:B.y,button:2}));
  return {fired:true};
}"""

# ★★E12 用：量角度 + 扫一个**真正命中墨线**的抓取点。
#   W 体只在墨线上可抓（中心是空的）⇒ 拿 `B.x/B.y` 去按会拖不动、位移恒 0（本探针第一版就白跑过）。
JS_DRAGST = r"""
()=>({
  th: __B.th, x: __B.x, y: __B.y,
  mbAng: __B.mb?__B.mb.angle:null,
  fixed: !!__B.fixed, editLock: !!__B.editLock,
  inkPt: (function(){
    var d,lim=Math.max(__B.hw||0,__B.hh||0)+24;
    for(d=0;d<lim;d+=1){ if(nearInk(__B,__B.x+d,__B.y))return [__B.x+d,__B.y]; }
    for(d=0;d<lim;d+=1){ if(nearInk(__B,__B.x,__B.y-d))return [__B.x,__B.y-d]; }
    return null;
  })()
})
"""

# ★★E13/E14 用：量矩形的宽高（从 `B.pts` 现算）+ 物理体的实际横向跨度。
#   物理体那一侧用 Matter 顶点的 x 跨度 —— 与圆的「外接半径」同一条思路：
#   **只量 B.pts 的话，「只改 pts 不重建」的旧实现也能全绿**。
JS_RECTST = r"""
()=>{
  var B=__B,minx=1e18,maxx=-1e18,miny=1e18,maxy=-1e18,i,p;
  for(i=0;i<B.pts.length;i++){p=B.pts[i];
    if(p[0]<minx)minx=p[0]; if(p[0]>maxx)maxx=p[0];
    if(p[1]<miny)miny=p[1]; if(p[1]>maxy)maxy=p[1];}
  var m=B.mb,v=(m&&m.vertices)||[],mxx=-1e18,mnx=1e18;
  for(i=0;i<v.length;i++){if(v[i].x>mxx)mxx=v[i].x;if(v[i].x<mnx)mnx=v[i].x;}
  return {w:maxx-minx,h:maxy-miny,x:B.x,y:B.y,
          pm:(typeof PX_PER_M!=='undefined')?PX_PER_M:null,
          ink:(typeof BND_INK!=='undefined')?BND_INK:null,
          mbW:mxx-mnx, th:B.th, wedit:!!B.wedit};
}
"""

# ★★E15/E16 用：三个内角（度）+ 三个顶点的**世界**坐标（真鼠标要按世界坐标）
#   + 物理体顶点数/parts（证「重建真的发生了」）+ 吸附窗口（从产品常量读，不写死）。
JS_TRIST = r"""
()=>{
  var B=__B,p=B.pts;
  var ang=wTriAngles(B)||[0,0,0];
  var c=Math.cos(B.th||0),s=Math.sin(B.th||0),i,v=[];
  for(i=0;i<p.length;i++)v.push([B.x+p[i][0]*c-p[i][1]*s, B.y+p[i][0]*s+p[i][1]*c]);
  var m=B.mb;
  return {ang:ang, v2:v[2], vAll:v,
          nverts:(m&&m.vertices)?m.vertices.length:0,
          nparts:(m&&m.parts)?m.parts.length:0,
          snapDeg:(typeof W_TRI_SNAP_DEG!=='undefined')?W_TRI_SNAP_DEG:null};
}
"""

# ★★E17~E19 用：内外半径 + **物理体**的内外半径（从所有 part 的顶点算到中心的最小/最大距离）。
#   环是复合体（一圈定向矩形），所以量 parts 的顶点，不是 `mb.vertices`。
JS_RINGST = r"""
()=>{
  var B=__B,rr=wRingRadii(B),i,k;
  var parts=(B.mb&&B.mb.parts)||[],v=[];
  for(i=0;i<parts.length;i++){var vv=parts[i].vertices||[];
    for(k=0;k<vv.length;k++)v.push(vv[k]);}
  var mn=1e18,mx=-1e18;
  for(i=0;i<v.length;i++){var d=Math.hypot(v[i].x-B.x,v[i].y-B.y);if(d<mn)mn=d;if(d>mx)mx=d;}
  return {rIn:rr.rIn,rOut:rr.rOut,rad:B.rad,ink:wInkHalf(B),
          mbIn:mn,mbOut:mx,nparts:parts.length,npts:B.pts.length,
          pm:(typeof PX_PER_M!=='undefined')?PX_PER_M:null};
}
"""

# ★★E19~E21 用：弧的角度 / 弧长（产品口径：弧长 = 角度 × 半径）+ pts 点数（证明 `arcResample` 真的跑了）
JS_ARCST = r"""
()=>{
  var B=__B,s=wArcState(B);
  return {deg:s?s.deg:null,len:s?s.len:null,r:s?s.r:null,
          npts:B.pts.length,
          pm:(typeof PX_PER_M!=='undefined')?PX_PER_M:null};
}
"""

# ★★E26 用（R143-k）：弧的**第三个尺寸出口**（弧身半径手柄）—— 需要的是
#   「扫过中点 / 两个端点 / **世界弧心** / 墨迹包围盒 / 物理体包围盒」。
#   ★端点与中点都按 `ell` 的**参数角**算世界点（`ex = lc + (rx cos a, ry sin a)` 再乘 R(th) + B），
#     与 `arcEndWorld` / `arcResample` 同一份定义 —— 但**不调产品函数拿结果**（避免自证）。
# ★★★E27 用（R143-k）：形状改尺寸后，挂在它**边界上**的锚点（弹簧/杆/绳/铰链的 `anc`）
#   是不是还贴在边界上。三件事：
#     ① 造形状（`shapeDefault` + `mkBoundary`，与形状工具落体同一条路）；
#     ② 造一根**真杆**（`makeRod`）并把一端**正好**放在边界上 ⇒ 走产品的挂接出口 `rodTryAnchor`；
#     ③ 量锚点**世界**位置到宿主边界的**最短距离** + 是否落在内部。
#   ★锚点的世界位置一律走产品自己的 `springAnchoredWorld`（唯一读出口），不自己复算 R(th)·ox
#     —— 两种偏移约定（本地系 / 高中 `_noRot` 世界系）它已经分好了，自己复算必然漏一种。
#   ★边界的最近距离**自己算**（逐段最近点）：不调产品函数 ⇒ 与「锚点怎么读」是两条独立来源。
#   ★射线方向取「离质心最远的那个边界点」——否则杆端会落进 R131-26 的**质心吸附带**
#     （实测三角形/弧用中点方向时 `ox/oy=(0,0)`，那测的是质心锚、不是边界锚）。
JS_ANC_SETUP = r"""([sh,angAuto])=>{
  clearAll(); GRAV=2600; TIME_SCALE=0;
  var r=shapeDefault(sh,600,300);
  var H=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:!r.open,notch:r.notch,ell:r.ell,arcs:r.arcs});
  if(!H)return {err:'no-host'};
  if(H.mb){Matter.Body.setStatic(H.mb,true);H.fixed=true;}
  function bndPt(a){
    var c=Math.cos(H.th||0),s=Math.sin(H.th||0),i,wp=[];
    for(i=0;i<H.pts.length;i++){var q=H.pts[i];
      wp.push([H.x+q[0]*c-q[1]*s,H.y+q[0]*s+q[1]*c]);}
    var dx=Math.cos(a),dy=Math.sin(a),best=null,bt=1e18,lim=H.closed?wp.length:wp.length-1;
    for(i=0;i<lim;i++){
      var p=wp[i],q2=wp[(i+1)%wp.length],ex=q2[0]-p[0],ey=q2[1]-p[1];
      var den=dx*ey-dy*ex; if(Math.abs(den)<1e-9)continue;
      var Dx=p[0]-H.x,Dy=p[1]-H.y;
      var tt=(Dx*ey-Dy*ex)/den, ww=(Dx*dy-Dy*dx)/den;
      if(tt>1e-6&&ww>=-1e-9&&ww<=1+1e-9&&tt<bt){bt=tt;best=[H.x+dx*tt,H.y+dy*tt];}
    }
    return best;
  }
  var ang=angAuto;
  if(ang==null||ang===undefined){
    var bd=-1,bi=0,j;
    for(j=0;j<H.pts.length;j++){var dd=Math.hypot(H.pts[j][0],H.pts[j][1]);if(dd>bd){bd=dd;bi=j;}}
    ang=Math.atan2(H.pts[bi][1],H.pts[bi][0]);
  }
  var p=bndPt(ang); if(!p)return {err:'no-bndpt'};
  var ux=Math.cos(ang),uy=Math.sin(ang);
  var R=makeRod(p[0]+85*ux, p[1]+85*uy, 0, 0);
  R.th=ang;                                   // 杆轴沿射线 ⇒ rodEndWorld(1) 正好落在边界点上
  if(R.mb)Matter.Body.setStatic(R.mb,true);
  rodTryAnchor(R);
  var ai=(R.anc[0]!=null)?0:((R.anc[1]!=null)?1:-1);
  window.__H=H;window.__R=R;window.__AI=ai;
  return {err:null,ai:ai,info:(typeof __ancInfo==='undefined')?null:__ancInfo(H,R,ai)};
}"""

# 锚点状态：世界位置（产品唯一出口）+ 到边界最短距离 + 是否在内部 + 本地坐标
JS_ANC_INFO = r"""()=>{
  var H=window.__H,E=window.__R,ei=window.__AI;
  if(!H||!E||ei<0||!E.anc[ei])return {err:'no-anchor'};
  var aw=springAnchoredWorld(E,ei);
  var c=Math.cos(H.th||0),s=Math.sin(H.th||0),i,wp=[];
  for(i=0;i<H.pts.length;i++){var q=H.pts[i];
    wp.push([H.x+q[0]*c-q[1]*s,H.y+q[0]*s+q[1]*c]);}
  var n=H.closed?wp.length:wp.length-1,dd=1e18;
  for(i=0;i<n;i++){
    var a=wp[i],b=wp[(i+1)%wp.length],ex=b[0]-a[0],ey=b[1]-a[1],L2=ex*ex+ey*ey;
    var t=L2>0?((aw.x-a[0])*ex+(aw.y-a[1])*ey)/L2:0;
    if(t<0)t=0;else if(t>1)t=1;
    var qx=a[0]+ex*t,qy=a[1]+ey*t,d=Math.hypot(aw.x-qx,aw.y-qy);
    if(d<dd)dd=d;
  }
  var inside=false;
  if(H.closed){
    for(i=0,j=wp.length-1;i<wp.length;j=i++){
      var yi=wp[i][1],yj=wp[j][1];
      if((yi>aw.y)!==(yj>aw.y)){
        var xc=wp[i][0]+(aw.y-yi)/(yj-yi)*(wp[j][0]-wp[i][0]);
        if(aw.x<xc)inside=!inside;
      }
    }
  }
  var lx=c*(aw.x-H.x)+s*(aw.y-H.y),ly=-s*(aw.x-H.x)+c*(aw.y-H.y);
  var rx0=H.x,ry0=H.y;                       // 参考中心（与产品同一条规则：弧 = 椭圆中心，其余 = 原点）
  if(H.ell){var wc2=arcWorldCenter(H);if(wc2){rx0=wc2.x;ry0=wc2.y;}}
  return {err:null,aw:[+aw.x.toFixed(2),+aw.y.toFixed(2)],d:+dd.toFixed(3),inside:inside,
          ang:+(Math.atan2(aw.y-ry0,aw.x-rx0)*180/Math.PI).toFixed(3),
          lx:+lx.toFixed(2),ly:+ly.toFixed(2),
          ox:+(E.anc[ei].ox||0).toFixed(2),oy:+(E.anc[ei].oy||0).toFixed(2),
          centroid:(!E.anc[ei].ox&&!E.anc[ei].oy)};
}"""

# 改尺寸（各形状走自己的产品出口）
JS_ANC_RESIZE = r"""([sh,kind])=>{
  var H=window.__H,E=window.__R,ei=window.__AI;
  if(sh==='rect'){var q=wRectWH(H);wSetRectSize(H,kind==='w'?q.w+140:q.w,kind==='h'?q.h+120:q.h);}
  else if(sh==='circle'){wSetRadius(H,(H.rad||100)+60);}
  else if(sh==='ring'){wSetRing(H,(H.rad||100)+60);}
  else if(sh==='tri'){
    var i;for(i=0;i<H.pts.length;i++){H.pts[i][0]*=1.6;H.pts[i][1]*=1.6;}
    wRefitBox(H);rebuildWBody(H,H.th);
  }else if(sh==='arc'){
    var wc=arcWorldCenter(H),A=springAnchoredWorld(E,ei);
    wSetArcRadiusAt(H, wc.x+(A.x-wc.x)*2, wc.y+(A.y-wc.y)*2);
  }else if(sh==='tub'){
    var cs=wTubCorners(H),wp=wWorldOf(H,cs[2][0],cs[2][1]);
    wSetTubCorner(H,2,wp.x+160,wp.y+90);
  }
  return true;
}"""

JS_ARCST2 = r"""()=>{
  var B=__B,e=B.ell,wc=arcWorldCenter(B),s=wArcState(B);
  var c=Math.cos(B.th||0),sn=Math.sin(B.th||0);
  function ptW(a){var ex=e.lcx+Math.cos(a)*e.rx,ey=e.lcy+Math.sin(a)*e.ry;
    return [B.x+ex*c-ey*sn, B.y+ex*sn+ey*c];}
  var i,p,x,y,mnx=1e18,mny=1e18,mxx=-1e18,mxy=-1e18;
  for(i=0;i<B.pts.length;i++){p=B.pts[i];x=B.x+p[0]*c-p[1]*sn;y=B.y+p[0]*sn+p[1]*c;
    if(x<mnx)mnx=x;if(x>mxx)mxx=x;if(y<mny)mny=y;if(y>mxy)mxy=y;}
  var pv=(B.mb&&B.mb.vertices)||[],amnx=1e18,amny=1e18,amxx=-1e18,amxy=-1e18;
  for(i=0;i<pv.length;i++){if(pv[i].x<amnx)amnx=pv[i].x;if(pv[i].x>amxx)amxx=pv[i].x;
    if(pv[i].y<amny)amny=pv[i].y;if(pv[i].y>amxy)amxy=pv[i].y;}
  return {r:s?s.r:null,deg:s?s.deg:null,len:s?s.len:null,rx:e.rx,ry:e.ry,
          mid:ptW((e.a0+e.a1)/2),e0:ptW(e.a0),e1:ptW(e.a1),ctr:[wc.x,wc.y],
          pink:[mxx-mnx,mxy-mny],mbk:[amxx-amnx,amxy-amny],
          knob:(typeof W_ARC_KNOB_R!=='undefined')?W_ARC_KNOB_R:null,
          tol:(typeof W_ARC_RAD_TOL!=='undefined')?W_ARC_RAD_TOL:null};
}
"""

# ★★E21~E23 用：凹槽/半凹槽的包围盒 + 四个角的**世界**坐标 + 物理体 parts 的包围盒 + 弧元数据。
#   「对角不动」必须量**世界**坐标（本地系的原点自己也在动，量本地等于自证）。
JS_TUBST = r"""
()=>{
  var B=__B,q=wBoxOf(B),cs=wTubCorners(B),c=Math.cos(B.th||0),s=Math.sin(B.th||0),i;
  var wc=[];
  for(i=0;i<4;i++)wc.push([B.x+cs[i][0]*c-cs[i][1]*s, B.y+cs[i][0]*s+cs[i][1]*c]);
  var A=(B.arcs&&B.arcs[0])||null;
  var parts=(B.mb&&B.mb.parts)||[],mnx=1e18,mxx=-1e18,mny=1e18,mxy=-1e18;
  for(i=0;i<parts.length;i++){var vv=parts[i].vertices||[];
    for(var k=0;k<vv.length;k++){var v=vv[k];
      if(v.x<mnx)mnx=v.x;if(v.x>mxx)mxx=v.x;if(v.y<mny)mny=v.y;if(v.y>mxy)mxy=v.y;}}
  return {w:q.w,h:q.h,wc:wc,npts:B.pts.length,
          rx:A?A.rx:null,ry:A?A.ry:null,r:A?A.r:null,
          mbW:mxx-mnx,mbH:mxy-mny,nparts:parts.length,
          ink:(typeof BND_INK!=='undefined')?BND_INK:null};
}
"""

# ★★E23 用：**直接调产品渲染路径** `traceWPath`，记录它走的是 `arc` 还是 `ellipse`。
#   比截 canvas 原型稳（不依赖 rAF 帧、不受别的图形干扰），测的正是「渲染到底认不认 rx/ry」。
JS_TRACEPATH = r"""
()=>{
  var rec=[],args=[];
  var fake={beginPath:function(){},moveTo:function(){},lineTo:function(){},closePath:function(){},
            arc:function(){rec.push('arc');},
            ellipse:function(x,y,rx,ry,rot,a0,a1,ccw){
              rec.push('ellipse');args.push([rx,ry]);}};
  traceWPath(fake,__B.pts,__B.closed,__B.arcs,__B.ell);
  return {calls:rec,ell:args};
}
"""

# ★★E25 用：存档往返（`scnSave` → `scnLoadScene`）。★`scnSave` 返回 `{ok,id,...}`，
#   `id` **不是**字符串本身（探针第一版直接把返回值当 id 传 ⇒ `notfound`，白跑一轮）。
#   一次往返同时测两件相反的事：
#     ① 瞬态交互态（`wedit`/`editLock`）**不许**被带回来（`SCN_BLK` 黑名单）；
#     ② 几何（tub 的 `arcs[].rx/ry`、ring 的 `bndInk`）**必须**能带回来（黑名单别拦多）。
JS_SCN = r"""
()=>{
  clearAll(); GRAV=2600;
  var o=shapeOutline('circle',500,300,700,500);
  var B=mkBoundary(o.pts,{shape:'circle',rad:o.rad});
  var rt=shapeDefault('tub',900,300);
  var BT=mkBoundary(rt.pts,{shape:'tub',rad:rt.rad,closed:true,notch:rt.notch,ell:rt.ell,arcs:rt.arcs});
  var csT=wTubCorners(BT);
  wSetTubCorner(BT,2,csT[2][0]+90,csT[2][1]+60);      // 拉成椭圆弧
  var rg=shapeDefault('ring',1200,300);
  var BR=mkBoundary(rg.pts,{shape:'ring',rad:rg.rad,closed:true});
  /* ★R143-k：圆轨只有**一个**半径 ⇒ 这里改成「把半径改大 26px」，往返要把它带回来
     （原来量的是 `B.bndInk` 壁厚，那个字段已随规格变更整条撤回）。 */
  wSetRing(BR,BR.rad+26);                            // 改半径
  window.__B=B;
  openParams(B,null);
  wEnterEdit(B,true);                                 // ★存盘时**正开着**编辑尺寸
  var sv=scnSave('__probe_e25');
  if(!sv||!sv.ok)return {err:'save-failed:'+JSON.stringify(sv)};
  var want={rx:BT.arcs[0].rx,ry:BT.arcs[0].ry,rad:BR.rad};
  scnLoadScene(sv.id);
  var nb=null,nbt=null,nbr=null;
  for(var i=0;i<bodies.length;i++){
    var b2=bodies[i];
    if(b2.dead||b2.kind!=='W')continue;
    if(b2.wshape==='circle'&&!nb)nb=b2;
    else if(b2.wshape==='tub'&&!nbt)nbt=b2;
    else if(b2.wshape==='ring'&&!nbr)nbr=b2;
  }
  if(!nb||!nbt||!nbr)return {err:'missing-after-load',has:[!!nb,!!nbt,!!nbr]};
  return {wedit:!!nb.wedit, editLock:!!nb.editLock, wasFixed:!!nb._wWasFixed,
          rx:(nbt.arcs&&nbt.arcs[0])?nbt.arcs[0].rx:null,
          ry:(nbt.arcs&&nbt.arcs[0])?nbt.arcs[0].ry:null,
          ink:nbr.rad, want:want};
}
"""
# ★★E24 用：**物理体的每个分段**与渲染中线逐段对账。
#   · `maxAngErr`：part 的朝向 vs `bndSegs` 给出的分段朝向 —— 这是**唯一**能抓住
#     「环被转两遍」的尺子（环是圆的，量位置量不出来：实测只有 0.09px）。
#   · `maxPosErr`：part 的中心 vs 分段中点 —— 抓「整体错位」（凹槽/半凹槽实测 177~204px）。
#   口径：`buildMatterBody` 按 `bndSegs` 的顺序建 part，`Body.create({parts})` 保序
#   ⇒ `mb.parts[i+1]` ↔ `sg[i]`（`parts[0]` 是根）。
JS_ALIGN = r"""
()=>{
  var B=__B,sg=bndSegs(B),ps=(B.mb&&B.mb.parts)||[],i;
  function wrap(a){while(a>Math.PI)a-=2*Math.PI;while(a<-Math.PI)a+=2*Math.PI;return a;}
  var mxa=0,mxd=0,n=Math.min(sg.length,ps.length-1);
  for(i=0;i<n;i++){
    var d=Math.abs(wrap(ps[i+1].angle-sg[i].th));
    if(d>mxa)mxa=d;
    var dd=Math.hypot(ps[i+1].position.x-sg[i].x,ps[i+1].position.y-sg[i].y);
    if(dd>mxd)mxd=dd;
  }
  return {maxAngErr:mxa*180/Math.PI,maxPosErr:mxd,nseg:n,nparts:ps.length,
          th:B.th,mbAng:B.mb?B.mb.angle:null};
}
"""

with Suite(viewport=(1400, 1200), html=HTML) as s:
    pg = s.page
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(s.url)
    pg.wait_for_function("typeof openParams === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    def click(sel, what):
        # ★必须用 **locator**（而不是 `mouse.click(x,y)`）：`.params` 是 `position:fixed` 且
        # **没有 overflow** ⇒ 面板一长（圆本身 5 行参数 + 运动轨迹行 + 编辑尺寸行），
        # 末尾那行会跑出视口 ⇒ 裸坐标点击**静默落空**（本轮 E8 第一次就是这么红的，状态原封不动）。
        # locator 会先滚到可见再点（真鼠标，不是 `el.click()`）。
        try:
            pg.locator(sel).click(timeout=8000)
        except Exception as ex:
            s.chk("点击 %s" % what, False, str(ex)[:120])
            return False
        return True

    o = pg.evaluate(JS_SETUP)
    pg.wait_for_timeout(300)
    st = pg.evaluate(JS_STATE)

    s.chk("E1 前提：圆已建 + 参数面板已开 + 出现「编辑尺寸」行",
          o.get("err") is None and st["on"] is True and st["hasRow"] is True,
          "rad=%.1f hw=%.1f npts=%s 面板=%s 行=%s err=%s"
          % (o.get("rad", -1), o.get("hw", -1), o.get("npts"), st["on"], st["hasRow"], o.get("err")))
    s.chk("E1b 前提：胶囊固定在「关」且此时**没有**尺寸输入框",
          st["swCls"] is not None and "on" not in st["swCls"] and st["inp"] is None,
          "cls=%r inp=%s" % (st["swCls"], st["inp"]))

    # ---------- E3 / E4：打开编辑模式 ----------
    click("#psize [data-sizesw]", "编辑尺寸胶囊")
    pg.wait_for_timeout(350)
    on1 = pg.evaluate(JS_STATE)
    s.chk("E3 点胶囊 ⇒ wedit ∧ editLock ∧ 体 static ∧ 无速度（圆固定住）",
          on1["wedit"] and on1["editLock"] and on1["isStatic"] and (on1["spd"] or 0) < 1e-9,
          "wedit=%s editLock=%s static=%s spd=%s"
          % (on1["wedit"], on1["editLock"], on1["isStatic"], on1["spd"]))
    s.chk("E4 打开后出现半径输入框，且初值 == rad/PX_PER_M（国际单位制）",
          on1["inp"] is not None and abs(on1["inp"] - on1["rad"] / on1["pm"]) < 1e-3,
          "输入框=%s rad=%.3f px, PX_PER_M=%s ⇒ 期望 %.4f m"
          % (on1["inp"], on1["rad"], on1["pm"], on1["rad"] / (on1["pm"] or 1)))
    # ★★E10：这条是**看图才发现的**副作用（判据原本抓不到）—— 打开尺寸编辑会把物体设成 static，
    #   而 `trailFrozen()` 认为「固定体永远不可能有轨迹」⇒「运动轨迹」整行消失。
    #   可那是**系统的临时固定**、不是用户固定 ⇒ 行不该消失（用户会以为功能丢了）。
    s.chk("E10 ★打开尺寸编辑后「运动轨迹」行**仍在**（临时固定不该让那一行消失）",
          on1["hasTrail"] is True, "hasTrail=%s" % on1["hasTrail"])

    # ---------- E5：输入框改半径 ⇒ 物理体同步（bug 修复证据之一） ----------
    NEW_M = 0.6                      # 目标半径 0.6 m
    pg.evaluate(JS_SET_R, NEW_M)
    pg.wait_for_timeout(400)
    on2 = pg.evaluate(JS_STATE)
    exp_px = NEW_M * on2["pm"]
    s.chk("E5 ★输入半径 ⇒ B.rad 变 ∧ **物理体顶点外接半径同步**（bug 修复证据）",
          abs(on2["rad"] - exp_px) < 0.6
          and abs(on2["mbR"] - (on2["rad"] + on2["ink"])) < 1.5,
          "输入 %.2f m ⇒ rad=%.2f px（期望 %.2f）；物理体实测外接 %.2f、期望 %.2f（rad+ink）"
          % (NEW_M, on2["rad"], exp_px, on2["mbR"], on2["rad"] + on2["ink"]))
    # 交叉证：产品自己写的 _circleR 也应同步（它与实测外接半径互相印证）
    s.chk("E5b 产品自报的 _circleR 与实测外接半径一致（两条独立通道互相印证）",
          on2["circleR"] is not None and abs(on2["circleR"] - on2["mbR"]) < 1.5,
          "_circleR=%s 实测=%.2f" % (on2["circleR"], on2["mbR"]))

    # ---------- E6：拖手柄 ⇒ 半径跟着指针（bug 修复证据之二） ----------
    # 把指针移到圆**右缘**（穿过圆心、沿 +x，距离 = 当前半径），再拖到 tgt_px
    tgt_px = 400.0
    cx = pg.evaluate("()=>({x:__B.x,y:__B.y,rad:__B.rad})")
    px, py = cx["x"] + cx["rad"], cx["y"]
    pg.mouse.move(px, py)
    pg.wait_for_timeout(120)
    hov = pg.evaluate(JS_STATE)
    s.chk("E6a 指针落到圆边缘 ⇒ 尺寸手柄出现", hov["resOn"] is True, "resOn=%s" % hov["resOn"])
    pg.mouse.down()
    pg.wait_for_timeout(80)
    for i in range(1, 9):
        pg.mouse.move(px + (tgt_px - on2["rad"]) * i / 8.0, py)
        pg.wait_for_timeout(30)
    pg.wait_for_timeout(80)
    pg.mouse.up()
    pg.wait_for_timeout(250)
    on3 = pg.evaluate(JS_STATE)
    s.chk("E6b ★拖手柄 ⇒ 半径 == 指针到圆心的距离 ∧ **物理体同步**（bug 修复证据）",
          abs(on3["rad"] - tgt_px) < 4
          and abs(on3["mbR"] - (on3["rad"] + on3["ink"])) < 1.5,
          "拖到 %.0f px ⇒ rad=%.2f（期望 %.0f）；物理体实测 %.2f、期望 %.2f"
          % (tgt_px, on3["rad"], tgt_px, on3["mbR"], on3["rad"] + on3["ink"]))

    # ---------- E8：关掉 ⇒ 恢复动态 ----------
    click("#psize [data-sizesw]", "编辑尺寸胶囊（关闭）")
    pg.wait_for_timeout(350)
    off = pg.evaluate(JS_STATE)
    s.chk("E8 再点胶囊 ⇒ wedit/editLock 清掉 ∧ 体恢复动态（原本自由 ⇒ 仍自由）",
          (not off["wedit"]) and (not off["editLock"]) and (not off["isStatic"])
          and off["fixed"] is False and off["inp"] is None,
          "wedit=%s editLock=%s static=%s fixed=%s inp=%s"
          % (off["wedit"], off["editLock"], off["isStatic"], off["fixed"], off["inp"]))

    # ---------- E7：手柄只在编辑模式下出现 ----------
    pg.mouse.move(cx["x"] + off["rad"], cx["y"])
    pg.wait_for_timeout(150)
    nf = pg.evaluate(JS_STATE)
    s.chk("E7 关掉编辑后，悬停圆边缘**不再**出现尺寸手柄",
          nf["resOn"] is False, "resOn=%s" % nf["resOn"])

    # ---------- E11：右键落在手柄上仍能弹出菜单（用户实测的那个 bug）----------
    # 用户原话：「这个圆打开尺寸调节后，再右键圆怎么参数面板不出来了」。
    # 根因 = 手柄是 `cv` 的**兄弟节点** ⇒ 落在它上面的 contextmenu 不冒泡到画布 ⇒ 菜单不弹。
    # ★必须先让手柄出现（悬停在圆边缘），否则测不到这条路径。
    click("#psize [data-sizesw]", "编辑尺寸胶囊（重新打开，给 E11 造手柄）")
    pg.wait_for_timeout(300)
    cc = pg.evaluate("()=>({x:__B.x,y:__B.y,rad:__B.rad})")
    pg.mouse.move(cc["x"] + cc["rad"], cc["y"])
    pg.wait_for_timeout(200)
    st11 = pg.evaluate(JS_STATE)
    s.chk("E11a 前提：手柄已出现（否则 E11 测不到那条路径）",
          st11["resOn"] is True, "resOn=%s" % st11["resOn"])
    pg.evaluate("()=>{closeMenu();}")
    pg.wait_for_timeout(150)
    pg.evaluate(JS_CTX, "#wres")
    pg.wait_for_timeout(250)
    m1 = pg.evaluate("()=>document.getElementById('menu').classList.contains('on')")
    s.chk("E11 ★右键落在尺寸手柄上 ⇒ 菜单照样弹出（手柄必须转发 contextmenu）",
          m1 is True, "menu=%s" % m1)
    pg.evaluate("()=>{closeMenu();}")
    pg.wait_for_timeout(120)
    pg.evaluate(JS_CTX, "#cv")
    pg.wait_for_timeout(250)
    m2 = pg.evaluate("()=>document.getElementById('menu').classList.contains('on')")
    s.chk("E11b 对照：右键画布同一位置也弹（两条路一致）", m2 is True, "menu=%s" % m2)
    pg.evaluate("()=>{closeMenu();}")
    pg.wait_for_timeout(120)

    s.chk("E9 全程无 JS 异常", not errs, "pageerrors=%s" % errs[:2])

    # ---------- E12：编辑态下拖**本体** ⇒ 角度不变（用户报的第二件事）----------
    # 用户原话：「那个矩形还有其他之类的，固定后拖动怎么还保持着根据力矩旋转角度？
    #           改成固定后拖动就是保持角度来拖动」
    # 根因：`stepMatter` 的自动旋转判据是 `… && !G.fixed && !G._lockRot && …`，
    #   而 `wEnterEdit` 只把体设成 static、**不动 `B.fixed`**（那要留到退出时还原用户原状态）
    #   ⇒ 判据看不见「编辑态的固定」⇒ 拖本体仍会按力矩转到平衡姿态。
    # ★负对照（本判据的牙）：把 `&&!G.editLock` 从 `canRot66` 里去掉 ⇒ 三种形状拖后
    #   th 分别变成 −1.1989 / −1.1878 / −0.6657（实测，见 `_tmp_mut_norotlock.html`）。
    print()
    for shape in ("rect", "tri"):
        pg.evaluate("""(s)=>{
          clearAll(); GRAV=2600;
          var r=shapeDefault(s,600,300);
          var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:true,notch:r.notch,ell:r.ell,arcs:r.arcs});
          window.__B=B;
          __B.fixed=false;                       // ★隔离：只留「编辑态」这一个变量
          Matter.Body.setStatic(__B.mb,false);
          Matter.Sleeping.set(__B.mb,false);
          wEnterEdit(__B,true);
          return true;
        }""", shape)
        pg.wait_for_timeout(350)
        a = pg.evaluate(JS_DRAGST)
        if not a["inkPt"]:
            s.chk("E12 前提：%s 找得到墨线抓取点" % shape, False, "inkPt=null")
            continue
        gx, gy = a["inkPt"]
        pg.mouse.move(gx, gy)
        pg.wait_for_timeout(120)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        for i in range(1, 9):                      # 往上拖（要在空中才触发自动旋转）
            pg.mouse.move(gx + 120 * i / 8.0, gy - 90 * i / 8.0)
            pg.wait_for_timeout(25)
        pg.mouse.up()
        pg.wait_for_timeout(300)
        b = pg.evaluate(JS_DRAGST)
        s.chk("E12 ★编辑态拖 %s 本体 ⇒ 角度**不变**（固定 = 只平移不旋转）" % shape,
              abs(b["th"] - a["th"]) < 1e-6 and (b["y"] - a["y"]) < -20,
              "th %.4f → %.4f（应相等）；位移 dy=%.1f（应显著为负，证明确实拖动了）"
              % (a["th"], b["th"], b["y"] - a["y"]))
        pg.evaluate("()=>{wEnterEdit(__B,false);}")

    # ---------- E13 / E14：矩形（用户口径「两个框，两个方向拖动」）----------
    print()
    pg.evaluate("""()=>{
      clearAll(); GRAV=2600;
      var r=shapeDefault('rect',600,300);
      var B=mkBoundary(r.pts,{shape:'rect',closed:true});
      window.__B=B; openParams(B,null);
      return true;
    }""")
    pg.wait_for_timeout(300)
    pg.locator("#psize [data-sizesw]").click(timeout=8000)
    pg.wait_for_timeout(350)
    nr = pg.evaluate("()=>document.querySelectorAll('#psize [data-sizein]').length")
    s.chk("E13a 矩形打开编辑后有**两个**尺寸框（宽 / 高）", nr == 2, "框数=%s" % nr)

    r0 = pg.evaluate(JS_RECTST)
    # 宽改 1.0 m（另一维应保持）
    pg.evaluate("""()=>{
      var ns=document.querySelectorAll('#psize [data-sizein]');
      ns[0].value='1'; ns[0].dispatchEvent(new Event('input',{bubbles:true}));
    }""")
    pg.wait_for_timeout(350)
    r1 = pg.evaluate(JS_RECTST)
    s.chk("E13 ★改「宽」⇒ pts 与**物理体**同步（另一维不动）",
          abs(r1["w"] - 1.0 * r1["pm"]) < 1.0
          and abs(r1["h"] - r0["h"]) < 1.0
          and abs(r1["mbW"] - (r1["w"] + 2 * r1["ink"])) < 3.0,
          "w %.1f→%.1f（期望 %.1f）｜h %.1f→%.1f（应不变）｜物理体宽 %.1f（期望 %.1f）"
          % (r0["w"], r1["w"], 1.0 * r1["pm"], r0["h"], r1["h"], r1["mbW"], r1["w"] + 2 * r1["ink"]))

    # E14：真鼠标拖**右边** ⇒ 只改宽
    e = pg.evaluate(JS_RECTST)
    px = e["x"] + e["w"] / 2.0          # 右边缘中点（世界）
    py = e["y"]
    pg.mouse.move(px, py)
    pg.wait_for_timeout(180)
    hov = pg.evaluate("""()=>{var el=document.getElementById('wres');
        return {on:el.classList.contains('on'), edge:el.getAttribute('data-edge')};}""")
    s.chk("E14a 指针落在矩形右边 ⇒ 手柄出现且方向 = x", hov["on"] and hov["edge"] == "x", str(hov))
    pg.mouse.down()
    pg.wait_for_timeout(80)
    for i in range(1, 9):
        pg.mouse.move(px + 90 * i / 8.0, py)
        pg.wait_for_timeout(25)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    r2 = pg.evaluate(JS_RECTST)
    s.chk("E14 ★拖右边 ⇒ 宽跟着指针（≈原宽+180）∧ 高**不变** ∧ 物理体同步",
          abs(r2["w"] - (r1["w"] + 180)) < 8 and abs(r2["h"] - r1["h"]) < 1.0
          and abs(r2["mbW"] - (r2["w"] + 2 * r2["ink"])) < 3.0,
          "w %.1f→%.1f（期望 %.1f）｜h %.1f→%.1f（应不变）｜物理体宽 %.1f"
          % (r1["w"], r2["w"], r1["w"] + 180, r1["h"], r2["h"], r2["mbW"]))
    pg.evaluate("()=>{wEnterEdit(__B,false);}")

    # ---------- E15 / E16：三角形（三个角框 + 三点拖动 + 近 90° 吸附）----------
    print()
    pg.evaluate("""()=>{
      clearAll(); GRAV=2600;
      var r=shapeDefault('tri',600,300);
      var B=mkBoundary(r.pts,{shape:'tri',closed:true});
      window.__B=B; openParams(B,null);
      return true;
    }""")
    pg.wait_for_timeout(300)
    pg.locator("#psize [data-sizesw]").click(timeout=8000)
    pg.wait_for_timeout(350)
    # ★★把面板钉到左上角：`openParams` 会把它放在物体**旁边**，而面板 `z-index:10` > 手柄 `7`
    #   ⇒ 形状若落在面板矩形内，**指针实际点在面板上**、手柄收不到 `pointerdown`
    #   （探针实测：手柄 `on=True` 却 `grab` 恒 `None`，拖了半天什么都没发生）。
    #   ★这是**既有行为**（弧端点/杆长/场域手柄同型），不是本轮引入的；自检时让开即可。
    pg.evaluate("()=>{var p=document.getElementById('pbox');p.style.left='20px';p.style.top='20px';}")
    pg.wait_for_timeout(200)
    nt = pg.evaluate("()=>document.querySelectorAll('#psize [data-sizein]').length")
    s.chk("E15a 三角形打开编辑后有**三个**角框", nt == 3, "框数=%s" % nt)

    a0 = pg.evaluate(JS_TRIST)
    pg.evaluate("""()=>{
      var ns=document.querySelectorAll('#psize [data-sizein]');
      ns[0].value='100'; ns[0].dispatchEvent(new Event('input',{bubbles:true}));
    }""")
    pg.wait_for_timeout(350)
    a1 = pg.evaluate(JS_TRIST)
    s.chk("E15 ★改角 A=100° ⇒ 角 A≈100 ∧ 三角和 = 180°（另两角按比例缩放）∧ 物理体重建",
          abs(a1["ang"][0] - 100) < 0.5 and abs(sum(a1["ang"]) - 180) < 0.5
          and a1["nparts"] > 0 and a1["nverts"] == a0["nverts"],
          "角=%s（和 %.2f）｜顶点数 %s→%s｜parts=%s"
          % (["%.1f" % x for x in a1["ang"]], sum(a1["ang"]), a0["nverts"], a1["nverts"], a1["nparts"]))

    # E16 吸附：先用产品函数把「角 2」摆到 92°（此时顶点 2 恰好落在「角=92°」的位置），
    # 再**真鼠标**拖它 1px 触发拖动分支 —— 结果角应被吸到 **90°**。
    pg.evaluate("""()=>{
      var a=wTriAngles(__B); a[0]=44; a[1]=44; a[2]=92;
      wSetTriAngles(__B,a); wRefitBox(__B); rebuildWBody(__B,__B.th);
      return true;
    }""")
    pg.wait_for_timeout(300)
    b0 = pg.evaluate(JS_TRIST)
    vx, vy = b0["v2"]
    pg.mouse.move(vx, vy)
    pg.wait_for_timeout(150)
    hov3 = pg.evaluate("""()=>{var e=document.getElementById('wres');
        return {on:e.classList.contains('on'), edge:e.getAttribute('data-edge')};}""")
    s.chk("E16a 指针落在三角形顶点 2 ⇒ 手柄出现且方向 = v2", hov3["on"] and hov3["edge"] == "v2", str(hov3))
    # ★拖动必须**越过产品的「移动 < 8px 当点击」阈值**，否则那一下会被当成点击、拖动根本不生效
    #   （第一版只挪 1.2px ⇒ 角原封不动 92°，白测）。
    #   而沿**切线**拖不改变「顶点到对边中点的距离」⇒ 该角**保持不变** ⇒ 既越过了阈值、
    #   又让顶点仍停在吸附窗口内。
    tang = pg.evaluate("""()=>{
      var B=__B,p=B.pts,i=2,b=p[(i+1)%3],c=p[(i+2)%3];
      var mx=(b[0]+c[0])/2,my=(b[1]+c[1])/2;
      var dx=p[i][0]-mx,dy=p[i][1]-my,d=Math.hypot(dx,dy);
      var tx=-dy/d,ty=dx/d,co=Math.cos(B.th||0),si=Math.sin(B.th||0);
      return {x:tx*co-ty*si,y:tx*si+ty*co};
    }""")
    pg.mouse.down()
    pg.wait_for_timeout(60)
    for i in range(1, 9):
        # ★步长必须是**整数像素**：`mouse.move(x+0.3)` 取整后坐标不变 ⇒ **一个 pointermove 都不派发**
        #   ⇒ 拖动完全没发生（第一版就是这样白测的：角原封不动 92°）。
        pg.mouse.move(round(vx + tang["x"] * 2.0 * i), round(vy + tang["y"] * 2.0 * i))
        pg.wait_for_timeout(30)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    b1 = pg.evaluate(JS_TRIST)
    s.chk("E16 ★拖顶点（角原本 92°，沿切线拖过 8px 阈值）⇒ 自动吸附到 **90°**",
          abs(b1["ang"][2] - 90) < 0.5,
          "角2 %.2f° → %.2f°（期望 90.00 ± 0.5；吸附窗口 = 90±%.0f°）"
          % (b0["ang"][2], b1["ang"][2], b0["snapDeg"]))
    pg.evaluate("()=>{wEnterEdit(__B,false);}")

    # ---------- E17~E18：圆轨（★R143-k 起 = **一个半径**）----------
    # ★★规格变更（用户 2026-10-15 第五批逐字）：「还有我之前搞错了，**圆轨道没有内外半径之分**，
    #   你改回来，**就一个半径控制就行**」⇒ R143-e 的「内外半径各自可调」整条作废，本组判据重写。
    #   新口径：`B.rad` = **中线半径**；壁厚 = 全局常量 `BND_INK`（内外缘由它派生，不可调）。
    print()
    pg.evaluate("""()=>{
      clearAll(); GRAV=2600;
      var r=shapeDefault('ring',600,300);
      var B=mkBoundary(r.pts,{shape:'ring',rad:r.rad,closed:true});
      window.__B=B; openParams(B,null);
      return {ok:!!B.mb,npts:B.pts.length};
    }""")
    pg.wait_for_timeout(300)
    pg.locator("#psize [data-sizesw]").click(timeout=8000)
    pg.wait_for_timeout(300)
    pg.evaluate("()=>{var p=document.getElementById('pbox');p.style.left='20px';p.style.top='20px';}")
    pg.wait_for_timeout(200)
    ng = pg.evaluate("()=>document.querySelectorAll('#psize [data-sizein]').length")
    s.chk("E17a ★圆轨打开编辑后只有**一个**框（R143-k：没有内外半径之分）", ng == 1, "框数=%s" % ng)

    g0 = pg.evaluate(JS_RINGST)
    # 改「半径」为 0.4 m（≈104px）
    pg.evaluate("""()=>{
      var ns=document.querySelectorAll('#psize [data-sizein]');
      ns[0].value='0.4'; ns[0].dispatchEvent(new Event('input',{bubbles:true}));
    }""")
    pg.wait_for_timeout(400)
    g1 = pg.evaluate(JS_RINGST)
    s.chk("E17 ★改半径 ⇒ 中线半径到 0.40m ∧ **物理体中线**同步 ∧ 壁厚恒为 2×BND_INK",
          abs(g1["rad"] - 0.4 * g1["pm"]) < 1.5
          and abs((g1["mbIn"] + g1["mbOut"]) / 2 - g1["rad"]) < 4.0
          and abs(g1["rOut"] - g1["rIn"] - 2 * g1["ink"]) < 0.6,
          "rad %.1f→%.1f（期望 %.1f）｜物理体中线 %.1f｜实测壁厚 %.2f（=2×BND_INK %.2f）"
          % (g0["rad"], g1["rad"], 0.4 * g1["pm"], (g1["mbIn"] + g1["mbOut"]) / 2,
             g1["rOut"] - g1["rIn"], 2 * g1["ink"]))

    # E18：拖**圆线** ⇒ 半径跟着指针走、壁厚不变
    g1b = pg.evaluate(JS_RINGST)
    cx0 = pg.evaluate("()=>({x:__B.x,y:__B.y})")
    ix, iy = cx0["x"] + g1b["rad"], cx0["y"]
    pg.mouse.move(round(ix), round(iy))
    pg.wait_for_timeout(180)
    hovr = pg.evaluate("""()=>{var e=document.getElementById('wres');
        return {on:e.classList.contains('on'), edge:e.getAttribute('data-edge')};}""")
    s.chk("E18a 指针落在圆轨的圆线上 ⇒ 手柄出现且方向 = rad",
          hovr["on"] and hovr["edge"] == "rad", str(hovr))
    pg.mouse.down()
    pg.wait_for_timeout(60)
    for i in range(1, 9):
        pg.mouse.move(round(ix - 40 * i / 8.0), round(iy))     # 往圆心方向拖 ⇒ 半径变小
        pg.wait_for_timeout(30)
    pg.mouse.up()
    pg.wait_for_timeout(350)
    g2 = pg.evaluate(JS_RINGST)
    s.chk("E18 ★拖圆线 ⇒ 半径跟着指针变小 ∧ 物理体同步 ∧ 壁厚仍然 = 2×BND_INK",
          abs(g2["rad"] - (g1b["rad"] - 40)) < 6
          and abs((g2["mbIn"] + g2["mbOut"]) / 2 - g2["rad"]) < 4.0
          and abs(g2["rOut"] - g2["rIn"] - 2 * g2["ink"]) < 0.6,
          "rad %.1f→%.1f（期望 %.1f）｜物理体中线 %.1f｜实测壁厚 %.2f（=2×BND_INK %.2f）"
          % (g1b["rad"], g2["rad"], g1b["rad"] - 40, (g2["mbIn"] + g2["mbOut"]) / 2,
             g2["rOut"] - g2["rIn"], 2 * g2["ink"]))
    pg.evaluate("()=>{wEnterEdit(__B,false);}")

    # ---------- E19~E21：弧（圆弧角度 / 圆弧周长）----------
    print()
    pg.evaluate("""()=>{
      clearAll(); GRAV=2600;
      var r=shapeDefault('arc',600,300);
      var B=mkBoundary(r.pts,{shape:'arc',closed:false,ell:r.ell});
      window.__B=B; openParams(B,null);
      return {ok:!!B.mb,npts:B.pts.length};
    }""")
    pg.wait_for_timeout(300)
    pg.locator("#psize [data-sizesw]").click(timeout=8000)
    pg.wait_for_timeout(300)
    na = pg.evaluate("()=>document.querySelectorAll('#psize [data-sizein]').length")
    s.chk("E19a 弧打开编辑后有**两个**框（圆弧角度 / 圆弧周长）", na == 2, "框数=%s" % na)

    c0 = pg.evaluate(JS_ARCST)
    pg.evaluate("""()=>{
      var ns=document.querySelectorAll('#psize [data-sizein]');
      ns[0].value='180'; ns[0].dispatchEvent(new Event('input',{bubbles:true}));
    }""")
    pg.wait_for_timeout(400)
    c1 = pg.evaluate(JS_ARCST)
    s.chk("E19 ★改圆弧角度 = 180° ⇒ 角度≈180 ∧ 弧长 = 角度×半径（产品口径自洽）",
          abs(c1["deg"] - 180) < 0.5
          and abs(c1["len"] - c1["deg"] * math.pi / 180 * c1["r"]) < 0.5
          and c1["npts"] != c0["npts"],
          "角度 %.1f→%.1f｜弧长 %.1f（期望 %.1f）｜pts %s→%s"
          % (c0["deg"], c1["deg"], c1["len"], c1["deg"] * math.pi / 180 * c1["r"],
             c0["npts"], c1["npts"]))

    # 改「圆弧周长」⇒ 角度跟着变（弧长 = 角度×半径，半径不变 ⇒ 两者一一对应）
    want_len = 150.0
    pg.evaluate("""(v)=>{
      var ns=document.querySelectorAll('#psize [data-sizein]');
      ns[1].value=String(v); ns[1].dispatchEvent(new Event('input',{bubbles:true}));
    }""", want_len / c1["pm"])
    pg.wait_for_timeout(400)
    c2 = pg.evaluate(JS_ARCST)
    s.chk("E20 ★改圆弧周长 ⇒ 弧长≈设定值 ∧ 角度按 弧长/半径 跟着变",
          abs(c2["len"] - want_len) < 3.0
          and abs(c2["deg"] - want_len / c2["r"] * 180 / math.pi) < 1.0,
          "弧长 %.1f→%.1f（期望 %.0f）｜角度 %.1f→%.1f（期望 %.1f）"
          % (c1["len"], c2["len"], want_len, c1["deg"], c2["deg"],
             want_len / c2["r"] * 180 / math.pi))

    # ---------- E26：弧的**第三个尺寸出口** —— 弧身上的「拖动调半径」手柄（R143-k）----------
    # 用户口径（2026-10-15 第五批）：「还有就是在调节圆弧的时候，调节尺寸的时候，鼠标放到**弧上**
    #   要能显示**拖动调节半径的按钮**（**除了端点处**，哪里是调节角度的）」。
    # ★★负对照（本判据的牙）：改前的 `backups/index_20261015_R143k_06e8a2e2_pre-batch5.html`
    #   里 `updateWRes` **根本没有 `arc` 分支** ⇒ E26a / E26c 当场红（E26b 会「假绿」——
    #   旧版本来就不出，所以那条必须配上 E26a 一起读，单看它会骗人）。
    # ★`mid` / `e0` 是**按 `ell` 参数角自己算的世界点**（不调产品函数），落点与前一条判据独立。
    print()
    st0 = pg.evaluate(JS_ARCST2)
    mid, e0w = st0["mid"], st0["e0"]
    dk = min(math.hypot(mid[0] - e0w[0], mid[1] - e0w[1]),
             math.hypot(mid[0] - st0["e1"][0], mid[1] - st0["e1"][1]))
    s.chk("E26 前提：弧的扫过中点离两个端点都 > 端点手柄半径（否则端点禁区把中点吃掉）",
          dk > (st0["knob"] or 16) + 4,
          "中点离最近端点 %.2fpx｜W_ARC_KNOB_R=%s｜扫过角=%.2f°"
          % (dk, st0["knob"], st0["deg"]))

    # ★★夹具前提（实测得来的，不是猜的）：`#pbox` 的 z-index=10 > `.wres` 的 7，
    #   而 `openParams` 把面板放在 `(B.x-120, B.y+44)`，面板一高就被 `clampParamPanel` 顶到视口上方
    #   ⇒ 实测面板 rect = [525,71,240,674]，**正好盖住弧**（`elementFromPoint(649,543)` 返回
    #   `psize`）⇒ `pointerdown` 落到面板上、`grab` 根本建不起来（E26c/E26e 会假红）。
    #   ★这是**夹具布局**问题、不是产品缺陷：真机上用户把面板空白处拖走或直接关掉面板即可
    #   （`closeParams` 不碰 `wedit`，手柄照样能用）—— 同 E21 组把面板挪到 (20,20) 的既有做法。
    pg.evaluate("()=>{var p=document.getElementById('pbox');p.style.left='20px';p.style.top='20px';}")
    pg.wait_for_timeout(200)

    pg.mouse.move(round(mid[0]), round(mid[1]))
    pg.wait_for_timeout(220)
    # ★「量得到的 = 抓得到的」：显示判定与**命中测试**两条独立来源都对上才算数
    covered = pg.evaluate("""(m)=>{var e=document.elementFromPoint(m[0],m[1]);
        return e?(e.id||e.className||e.tagName):null;}""",
                          [round(mid[0]), round(mid[1])])
    s.chk("E26c0 ★弧身中点处**命中测试**打到尺寸手柄本体（面板已让开，不是被面板吃掉）",
          covered == "wres", "elementFromPoint=%s（期望 wres）" % covered)

    hovA = pg.evaluate("""()=>{var e=document.getElementById('wres');
        return {on:e.classList.contains('on'),edge:e.getAttribute('data-edge'),
                left:parseFloat(e.style.left),top:parseFloat(e.style.top)};}""")
    s.chk("E26a ★指针落在**弧身**（扫过中点）⇒ 尺寸手柄出现且方向 = arcrad",
          hovA["on"] and hovA["edge"] == "arcrad",
          "on=%s edge=%s（期望 arcrad；旧版这里恒 off）" % (hovA["on"], hovA["edge"]))

    pg.mouse.move(round(e0w[0]), round(e0w[1]))
    pg.wait_for_timeout(220)
    hovB = pg.evaluate("""()=>{var e=document.getElementById('wres');
        return {on:e.classList.contains('on'),edge:e.getAttribute('data-edge'),
                ark:document.getElementById('ark0').classList.contains('on')};}""")
    s.chk("E26b ★指针落在**弧端点** ⇒ 出的是调角度的手柄（.arknob），**不是** arcrad",
          (not hovB["on"]) or hovB["edge"] != "arcrad",
          "on=%s edge=%s（期望不是 arcrad）｜.arknob 已亮=%s" % (hovB["on"], hovB["edge"], hovB["ark"]))

    # ③ 回到弧身、按下、**径向外拖 40px** ⇒ 半径 +40 ∧ 扫过角/弧心不动 ∧ 物理体同步
    cx, cy = st0["ctr"]
    ux, uy = (mid[0] - cx) / st0["r"], (mid[1] - cy) / st0["r"]
    pg.mouse.move(round(mid[0]), round(mid[1]))
    pg.wait_for_timeout(180)
    pg.mouse.down()
    pg.wait_for_timeout(80)
    alive = True
    for i in range(1, 9):
        pg.mouse.move(round(mid[0] + ux * 5.0 * i), round(mid[1] + uy * 5.0 * i))
        pg.wait_for_timeout(40)
        if not pg.evaluate("()=>document.getElementById('wres').classList.contains('on')"):
            alive = False
    pg.mouse.up()
    pg.wait_for_timeout(300)
    st1 = pg.evaluate(JS_ARCST2)
    s.chk("E26c ★拖弧身手柄径向外移 40px ⇒ 半径 +40（拖到哪就多大）∧ 扫过角 ∧ 弧心都不动",
          abs((st1["r"] - st0["r"]) - 40.0) < 4.0
          and abs(st1["deg"] - st0["deg"]) < 1e-6
          and abs(st1["ctr"][0] - cx) < 0.5 and abs(st1["ctr"][1] - cy) < 0.5,
          "半径 %.2f→%.2f（Δ=%+.2f，期望 +40）｜扫过角 %.2f→%.2f｜弧心 (%+.2f,%+.2f)"
          % (st0["r"], st1["r"], st1["r"] - st0["r"], st0["deg"], st1["deg"],
             st1["ctr"][0] - cx, st1["ctr"][1] - cy))
    s.chk("E26d ★物理体跟着重建（物理盒增量 ≈ 墨迹盒增量；不是「看着变大了碰撞还是旧的」）",
          abs((st1["mbk"][0] - st0["mbk"][0]) - (st1["pink"][0] - st0["pink"][0])) < 2.0
          and abs((st1["mbk"][1] - st0["mbk"][1]) - (st1["pink"][1] - st0["pink"][1])) < 2.0
          # ★不许「什么都没动也算过」（旧版两个增量都是 0 ⇒ 这条会假绿）
          and abs(st1["pink"][0] - st0["pink"][0]) > 30,
          "墨迹盒 %.1fx%.1f → %.1fx%.1f｜物理盒 %.1fx%.1f → %.1fx%.1f"
          % (st0["pink"][0], st0["pink"][1], st1["pink"][0], st1["pink"][1],
             st0["mbk"][0], st0["mbk"][1], st1["mbk"][0], st1["mbk"][1]))
    s.chk("E26e 拖动期间手柄一直亮（grab 中 hoverW 为空，靠 updateWRes 自己顶住）",
          alive, "8 步全程亮=%s" % alive)
    pg.evaluate("()=>{wEnterEdit(__B,false);}")

    # ---------- E27：形状改尺寸 ⇒ 挂在它**边界上**的锚点跟着边界走（R143-k 用户 ②）----------
    # 用户逐字：「还有一个bug，就是当那些形状上面固定了像弹簧，杆，绳这类模型后，再调节大小，
    #           会导致固定点**偏移**或者**移到物体内**，修改一下自适应，让其能**始终跟着边界走**」。
    # ★判据 = **锚点到宿主边界的最短距离**（挂上时 0，改完尺寸仍必须 ≈0）+ **不在内部**。
    #   它量的正是用户那句「移到物体内」的反面，且与实现无关（谁都改不掉「贴边」这个事实）；
    #   锚点世界位置走 `springAnchoredWorld`，边界距离**自己逐段算** —— 两条独立来源。
    # ★负对照（本判据的牙）：改前的 `backups/index_20261015_R143k_06e8a2e2_pre-batch5.html`
    #   实测 矩形 **0→45.000**、圆 **0→59.711**、圆轨 **0→60.000**，且都落进内部 ⇒ 当场红。
    # ★E27b 的余量说明：判据量的是「**以宿主原点为基准**的方位」，而凹槽缩放的不动点是**对角**
    #   （`wSetTubCorner`），不是原点 ⇒ 生长时锚点会沿边界**切向**滑几度（实测 3.504°）。那是
    #   预期行为、不是缺陷 ⇒ 阈值取 15°（仍能抓住「被投到对面那条边」，那里是 180° 量级）。
    #   ⚠ 它**没有**对用户这个 bug 的牙（改前锚点根本不动、Δ=0）—— 它是**属性回归**判据：
    #     钉住「投影只许沿原方位重落，不许改写用户摆的方位」这条实现承诺。
    print()
    for shape, ang, kind, label in (
            ("rect", 0.0, "w", "矩形（加宽 +140）"),
            ("rect", 0.0, "h", "矩形（加高 +120）"),
            ("circle", 0.0, "", "圆（半径 +60）"),
            ("ring", 0.0, "", "圆轨（半径 +60）"),
            ("tri", None, "", "三角形（三顶点外扩 1.6×）"),
            ("arc", None, "", "弧（半径 ×2）"),
            ("tub", 0.0, "", "凹槽（拖右下角 +160/+90）")):
        st0 = pg.evaluate(JS_ANC_SETUP, [shape, ang])
        if st0.get("err") or st0.get("ai", -1) < 0:
            s.chk("E27 前提：%s 上能挂上一根真杆（走 rodTryAnchor）" % label, False, str(st0))
            continue
        i0 = pg.evaluate(JS_ANC_INFO)
        if i0["centroid"]:
            s.chk("E27 前提：%s 的锚点落在**边界**上（不是 R131-26 的质心吸附）" % label,
                  False, "ox/oy=(0,0) ⇒ 测的是质心锚")
            continue
        # ★★改尺寸这一步必须**包住异常**：`JS_ANC_RESIZE` 的弧那一支要调本轮**新加的**
        #   `wSetArcRadiusAt`，在改前基线上它不存在 ⇒ 不包的话整支守卫**抛异常中断**
        #   （实测：改前基线上 E28/E25 全跑不到），负对照就拿不到读数。
        #   纪律原文：「诊断必须能在改前基线上跑完并报红」。⇒ 包成 FAIL，让本脚本跑到底。
        try:
            pg.evaluate(JS_ANC_RESIZE, [shape, kind])
            pg.wait_for_timeout(120)
            i1 = pg.evaluate(JS_ANC_INFO)
            # ③ 再走一遍**重建**（拖动中每帧都会发生）⇒ 锚点必须一动不动（幂等）
            pg.evaluate("()=>{rebuildWBody(window.__H,window.__H.th);}")
            pg.wait_for_timeout(60)
            i2 = pg.evaluate(JS_ANC_INFO)
            rsErr = None
        except Exception as ex:
            i1 = i2 = i0
            rsErr = str(ex)[:160]
        d12 = ((i2["aw"][0] - i1["aw"][0]) ** 2 + (i2["aw"][1] - i1["aw"][1]) ** 2) ** 0.5
        dang = abs(((i1["ang"] - i0["ang"] + 180) % 360) - 180)
        print("     %s：锚点 %s → %s ｜ 到边界 %.3f → %.3f ｜ 方位 %.3f°→%.3f° ｜ "
              "本地 (%.2f,%.2f)→(%.2f,%.2f) ｜ 再重建位移 %.4f%s"
              % (label, i0["aw"], i1["aw"], i0["d"], i1["d"], i0["ang"], i1["ang"],
                 i0["lx"], i0["ly"], i1["lx"], i1["ly"], d12,
                 ("  ｜ 改尺寸抛异常：%s" % rsErr) if rsErr else ""))
        s.chk("E27 ★%s：改尺寸后锚点仍**贴在新边界上**（距离 %.3f→%.3f）" % (label, i0["d"], i1["d"]),
              rsErr is None and i0["d"] <= 1.0 and i1["d"] <= 1.0,
              ("改尺寸这一步跑不起来（%s）" % rsErr) if rsErr
              else "改前 %.3f（应≈0，不然夹具就没挂上边界）｜改后 %.3f" % (i0["d"], i1["d"]))
        s.chk("E27b %s：锚点**方位不变**（没被投到对面那条边上去；Δ≤15°）" % label,
              rsErr is None and dang <= 15.0,
              ("改尺寸这一步跑不起来（%s）" % rsErr) if rsErr
              else "方位 %.3f° → %.3f°（Δ=%.3f°）" % (i0["ang"], i1["ang"], dang))
        s.chk("E27c ★%s：再重建一次锚点**一动不动**（拖动中每帧都会重建；不幂等就会逐帧漂）" % label,
              rsErr is None and d12 < 0.05,
              ("改尺寸这一步跑不起来（%s）" % rsErr) if rsErr else "再重建后位移 %.4fpx" % d12)

    # E27d **反向**判据：质心锚（R131-26 吸附成 (0,0)）**不许**被投影挪走 ——
    #   质心在本地系里恒是原点（buildMatterBody 每轮把原点重定位到质心）⇒ 它是缩放的**不动点**，
    #   把它投到边界上反而是引入新 bug。（实测三角形质心锚：改尺寸前后世界位置只动 0.37px。）
    st0 = pg.evaluate(JS_ANC_SETUP, ["tri", -0.6])       # 朝中段 ⇒ 落进质心吸附带
    i0 = pg.evaluate(JS_ANC_INFO) if not st0.get("err") else {"err": "setup"}
    if i0.get("err") or not i0.get("centroid"):
        s.chk("E27d 前提：三角形朝中段挂杆 ⇒ 锚点被吸到**质心**（ox/oy=(0,0)）", False, str(st0) + str(i0))
    else:
        pg.evaluate(JS_ANC_RESIZE, ["tri", ""])
        pg.wait_for_timeout(120)
        i1 = pg.evaluate(JS_ANC_INFO)
        s.chk("E27d ★质心锚**不被投影挪走**（质心是缩放不动点；投到边界才是新 bug）",
              i1.get("centroid") is True,
              "改后 ox/oy=(%s,%s)（期望 (0,0)）｜世界 %s → %s"
              % (i1.get("ox"), i1.get("oy"), i0["aw"], i1["aw"]))

    # ---------- E28：拖三角形一个顶点 ⇒ **另两个顶点必须一动不动**（R143-k 用户 ⑤）----------
    # 用户逐字：「还有我在拖动一个端点时，另外两个端点为什么也在动，应该是**只有这一个端点动**啊」。
    # ★根因（`_diag_r143k_tri.py` 真鼠标斜拖顶点 0、逐步记录三顶点世界坐标）：
    #   `buildMatterBody` 末尾的「原点重定位补偿」把差值**加进 `B.pts`**（= 画出来的几何）
    #   而没从原点/刚体上扣回 ⇒ **世界画面整体平移**；被拖的那个顶点每帧被指针重写（把平移
    #   吃掉了），另两个**照单全收并逐帧累积**。实测修前 V1/V2 世界位移线性累积到 **43.685px**，
    #   修后 **0.000px**。
    # ★判据量的是**世界**坐标（本地坐标的原点自己也在动 ⇒ 量本地 = 自证）。
    # ★负对照（本判据的牙）：改前的 `backups/index_20261015_R143k_06e8a2e2_pre-batch5.html`
    #   ⇒ 实测 V1/V2 都在几十 px 量级，当场红。
    print()
    pg.evaluate("""()=>{
      clearAll(); GRAV=2600;
      var r=shapeDefault('tri',600,300);
      var B=mkBoundary(r.pts,{shape:'tri',closed:true});
      B._nm='TRI'; window.__B=B; openParams(B,null);
      return true;
    }""")
    pg.wait_for_timeout(300)
    pg.locator("#psize [data-sizesw]").click(timeout=8000)
    pg.wait_for_timeout(300)
    pg.evaluate("()=>{var p=document.getElementById('pbox');p.style.left='20px';p.style.top='20px';}")
    pg.wait_for_timeout(200)
    t0 = pg.evaluate(JS_TRIST)
    v0 = t0["vAll"][0]
    pg.mouse.move(round(v0[0]), round(v0[1]))
    pg.wait_for_timeout(220)
    hE28 = pg.evaluate("""()=>{var e=document.getElementById('wres');
        return {on:e.classList.contains('on'),edge:e.getAttribute('data-edge')};}""")
    s.chk("E28 前提：指针落在三角形顶点 0 ⇒ 尺寸手柄出现（方向 v0）",
          hE28["on"] and hE28["edge"] == "v0", str(hE28))
    pg.mouse.down()
    pg.wait_for_timeout(60)
    mv = [0.0, 0.0, 0.0]
    for i in range(1, 15):                       # 真鼠标**斜着**拖（+6,+3）/步
        pg.mouse.move(round(v0[0] + i * 6), round(v0[1] + i * 3))
        pg.wait_for_timeout(40)
        rr = pg.evaluate(JS_TRIST)
        for k in range(3):
            d = math.hypot(rr["vAll"][k][0] - t0["vAll"][k][0],
                           rr["vAll"][k][1] - t0["vAll"][k][1])
            if d > mv[k]:
                mv[k] = d
    pg.mouse.up()
    pg.wait_for_timeout(200)
    print("     14 步斜拖（顶点 0 共走 %.1fpx）⇒ 三个顶点各自的最大世界位移："
          "V0=%.3fpx（被拖的那个，应该很大）｜V1=%.3fpx ｜V2=%.3fpx（这两个必须是 0）"
          % (math.hypot(14 * 6, 14 * 3), mv[0], mv[1], mv[2]))
    s.chk("E28 ★拖一个顶点时**另外两个顶点一动不动**（<0.5px；修前实测 43.685px）",
          mv[1] < 0.5 and mv[2] < 0.5,
          "V1=%.3fpx V2=%.3fpx" % (mv[1], mv[2]))
    s.chk("E28b 被拖的那个顶点**确实跟着指针走了**（否则本条判据在空转）",
          mv[0] > 30.0, "V0=%.3fpx（期望 ≳ 拖拽量）" % mv[0])
    pg.evaluate("()=>{wEnterEdit(__B,false);}")

    # ---------- E21~E23：凹槽 / 半凹槽（角手柄 + **对角锚定**缩放；**没有参数调节框**）----------
    # 用户口径：「凹槽（开启调试后**和画图时一样**，拖动一个角的点时，**固定住对角的点**来调节大小），
    #           半凹槽（和凹槽一样，**这两个没有参数调节框**）」。
    # ★★核心判据是 E21 的「**对角世界坐标不动**」—— 那正是用户那句话的字面意思。
    #   ★负对照（本判据的牙）= `_tmp_mut_tub_center.html`：把仿射的**不动点**从「对角」换成
    #     「包围盒中心」（= 最 naive 的「绕中心缩放」写法）⇒ 实测定点漂 **(−120.00, −79.85)**
    #     （凹槽）/ **(−120.00, −79.75)**（半凹槽）—— 正好等于拖拽量，判据当场红。
    #   ★另一类曾以为要守、**实测是死代码**的东西（别再写回去）：「重建后把定点扳回」与
    #     「质心搬家」两块，删掉后定点漂移/物理↔渲染间隙都是 **0.000**
    #     （`_tmp_probe_tubsnap.py`；`buildMatterBody` 的原点重定位已等价补偿）。
    for shape, label in (("tub", "凹槽"), ("trough", "半凹槽")):
        print()
        pg.evaluate("""(sh)=>{
          clearAll(); GRAV=2600;
          var r=shapeDefault(sh,600,300);
          var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:true,notch:r.notch,ell:r.ell,arcs:r.arcs});
          window.__B=B; openParams(B,null);
          return true;
        }""", shape)
        pg.wait_for_timeout(300)
        pg.locator("#psize [data-sizesw]").click(timeout=8000)
        pg.wait_for_timeout(300)
        pg.evaluate("()=>{var p=document.getElementById('pbox');p.style.left='20px';p.style.top='20px';}")
        pg.wait_for_timeout(200)

        nb = pg.evaluate("()=>document.querySelectorAll('#psize [data-sizein]').length")
        s.chk("E21a %s 打开编辑后**没有**尺寸输入框（用户口径「这两个没有参数调节框」）" % label,
              nb == 0, "框数=%s" % nb)

        t0 = pg.evaluate(JS_TUBST)
        tr0 = pg.evaluate(JS_TRACEPATH)
        s.chk("E23a 前提：%s 拉伸**前**的弧走 `arc`（正圆渲染路径没被动过）" % label,
              ("arc" in tr0["calls"]) and ("ellipse" not in tr0["calls"]),
              "traceWPath calls=%s" % (tr0["calls"],))

        # 拖 2 号角（右下）往右下 +120 / +80
        ci = 2
        gx, gy = t0["wc"][ci]
        pg.mouse.move(round(gx), round(gy))
        pg.wait_for_timeout(200)
        hov = pg.evaluate("""()=>{var e=document.getElementById('wres');
            return {on:e.classList.contains('on'),edge:e.getAttribute('data-edge')};}""")
        s.chk("E21b 指针落在%s**包围盒的角**上 ⇒ 手柄出现且方向 = c%d" % (label, ci),
              hov["on"] and hov["edge"] == ("c%d" % ci), str(hov))
        pg.mouse.down()
        pg.wait_for_timeout(80)
        for i in range(1, 9):
            pg.mouse.move(round(gx + 120 * i / 8.0), round(gy + 80 * i / 8.0))
            pg.wait_for_timeout(30)
        pg.mouse.up()
        pg.wait_for_timeout(300)
        t1 = pg.evaluate(JS_TUBST)

        dfx = t1["wc"][(ci + 2) % 4][0] - t0["wc"][(ci + 2) % 4][0]
        dfy = t1["wc"][(ci + 2) % 4][1] - t0["wc"][(ci + 2) % 4][1]
        ddx = t1["wc"][ci][0] - t0["wc"][ci][0]
        ddy = t1["wc"][ci][1] - t0["wc"][ci][1]
        s.chk("E21 ★拖%s的角 ⇒ 被拖的角跟到指针(+120,+80) ∧ **对角世界坐标不动**（<1.5px）" % label,
              abs(ddx - 120) < 4 and abs(ddy - 80) < 4
              and abs(dfx) < 1.5 and abs(dfy) < 1.5,
              "被拖的角 (%+.1f,%+.1f)（期望 +120,+80）｜**定点** (%+.2f,%+.2f)（期望 0,0）"
              % (ddx, ddy, dfx, dfy))
        s.chk("E21c %s 拖后包围盒变化 = 拖拽量（形状没被重新生成：pts 点数不变）" % label,
              abs(t1["w"] - (t0["w"] + 120)) < 4 and abs(t1["h"] - (t0["h"] + 80)) < 4
              and t1["npts"] == t0["npts"],
              "%.1fx%.1f → %.1fx%.1f（期望 %.1fx%.1f）｜pts %s→%s"
              % (t0["w"], t0["h"], t1["w"], t1["h"], t0["w"] + 120, t0["h"] + 80,
                 t0["npts"], t1["npts"]))
        s.chk("E22 ★%s 拖后**物理体**同步（parts 包围盒 ≈ 包围盒 + 2·墨厚）" % label,
              abs(t1["mbW"] - (t1["w"] + 2 * t1["ink"])) < 3.0
              and abs(t1["mbH"] - (t1["h"] + 2 * t1["ink"])) < 3.0,
              "物理体 %.1fx%.1f｜期望 %.1fx%.1f（%.1f + 2×%.2f）｜parts=%s"
              % (t1["mbW"], t1["mbH"], t1["w"] + 2 * t1["ink"], t1["h"] + 2 * t1["ink"],
                 t1["w"], t1["ink"], t1["nparts"]))

        tr1 = pg.evaluate(JS_TRACEPATH)
        eOK = (len(tr1["ell"]) == 1 and "ellipse" in tr1["calls"] and "arc" not in tr1["calls"]
               and abs(tr1["ell"][0][0] - t1["rx"]) < 1e-6 and abs(tr1["ell"][0][1] - t1["ry"]) < 1e-6
               and abs(t1["rx"] - t1["ry"]) > 0.5)
        s.chk("E23 ★%s 被轴向拉伸后弧改走 `ellipse`（rx≠ry，不再当正圆画）" % label,
              eOK,
              "calls=%s rx/ry=(%.2f,%.2f)（B.arcs: %.2f,%.2f）｜原始 r=%.2f"
              % (tr1["calls"], tr1["ell"][0][0] if tr1["ell"] else -1,
                 tr1["ell"][0][1] if tr1["ell"] else -1,
                 t1["rx"] or -1, t1["ry"] or -1, t1["r"] or -1))
        pg.evaluate("()=>{wEnterEdit(__B,false);}")

    # ---------- E24：**转过角度之后**再改尺寸 ⇒ 物理体与渲染仍重合 ----------
    # ★★这条是「判据必须钉住**结构**、不能只钉末态」的教训：上面 E21~E23 全在 `th=0` 下测，
    #   而 `trough/tub/ring` 走 `segCompound`（`bndSegs` → `bndPts` **按 `B.th` 旋转**取世界顶点），
    #   `buildMatterBody` 末尾又 `setAngle(mb, prevTh)` 转一次 ⇒ 调用方不把 `B.th` 归零就会被
    #   转**两遍**。★实测（`_tmp_probe_tubrot.py`，把体拧到 40° 再改尺寸）：
    #     物理顶点到渲染中线的最大间隙  3.29px（正常）→ **177.78px**（凹槽）/ **203.60px**（半凹槽）
    #   而**环是圆的** ⇒ 量**位置**量不出来（实测 part 中心只有 0.09px 偏差），
    #   只有量 **part 的朝向** 才看得见：实测差 **+40.00°**（正好等于拧的角度）。
    #   口径出处：`arcResample` 里明写「建体必须在 th=0 下做；姿态通过 rebuildWBody 的第二个
    #   参数带进去」—— 这条纪律对**所有走 segCompound 的形状**都成立，不只弧。
    print()
    for shape, label in (("tub", "凹槽"), ("trough", "半凹槽"), ("ring", "圆环")):
        pg.evaluate("""(sh)=>{
          clearAll(); GRAV=2600;
          var r=shapeDefault(sh,600,300);
          var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:true,notch:r.notch,ell:r.ell,arcs:r.arcs});
          window.__B=B; B.th=40*Math.PI/180;
          if(B.mb){Matter.Body.setAngle(B.mb,B.th);Matter.Sleeping.set(B.mb,false);}
          openParams(B,null);
          return true;
        }""", shape)
        pg.wait_for_timeout(300)
        pg.locator("#psize [data-sizesw]").click(timeout=8000)
        pg.wait_for_timeout(250)
        pg.evaluate("()=>{var p=document.getElementById('pbox');p.style.left='20px';p.style.top='20px';}")
        pg.wait_for_timeout(200)
        pg.evaluate("""(sh)=>{
          if(sh==='ring'){var rr=wRingRadii(__B);wSetRing(__B,rr.rIn+15,rr.rOut);}
          else{var cs=wTubCorners(__B);wSetTubCorner(__B,2,cs[2][0]+90,cs[2][1]+60);}
        }""", shape)
        pg.wait_for_timeout(300)
        al = pg.evaluate(JS_ALIGN)
        s.chk("E24 ★%s 拧到 40° 后再改尺寸 ⇒ 物理体分段**朝向**与渲染一致（<1°）∧ 中心重合" % label,
              al["maxAngErr"] < 1.0 and al["maxPosErr"] < 0.6
              and abs((al["mbAng"] or 0) - 40 * math.pi / 180) < 0.01,
              "最大角差 %.2f°（期望 <1）｜最大中心距 %.3fpx（期望 <0.6）｜mbAng=%.4f rad（期望 %.4f）"
              % (al["maxAngErr"], al["maxPosErr"], al["mbAng"] or -9, 40 * math.pi / 180))
        pg.evaluate("()=>{wEnterEdit(__B,false);}")

    # ---------- E25：存档往返 —— 瞬态编辑态**不许**被带回来，几何**必须**能带回来 ----------
    # 起因：`scnState` 是**通用捕获 + 黑名单**（`SCN_BLK`，设计口径「将来新加的字段自动被保存」）
    #   ⇒ R143-e 新加的 `wedit`/`editLock` 默认会被存进存档。而它们是**瞬态交互态**：
    #     · `wedit` 读回来 ⇒ 参数面板显示成「还开着」；
    #     · `editLock` 读回来 ⇒ `rebuildWBody` 按它决定重建后是否保持 static ⇒ 读档后的重建把物体**钉死**。
    #   ⇒ 三个键加进 `SCN_BLK`。★反向也要守住：`B.rad`（圆轨半径）与 `B.arcs`（含 `rx/ry`）是**几何**，
    #     **必须能存回来**（黑名单别拦多 —— 拦多了就是「存档丢尺寸」）。
    #   ★负对照（本判据的牙）：`_tmp_mut_scn_noblk.html`（把那三个键从黑名单里去掉）
    #     ⇒ 实测读档后 `wedit=True` / `editLock=True`，判据红。
    print()
    sc = pg.evaluate(JS_SCN)
    if sc.get("err"):
        s.chk("E25 存档往返：瞬态编辑态不带回 ∧ 几何带回来", False, str(sc))
    else:
        w = sc["want"]
        s.chk("E25a 存档往返：开着编辑尺寸存盘 ⇒ 读回来**不在编辑态**（瞬态态被黑名单拦住）",
              (not sc["wedit"]) and (not sc["editLock"]) and (not sc["wasFixed"]),
              "wedit=%s editLock=%s _wWasFixed=%s（都应为 False）"
              % (sc["wedit"], sc["editLock"], sc["wasFixed"]))
        s.chk("E25b 存档往返：**几何**照样带回来（拉伸过的弧 rx/ry ∧ 圆轨半径 rad）",
              sc["rx"] is not None and sc["ry"] is not None and sc["ink"] is not None
              and abs(sc["rx"] - w["rx"]) < 1e-6 and abs(sc["ry"] - w["ry"]) < 1e-6
              and abs(sc["ink"] - w["rad"]) < 1e-6,
              "tub rx/ry %.2f/%.2f（存盘 %.2f/%.2f）｜ring rad %.3f（存盘 %.3f）"
              % (sc["rx"] or -1, sc["ry"] or -1, w["rx"], w["ry"], sc["ink"] or -1, w["rad"]))

    print("R143ESIZE_ALL_OK:", not s.failed)
