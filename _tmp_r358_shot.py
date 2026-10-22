# -*- coding: utf-8 -*-
"""_tmp_r358_shot.py —— R132-9o 的 UI 自测截图：铰链销落在三角顶点上时的画面。

看什么：① 铰链（销）画在哪、有没有明显"飞出去"；② 板与三角的姿态是否合理；
        ③ 板底边与三角顶点的接触是否看起来"贴着"而不是互埋。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = sys.argv[2] if len(sys.argv) > 2 else "_r358_hinge_apex.png"

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var gY=groundY, ax=700, ay=gY-120, hgt=gY-6-ay;
  var half=Math.tan(36.25*Math.PI/180)*hgt;
  var tri=mkBoundary([[ax,ay],[ax+half,gY-6],[ax-half,gY-6]],{shape:'poly',closed:true});
  tri.fixed=true;try{Matter.Body.setStatic(tri.mb,true);}catch(e){}
  Matter.Sleeping.set(tri.mb,false);Matter.Body.setAngle(tri.mb,0);tri.th=0;
  var L=420,T=26,cx=ax+88,cy=ay-13;
  var plank=mkBoundary([[cx-L/2,cy-T/2],[cx+L/2,cy-T/2],[cx+L/2,cy+T/2],[cx-L/2,cy+T/2]],
                       {shape:'poly',closed:true});
  plank.th=0;Matter.Body.setAngle(plank.mb,0);Matter.Sleeping.set(plank.mb,false);
  var q0=hostCornerSnapPoint(tri,ax,ay)||hostClosestPoint(tri,ax,ay)||{x:ax,y:ay};
  var q0p=hingeSurfacePoint(tri,q0);
  var H=makeHinge(ax,ay);
  H.e0.x=q0p.x;H.e0.y=q0p.y;H.anc[0]={B:tri};springAnchorOffset(H,0);
  var q1=hingeSurfacePoint(plank,hostClosestPoint(plank,ax,ay)||{x:ax,y:ay});
  H.e1.x=q1.x;H.e1.y=q1.y;H.anc[1]={B:plank};springAnchorOffset(H,1);
  refreshSpringGeom(H);ensureMatter();
  try{if(H.mb)Matter.Sleeping.set(H.mb,false);}catch(e){}
  window.__T=tri;window.__P=plank;window.__H=H;
  /* 把吸附预览红点也画出来（走产品的绘制入口），并放大到顶点附近便于肉眼看 */
  return {ok:true,corner:[+q0.x.toFixed(2),+q0.y.toFixed(2)],
          anchor:[+q0p.x.toFixed(2),+q0p.y.toFixed(2)]};}"""


def main():
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        print("[setup] %s" % r.build(FIX))
        r.tick(240)
        pg.screenshot(path=OUT)
        print("shot -> %s" % OUT)
        # 再拍一张：销附近 4× 放大（用 canvas 的 imageSmoothing 关掉，靠 CSS 缩放）
        pg.evaluate("""()=>{
          var cv=document.querySelector('#cv');
          var wrap=document.createElement('div');
          wrap.id='__zoom';
          wrap.style.cssText='position:fixed;left:10px;top:10px;width:320px;height:320px;'
            +'z-index:99999;border:2px solid #e33;background:#fff;overflow:hidden';
          var c2=document.createElement('canvas');
          c2.width=320;c2.height=320;
          var g=c2.getContext('2d');
          g.imageSmoothingEnabled=false;
          g.drawImage(cv,690,600,80,80,0,0,320,320);
          wrap.appendChild(c2);
          document.body.appendChild(wrap);
          return 1;}""")
        pg.screenshot(path=OUT.replace(".png", "_zoom.png"))
        print("shot -> %s" % OUT.replace(".png", "_zoom.png"))
        print("TMP_R358_DONE")


main()
