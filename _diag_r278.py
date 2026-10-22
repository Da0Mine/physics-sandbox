# -*- coding: utf-8 -*-
"""_diag_r278.py —— bug⑤ 第六轮（★收官量测）：用**用户的尺子**重定判据，五臂对照。

## 为什么换判据（诚实记录）
前几轮我一直沿用 R131-64 遗留的「能量正漂」判据，但 r277 揭穿了它在这个夹具上**无效**：

```
r277 τ=0 臂：30 帧后 θ 1.047→0.981、A.y 257.5→323.9（**位姿在变**）
             而打印的 ω = 0.0000 rad/s（**速度没变**）
```
⇒ `rodSyncAnchors` 的**位置相位是纯瞬移**（`setAngle/setPosition`，不碰速度）
⇒ PE 每帧在变、KE 不变 ⇒ `ET` 必然"漂移"，**与物理对不对无关** ⇒ 尺子坏。

## 新判据（用户视角，逐条可测）
| # | 判据 | 说明 |
|---|------|------|
| 1 | 首达 \\|θ\\|<0.15 ≤ **30 帧** | 「半天不旋转」= 慢；30 帧 = 0.5s 内到位 |
| 2 | 末态 \\|θ\\| < 0.15 | 真的**停在**最低势能点 |
| 3 | 全程 \\|θ\\|max < 2.0 | 不翻圈（现状会爬到 π=3.14 = 倒悬） |
| 4 | 杆端残差峰 ≤ 1.0px | 连接点不脱开 |
| 5 | θ 极值数 ≥ 4 | 有摆动、且摆幅在衰减（不是卡住） |
| 6 | A.y ∈ [P.y, P.y+195] | 质心不飞出、不钻到墙里 |

## 五臂（洁净夹具 `__mkP`，60° 释放，1200 帧）
G0 τ=0（R131-64 行为）· G1 τ=+rx·I_cm · G2 τ=+rx·I_pivot · G3 τ=+rx·I_pivot+w1=0 · G4 现状 τ=-rx

用法： /d/python3.12.1/python.exe -u _diag_r278.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SCENE = r"""
  window.__clean=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
    ensureMatter();TIME_SCALE=1;PHYS_MODE='uni';GRAV=2600;
    if(typeof grab!=='undefined'&&grab){grab.kind=null;grab.obj=null;}
    window.__ptrDown=false;};
  window.__box=function(cx,cy,hw,hh,fixed){
    var K=mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                     {shape:'poly',closed:true});
    if(K&&K.mb){Matter.Sleeping.set(K.mb,false);
      if(fixed){K.fixed=true;Matter.Body.setStatic(K.mb,true);}}
    return K;};
  window.__wzero=function(on){
    try{
      if(!window.__origSA)window.__origSA=window.rodSyncAnchors;
      var src=window.__origSA.toString();
      var A='var w0=(iI0>0&&j0)?(-iI0*j0*lam):0,w1=(iI1>0&&j1)?(iI1*j1*lam):0;';
      if(src.indexOf(A)<0)return '<w1注入未命中>';
      src=src.replace(A,A+"if(window.__WZERO&&h1&&h1.mb&&h1.kind==='W'&&!h1.mb.isStatic)w1=0;"
                        +"if(window.__WZERO&&h0&&h0.mb&&h0.kind==='W'&&!h0.mb.isStatic)w0=0;");
      window.rodSyncAnchors=eval('('+src+')');
      window.__WZERO=!!on;return 'WZ='+window.__WZERO;
    }catch(e){return '<wzero失败:'+e+'>';}};
  window.__ovTq=function(mode){
    try{
      if(!window.__origTq)window.__origTq=window.rodHingeTorque;
      if(mode==='orig'){window.rodHingeTorque=window.__origTq;return 'orig';}
      var src=window.__origTq.toString(),hits=[];
      function rep(a,b,t){if(src.indexOf(a)<0)return '<未命中:'+t+'>';src=src.replace(a,b);hits.push(t);return null;}
      if(mode.indexOf('pos')===0){var e=rep('tau=(-rx)*(m*GRAV)*_tw;','tau=(rx)*(m*GRAV)*_tw;','sign');if(e)return e;}
      if(mode.indexOf('Ip')>0){var e2=rep('var I=h.mb.inertia||1;',
        'var I=((h.mb.inertia||1)+m*((h.x-p.x)*(h.x-p.x)+(h.y-p.y)*(h.y-p.y)));','Ip');if(e2)return e2;}
      window.rodHingeTorque=eval('('+src+')');return mode;
    }catch(e){return '<ovTq失败:'+e+'>';}};
  window.__mkP=function(deg,MX,MY,HW,HH){
    window.__clean();GRAV=2600;
    MX=(MX==null?0:MX);MY=(MY==null?-40:MY);
    HW=(HW==null?40:HW);HH=(HH==null?40:HH);
    var P={x:400,y:165},L=145;
    window.__P=P;
    window.__WF=window.__box(400,150,120,15,true);
    var A=window.__box(P.x,P.y+L+(-MY),HW,HH,false);
    var r1=makeRod(P.x,P.y+L/2);
    rodPlaceEnds(r1,P.x,P.y,P.x,P.y+L,true);
    rodTryAnchor(r1);
    window.__A=A;window.__r1=r1;
    var th=deg*Math.PI/180.0, LA=L+(-MY);
    rodPlaceEnds(r1,P.x,P.y,P.x-L*Math.sin(th),P.y+L*Math.cos(th),true);
    var nx=P.x-LA*Math.sin(th), ny=P.y+LA*Math.cos(th);
    var c=Math.cos(th),s=Math.sin(th);
    A.th=th;A.x=nx;A.y=ny;
    Matter.Body.setAngle(A.mb,th);Matter.Body.setPosition(A.mb,{x:nx,y:ny});
    Matter.Sleeping.set(A.mb,false);
    rodTryAnchor(r1);
    var ai=-1;
    for(var j=0;j<2;j++)if(r1.anc[j]&&r1.anc[j].B===A)ai=j;
    if(ai>=0){
      r1.anc[ai].ox=MX;r1.anc[ai].oy=MY;r1.anc[ai]._noRot=false;
      var w2x=nx+MX*c-MY*s, w2y=ny+MX*s+MY*c;
      var ax2=(ai===0)?w2x:P.x, ay2=(ai===0)?w2y:P.y;
      var bx2=(ai===0)?P.x:w2x,  by2=(ai===0)?P.y:w2y;
      rodPlaceEnds(r1,ax2,ay2,bx2,by2,true);
    }
    window.__PY=P.y;window.__LA=LA;
    return {ai:ai, len:+((r1.len!==undefined)?r1.len.toFixed(3):-1), LA:+LA.toFixed(2),
            Am:+(A.mb.mass||0).toFixed(3), AI:+(A.mb.inertia||0).toFixed(1),
            th0:+th.toFixed(4)};};
  window.__mkSamp=function(){
    window.__samp=function(){
      var A=window.__A,r1=window.__r1,rd=0;
      if(r1&&r1.anc)for(var e2=0;e2<2;e2++){var a=r1.anc[e2];if(!a||!a.B)continue;
        var h=a.B,cc=Math.cos(h.th||0),ss=Math.sin(h.th||0);
        var wx=h.x+a.ox*cc-a.oy*ss,wy=h.y+a.ox*ss+a.oy*cc,pe=rodEndWorld(r1,e2);
        var dd=Math.hypot(pe.x-wx,pe.y-wy);if(dd>rd)rd=dd;}
      return {t:+MW.engine.timing.timestamp.toFixed(1),
              th:+A.mb.angle.toFixed(6), rd:+rd.toFixed(3),
              Ax:+A.mb.position.x.toFixed(2), Ay:+A.mb.position.y.toFixed(2),
              v:+(Math.hypot(A.mb.velocity.x,A.mb.velocity.y)*60).toFixed(2),
              w:+(A.mb.angularVelocity).toFixed(5)};};};
