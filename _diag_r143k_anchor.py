# -*- coding: utf-8 -*-
"""诊断（不入册）：形状改尺寸后，挂在它上面的**杆/弹簧锚点**是不是还贴在边界上。

用户逐字（2026-10-15 第五批）：
> 「还有一个bug，就是当那些形状上面固定了像弹簧，杆，绳这类模型后，再调节大小，会导致
>   固定点偏移或者**移到物体内**，修改一下自适应，让其能**始终跟着边界走**」

夹具（全部走产品自己的函数，不手写锚点）：
  · 形状 = `shapeDefault(shape,…)` + `mkBoundary`（与形状工具落体同一条路）
  · 杆   = `makeRod` 放在形状右边，端点在墨迹 15px 内 ⇒ 调 `rodTryAnchor(rod)`（= 松手那一步）
量三件事（`springAnchoredWorld(rod,0)` 是产品**读锚点**的唯一出口，用它当世界真值）：
  A 锚点到宿主边界的**最短距离**（贴边应 ≈0）
  B 锚点是否落在宿主**内部**（用户说的「移到物体内」）
  C 锚点相对**宿主原点**的本地坐标 + 宿主当前半宽/半径（看它有没有跟着几何变）
改尺寸前后各量一次。

末行：`R143K_ANCHOR_MEASURED: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

JS_SETUP = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;PHYS_MODE='uni';
  window.__mk=function(shape,cx,cy){
    var r=shapeDefault(shape,cx,cy);
    var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:!r.open,notch:r.notch,ell:r.ell,arcs:r.arcs});
    B._nm=shape;
    if(B.mb){Matter.Body.setStatic(B.mb,true);B.fixed=true;}
    return B;
  };
  /* 在宿主边界外侧造一根杆：**一端正好落在边界上**、另一端远在宿主之外。
     ★索引坑：`rodEndWorld(0)` 取的是 **+u 那一侧**（R100① 注释），所以「中心 = 边界点 + 85·u」
       时贴着边界的是**索引 1**、索引 0 在 170px 外。这里不跟它斗，直接把两端的距离都算出来，
       由调用方挑**真锚上的那一端**（`R.anc[i]`）来量。 */
  window.__rodAt=function(H,ang){
    if(ang==null){                                   // ★自动挑「离质心最远的边界点」方向 ——
      var bd=-1,bi=0,i;                              //   否则杆端会落进 R131-26 的质心吸附带
      for(i=0;i<H.pts.length;i++){
        var d=Math.hypot(H.pts[i][0],H.pts[i][1]);
        if(d>bd){bd=d;bi=i;}
      }
      ang=Math.atan2(H.pts[bi][1],H.pts[bi][0]);
    }
    var p=window.__bndPoint(H,ang);                  // 边界上的世界点（按方向角取）
    var ux=Math.cos(ang),uy=Math.sin(ang);
    var R=makeRod(p.x+85*ux, p.y+85*uy, 0, 0);
    R._nm='rod';
    R.th=ang;                                        // ★杆轴必须沿射线方向，否则「中心+85u」不在杆轴上
    if(R.mb)Matter.Body.setStatic(R.mb,true);
    if(typeof rodTryAnchor==='function')rodTryAnchor(R);
    return R;
  };
  /* 宿主边界上「从原点朝 ang 方向」的那个点（世界系）—— 用产品自己的 pts 走线求交 */
  window.__bndPoint=function(H,ang){
    var c=Math.cos(H.th||0),s=Math.sin(H.th||0),i;
    var wp=[];
    for(i=0;i<H.pts.length;i++){var p=H.pts[i];
      wp.push([H.x+p[0]*c-p[1]*s,H.y+p[0]*s+p[1]*c]);}
    var dx=Math.cos(ang),dy=Math.sin(ang);
    var best=null,bt=1e18,n=H.closed?wp.length:wp.length-1;
    for(i=0;i<n;i++){
      var a=wp[i],b=wp[(i+1)%wp.length];
      var ex=b[0]-a[0],ey=b[1]-a[1];
      var den=dx*ey-dy*ex;
      if(Math.abs(den)<1e-9)continue;
      var tt=((a[0]-H.x)*ey-(a[1]-H.y)*ex)/den;      // 射线参数（从原点沿 (dx,dy)）
      var uu=((a[0]-H.x)*dy-(a[1]-H.y)*dx)/den;
      if(tt>0&&uu>=0&&uu<=1&&tt<bt){bt=tt;best={x:H.x+dx*tt,y:H.y+dy*tt};}
    }
    return best;
  };
  /* 锚点世界位置（产品唯一出口）→ 到宿主边界的最短距离 + 在不在内部 */
  window.__ancInfo=function(H,E,ei){
    var aw=(typeof springAnchoredWorld==='function')?springAnchoredWorld(E,ei):null;
    if(!aw)return {err:'no-anchor'};
    var c=Math.cos(H.th||0),s=Math.sin(H.th||0),i;
    var wp=[];
    for(i=0;i<H.pts.length;i++){var p=H.pts[i];
      wp.push([H.x+p[0]*c-p[1]*s,H.y+p[0]*s+p[1]*c]);}
    var n=H.closed?wp.length:wp.length-1,dd=1e18;
    for(i=0;i<n;i++){
      var a=wp[i],b=wp[(i+1)%wp.length];
      var ex=b[0]-a[0],ey=b[1]-a[1],L2=ex*ex+ey*ey;
      var t=L2>0?((aw.x-a[0])*ex+(aw.y-a[1])*ey)/L2:0;
      if(t<0)t=0;else if(t>1)t=1;
      var qx=a[0]+ex*t,qy=a[1]+ey*t;
      var d=Math.hypot(aw.x-qx,aw.y-qy);
      if(d<dd)dd=d;
    }
    var inside=false;                                  // even-odd（只在闭合形状上有意义）
    if(H.closed){
      for(i=0,j=wp.length-1;i<wp.length;j=i++){
        var yi=wp[i][1],yj=wp[j][1];
        if((yi>aw.y)!==(yj>aw.y)){
          var xc=wp[i][0]+(aw.y-yi)/(yj-yi)*(wp[j][0]-wp[i][0]);
          if(aw.x<xc)inside=!inside;
        }
      }
    }
    var lx=c*(aw.x-H.x)+s*(aw.y-H.y), ly=-s*(aw.x-H.x)+c*(aw.y-H.y);
    return {aw:[+aw.x.toFixed(2),+aw.y.toFixed(2)],d:+dd.toFixed(3),inside:inside,
            lx:+lx.toFixed(2),ly:+ly.toFixed(2),
            ox:+(E.anc[ei].ox||0).toFixed(2),oy:+(E.anc[ei].oy||0).toFixed(2),
            rad:H.rad!=null?+H.rad.toFixed(2):null,
            wh:(function(){var q=wRectWH(H);return [+q.w.toFixed(1),+q.h.toFixed(1),+q.cx.toFixed(1),+q.cy.toFixed(1)];})()};
  };
  return {ok:true};
}"""

