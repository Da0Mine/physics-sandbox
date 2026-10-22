# -*- coding: utf-8 -*-
"""_tmp_r354_miter_ab.py —— 铰链销落在**顶点**上时的外推幅度 A/B（走产品真实吸附链）。

## 机制（解析 + 已量到的证据）
`hingeSurfacePoint` 现行规则：找最近那条**边**，沿该边外法线推 `pad=BND_INK`。
顶点处这是错的 —— `inflateHull` 的碰撞角点是**相邻两条外偏线的交点**（斜接点），
它离顶点 `pad/sinψ`（ψ=顶角的一半），而"沿单边法线推 pad"的落点离顶点只有 `pad`。
⇒ 锚点落在碰撞壳**边界外的一条射线上**没问题（两锚点重合仍相切），但**该宿主自己的
碰撞角点**会朝另一个宿主多戳出去 `pad·(1/sinψ − 1)`：
    直角(ψ=45°) 0.96px；ψ=36.25° 1.61px；顶角 40°(ψ=20°) **4.47px**。
`hingeContactUnfold` 的进入门是 `hingePairDepth > HINGE_UF_EPS(2.0)` ⇒
**顶角尖于 ≈65° 的三角形，销一装上就是「无解构型」**：接触解算每帧把可动宿主顶出去、
`conPull` 立刻把它拖回销上（R105-1 原话）⇒ `d0 > dPre+0.5` 每帧成立 ⇒ unfold 每帧
`Matter.Body.rotate` 宿主（**只改 angle/position、不改 angularVelocity**）⇒
位姿写在速度通道之外 ⇒ 自维持极限环。大学模式有空气阻力/摩擦把它压住，高中 `air=μ=e=0`
⇒ 全幅抽搐（用户：「切为高中模式后更加严重」）。

## 本脚本
走产品真实吸附链（`hostCornerSnapPoint` → `hingeSurfacePoint` → `springAnchorOffset`），
扫顶角 {40°,60°,72.5°,90°} × 两条规则：
    prod  = 现行（单边法线 × pad）
    miter = 顶点处改用**两条相邻边外法线的角平分线 × pad/cos(θ/2)**（= pad/sinψ）
量：稳态互埋深度 / 每帧 unfold 次数 / 大学与高中各段的 θ 极差。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

MITER_PATCH = r"""()=>{
  window.__hs_orig=window.__hs_orig||window.hingeSurfacePoint;
  window.hingeSurfacePoint=function(host,q){
    var o=window.__hs_orig;
    if(!host||!q||!host.pts||host.pts.length<2||!host.closed)return o(host,q);
    var pad=(host.kind==='W')?BND_INK:0;
    if(!(pad>0))return o(host,q);
    var c=Math.cos(host.th||0),s=Math.sin(host.th||0),n=host.pts.length;
    var W=function(p){return [host.x+p[0]*c-p[1]*s,host.y+p[0]*s+p[1]*c];};
    /* 1) 找最近边 + 最近点 */
    var lim=n,bd=1e9,bi=-1,bq=null;
    for(var i=0;i<lim;i++){
      var A=W(host.pts[i]),B=W(host.pts[(i+1)%n]);
      var qq=segClosest(A[0],A[1],B[0],B[1],q.x,q.y);
      var dd=Math.hypot(q.x-qq.x,q.y-qq.y);
      if(dd<bd){bd=dd;bi=i;bq=qq;}
    }
    if(bi<0)return o(host,q);
    /* 2) 命中点是否落在某个顶点 pad 内 */
    var A2=W(host.pts[bi]),B2=W(host.pts[(bi+1)%n]);
    var dA=Math.hypot(bq.x-A2[0],bq.y-A2[1]),dB=Math.hypot(bq.x-B2[0],bq.y-B2[1]);
    var k=-1;
    if(dA<pad)k=bi; else if(dB<pad)k=(bi+1)%n;
    if(k<0)return o(host,q);
    /* 3) 顶点：取两条相邻边的**外法线**，角平分线 × pad/cos(θ/2) = 斜接角 */
    var v=W(host.pts[k]);
    var pv=W(host.pts[(k-1+n)%n]), nv=W(host.pts[(k+1)%n]);
    var e1=[v[0]-pv[0],v[1]-pv[1]],e2=[nv[0]-v[0],nv[1]-v[1]];
    var L1=Math.hypot(e1[0],e1[1])||1,L2=Math.hypot(e2[0],e2[1])||1;
    var n1=[e1[1]/L1,-e1[0]/L1],n2=[e2[1]/L2,-e2[0]/L2];
    var m1=[(pv[0]+v[0])/2-host.x,(pv[1]+v[1])/2-host.y];
    var m2=[(nv[0]+v[0])/2-host.x,(nv[1]+v[1])/2-host.y];
    if(n1[0]*m1[0]+n1[1]*m1[1]<0){n1[0]=-n1[0];n1[1]=-n1[1];}
    if(n2[0]*m2[0]+n2[1]*m2[1]<0){n2[0]=-n2[0];n2[1]=-n2[1];}
    var bx=n1[0]+n2[0],by=n1[1]+n2[1],bl=Math.hypot(bx,by);
    if(!(bl>1e-6))return o(host,q);
    bx/=bl;by/=bl;
    var cosHalf=n1[0]*bx+n1[1]*by;                 // = cos(θ/2)，θ=两外法线夹角
    if(!(cosHalf>0.2))return o(host,q);
    var mag=pad/cosHalf;                            // = pad/sinψ
    return {x:v[0]+bx*mag,y:v[1]+by*mag};
  };
  return {patched:true};}"""

RESET_PATCH = r"""()=>{if(window.__hs_orig){window.hingeSurfacePoint=window.__hs_orig;}return 1;}"""

FIX = r"""(o)=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var gY=groundY, ax=700, ay=gY-96;
  var half=Math.tan(o.psi*Math.PI/180)*96;        // 底边半宽 ⇒ 顶角半角 = psi
  var tri=mkBoundary([[ax,ay],[ax+half,gY-6],[ax-half,gY-6]],{shape:'poly',closed:true});
  tri.fixed=true;try{Matter.Body.setStatic(tri.mb,true);}catch(e){}
  Matter.Sleeping.set(tri.mb,false);Matter.Body.setAngle(tri.mb,0);tri.th=0;
  var L=420,T=26,cx=ax+88,cy=ay-13;
  var plank=mkBoundary([[cx-L/2,cy-T/2],[cx+L/2,cy-T/2],[cx+L/2,cy+T/2],[cx-L/2,cy+T/2]],
                       {shape:'poly',closed:true});
  plank.th=0;Matter.Body.setAngle(plank.mb,0);Matter.Sleeping.set(plank.mb,false);
  /* ---- 走产品真实吸附链 ---- */
  var H=makeHinge(ax,ay);
  var q0=hostCornerSnapPoint(tri,ax,ay)||hostClosestPoint(tri,ax,ay)||{x:ax,y:ay};
  q0=hingeSurfacePoint(tri,q0);          /* ★必须走这一步：产品的 pad 就在这里面 */
  H.e0.x=q0.x;H.e0.y=q0.y;
  H.anc[0]={B:tri};springAnchorOffset(H,0);
  var q1=hostClosestPoint(plank,ax,ay)||{x:ax,y:ay};
  q1=hingeSurfacePoint(plank,q1);
  H.e1.x=q1.x;H.e1.y=q1.y;
  H.anc[1]={B:plank};springAnchorOffset(H,1);
  refreshSpringGeom(H);ensureMatter();
  try{if(H.mb)Matter.Sleeping.set(H.mb,false);}catch(e){}
  window.__T=tri;window.__P=plank;window.__H=H;
  window.__cnt={uf:0};
  if(!window.__wrap){window.__wrap=1;
    var oU=window.hingeContactUnfold;
    window.hingeContactUnfold=function(){var r=oU.apply(null,arguments);
      if(r>0)window.__cnt.uf++;return r;};}
  return {ok:true,apexDeg:+(o.psi*2).toFixed(1),halfW:+half.toFixed(1),
          H0:[+H.e0.x.toFixed(2),+H.e0.y.toFixed(2)],H1:[+H.e1.x.toFixed(2),+H.e1.y.toFixed(2)],
          dep0:+hingePairDepth(tri.mb,plank.mb).toFixed(2)};}"""

SAMPLE = r"""()=>{
  var P=window.__P,H=window.__H,T=window.__T;
  return {mode:PHYS_MODE,thDeg:+(P.th*57.29578).toFixed(3),x:+P.x.toFixed(2),y:+P.y.toFixed(2),
          w:+((P.mb.angularVelocity||0)*60).toFixed(4),
          dep:+hingePairDepth(T.mb,P.mb).toFixed(2),
          pinErr:+Math.hypot(H.e0.x-H.e1.x,H.e0.y-H.e1.y).toFixed(2),uf:window.__cnt.uf};}"""

SWITCH = r"""()=>{var b=document.querySelector('.sbtn[data-mode="high"]');
  if(!b)return {err:'no btn'};b.click();return {mode:PHYS_MODE};}"""
ZERO = r"""()=>{window.__cnt.uf=0;return 1;}"""


def band(seq):
    th = [s["thDeg"] for s in seq]
    return max(th) - min(th)


def main():
    print("=" * 118)
    print("_tmp_r354_miter_ab —— 销落在顶点：现行单边法线规则 vs 斜接规则（走产品真实吸附链）")
    print("=" * 118)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        for rule in ("prod", "miter"):
            print("\n########## 规则 = %s ##########" % rule)
            for psi in (20.0, 30.0, 36.25, 45.0):
                if rule == "miter":
                    pg.evaluate(MITER_PATCH)
                else:
                    pg.evaluate(RESET_PATCH)
                st = r.build(FIX, {"psi": psi})
                # 装补丁后再建夹具（建夹具时会调用 hingeSurfacePoint）
                # 注：Rig.build 会 reload？——不会，同一页；但 patch 可能在 build 之后
                #     被 __hs_orig 覆盖，所以这里再确认一次
                if rule == "miter":
                    pg.evaluate(MITER_PATCH)
                uni = []
                for k in range(30):
                    r.tick(10)
                    uni.append(pg.evaluate(SAMPLE))
                pg.evaluate(SWITCH)
                hi = []
                for k in range(30):
                    pg.evaluate(ZERO)
                    r.tick(10)
                    hi.append(pg.evaluate(SAMPLE))
                ut, ht = uni[-15:], hi[-15:]
                print("  顶角%5.1f° | 装钉时互埋 %5.2f | uni θ极差 %7.3f° pinErr %5.2f | "
                      "high θ极差 %7.3f° dep末 %5.2f uf/帧 %4.1f pinErr %5.2f"
                      % (psi * 2, st["dep0"], band(ut), ut[-1]["pinErr"], band(ht),
                         ht[-1]["dep"], ht[-1]["uf"] / 10.0, ht[-1]["pinErr"]))
        print("\nTMP_R354_DONE")


main()
