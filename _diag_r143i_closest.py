# -*- coding: utf-8 -*-
"""诊断（不入册）：`hostClosestPoint`（产品算的「宿主最近表面点」）与**真实轮廓**是否一致。

动机：`_verify_r143h.py` A 组量到「吸附后端点 ↔ 宿主轮廓 = 0.00px」，可用户仍说
「没固定到物体上，有一定距离，虚空吸附」。两者要能同时成立，只有一种可能 ——
**产品吸到的那条线不是画出来的那条线**：`hostClosestPoint` 走的是 `shapeOutline(B)`，
而渲染走的是 `B.ptsF`/`bndPts`。只要两者差几个像素，几何判据全绿、画面照样有缝。

本诊断对每种宿主形状：绕一圈取 72 个方向、从体外 12px 处问 `hostClosestPoint`，
再把返回的点与「真实轮廓（`ptsF` 世界变换后）的最近点」比 —— 报最大/平均偏差。
偏差 ≈ 0 ⇒ 假设不成立；偏差稳定在某个量 ⇒ 就是它。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402


def js_setup(host, cx, cy, size):
    return r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;
  function circPts(cx,cy,R,n){var a=[];n=n||32;
    for(var i=0;i<n;i++){var t=i*2*Math.PI/n;a.push([cx+R*Math.cos(t),cy+R*Math.sin(t)]);}return a;}
  var H=null;
  if(cfg.host==='circle'){
    H=mkBoundary(circPts(700,400,60),{shape:'circle',closed:true});
    if(H){H.wshape='circle';H.rad=60;}
  }else if(cfg.host==='tri'){
    H=mkBoundary([[700,340],[646,442],[754,442]],{shape:'poly',closed:true});
  }else if(cfg.host==='open'){           /* 开笔画：一根横线 */
    H=mkBoundary([[640,400],[700,400],[760,400]],{closed:false});
  }else if(cfg.host==='round'){
    /* 圆角矩形：8 段折线近似 */
    var hw=60,hh=60,r=18,p=[];
    p.push([700-hw+r,400-hh]);p.push([700+hw-r,400-hh]);
    for(var k=0;k<=6;k++){var t=-Math.PI/2+k*(Math.PI/2)/6;
      p.push([700+hw-r+r*Math.cos(t),400-hh+r+r*Math.sin(t)]);}
    p.push([700+hw,400+hh-r]);
    for(var k2=0;k2<=6;k2++){var t2=k2*(Math.PI/2)/6;
      p.push([700+hw-r+r*Math.cos(t2),400+hh-r+r*Math.sin(t2)]);}
    p.push([700-hw+r,400+hh]);
    for(var k3=0;k3<=6;k3++){var t3=Math.PI/2+k3*(Math.PI/2)/6;
      p.push([700-hw+r+r*Math.cos(t3),400+hh-r+r*Math.sin(t3)]);}
    p.push([700-hw,400-hh+r]);
    for(var k4=0;k4<=6;k4++){var t4=Math.PI+k4*(Math.PI/2)/6;
      p.push([700-hw+r+r*Math.cos(t4),400-hh+r+r*Math.sin(t4)]);}
    H=mkBoundary(p,{shape:'poly',closed:true});
  }else{
    H=mkBoundary([[640,340],[760,340],[760,460],[640,460]],{shape:'poly',closed:true});
  }
  if(!H)return {err:'no-host'};
  H.fixed=true;try{if(H.mb)Matter.Body.setStatic(H.mb,true);}catch(e){}
  window.__H=H;
  window.__outline=function(H,P){
    var c=Math.cos(H.th||0),s=Math.sin(H.th||0);
    var pts=H.ptsF||H.pts||[];if(!pts.length)return null;
    var n=pts.length,last=H.closed?n:n-1,best=1e9,bx=0,by=0;
    for(var i=0;i<last;i++){
      var a=pts[i],b=pts[(i+1)%n];
      var ax=H.x+a[0]*c-a[1]*s, ay=H.y+a[0]*s+a[1]*c;
      var qx=H.x+b[0]*c-b[1]*s, qy=H.y+b[0]*s+b[1]*c;
      var ex=qx-ax,ey=qy-ay,L2=ex*ex+ey*ey;
      var t=L2>0?((P.x-ax)*ex+(P.y-ay)*ey)/L2:0; t=t<0?0:(t>1?1:t);
      var px2=ax+ex*t,py2=ay+ey*t;
      var d=Math.hypot(P.x-px2,P.y-py2);
      if(d<best){best=d;bx=px2;by=py2;}
    }
    return {d:best,x:bx,y:by};
  };
  return {ok:true,closed:!!H.closed,rad:H.rad||0};
}"""


SCAN = r"""()=>{
  var H=window.__H,out=[],miss=0;
  for(var k=0;k<72;k++){
    var a=k*2*Math.PI/72;
    var dx=Math.cos(a),dy=Math.sin(a);
    /* 从宿主外侧 12px 处朝质心方向问一次 */
    var px=H.x+dx*(140),py=H.y+dy*(140);
    var q=null;
    try{q=hostClosestPoint(H,px,py);}catch(e){}
    if(!q){miss++;continue;}
    var truth=window.__outline(H,q);
    if(!truth){miss++;continue;}
    out.push([+q.x.toFixed(2),+q.y.toFixed(2),+truth.d.toFixed(2),+(H.closed?1:0)]);
  }
  var ds=out.map(function(o){return o[2];});
  var mx=0,sm=0;
  for(var i=0;i<ds.length;i++){if(ds[i]>mx)mx=ds[i];sm+=ds[i];}
  return {n:out.length,miss:miss,max:+mx.toFixed(2),
          mean:+(ds.length?sm/ds.length:0).toFixed(2),
          worst:out.slice().sort(function(A,B){return B[2]-A[2];}).slice(0,3)};
}"""


def main():
    with Suite(html="index.html", viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        for host, label in [("rect", "矩形 120x120"), ("circle", "圆 R=60"),
                            ("tri", "三角形"), ("round", "圆角矩形"),
                            ("open", "开笔画（横线）")]:
            r = pg.evaluate(js_setup(host, 700, 400, 60), {"host": host})
            pg.wait_for_timeout(60)
            m = pg.evaluate(SCAN)
            print("%-18s closed=%s  n=%d miss=%d  max=%.2f mean=%.2f  worst=%s"
                  % (label, r.get("closed"), m["n"], m["miss"], m["max"], m["mean"], m["worst"]))


if __name__ == "__main__":
    main()
