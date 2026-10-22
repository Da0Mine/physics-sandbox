# -*- coding: utf-8 -*-
"""_diag_r261.py —— R131-64 **真复摆夹具修正版**（S3 正确初条件）· ★R132 判据重建。

## 为什么要重做（历史）
_diag_r260 的 S3 里 `杆端残差峰=107.14` —— 那是**夹具自己的错**：
  - 我把 A 的 body 角度设成 +θ，却把 A 的中心搬到 P + (L+40)·(sinθ, cosθ)（符号相反）
  - 更要命的是：A 绕 P 刚性转过 θ 后，**它的材料点也跟着转**，而杆端 1 还留在
    (400,310) 竖直位 ⇒ 一开始就有 107px 的约束违反。这不是产品行为。

## 正确的复摆初条件（装配体绕 P 刚性转 θ）
  P=(400,165)，A 中心距 P 185 = 145(杆) + 40(到 A 中心的距离)，A 半高 40 ⇒ 锚点材料点本地 (0,-40)
  A_center = P + R(θ)·(0,185) = (P.x − 185·sinθ, P.y + 185·cosθ)
  anchor_w = A_center + R(θ)·(0,−40) = (P.x − 145·sinθ, P.y + 145·cosθ)
  杆端 1 必须**同时**搬到 anchor_w（杆端 0 仍在 P，杆长不变）⇒ 装配体整体转过 θ。
  ⇒ 这样 `info.err` 必须 ≈ 0.00px，才是干净的复摆。

--------------------------------------------------------------------------------
★★★R132 判据重建（用户 bug⑤ 收口；量证脚本 `_tmp_r261_ab2.py`）—— **弃用「能量正漂」**

## 旧判据为什么坏（逐条实测，不是推测）
旧判据 ② = `能量正漂/KE峰 ≤ 0.05`。`_tmp_r261_ab2.py` 在同一夹具上跑三臂（1200 帧）：

| 臂 | 开关 | 首达 \\|θ\\|<0.15 | 旧判据 drift | 几何 |
|----|------|------------------|-------------|------|
| A 现状 τ=1 | 1 | **9**(30°) / **10**(60°) | **+0.4851 / +0.5292**（判"注能 FAIL"） | 六条全过 |
| B τ=true    | True | 9 / 10（**与 A 逐位相同**） | +0.4851 / +0.5292 | 六条全过 |
| C τ=0       | 0 | **332**(30°) / **609**(60°) | **+0.0018 / +0.0016**（判"守恒 OK"） | 首达 FAIL |

两条结论：
1. **`drift` 与几何行为完全反向** —— 越"守恒"的那一臂恰恰是用户抱怨的「半天不旋转」
   （609 帧 = 10.15s）。根因与 r277/r278 已声明的一致：`rodSyncAnchors` 的位置相位是
   **纯瞬移**（`setAngle/setPosition`，不碰速度）⇒ PE 每帧在变、KE 不变 ⇒ `ET` 必然漂，
   **与物理对不对无关**。⇒ 尺子坏，撤。
2. **旧负对照（`ROD_HINGE_TORQUE=true`）在这个夹具上无牙** —— A 与 B **逐位相同**。
   根因：夹具另一端是**静态铁砧**（横梁）⇒ `_oDyn=false` ⇒ `_tqMode` 的 1 与 2 走同一条
   分支（`if(_tqMode<2&&_oDyn)continue;` 对 `_oDyn=false` 不生效）。⇒ 负对照换成
   **`ROD_HINGE_TORQUE=0`**（= R131-64 的"半天不转"状态），与现状分离 **37×/61×**。

## 现行判据（r278 同款六条，用户视角，逐条可测）
  1 首达 \\|θ\\|<0.15 ≤ **30 帧**（0.5s 内到位 = 用户说的"转得动"）
  2 末态 \\|θ\\| < 0.15（真的**停在**最低势能点）
  3 全程 \\|θ\\|max < 2.0（不翻圈；反号力矩会把它驱向 π=3.14）
  4 杆端残差峰 ≤ 1.0px（连接点不脱开）
  5 θ 极值数 ≥ 4（有摆动、且在衰减 —— 不是卡住）
  6 质心 Ay ∈ [P.y − 5, P.y + 195]（不飞出、不钻墙）
  + 夹具自洽：err ≈ 0
  + **负对照自检**：τ=0 臂首达必须 > 30 帧且 ≥ 5×现状（它绿了说明尺子没牙）

用法： /d/python3.12.1/python.exe -u _diag_r261.py [index.html]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# ★★R131-64 入册改造：`verdict()` 只认最后一行 `ALL_OK: True`。本探针原先无该标记 ⇒
#   永远无法入册 ⇒「真复摆会摆动且守恒」+「轻质杆另一端自由时不影响物体」没有在册守卫。
RESULTS = []


def _ok(name, val):
    RESULTS.append((name, bool(val)))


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

  /* ★ S3-fixed：真复摆（装配体绕 P 刚性转 θ0） */
  window.__mkP=function(deg){
    window.__clean();
    window.__WF=window.__box(400,150,120,15,true);            // 横梁（铁砧）
    var A=window.__box(400,350,40,40,false);                  // 悬体
    var r1=makeRod(400,237.5);                                // 竖直杆，锚在横梁下沿
    rodPlaceEnds(r1,400,165,400,310,true);
    rodTryAnchor(r1);
    window.__A=A;window.__r1=r1;window.__r2=null;window.__B=null;
    var info={r1:r1.anc.map(function(a){return a&&a.B?1:0;})};
    var th=deg*Math.PI/180.0,P={x:400,y:165},L=145,LA=185;    // LA = 杆长+到 A 中心
    /* 1) 杆端 1 → anchor_w（杆端 0 不动） */
    var ax=P.x-L*Math.sin(th), ay=P.y+L*Math.cos(th);
    rodPlaceEnds(r1,P.x,P.y,ax,ay,true);
    /* 2) A 绕 P 刚性转 θ */
    var nx=P.x-LA*Math.sin(th), ny=P.y+LA*Math.cos(th);
    var c=Math.cos(th),s=Math.sin(th),mx=0,my=-40;
    var wx=nx+mx*c-my*s, wy=ny+mx*s+my*c;
    A.th=th;A.x=nx;A.y=ny;
    Matter.Body.setAngle(A.mb,th);
    Matter.Body.setPosition(A.mb,{x:nx,y:ny});
    rodTryAnchor(r1);
    info.anchorWorld=[+wx.toFixed(2),+wy.toFixed(2)];
    info.rodEnd1=(function(){var p=rodEndWorld(r1,1);return [+p.x.toFixed(2),+p.y.toFixed(2)];})();
    info.err=+Math.hypot(info.rodEnd1[0]-wx,info.rodEnd1[1]-wy).toFixed(3);
    info.theta0=+th.toFixed(4);info.L=+Math.hypot(info.rodEnd1[0]-P.x,info.rodEnd1[1]-P.y).toFixed(2);
    info.rodLen=+((r1.len!==undefined)?r1.len:-1);
    info.py=P.y;
    Matter.Sleeping.set(A.mb,false);
    return info;};

  /* 辅助：横向单端杆（bug③ 直测） */
  window.__mkFree=function(){
    window.__clean();
    window.__WF=window.__box(400,150,120,15,true);
    var A=window.__box(400,350,40,40,false);
    var r1=makeRod(400,237.5);
    rodPlaceEnds(r1,400,165,400,310,true);rodTryAnchor(r1);
    var r2=makeRod(510,350);
    rodPlaceEnds(r2,440,350,580,350,true);rodTryAnchor(r2);   // 一端在 A 右侧面，一端自由
    window.__A=A;window.__r1=r1;window.__r2=r2;window.__B=null;
    return {r1:r1.anc.map(function(a){return a&&a.B?1:0;}),
            r2:r2.anc.map(function(a){return a&&a.B?1:0;}), py:165};};

  window.__mkSamp=function(){
    window.__samp=function(){
      var A=window.__A,B=window.__B,KE=0,PE=0,i;
      for(i=0;i<bodies.length;i++){var b=bodies[i];
        if(b.dead||!b.mb||b.mb.isStatic)continue;
        var m=b.mb.mass||0,vx=b.mb.velocity.x*60,vy=b.mb.velocity.y*60,w=b.mb.angularVelocity*60;
        KE+=0.5*m*(vx*vx+vy*vy)+0.5*(b.mb.inertia||0)*w*w;
        PE+=-m*GRAV*b.mb.position.y;}
      var rd=0;
      for(i=0;i<bodies.length;i++){var R=bodies[i];
        if(R.kind!=='T'||R.dead||!R.anc)continue;
        for(var e2=0;e2<2;e2++){var a=R.anc[e2];if(!a||!a.B)continue;
          var h=a.B,c=Math.cos(h.th||0),s=Math.sin(h.th||0);
          var wx=h.x+a.ox*c-a.oy*s,wy=h.y+a.ox*s+a.oy*c,pe=rodEndWorld(R,e2);
          var dd=Math.hypot(pe.x-wx,pe.y-wy);if(dd>rd)rd=dd;}}
      return {t:+MW.engine.timing.timestamp.toFixed(1),KE:+KE.toFixed(3),ET:+(KE+PE).toFixed(3),
              rd:+rd.toFixed(3),ath:+(A.mb.angle).toFixed(6),
              aw:+A.mb.angularVelocity.toFixed(5),
              ax:+A.mb.position.x.toFixed(3),ay:+A.mb.position.y.toFixed(3)};};};
"""


