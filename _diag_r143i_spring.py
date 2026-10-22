# -*- coding: utf-8 -*-
"""诊断（不入册）：弹簧「虚空吸附」到底有没有视觉间隙 —— 直接从 canvas 像素量。

用户逐字（2026-10-15，第二轮）：
> 「这个bug还是没有解决啊……你看这都没固定到物体上，有一定距离，虚空吸附啊」
（第三轮又说「这个也没有被修复」。）

为什么要**量像素**而不是量几何：`_verify_r143h.py` 的 A 组量的是「端点 ↔ 宿主几何轮廓」，
改后已经是 0.00px。可用户看到的是**画出来的东西** —— 端点画成一个 r=4.4 的实心点，
宿主画成一条 3px 宽的墨线，两者之间只要有一条白缝，人眼就读成「没连上」。

所以本诊断做的是：从端点点心沿「指向宿主质心」的方向采样 canvas，
输出**墨/白游程**，直接看有没有白缝、缝有多宽。同时给出几何距离做对照。

用法：python _diag_r143i_spring.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = "index.html"

SETUP = r"""(cfg)=>{
  /* ---- 清场 ---- */
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;                                  /* 冻住：诊断只要静态画面 */
  if(typeof PHYS_MODE!=='undefined')PHYS_MODE='uni';

  window.__distOutline=function(H,P){
    var c=Math.cos(H.th||0),s=Math.sin(H.th||0);
    var pts=H.ptsF||H.pts||[];if(!pts.length)return -1;
    var n=pts.length,last=H.closed?n:n-1,best=1e9;
    for(var i=0;i<last;i++){
      var a=pts[i],b=pts[(i+1)%n];
      var ax=H.x+a[0]*c-a[1]*s, ay=H.y+a[0]*s+a[1]*c;
      var bx=H.x+b[0]*c-b[1]*s, by=H.y+b[0]*s+b[1]*c;
      var ex=bx-ax,ey=by-ay,L2=ex*ex+ey*ey;
      var t=L2>0?((P.x-ax)*ex+(P.y-ay)*ey)/L2:0; t=t<0?0:(t>1?1:t);
      var d=Math.hypot(P.x-(ax+ex*t),P.y-(ay+ey*t));
      if(d<best)best=d;
    }
    return best;
  };
  /* 从 P 沿 dir 走到 maxD，采样 canvas 像素，返回墨色游程 [[d0,d1],...]（世界 px = canvas px） */
  window.__runs=function(P,dir,maxD){
    var g=cvx.getImageData(0,0,cv.width,cv.height);
    var W=cv.width,HH=cv.height,out=[],cur=null,step=0.4;
    for(var d=0;d<=maxD;d+=step){
      var x=Math.round(P.x+dir[0]*d),y=Math.round(P.y+dir[1]*d);
      if(x<0||y<0||x>=W||y>=HH)break;
      var o=(y*W+x)*4;
      /* ★canvas 是**透明底**（纸色来自 CSS）：没画到的地方读回来是 rgba(0,0,0,0)，
         只看亮度会把整条射线都判成墨（第一版就是这么得出「[0,119.6] 一整段墨」的假象）。 */
      var A=g.data[o+3];
      var lum=(g.data[o]*0.299+g.data[o+1]*0.587+g.data[o+2]*0.114);
      var ink=(A>40)&&(lum<170);
      if(ink){ if(!cur)cur=[d,d]; else cur[1]=d; }
      else if(cur){ out.push([+cur[0].toFixed(1),+cur[1].toFixed(1)]); cur=null; }
    }
    if(cur)out.push([+cur[0].toFixed(1),+cur[1].toFixed(1)]);
    return out;
  };

  function circPts(cx,cy,R,n){var a=[];n=n||32;
    for(var i=0;i<n;i++){var t=i*2*Math.PI/n;a.push([cx+R*Math.cos(t),cy+R*Math.sin(t)]);}return a;}

  /* ---- 宿主 ---- */
  var H=null;
  if(cfg.host==='circle'){
    H=mkBoundary(circPts(cfg.cx,cfg.cy,cfg.R),{shape:'circle',closed:true});
    if(H){H.wshape='circle';H.rad=cfg.R;}
  }else if(cfg.host==='tri'){
    H=mkBoundary([[cfg.cx,cfg.cy-cfg.R],[cfg.cx-cfg.R*0.9,cfg.cy+cfg.R*0.7],
                  [cfg.cx+cfg.R*0.9,cfg.cy+cfg.R*0.7]],{shape:'poly',closed:true});
  }else{ /* rect */
    var hw=cfg.hw,hh=cfg.hh;
    H=mkBoundary([[cfg.cx-hw,cfg.cy-hh],[cfg.cx+hw,cfg.cy-hh],
                  [cfg.cx+hw,cfg.cy+hh],[cfg.cx-hw,cfg.cy+hh]],
                 {shape:'poly',closed:true});
  }
  if(!H)return {err:'no-host'};
  H.fixed=true;try{if(H.mb)Matter.Body.setStatic(H.mb,true);}catch(e){}

  /* ---- 弹簧：先造出来，再把锚端**显式**摆到目标点（模拟「用户拖到那里」） ---- */
  var S=makeSpring(cfg.cx+400,cfg.cy-400,cfg.cx+400+180,cfg.cy-400);
  if(!S)return {err:'no-spring'};
  var ax=cfg.ax,ay=cfg.ay;
  S.e0={x:ax,y:ay};
  S.e1={x:ax+180,y:ay};      /* 另一端先放在右边，方向不影响锚端测量 */
  S.anc[0]={B:H};S.anc[1]=null;
  if(typeof springAnchorOffset==='function')springAnchorOffset(S,0);
  if(typeof springSyncEnds==='function')springSyncEnds(S);
  try{if(S.mb)Matter.Body.setStatic(S.mb,true);}catch(e){}
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);

  window.__S=S;window.__H=H;
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  return {ok:true,host:cfg.host,
          e0:{x:+S.e0.x.toFixed(2),y:+S.e0.y.toFixed(2)},
          hostPose:{x:+H.x.toFixed(2),y:+H.y.toFixed(2),th:+(H.th||0).toFixed(4)}};
}"""

MEASURE = r"""()=>{
  var S=window.__S,H=window.__H,P={x:S.e0.x,y:S.e0.y};
  var c=Math.cos(H.th||0),s=Math.sin(H.th||0);
  /* 方向：端点 → 宿主质心 */
  var dx=H.x-P.x,dy=H.y-P.y,L=Math.hypot(dx,dy)||1;
  var dir=[dx/L,dy/L];
  var runs=window.__runs(P,dir,Math.min(140,L+60));
  return {P:{x:+P.x.toFixed(2),y:+P.y.toFixed(2)},
          dir:[+dir[0].toFixed(4),+dir[1].toFixed(4)],
          distOutline:+window.__distOutline(H,P).toFixed(2),
          runs:runs};
}"""


def main():
    cases = [
        ("矩形 120x120（用户截图里的方块），锚在右边中点", dict(host="rect", cx=700, cy=400, hw=60, hh=60, ax=760, ay=400)),
        ("矩形 120x120，锚在右边中点**内侧 6px**（R143-h 的 _keepIn 分支）", dict(host="rect", cx=700, cy=400, hw=60, hh=60, ax=754, ay=400)),
        ("矩形 120x120，锚在右边中点**外侧 8px**（走最近的表面点）", dict(host="rect", cx=700, cy=400, hw=60, hh=60, ax=768, ay=400)),
        ("矩形 120x120，锚在上边中点", dict(host="rect", cx=700, cy=400, hw=60, hh=60, ax=700, ay=340)),
        ("矩形 120x120，锚在角点附近", dict(host="rect", cx=700, cy=400, hw=60, hh=60, ax=752, ay=352)),
        ("圆 R=60，锚在右边中点", dict(host="circle", cx=700, cy=400, R=60, ax=760, ay=400)),
        ("三角形 R=60，锚在右边", dict(host="tri", cx=700, cy=400, R=60, ax=754, ay=420)),
    ]
    with Suite(html=HTML, viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        for name, cfg in cases:
            r = pg.evaluate(SETUP, cfg)
            pg.wait_for_timeout(120)
            m = pg.evaluate(MEASURE)
            print("=" * 100)
            print("·", name)
            print("   setup:", r)
            print("   端点 %s   几何距轮廓 %.2f px" % (m["P"], m["distOutline"]))
            # 游程解释：第 1 段是端点圆点（r=4.4），第 2 段应当是宿主墨线
            runs = m["runs"]
            print("   墨色游程:", runs)
            if len(runs) >= 2:
                gap = runs[1][0] - runs[0][1]
                print("   >>> 端点圆点与下一段墨线之间的**白缝** = %.1f px" % gap)
            else:
                print("   >>> 只有 %d 段墨（端点圆点与宿主墨线连成一片 ⇒ 无白缝）" % len(runs))
        pg.screenshot(path="_diag_r143i_spring_shot.png")
    print("shot: _diag_r143i_spring_shot.png")


if __name__ == "__main__":
    main()
