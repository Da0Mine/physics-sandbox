# -*- coding: utf-8 -*-
"""诊断（不入册）：`hostInsideInk` 在**体外**会不会误判为「内部」。

动机（R143-i 追查弹簧「虚空吸附」）：
R143-h 为了治「吸附改写了弹簧长度」，在两条吸附入口都加了
    var _keepIn = (B.kind==='S'&&!B.hinge) && hostInsideInk(hit, e.x, e.y);
    if(q && !_keepIn){ e.x=q.x; e.y=q.y; }      // 只在**体外**才搬到表面
⇒ 只要 `hostInsideInk` 对**体外**的点返回 true，端点就**不搬**、锚点被记在体外
   ⇒ 画面上锚点圆点离物体边缘有一段距离 = 用户说的「没固定到物体上，虚空吸附」。

本诊断：绕宿主一圈，从边界往外每 0.5px 问一次 `hostInsideInk`，
报「体外多远开始判 false」（正确值应当 ≈0.0，因为边界外即体外）。
★注意 `hostInsideInk` 是**几何**判据（射线奇偶），画出来的墨线有 3px 宽，
  所以「视觉上还在墨里」的范围是 0~1.5px，用 2.5px 作红线。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

SETUP = r"""(cfg)=>{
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
  }else if(cfg.host==='pen'){          /* 手画闭合多边形（含重复末点，模拟笔画闭合） */
    var p=[[640,340],[760,340],[760,460],[640,460]];p.push([640,340]);
    H=mkBoundary(p,{closed:true});
  }else if(cfg.host==='open'){
    H=mkBoundary([[640,400],[700,400],[760,400]],{closed:false});
  }else{
    H=mkBoundary([[640,340],[760,340],[760,460],[640,460]],{shape:'poly',closed:true});
  }
  if(!H)return {err:'no-host'};
  H.fixed=true;try{if(H.mb)Matter.Body.setStatic(H.mb,true);}catch(e){}
  window.__H=H;
  /* 真实轮廓：ptsF 世界变换 */
  window.__outlinePt=function(H,ang){
    var c=Math.cos(H.th||0),s=Math.sin(H.th||0);
    var pts=H.ptsF||H.pts||[];var n=pts.length;
    var a=pts[0],b=pts[1];
    var ax=H.x+a[0]*c-a[1]*s, ay=H.y+a[0]*s+a[1]*c;
    var bx=H.x+b[0]*c-b[1]*s, by=H.y+b[0]*s+b[1]*c;
    var ex=bx-ax,ey=by-ay;return {x:ax,y:ay,ex:ex,ey:ey};
  };
  return {ok:true,closed:!!H.closed};
}"""

PROBE = r"""()=>{
  var H=window.__H;
  /* 用一个简单的办法：沿 72 个方向的**射线**从质心向外走，找最后一个 hostInsideInk 为 true 的半径；
     再与「真实轮廓在该方向的半径」相减 ⇒ 差 = 体外被判成内部的深度。 */
  var res=[];
  for(var k=0;k<72;k++){
    var a=k*2*Math.PI/72,ux=Math.cos(a),uy=Math.sin(a);
    /* 轮廓半径：沿射线找所有边交点，取最外一个 */
    var c=Math.cos(H.th||0),s=Math.sin(H.th||0);
    var pts=H.ptsF||H.pts||[],n=pts.length,last=H.closed?n:n-1,R=0;
    for(var i=0;i<last;i++){
      var p1=pts[i],p2=pts[(i+1)%n];
      var ax=H.x+p1[0]*c-p1[1]*s, ay=H.y+p1[0]*s+p1[1]*c;
      var qx=H.x+p2[0]*c-p2[1]*s, qy=H.y+p2[0]*s+p2[1]*c;
      var ex=qx-ax,ey=qy-ay,den=ux*ey-uy*ex;
      if(Math.abs(den)<1e-9)continue;
      var t=((ax-H.x)*ey-(ay-H.y)*ex)/den;
      var v=((ax-H.x)*uy-(ay-H.y)*ux)/den;
      if(t>0&&v>=0&&v<=1&&t>R)R=t;
    }
    /* 找「最后一个判为内部」的半径 */
    var lastIn=0;
    for(var r=0;r<=R+20;r+=0.25){
      var px=H.x+ux*r,py=H.y+uy*r;
      var ins=false;try{ins=hostInsideInk(H,px,py);}catch(e){}
      if(ins)lastIn=r;
    }
    res.push(+(lastIn-R).toFixed(2));
  }
  var mx=-1e9,mn=1e9,sm=0,cnt=0,pos=0;
  for(var i=0;i<res.length;i++){var v=res[i];
    if(v>mx)mx=v; if(v<mn)mn=v; sm+=v; cnt++; if(v>0.01)pos++;}
  return {n:cnt,max:+mx.toFixed(2),min:+mn.toFixed(2),mean:+(sm/cnt).toFixed(2),
          outsideWrong:pos, samples:res};
}"""


def main():
    with Suite(html="index.html", viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        for host, label in [("poly", "矩形 poly"), ("pen", "矩形（末点重复＝手画笔画）"),
                            ("circle", "圆"), ("tri", "三角形"), ("open", "开笔画（横线）")]:
            r = pg.evaluate(SETUP, {"host": host})
            pg.wait_for_timeout(60)
            m = pg.evaluate(PROBE)
            print("%-26s closed=%-5s  轮廓外仍判「内部」: max=%.2f mean=%.2f  "
                  "超 0.01px 的方向数=%d/%d"
                  % (label, r.get("closed"), m["max"], m["mean"], m["outsideWrong"], m["n"]))
            if m["max"] > 0.01:
                print("      样本:", m["samples"])


if __name__ == "__main__":
    main()