def run(scene, frames, arg=None, torque=None):
    with Rig(html=HTML) as r:
        pg = r.page
        pg.evaluate("()=>{" + SCENE + "}")
        tq = pg.evaluate("()=>window.__tq()")
        if torque is not None:
            tq = pg.evaluate("(v)=>window.__tq(v)", torque)
        info = pg.evaluate("()=>window.%s(%s)" % (scene, "" if arg is None else arg))
        pg.evaluate("()=>{window.__mkSamp();window.__rec=[];window.__recOn=true;"
                    "window.__sampler=window.__samp;window.__tick(%d);window.__recOn=false;}" % frames)
        d = pg.evaluate("()=>window.__rec")
        err = pg.evaluate("()=>window.__rig.err")
    return info, d, err, tq


def judge(d, py):
    """★R132 新判据：几何/行为六条（与 `_diag_r278.judge` 同款）。"""
    th = [q["ath"] for q in d]
    first = None
    for i in range(len(th)):
        if abs(th[i]) < 0.15:
            first = i
            break
    ext = sum(1 for i in range(1, len(th) - 1)
              if (th[i] - th[i - 1]) * (th[i + 1] - th[i]) < 0)
    ay = [q["ay"] for q in d]
    return {"1 首达≤30": (first is not None and first <= 30), "first": first,
            "2 末|θ|<0.15": abs(th[-1]) < 0.15, "thend": th[-1],
            "3 不翻圈": max(abs(t) for t in th) < 2.0, "thmax": max(abs(t) for t in th),
            "4 残差≤1px": max(q["rd"] for q in d) <= 1.0, "rd": max(q["rd"] for q in d),
            "5 极值≥4": ext >= 4, "ext": ext,
            "6 Ay含界": (min(ay) >= py - 5) and (max(ay) <= py + 195),
            "ay": (min(ay), max(ay)),
            "aw": max(abs(q["aw"]) for q in d)}


