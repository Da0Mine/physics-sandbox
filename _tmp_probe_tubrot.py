# -*- coding: utf-8 -*-
"""探针：**转过角度的**凹槽/半凹槽（以及圆环）在尺寸编辑后，「物理体」与「渲染几何」还重合吗？

起因：`buildMatterBody` 的 `trough/tub/ring/arc` 支走 `bndSegs` → `bndPts`，而 `bndPts` **按
`B.th` 旋转**；函数末尾又 `setAngle(mb, prevTh)` 转一次 ⇒ 若调用方没在重建前把 `B.th` 清零，
体就会被转 **两次**（渲染一次、物理两次）。`arcResample` 里明写着「建体必须在 th=0 下做」，
所以本探针量：尺寸编辑的各个出口有没有照这条办。

量法：把物理体**所有 part 的顶点**逐个拿去量「到渲染中线折线的最短距离」，取最大值。
  · 重合 ⇒ 最大值 ≈ 墨半厚（2.33） + 弧折线矢高（<1）
  · 转了两次 ⇒ 几十~几百 px（形状整体错位）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

JS_MAKE = r"""(sh)=>{
  clearAll(); GRAV=2600;
  var r=shapeDefault(sh,600,300);
  var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:true,notch:r.notch,ell:r.ell,arcs:r.arcs});
  window.__B=B; openParams(B,null);
  return {ok:!!B.mb,npts:B.pts.length};
}"""

# 把体转过角度（与「用户拧过旋转手柄」等价：B.th + Matter angle 一起写）
JS_ROT = r"""(deg)=>{
  var B=__B,th=deg*Math.PI/180;
  B.th=th;
  if(B.mb){Matter.Body.setAngle(B.mb,th);Matter.Sleeping.set(B.mb,false);}
  return {th:B.th};
}"""

# 物理 vs 渲染的最大间隙
JS_GAP = r"""
()=>{
  var B=__B;
  var wp=bndPts(B),n=wp.length,i,k;
  function d2seg(px,py,ax,ay,bx,by){
    var ex=bx-ax,ey=by-ay,L2=ex*ex+ey*ey;
    var t=L2>0?((px-ax)*ex+(py-ay)*ey)/L2:0;
    t=Math.max(0,Math.min(1,t));
    return Math.hypot(px-(ax+t*ex),py-(ay+t*ey));
  }
  var parts=(B.mb&&B.mb.parts)||[],mx=0,mxc=0;
  for(i=1;i<parts.length;i++){
    var c=parts[i].position,best=1e18;
    for(var j=0;j<n;j++){
      var a2=wp[j],b2=wp[(j+1)%n];
      var d2=d2seg(c.x,c.y,a2[0],a2[1],b2[0],b2[1]);
      if(d2<best)best=d2;
    }
    if(best>mxc)mxc=best;
  }
  for(i=0;i<parts.length;i++){
    var vv=parts[i].vertices||[];
    for(k=0;k<vv.length;k++){
      var best=1e18;
      for(var j=0;j<n;j++){
        var a=wp[j],b=wp[(j+1)%n];
        var d=d2seg(vv[k].x,vv[k].y,a[0],a[1],b[0],b[1]);
        if(d<best)best=d;
      }
      if(best>mx)mx=best;
    }
  }
  return {gap:mx, gapC:mxc, npts:n, nparts:parts.length,
          th:B.th, mbAng:B.mb?B.mb.angle:null,
          bx:B.x, by:B.y, mbx:B.mb?B.mb.position.x:null, mby:B.mb?B.mb.position.y:null};
}
"""

JS_EDIT_OPEN = r"""()=>{
  var B=__B;
  openParams(B,null);
  wEnterEdit(B,true);
  return {wedit:!!B.wedit,th:B.th};
}"""

JS_RESIZE = r"""(kind)=>{
  var B=__B,q=wBoxOf(B),cs=wTubCorners(B),c=cs[0];
  var target=[cs[2][0]+90, cs[2][1]+60];        // 拖 2 号角（对角 = 0 号）
  wSetTubCorner(B,2,target[0],target[1]);
  return true;
}"""

with Suite(viewport=(1400, 1200), html="index.html") as s:
    pg = s.page
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(s.url)
    pg.wait_for_function("typeof wSetTubCorner === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    for shape in ("tub", "trough", "ring"):
        for deg in (0, 40):
            pg.evaluate(JS_MAKE, shape)
            pg.wait_for_timeout(250)
            pg.evaluate(JS_ROT, deg)
            pg.wait_for_timeout(150)
            a = pg.evaluate(JS_GAP)
            if shape == "ring":
                pg.evaluate("""()=>{var rr=wRingRadii(__B);wSetRing(__B,rr.rIn+15,rr.rOut);}""")
            else:
                pg.evaluate(JS_RESIZE, "tub")
            pg.wait_for_timeout(250)
            b = pg.evaluate(JS_GAP)
            print("%-7s th=%3d°  改尺寸前 gap=%7.2f  →  改后 gap=%7.2f  part中心=%7.2f  (npts=%s parts=%s)  mbAng=%.3f"
                  % (shape, deg, a["gap"], b["gap"], b["gapC"], b["npts"], b["nparts"], b["mbAng"]))
    print("pageerrors:", errs[:3])
