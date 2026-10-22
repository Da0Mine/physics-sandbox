# -*- coding: utf-8 -*-
"""_tmp_r261_ab2.py —— 为「重建 `_diag_r261.py` 判据」先量证据（不改产品、不改在册探针）。

## 要证三件事
1) r261 的旧判据里**唯一红的那条 `drift`（能量正漂）在这类 rod 夹具上失效**
   —— 与 r278 已声明的同类（`rodSyncAnchors` 位置相位是纯瞬移 ⇒ PE 变 KE 不变 ⇒ ET 必漂）。
2) r261 的旧 O1 负对照（`ROD_HINGE_TORQUE=true`）**在这个夹具上与 O0 不可区分**
   —— 因为夹具另一端是**静态铁砧** ⇒ `_oDyn=false` ⇒ `_tqMode` 1 与 2 走同一条分支
   ⇒ 「逐位相同」不是产品坏，是**尺子没有牙**。
3) 真正有牙的负对照 = `ROD_HINGE_TORQUE=0`（全停，即 R131-64 的"半天不转"状态）
   ⇒ 必须用 r278 的几何/行为六条判据量它，并确认与现状**硬分离**。

## 判据（r278 同款六条，用户视角）
  1 首达 |θ|<0.15 ≤ 30 帧   2 末态 |θ|<0.15   3 全程 |θ|max < 2.0（不翻圈）
  4 杆端残差峰 ≤ 1.0px      5 θ 极值数 ≥ 4    6 质心 Ay ∈ [P.y, P.y+195]

用法：/d/python3.12.1/python.exe -u _tmp_r261_ab2.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# ★★纪律：跨文件复用探针必须先确认入口有没有 html 通路。本脚本自带 html 通路（上行的 HTML）。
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
  window.__tq=function(v){
    if(typeof v==='undefined'){try{return {val:ROD_HINGE_TORQUE,ok:true};}
                              catch(e){return {val:null,ok:false,e:String(e)};}}
    try{ROD_HINGE_TORQUE=v;return {val:ROD_HINGE_TORQUE,ok:true};}
    catch(e){return {val:null,ok:false,e:String(e)};}};

  /* 与 _diag_r261.__mkP 逐字同构（装配体绕 P 刚性转 θ0） */
  window.__mkP=function(deg){
    window.__clean();
    window.__WF=window.__box(400,150,120,15,true);
    var A=window.__box(400,350,40,40,false);
    var r1=makeRod(400,237.5);
    rodPlaceEnds(r1,400,165,400,310,true);
    rodTryAnchor(r1);
    window.__A=A;window.__r1=r1;
    var th=deg*Math.PI/180.0,P={x:400,y:165},L=145,LA=185;
    var ax=P.x-L*Math.sin(th), ay=P.y+L*Math.cos(th);
    rodPlaceEnds(r1,P.x,P.y,ax,ay,true);
    var nx=P.x-LA*Math.sin(th), ny=P.y+LA*Math.cos(th);
    var c=Math.cos(th),s=Math.sin(th),mx=0,my=-40;
    var wx=nx+mx*c-my*s, wy=ny+mx*s+my*c;
    A.th=th;A.x=nx;A.y=ny;
    Matter.Body.setAngle(A.mb,th);
    Matter.Body.setPosition(A.mb,{x:nx,y:ny});
    rodTryAnchor(r1);
    Matter.Sleeping.set(A.mb,false);
    var pe=rodEndWorld(r1,1);
    window.__PY=P.y;
    return {nAnc:(r1.anc[0]&&r1.anc[0].B?1:0)+(r1.anc[1]&&r1.anc[1].B?1:0),
            th0:+th.toFixed(4), rodLen:+((r1.len!==undefined)?r1.len:-1),
            py:P.y, err:+Math.hypot(pe.x-wx,pe.y-wy).toFixed(3)};};

  window.__mkSamp=function(){
    window.__samp=function(){
      var A=window.__A,r1=window.__r1,rd=0,i;
      for(i=0;i<bodies.length;i++){var R=bodies[i];
        if(R.kind!=='T'||R.dead||!R.anc)continue;
        for(var e2=0;e2<2;e2++){var a=R.anc[e2];if(!a||!a.B)continue;
          var h=a.B,cc=Math.cos(h.th||0),ss=Math.sin(h.th||0);
          var wx=h.x+a.ox*cc-a.oy*ss,wy=h.y+a.ox*ss+a.oy*cc,pe=rodEndWorld(R,e2);
          var dd=Math.hypot(pe.x-wx,pe.y-wy);if(dd>rd)rd=dd;}}
      /* 旧判据要的 KE/ET 一并保留（只为证明它确实在漂） */
      var KE=0,PE=0;
      for(i=0;i<bodies.length;i++){var b=bodies[i];
        if(b.dead||!b.mb||b.mb.isStatic)continue;
        var mm=b.mb.mass||0,vx=b.mb.velocity.x*60,vy=b.mb.velocity.y*60,w=b.mb.angularVelocity*60;
        KE+=0.5*mm*(vx*vx+vy*vy)+0.5*(b.mb.inertia||0)*w*w;
        PE+=-mm*GRAV*b.mb.position.y;}
      return {t:+MW.engine.timing.timestamp.toFixed(1),
              th:+A.mb.angle.toFixed(6), rd:+rd.toFixed(3),
              Ax:+A.mb.position.x.toFixed(2), Ay:+A.mb.position.y.toFixed(2),
              KE:+KE.toFixed(3), ET:+(KE+PE).toFixed(3)};};};
"""