JKEYS = ("1 首达≤30", "2 末|θ|<0.15", "3 不翻圈", "4 残差≤1px", "5 极值≥4", "6 Ay含界")


def legacy_drift(d):
    """旧判据（能量正漂）。**只打印、不判** —— 保留它只为在日志里持续暴露"这把尺子坏了"。"""
    ET = [q["ET"] for q in d]; KE = [q["KE"] for q in d]
    ref = sum(ET[5:10]) / 5.0
    return max(e - ref for e in ET[5:]) / max(1.0, max(KE))


def main():
    print("=" * 136)
    print("_diag_r261 —— R131-64 真复摆（修正夹具）：装配体绕 P 刚性转 θ0，夹具自洽 err≈0")
    print("           ★R132 判据重建：弃用「能量正漂」（已量证失效），改几何/行为六条")
    print("=" * 136)

    firsts = {}      # deg -> 现状首达（供负对照分离度判据）

    for deg in (30, 60):
        print("\n【复摆 θ0=%d°】判据：err≈0 / 首达≤30帧 / 末态收到 0 / 不翻圈 / 残差≤1px / 极值≥4 / Ay 含界"
              % deg)
        for tag, tq in [("O0 现状（ROD_HINGE_TORQUE=1 只铁砧端）", None),
                        ("O1 负对照：ROD_HINGE_TORQUE=0（R131-64 全停）", 0),
                        ("（供参照）O2 τ=true 全开", True)]:
            info, d, err, tqv = run("__mkP", 1200, arg=str(deg), torque=tq)
            if not d:
                print("   %-46s ⚠ 空（info=%s）" % (tag, info))
                continue
            j = judge(d, info["py"])
            th0 = math.radians(deg)
            good = (info["err"] < 1.0 and all(j[k] for k in JKEYS))
            print("   %-46s 开关=%s 夹具: err=%.3fpx 杆长=%.2f 锚=%s θ0=%+.4f"
                  % (tag, tqv.get("val"), info["err"], info["L"], info["r1"], info["theta0"]))
            print("   %46s 首达=%-6s 末θ=%+.4f |θ|峰=%.3f 残差=%.2f 极值=%d Ay=[%.1f,%.1f] |ω|峰=%.5f"
                  % ("", str(j["first"]) if j["first"] is not None else "**从未**",
                     j["thend"], j["thmax"], j["rd"], j["ext"], j["ay"][0], j["ay"][1], j["aw"]))
            print("   %46s 几何判定：%s  ⇒ %s"
                  % ("", "  ".join("%s=%s" % (k, "OK" if j[k] else "FAIL") for k in JKEYS),
                     "★全过" if good else "✗未过"))
            print("   %46s ★旧判据(能量正漂)=%+.4f %s  ← R132 已弃用（与几何行为反向，见文件头）"
                  % ("", legacy_drift(d), "守恒" if legacy_drift(d) <= 0.05 else "注能"))
            print("   %46s θ 每 20 帧（前 400）：%s"
                  % ("", " ".join("%+.2f" % d[i]["ath"] for i in range(0, min(400, len(d)), 20))))
            if err:
                print("   %46s ⚠ %s" % ("", str(err)[:130]))
            if tq is None:
                _ok("O0_%d_现状六条几何全过" % deg, good)
                firsts[deg] = j["first"]
            elif tq is False or tq == 0:
                # ★负对照自检：τ=0 必须**明显慢**（首达 >30 且 ≥5×现状）—— 它绿了 = 尺子没牙。
                f0 = firsts.get(deg)
                slow = (j["first"] is None or j["first"] > 30) and \
                       (f0 is not None and j["first"] is not None and j["first"] >= 5 * f0)
                _ok("O1_%d_负对照仍慢(尺子有牙)" % deg, slow)

    print("\n【bug③ 直测：横向单端杆（另一端自由）】判据：A 完全不动、|ω|峰=0")
    for tag, tq in [("O0 现状", None), ("O1 对照：τ=true", True)]:
        info, d, err, tqv = run("__mkFree", 600, torque=tq)
        xs = [q["ax"] for q in d]; ys = [q["ay"] for q in d]
        span = (max(xs) - min(xs), max(ys) - min(ys))
        awpk = max(abs(q["aw"]) for q in d)
        print("   %-34s 锚=%s 跨度(%.2f,%.2f) |ω|峰=%.5f rd峰=%.2f 旧判据正漂=%+.4f"
              % (tag, info["r2"], span[0], span[1], awpk, max(q["rd"] for q in d), legacy_drift(d)))
        if err:
            print("   %34s ⚠ %s" % ("", str(err)[:130]))
        # ★用户原话③「轻质杆…另一端没有连接时应该是不能影响物体运动啊」⇒ 现状必须完全不动。
        if tq is None:
            _ok("bug3_现状物体完全不动", span[0] < 0.01 and span[1] < 0.01 and awpk < 1e-4)

    print("\n判据汇总：%s"
          % "  ".join("%s=%s" % (k, "PASS" if v else "FAIL") for k, v in RESULTS))
    print("R261_ALL_OK: %s" % (all(v for _, v in RESULTS) and len(RESULTS) == 5))
    print("\nDIAG_R261_DONE")


main()
