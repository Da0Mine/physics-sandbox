# -*- coding: utf-8 -*-
"""_tmp_r351_seesaw_diag.py —— 跷跷板抽搐的**机制受控 A/B**。

问题：三角形固定 + 板铰接在**三角形顶点（一个角！）**上，板会自维持抽搐。
候选机制：「销落在碰撞面上 ⇒ 两个宿主的碰撞壳在销处**互埋** ⇒ 接触解算每帧把板顶开、
铰链每帧把板拉回 ⇒ 两个位置级解算器互斗 ⇒ 极限环」。

本脚本做四臂对照（只读产品，不改 index.html）：
    arm=corner  ：销 = 三角顶点原样（无外推）—— 对照
    arm=facenorm：按**产品现行规则**外推 pad（沿最近边法线）
    arm=miter   ：按**斜接几何**外推 pad/sinφ（沿外角平分线）
    arm=nocollide：销原样 + 把两个宿主的 collisionFilter.group 设成同一个**负数**
                    ⇒ Matter 永不判它们碰撞（用来证「抽搐是否来自互埋接触」）

每种臂都量：板角度波形 / 与三角的接触帧数 / 最小间隙(负=互埋) / uni→high 两段。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIX = r"""(o)=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;
  ensureMatter();
  var gY=groundY;
  var ax=700, ay=gY-96;                          // 三角顶点
  var tri=mkBoundary([[ax,ay],[ax+66,gY-6],[ax-66,gY-6]],{shape:'poly',closed:true});
  if(!tri)return {err:'tri null'};
  tri.fixed=true;try{Matter.Body.setStatic(tri.mb,true);}catch(e){}
  Matter.Sleeping.set(tri.mb,false);
  Matter.Body.setAngle(tri.mb,0);tri.th=0;
  var L=420,T=26;
  var cx=ax+88, cy=ay-13;
  var plank=mkBoundary([[cx-L/2,cy-T/2],[cx+L/2,cy-T/2],[cx+L/2,cy+T/2],[cx-L/2,cy+T/2]],
                       {shape:'poly',closed:true});
  if(!plank)return {err:'plank null'};
  plank.th=0;Matter.Body.setAngle(plank.mb,0);
  Matter.Sleeping.set(plank.mb,false);
  /* 三角顶点处的半边角：u1=(66,90)/L, u2=(-66,90)/L ⇒ cosφ = u1·u2 */
  var u1x=66,u1y=90,u2x=-66,u2y=90;
  var n1=Math.hypot(u1x,u1y),n2=Math.hypot(u2x,u2y);
  u1x/=n1;u1y/=n1;u2x/=n2;u2y/=n2;
  var cosPhi=u1x*u2x+u1y*u2y, sinPhi=Math.sqrt(Math.max(1e-9,1-cosPhi*cosPhi));
  var PAD=BND_INK, bx=0,by=-1;                   // 外角平分线（指向三角形外 = 屏幕上方）
  var px=ax, py=ay, padUsed=0;
  if(o.arm==='facenorm'){                        // 沿最近边(顶点所在边)的外法向推 pad
    var ex=66,ey=90,el=Math.hypot(ex,ey);        // 右斜边方向（顶点→右下角）
    var nx=ey/el,ny=-ex/el;                      // 边法线
    var mx=(ax+ax+66)/2-tri.x, my=(ay+ay+90)/2-tri.y;
    if(nx*mx+ny*my<0){nx=-nx;ny=-ny;}
    px=ax+nx*PAD;py=ay+ny*PAD;padUsed=PAD;
  }else if(o.arm==='miter'){
    px=ax+bx*PAD/sinPhi;py=ay+by*PAD/sinPhi;padUsed=PAD/sinPhi;
  }
  var H=makeHinge(px,py);
  H.anc[0]={B:tri};springAnchorOffset(H,0);
  H.anc[1]={B:plank};springAnchorOffset(H,1);
  refreshSpringGeom(H);
  ensureMatter();
  try{if(H.mb)Matter.Sleeping.set(H.mb,false);}catch(e){}
  if(o.arm==='nocollide'){
    try{plank.mb.collisionFilter.group=-77;tri.mb.collisionFilter.group=-77;}catch(e){}
  }
  window.__T=tri;window.__P=plank;window.__H=H;
  return {ok:true,arm:o.arm,px:+px.toFixed(2),py:+py.toFixed(2),
          padUsed:+padUsed.toFixed(3),sinPhi:+sinPhi.toFixed(4),gY:gY,
          plank:{x:+plank.x.toFixed(1),y:+plank.y.toFixed(1)},
          tri:{x:+tri.x.toFixed(1),y:+tri.y.toFixed(1)}};}"""

SAMPLE = r"""()=>{
  var P=window.__P,H=window.__H,T=window.__T;
  var col=null,dep=0;
  try{col=Matter.Collision.collides(P.mb,T.mb);}catch(e){}
  if(col&&col.collided){
    var d=col.depth;
    if(typeof d==='number'&&isFinite(d))dep=d; else dep=-1;
  }
  return {mode:PHYS_MODE,
          thDeg:+(((P.th||0))*57.29578).toFixed(3),
          x:+P.x.toFixed(2),y:+P.y.toFixed(2),
          w:+((P.mb?P.mb.angularVelocity:0)*60).toFixed(4),
          vx:+((P.mb?P.mb.velocity.x:0)*60).toFixed(2),
          vy:+((P.mb?P.mb.velocity.y:0)*60).toFixed(2),
          hit:col&&col.collided?1:0,dep:+(isFinite(dep)?dep:0).toFixed(3),
          pinErr:+Math.hypot(H.e0.x-H.e1.x,H.e0.y-H.e1.y).toFixed(3),
          con:!!H._hcon};}"""

SWITCH = r"""()=>{var b=document.querySelector('.sbtn[data-mode="high"]');
  if(!b)return {err:'no btn'};b.click();return {mode:PHYS_MODE};}"""


def run_arm(pg, r, arm):
    r.build(FIX, {"arm": arm})
    st = pg.evaluate(SAMPLE)
    # phase 1: uni
    uni = []
    for k in range(40):
        r.tick(6)
        uni.append(pg.evaluate(SAMPLE))
    pg.evaluate(SWITCH)
    hi = []
    for k in range(40):
        r.tick(6)
        hi.append(pg.evaluate(SAMPLE))
    return uni, hi


def summary(tag, seq, n=12):
    tail = seq[-n:]
    th = [s["thDeg"] for s in tail]
    xs = [s["x"] for s in tail]
    ys = [s["y"] for s in tail]
    hits = sum(s["hit"] for s in tail)
    deps = [s["dep"] for s in tail]
    return ("%-9s θ末=%+8.3f°  θ极差(末%df)=%6.3f°  x极差=%5.2f  y极差=%5.2f  "
            "接触帧=%2d/%d  最大穿透=%6.2f" % (tag, seq[-1]["thDeg"], n, max(th) - min(th),
            max(xs) - min(xs), max(ys) - min(ys), hits, n, max(deps) if deps else 0))


def main():
    print("=" * 112)
    print("_tmp_r351_seesaw_diag —— 跷跷板抽搐机制 A/B（销在三角**顶点(角)** / 面法线外推 / 斜接外推 / 禁碰撞）")
    print("=" * 112)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        for arm in ("corner", "facenorm", "miter", "nocollide"):
            print("\n---- arm=%s ----" % arm)
            print("  setup: %s" % r.build(FIX, {"arm": arm}))
            uni = []
            for k in range(40):
                r.tick(6)
                uni.append(pg.evaluate(SAMPLE))
            print("  uni : " + summary("uni", uni))
            m = pg.evaluate(SWITCH)
            hi = []
            for k in range(40):
                r.tick(6)
                hi.append(pg.evaluate(SAMPLE))
            print("  high: " + summary("high", hi))
            if arm == "corner":
                print("  波形(uni 末 20 帧, 每帧):")
                r.build(FIX, {"arm": arm})
                w = []
                for k in range(150):
                    r.tick(1)
                    s = pg.evaluate(SAMPLE)
                    if k >= 130:
                        w.append(s)
                for s in w:
                    print("     th=%+8.3f°  pos=(%8.2f,%8.2f)  ω=%+7.4f  v=(%+8.2f,%+8.2f) hit=%d dep=%6.3f"
                          % (s["thDeg"], s["x"], s["y"], s["w"], s["vx"], s["vy"], s["hit"], s["dep"]))
        print("\nTMP_R351_DONE")


main()
