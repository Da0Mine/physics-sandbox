# -*- coding: utf-8 -*-
"""探针：`wSetTubCorner` 末尾那段「定点扳回」到底拦的是什么？
量三件事：
  A 单次调用后，**定点**（对角）的世界坐标漂多少
  B 连拖 30 次（模拟拖动中每帧一次）后，定点累计漂多少 —— 「累积漂移」是那段代码的唯一理由
  C 连拖 30 次后，物理体分段与渲染中线还重合吗
用法：`python _tmp_probe_tubsnap.py [index.html]`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

JS_MAKE = r"""(deg)=>{
  clearAll(); GRAV=2600;
  var r=shapeDefault('tub',600,300);
  var B=mkBoundary(r.pts,{shape:'tub',rad:r.rad,closed:true,notch:r.notch,ell:r.ell,arcs:r.arcs});
  window.__B=B;
  if(deg){B.th=deg*Math.PI/180;Matter.Body.setAngle(B.mb,B.th);}
  wEnterEdit(B,true);
  return {ok:!!B.mb};
}"""

JS_ANCHOR = r"""
()=>{
  var B=__B,cs=wTubCorners(B),c=Math.cos(B.th||0),s=Math.sin(B.th||0);
  function W(p){return [B.x+p[0]*c-p[1]*s, B.y+p[0]*s+p[1]*c];}
  return {fixed:W(cs[0]), dragged:W(cs[2]), w:Math.abs(cs[2][0]-cs[0][0]),
          h:Math.abs(cs[2][1]-cs[0][1]), bx:B.x, by:B.y, th:B.th,
          mbx:B.mb?B.mb.position.x:null, mby:B.mb?B.mb.position.y:null};
}"""

# 连拖 30 次：每次都把 2 号角拖到「定点 + 固定向量」的位置（模拟手指停在原地不动）
JS_DRAG30 = r"""
()=>{
  var B=__B,cs=wTubCorners(B),c=Math.cos(B.th||0),s=Math.sin(B.th||0);
  var fixedW=[B.x+cs[0][0]*c-cs[0][1]*s, B.y+cs[0][0]*s+cs[0][1]*c];
  var tx=cs[2][0]+150, ty=cs[2][1]+100;          // 本地目标（= 把角拖出去 150/100）
  for(var i=0;i<30;i++){wSetTubCorner(B,2,tx,ty);}
  return true;
}
"""

JS_GAP = r"""
()=>{
  var B=__B,wp=bndPts(B),n=wp.length,i,k;
  function d2seg(px,py,ax,ay,bx,by){
    var ex=bx-ax,ey=by-ay,L2=ex*ex+ey*ey;
    var t=L2>0?((px-ax)*ex+(py-ay)*ey)/L2:0;
    t=Math.max(0,Math.min(1,t));
    return Math.hypot(px-(ax+t*ex),py-(ay+t*ey));
  }
  var parts=(B.mb&&B.mb.parts)||[],mx=0;
  for(i=1;i<parts.length;i++){
    var c=parts[i].position,best=1e18;
    for(var j=0;j<n;j++){var a=wp[j],b=wp[(j+1)%n];
      var d=d2seg(c.x,c.y,a[0],a[1],b[0],b[1]);if(d<best)best=d;}
    if(best>mx)mx=best;
  }
  return {gap:mx};
}
"""

with Suite(viewport=(1400, 1200), html=HTML) as s:
    pg = s.page
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(s.url)
    pg.wait_for_function("typeof wSetTubCorner === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    for deg in (0, 40):
        pg.evaluate(JS_MAKE, deg)
        pg.wait_for_timeout(250)
        a0 = pg.evaluate(JS_ANCHOR)
        pg.evaluate("()=>{var cs=wTubCorners(__B);wSetTubCorner(__B,2,cs[2][0]+150,cs[2][1]+100);}")
        pg.wait_for_timeout(200)
        a1 = pg.evaluate(JS_ANCHOR)
        d1 = (a1["fixed"][0] - a0["fixed"][0], a1["fixed"][1] - a0["fixed"][1])
        pg.evaluate(JS_DRAG30)
        pg.wait_for_timeout(200)
        a2 = pg.evaluate(JS_ANCHOR)
        d2 = (a2["fixed"][0] - a1["fixed"][0], a2["fixed"][1] - a1["fixed"][1])
        g = pg.evaluate(JS_GAP)
        print("th=%3d°  单次定点漂 (%+.3f,%+.3f) ｜ 再连拖 30 次后漂 (%+.3f,%+.3f) ｜ 物理↔渲染 gap=%.3f"
              % (deg, d1[0], d1[1], d2[0], d2[1], g["gap"]))
    print("pageerrors:", errs[:3])