def run(deg, tqmode, frames=1200):
    with Rig(html=HTML) as r:
        pg = r.page
        pg.evaluate("()=>{" + SCENE + "}")
        info = pg.evaluate("(d)=>window.__mkP(d)", deg)
        tqv = pg.evaluate("()=>window.__tq()")
        if tqmode is not None:
            tqv = pg.evaluate("(v)=>window.__tq(v)", tqmode)
        pg.evaluate("()=>{window.__mkSamp();window.__rec=[];window.__recOn=true;"
                    "window.__sampler=window.__samp;window.__tick(%d);window.__recOn=false;}" % frames)
        d = pg.evaluate("()=>window.__rec")
        err = pg.evaluate("()=>window.__rig.err")
    return info, d, err, tqv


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
    return {"1 首达≤30": (first is not None and first <= 30), "first": first,
            "2 末|θ|<0.15": abs(th[-1]) < 0.15, "thend": th[-1],
            "3 不翻圈": max(abs(t) for t in th) < 2.0, "thmax": max(abs(t) for t in th),
            "4 残差≤1px": rdmax <= 1.0, "rd": rdmax,
            "5 极值≥4": ext >= 4, "ext": ext,
            "6 Ay含界": (min(ay) >= py - 5) and (max(ay) <= py + 195), "ay": (min(ay), max(ay))}


def drift(d):
    ET = [q["ET"] for q in d]; KE = [q["KE"] for q in d]
    ref = sum(ET[5:10]) / 5.0
    return max(e - ref for e in ET[5:]) / max(1.0, max(KE))


def report(tag, deg, tqmode, frames=1200):
    info, d, err, tqv = run(deg, tqmode, frames=frames)
    if not d:
        print("\n【%s】⚠ 空 info=%s" % (tag, info))
        return None
    j = judge(d, info["py"])
    keys = ("1 首达≤30", "2 末|θ|<0.15", "3 不翻圈", "4 残差≤1px", "5 极值≥4", "6 Ay含界")
    print("\n【%s】开关读回=%s  夹具 err=%.3fpx 锚数=%d" % (tag, tqv.get("val"), info["err"], info["nAnc"]))
    print("   几何判据：首达=%-6s 末θ=%+.4f |θ|峰=%.3f 残差=%.2f 极值=%d Ay=[%.1f,%.1f]"
          % (str(j["first"]) if j["first"] is not None else "**从未**",
             j["thend"], j["thmax"], j["rd"], j["ext"], j["ay"][0], j["ay"][1]))
    print("   几何判定：%s" % "  ".join("%s=%s" % (k, "OK" if j[k] else "FAIL") for k in keys))
    print("   ★旧判据（drift 能量正漂）= %+.4f  %s  ← 本轮要证它失效"
          % (drift(d), "守恒 OK" if drift(d) <= 0.05 else "**注能 FAIL**"))
    print("   θ 每 20 帧（前 400）：%s" % " ".join("%+.2f" % d[i]["th"] for i in range(0, min(400, len(d)), 20)))
    if err:
        print("   ⚠ %s" % str(err)[:140])
    return j, d


def main():
    print("=" * 136)
    print("_tmp_r261_ab2 —— r261 夹具三臂对照（证明旧 drift 判据失效 / 旧 O1 负对照无效 / τ=0 才是真负对照）")
    print("=" * 136)
    for deg in (30, 60):
        print("\n" + "-" * 136)
        print("θ0 = %d°" % deg)
        print("-" * 136)
        r0 = report("A 现状 τ=1（默认，只铁砧端）", deg, None)
        r1 = report("B 旧负对照 τ=true（应→_tqMode=2）", deg, True)
        r2 = report("C 真负对照 τ=0（全停 = R131-64 的「半天不转」状态）", deg, 0)
        if r0 and r1:
            same = [q["th"] for q in r0[1]] == [q["th"] for q in r1[1]]
            print("\n   ★A≡B 逐位相同？ %s   ⇒ 旧 O1 负对照%s" % (same, "**无牙**" if same else "有区别"))
        if r0 and r2:
            f0, f2 = r0[0]["first"], r2[0]["first"]
            print("   ★A vs C 首达：%s vs %s ⇒ 分离度 %s"
                  % (f0, f2, "**足够（>5x）**" if (f0 and f2 and f2 > 5 * f0) else "不足/需人工核对"))
    print("\nTMP_R261_AB2_DONE")


main()