"""


def run(deg, tqmode, wz, frames=1200, html=None):
    with Rig(html=html or HTML) as r:
        pg = r.page
        pg.evaluate("()=>{" + SCENE + "}")
        info = pg.evaluate("(d)=>window.__mkP(d,0,-40,40,40)", deg)
        pg.evaluate("(v)=>{try{ROD_HINGE_TORQUE=!!v;}catch(e){}}", tqmode != "orig")
        ovr = pg.evaluate("(m)=>window.__ovTq(m)", tqmode)
        wzr = pg.evaluate("(v)=>window.__wzero(v)", wz)
        pg.evaluate("()=>{window.__mkSamp();window.__rec=[];window.__recOn=true;"
                    "window.__sampler=window.__samp;window.__tick(%d);window.__recOn=false;}" % frames)
        d = pg.evaluate("()=>window.__rec")
        err = pg.evaluate("()=>window.__rig.err")
    return info, d, err, ovr, wzr


def judge(d, py):
    th = [q["th"] for q in d]
    first = None
    for i in range(len(th)):
        if abs(th[i]) < 0.15:
            first = i
            break
    ext = sum(1 for i in range(1, len(th) - 1)
              if (th[i] - th[i - 1]) * (th[i + 1] - th[i]) < 0)
    ay = [q["Ay"] for q in d]
    rdmax = max(q["rd"] for q in d)
    res = {
        "1 首达≤30": (first is not None and first <= 30), "first": first,
        "2 末|θ|<0.15": abs(th[-1]) < 0.15, "thend": th[-1],
        "3 不翻圈": max(abs(t) for t in th) < 2.0, "thmax": max(abs(t) for t in th),
        "4 残差≤1px": rdmax <= 1.0, "rd": rdmax,
        "5 极值≥4": ext >= 4, "ext": ext,
        "6 Ay含界": (min(ay) >= py - 5) and (max(ay) <= py + 195), "ay": (min(ay), max(ay)),
    }
    return res


def report(tag, deg, tqmode, wz, frames=1200, html=None):
    info, d, err, ovr, wzr = run(deg, tqmode, wz, frames=frames, html=html)
    if not d:
        print("\n【%s】⚠ vacuous info=%s err=%s" % (tag, info, str(err)[:180]))
        return None
    j = judge(d, info["PY"] if "PY" in info else 165)
    ok = all(j[k] for k in j if k in ("1 首达≤30", "2 末|θ|<0.15", "3 不翻圈",
                                      "4 残差≤1px", "5 极值≥4", "6 Ay含界"))
    print("\n【%s】改写=%s %s  %s" % (tag, ovr, wzr, "★全过" if ok else "✗未过"))
    print("   阈值→ 首达=%-6s 末θ=%+.4f  |θ|峰=%.3f  残差=%.2f  极值=%d  Ay=[%.1f,%.1f]"
          % (str(j["first"]) if j["first"] is not None else "**从未**",
             j["thend"], j["thmax"], j["rd"], j["ext"], j["ay"][0], j["ay"][1]))
    print("   判定：%s" % "  ".join(
        ("%s=%s" % (k, "OK" if j[k] else "FAIL")) for k in
        ("1 首达≤30", "2 末|θ|<0.15", "3 不翻圈", "4 残差≤1px", "5 极值≥4", "6 Ay含界")))
    print("   θ 每 20 帧（前 400 帧）：%s"
          % " ".join("%+.2f" % d[i]["th"] for i in range(0, min(400, len(d)), 20)))
    if err:
        print("   ⚠ %s" % str(err)[:140])
    return j


def main():
    print("=" * 140)
    print("_diag_r278 —— bug⑤ 收官量测（60° 释放，洁净夹具，新判据）")
    print("=" * 140)
    report("G0 τ=0（R131-64 行为）", 60, "orig", False)
    report("G1 τ=+rx·I_cm（只翻符号）", 60, "pos", False)
    report("G2 τ=+rx·I_pivot", 60, "posIp", False)
    report("G3 τ=+rx·I_pivot + w1=0", 60, "posIp", True)
    report("G4 现状 τ=-rx·I_cm", 60, "orig", False)
    print("\n" + "=" * 140)
    print("30° / 20° 复验（用最优点）")
    print("=" * 140)
    report("G5 30° τ=+rx·I_pivot + w1=0", 30, "posIp", True)
    report("G6 20° τ=+rx·I_pivot + w1=0", 20, "posIp", True)
    print("\nDIAG_R278_DONE")


main()
