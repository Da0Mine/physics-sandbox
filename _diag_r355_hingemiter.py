# -*- coding: utf-8 -*-
"""_diag_r355_hingemiter.py —— R132-9o 守卫：铰链销落在**顶点**上时必须落在碰撞壳的**斜接角**。

## 用户原话（本轮的病）
「跷跷板的我不是和你说了吗，关键弹不起来不是这个问题，是把那个三角形固定后**整体会抽搐**，
  如果把三角形固定后，整体不抽搐，那就可以弹起来了啊，你就修这个就行」
「固定三角后整体抽搐这就是现象，而且**切为高中模式后更加严重**」
录屏证据 `rec_2026-10-02-10-47-37.json`（mode=high，902 帧）：
  · id1 三角（fx=1,st=1 **固定**）+ id2 板（19.95kg）+ id3 铰链（len=0，anc=[1,1]→ancI=[1,2]，
    把**三角与板**钉在同一点 = 跷跷板）。
  · 切 high 后板被抬起 16px、转到 −9°，然后进入**周期 24 帧、连续 3.3s 不衰减**的极限环
    （θ ∈ [−10.06°,−8.25°]、x ∈ [797.7,803.2]、y ∈ [521.9,532.0]）。
  · 同一构型在 uni 模式下被空气阻力/摩擦压住 ⇒ 用户观感「切高中更严重」。

## 机制（解析 + 实测，先量后改）
碰撞壳 = `inflateHull(pts, BND_INK)`：每条边平行外移 pad，壳顶点 = **相邻两条外偏线的交点**
（斜接 / miter）⇒ 壳角点离墨迹顶点 `pad/sinψ`（ψ = 顶角的一半）。
而 R132-9j 定稿的 `hingeSurfacePoint` 在顶点上只沿**单条边的法线**推 `pad` ⇒ 落点离顶点只有
`pad`，**本宿主的壳角点**于是朝另一个宿主多戳出 `pad(1/sinψ − 1)`：
    直角 0.96px；ψ=26.6° 2.87px；顶角 40°(ψ=20°) **4.47px**。
两锚点重合后两壳互埋 ≥ 2.0px 就跨过 `hingeContactUnfold` 的进入门 `HINGE_UF_EPS=2.0`
⇒ R105-1 说过的**无解构型**成立：接触解算每帧把可动宿主顶出去、`conPull` 立刻把它拖回销上
⇒ `d0 > dPre+0.5` 每帧成立 ⇒ unfold 每帧 `Matter.Body.rotate` 宿主（**只改 angle/position、
不改 angularVelocity**）⇒ 位姿写在速度通道之外 ⇒ **自维持极限环**。

## 判据（全部先量后定；括号内为实测分离度）
  N1 顶点落点 = 解析斜接距离 pad/sinψ（独立解析式，不使用产品公式）  [改前 2.325 / 改后 5.199，ψ=26.565°]
  N2 销处两宿主**稳态互埋 ≈ 0**（<0.5px，固定三角+板）              [改前 3.16~58.18px / 改后 0.00]
  N3 高中模式静置**不自激**（末 150 帧 θ 极差 < 0.5°）              [改前 34.3°/87.0° / 改后 0.000°]
  N4 负对照：平直边（非顶点）落点仍是 pad（不能把直线段也放大）      [改前后同值]
  N5 全程无 JS 异常
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

OK, F = [], []


def chk(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  " + info) if info else ""))
    (OK if cond else F).append(name)


FIX = r"""(o)=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var gY=groundY, ax=700, ay=gY-96;
  var hgt=gY-6-ay;                                   /* ★顶角必须按**真实高**算，否则标签失真 */
  var half=Math.tan(o.psi*Math.PI/180)*hgt;
  var tri=mkBoundary([[ax,ay],[ax+half,gY-6],[ax-half,gY-6]],{shape:'poly',closed:true});
  if(!tri)return {err:'tri null'};
  tri.fixed=true;try{Matter.Body.setStatic(tri.mb,true);}catch(e){}
  Matter.Sleeping.set(tri.mb,false);Matter.Body.setAngle(tri.mb,0);tri.th=0;
  /* ★诊断：产品字段与 mb 是否同步、真实世界顶点在哪、hostCornerSnapPoint 原样返回什么 */
  var _cw=[],_i,_c=Math.cos(tri.th||0),_s=Math.sin(tri.th||0);
  for(_i=0;_i<tri.pts.length;_i++){var _p=tri.pts[_i];
    _cw.push([+(tri.x+_p[0]*_c-_p[1]*_s).toFixed(2),+(tri.y+_p[0]*_s+_p[1]*_c).toFixed(2)]);}
  window.__diag={gY:+groundY.toFixed(2),inApex:+ay.toFixed(2),ptsN:tri.pts.length,
                 pts0:[+tri.pts[0][0].toFixed(2),+tri.pts[0][1].toFixed(2)],
                 tx:+tri.x.toFixed(2),ty:+tri.y.toFixed(2),tth:tri.th,
                 mbx:+tri.mb.position.x.toFixed(2),mby:+tri.mb.position.y.toFixed(2),
                 mba:+tri.mb.angle.toFixed(4),corners:_cw};
  var L=420,T=26,cx=ax+88,cy=ay-13;
  var plank=mkBoundary([[cx-L/2,cy-T/2],[cx+L/2,cy-T/2],[cx+L/2,cy+T/2],[cx-L/2,cy+T/2]],
                       {shape:'poly',closed:true});
  if(!plank)return {err:'plank null'};
  plank.th=0;Matter.Body.setAngle(plank.mb,0);Matter.Sleeping.set(plank.mb,false);
  /* ---- 走产品真实吸附链（顶点吸附 → hingeSurfacePoint 外推 → 记锚点偏移） ---- */
  var vtxW=[ax,ay];
  var q0=hostCornerSnapPoint(tri,ax,ay)||hostClosestPoint(tri,ax,ay)||{x:ax,y:ay};
  var q0p=hingeSurfacePoint(tri,q0);
  var H=makeHinge(ax,ay);
  H.e0.x=q0p.x;H.e0.y=q0p.y;
  H.anc[0]={B:tri};springAnchorOffset(H,0);
  var q1=hostClosestPoint(plank,ax,ay)||{x:ax,y:ay};
  q1=hingeSurfacePoint(plank,q1);
  H.e1.x=q1.x;H.e1.y=q1.y;
  H.anc[1]={B:plank};springAnchorOffset(H,1);
  refreshSpringGeom(H);ensureMatter();
  try{if(H.mb)Matter.Sleeping.set(H.mb,false);}catch(e){}
  window.__T=tri;window.__P=plank;window.__H=H;
  /* 平直边负对照：板底边中点（离顶点很远 ⇒ 不是顶点） */
  var qe=hingeSurfacePoint(plank,{x:cx,y:cy+T/2})||null;
  function _nf(v,n){return (v==null||!isFinite(v))?null:+Number(v).toFixed(n);}
  var _pad=null;
  try{_pad=_nf(hostSurfacePad(tri),4);}catch(e){}
  return {ok:true,
     apexDist:_nf(Math.hypot(q0p.x-q0.x,q0p.y-q0.y),3),
     pad:_pad,
     edgeDist:qe?_nf(Math.hypot(qe.x-cx,qe.y-(cy+T/2)),3):null,
     corner:[_nf(q0.x,2),_nf(q0.y,2)],anchor:[_nf(q0p.x,2),_nf(q0p.y,2)],
     cornerUsed:_nf(Math.hypot(q0.x-ax,q0.y-ay),3),
     diag:(window.__diag||null),
     snapNull:(hostCornerSnapPoint(tri,ax,ay)===null),
     closestRaw:(function(){var w=hostClosestPoint(tri,ax,ay);
       return w?[_nf(w.x,2),_nf(w.y,2)]:null;})()};}"""

SAMPLE = r"""()=>{
  var P=window.__P,H=window.__H,T=window.__T;
  return {mode:PHYS_MODE,thDeg:+(P.th*57.29578).toFixed(3),
          dep:+hingePairDepth(T.mb,P.mb).toFixed(3),
          pinErr:+Math.hypot(H.e0.x-H.e1.x,H.e0.y-H.e1.y).toFixed(3)};}"""

# ★★R138-E④（用户 2026-10-08）：「高中模式」设置项已删 ⇒ 旧写法 `querySelector('.sbtn[data-mode="high"]')`
#   恒为 null，被 `if(!b)return {err:'no btn'}` **静默吞掉** —— 不报错、不判红，只是**根本没切**，
#   于是 N3b「高中模式静置不自激」实际在**重复测大学模式**（照样 PASS = **静默丢覆盖**，最阴的一种）。
#   改为**直接赋 `PHYS_MODE`** + 复刻原切换委托的全部副作用（与 `_verify_r129.py` 同范式），
#   并返回 `mode` 供调用方**断言真的切过去了**（不许再静默）。
SWITCH = r"""()=>{
  PHYS_MODE='high';
  if(typeof syncModeUI==='function')syncModeUI();
  for(var i=0;i<bodies.length;i++){
    if(bodies[i].kind!=='W')continue;
    if(typeof applyWFrict==='function')applyWFrict(bodies[i]);
    if(typeof applyWBounc==='function')applyWBounc(bodies[i]);
  }
  for(var j=0;j<bodies.length;j++){
    var BW=bodies[j];
    if(BW.kind!=='W'||!BW.mb||BW.dead||BW.mb.isStatic)continue;
    Matter.Body.setAngularVelocity(BW.mb,0);
  }
  for(var k=0;k<bodies.length;k++){
    var S=bodies[k];
    if(S.kind!=='S'||S.dead)continue;
    for(var e=0;e<2;e++){if(S.anc[e]&&S.anc[e].B)springAnchorOffset(S,e);}
    if(PHYS_MODE==='high'&&!S.dirLock){
      var dx=S.e1.x-S.e0.x,dy=S.e1.y-S.e0.y,dd=Math.hypot(dx,dy)||1e-6;
      S.dirLock={mx:S.x,my:S.y,ux:dx/dd,uy:dy/dd,auto:true};
      refreshSpringGeom(S);
    }
  }
  return {mode:PHYS_MODE};
}"""

ERRS = r"""()=>({errs:(window.__rig&&window.__rig.errs)?window.__rig.errs.slice(0,4):[]})"""


def _interior_deg(corners, k):
    """顶点 k 的**内角**（度）—— 独立解析，不调用产品任何函数。"""
    n = len(corners)
    v = corners[k]
    p = corners[(k - 1) % n]
    q = corners[(k + 1) % n]
    u1 = (p[0] - v[0], p[1] - v[1])
    u2 = (q[0] - v[0], q[1] - v[1])
    L1 = math.hypot(u1[0], u1[1]) or 1.0
    L2 = math.hypot(u2[0], u2[1]) or 1.0
    c = (u1[0] * u2[0] + u1[1] * u2[1]) / (L1 * L2)
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def _miter_expect(corners, k, pad):
    """独立解析期望（**不调用产品任何函数**）：顶点 k 处碰撞壳的斜接角到顶点的距离
    = pad / sin(半内角) —— 壳是 inflateHull（每边外移 pad、顶点取相邻外偏线的交点）。"""
    return pad / math.sin(math.radians(_interior_deg(corners, k)) / 2.0)


def main():
    print("=" * 104)
    print("_diag_r355_hingemiter —— R132-9o：顶点销必须落在碰撞壳的斜接角（改前会抽搐/切高中更严重）")
    print("=" * 104)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        for psi in (20.0, 30.0, 36.25, 45.0):
            st = r.build(FIX, {"psi": psi})
            # 期望值**从产品实际报出的顶点算**（fixture 里"以为"的顶点可能与产品口径差一个
            #  原点重定位量；判据要量产品，不能量我以为）——顶点 = 离吸附点最近的那个角。
            cs = st["diag"]["corners"]
            k = min(range(len(cs)),
                    key=lambda i: (cs[i][0] - st["corner"][0]) ** 2 + (cs[i][1] - st["corner"][1]) ** 2)
            exp = _miter_expect(cs, k, st["pad"] or 0)
            ang = _interior_deg(cs, k)
            chk("N1 顶角 %.2f°（解析）：锚点距顶点 = 解析斜接距离 pad/sinψ" % ang,
                st["apexDist"] is not None and abs(st["apexDist"] - exp) <= 0.15
                and st["apexDist"] >= (st["pad"] or 0) - 0.05,
                "顶点=%s 锚点=%s 距顶点=%.3fpx  解析期望=%.3fpx  pad=%.3fpx  吸附走角点=%s"
                % (st["corner"], st["anchor"], st["apexDist"], exp, st["pad"] or 0,
                   st["cornerUsed"]))
            # 静置（大学）
            uni = []
            for k in range(30):
                r.tick(10)
                uni.append(pg.evaluate(SAMPLE))
            ut = uni[-15:]
            uth = [s["thDeg"] for s in ut]
            chk("N2 顶角 %.1f°：销处两宿主稳态互埋 ≈ 0（固定三角 + 板）" % (psi * 2),
                max(s["dep"] for s in ut) < 0.5 and ut[-1]["pinErr"] < 1.0,
                "互埋=%s  销残差=%.3fpx" % ([s["dep"] for s in ut[-4:]], ut[-1]["pinErr"]))
            chk("N3a 顶角 %.1f°：大学模式静置不自激（末 150 帧 θ 极差 <0.5°）" % (psi * 2),
                (max(uth) - min(uth)) < 0.5,
                "θ 极差=%.3f°  θ末=%+.3f°" % (max(uth) - min(uth), ut[-1]["thDeg"]))
            # ★R138-E④：切换后**先断言真的切到 high** —— 否则「静默没切」会让 N3b 变成 N3a 的
            #   重复（旧写法就是这个下场：`{err:'no btn'}` 被无视，一路 PASS 至此）。
            _sw = pg.evaluate(SWITCH)
            chk("N3b-pre R138-E④ 守卫：模式切换真的生效（PHYS_MODE=='high'）",
                _sw.get("mode") == "high", "SWITCH=%s" % _sw)
            hi = []
            for k in range(30):
                r.tick(10)
                hi.append(pg.evaluate(SAMPLE))
            ht = hi[-15:]
            hth = [s["thDeg"] for s in ht]
            chk("N3b 顶角 %.1f°：**高中**模式静置不自激（末 150 帧 θ 极差 <0.5°）" % (psi * 2),
                (max(hth) - min(hth)) < 0.5 and max(s["dep"] for s in ht) < 0.5,
                "θ 极差=%.3f°  互埋=%s" % (max(hth) - min(hth), [s["dep"] for s in ht[-3:]]))
        # N4 平直边负对照
        st = r.build(FIX, {"psi": 45.0})
        chk("N4 负对照：**平直边**上的落点仍恰为 pad（直线段不许被斜接公式放大）",
            st["edgeDist"] is not None and abs(st["edgeDist"] - (st["pad"] or 0)) <= 0.05,
            "板底边落点距边=%.3fpx  pad=%.3fpx" % (st["edgeDist"], st["pad"] or 0))
        e = pg.evaluate(ERRS)
        chk("N5 全程无 JS 异常", not e.get("errs"), "errs=%s" % (e.get("errs") or []))
    print("-" * 104)
    print("小计：OK=%d  FAIL=%d" % (len(OK), len(F)))
    if F:
        print("失败项：" + repr(F))
    print("R355_ALL_OK: %s" % (len(F) == 0))
    print("DIAG_R355_DONE")


main()