CASES = [
    # (形状, 射线方向(rad), 说明, 改尺寸的 JS)
    ("rect", 0.0, "矩形（右边界中点）", "var q=wRectWH(H);wSetRectSize(H,q.w+140,q.h);"),
    ("rect", 0.0, "矩形（右边界中点，**加高**）", "var q=wRectWH(H);wSetRectSize(H,q.w,q.h+120);"),
    ("circle", 0.0, "圆（右侧）", "wSetRadius(H,(H.rad||100)+60);"),
    ("circle", 0.0, "圆（**缩小**到一半）", "wSetRadius(H,(H.rad||100)*0.5);"),
    ("ring", 0.0, "圆轨（右侧）", "wSetRing(H,(H.rad||100)+60);"),
    ("tri", None, "三角形（离质心最远的顶点方向）", ""),   # 尺寸在下面按形状单独给
    ("arc", -1.05, "弧（靠端点处的弧身）", ""),
    ("tub", 0.0, "凹槽（右侧壁）", ""),
]


def main():
    tgt = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("target = %s" % tgt)
    with Suite(html=tgt, viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        st = pg.evaluate(JS_SETUP)
        if not st.get("ok"):
            print("夹具准备失败: %s" % st)
            print("R143K_ANCHOR_MEASURED:", False)
            return
        for shape, ang, label, resize in CASES:
            a = pg.evaluate("""([sh,ang])=>{
              clearAll();
              var H=window.__mk(sh,600,300);
              var R=window.__rodAt(H,ang);
              window.__H=H;window.__R=R;
              var ai=(R.anc[0]!=null)?0:((R.anc[1]!=null)?1:-1);
              window.__AI=ai;
              return {host:H._nm,anc:ai,
                      pre:(ai>=0)?window.__ancInfo(H,R,ai):null,
                      rodEnds:[rodEndWorld(R,0),rodEndWorld(R,1)]};
            }""", [shape, ang])
            print("-" * 104)
            if a["anc"] < 0:
                print("%-4s 杆端**没能锚上**（anc=%s）⇒ 本形状跳过" % (shape, a["anc"]))
                continue
            pre = a["pre"]
            print("%s %s：**索引 %d** 锚上；锚点世界=%s 到边界=%.3fpx 内部=%s 本地=(%.2f,%.2f) ox/oy=(%.2f,%.2f)"
                  % (shape, label, a["anc"], pre["aw"], pre["d"], pre["inside"], pre["lx"], pre["ly"],
                     pre["ox"], pre["oy"]))
            print("        杆两端=%s" % a["rodEnds"])
            print("        宿主 rad=%s 矩形w/h/cx/cy=%s" % (pre["rad"], pre["wh"]))
            # 改尺寸：各形状走自己的产品出口
            pg.evaluate("""([sh,resize])=>{
              var H=window.__H,R=window.__R,ai=window.__AI;
              var A=(typeof springAnchoredWorld==='function')?springAnchoredWorld(R,ai):null;
              if(sh==='tri'){
                var c=Math.cos(H.th||0),s=Math.sin(H.th||0),i;
                for(i=0;i<H.pts.length;i++){H.pts[i][0]*=1.6;H.pts[i][1]*=1.6;}
                wRefitBox(H);rebuildWBody(H,H.th);
              }else if(sh==='arc'){
                var wc=arcWorldCenter(H);
                var k=2.0;
                wSetArcRadiusAt(H, wc.x+(A.x-wc.x)*k, wc.y+(A.y-wc.y)*k);
              }else if(sh==='tub'){
                var cs=wTubCorners(H);
                var wp=wWorldOf(H,cs[2][0],cs[2][1]);       // 拖右下角（对角 = 左上角固定）
                wSetTubCorner(H,2,wp.x+160,wp.y+90);
              }else if(resize){
                eval(resize);                               // rect / circle / ring：直接用产品出口
              }
            }""", [shape, resize])
            pg.wait_for_timeout(120)
            post = pg.evaluate("()=>window.__ancInfo(window.__H,window.__R,window.__AI)")
            print("    改尺寸后：锚点世界=%s 到边界=%.3fpx **内部=%s** 本地=(%.2f,%.2f) ox/oy=(%.2f,%.2f)"
                  % (post["aw"], post["d"], post["inside"], post["lx"], post["ly"],
                     post["ox"], post["oy"]))
            print("        宿主 rad=%s 矩形w/h/cx/cy=%s" % (post["rad"], post["wh"]))
            mvd = ((post["aw"][0] - pre["aw"][0]) ** 2 + (post["aw"][1] - pre["aw"][1]) ** 2) ** 0.5
            print("        ★锚点世界位移=%.2fpx  离边界 %.3f→%.3f（期望恒 0）  内部 %s→%s"
                  % (mvd, pre["d"], post["d"], pre["inside"], post["inside"]))
        print("-" * 104)
        print("R143K_ANCHOR_MEASURED:", True)


if __name__ == "__main__":
    main()
