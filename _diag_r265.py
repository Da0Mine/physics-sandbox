# -*- coding: utf-8 -*-
"""_diag_r265.py —— **用户三份录屏的真实场景**逐字复现（bug③ / bug④）。

## 场景来源（D:/111临时文件/rec_2026-09-30-*.json，逐帧实测反推）
`rec_2026-09-30-12-55-39.json` 末帧 = 用户原话④的现场：
```json
{"i":2,"k":"W","s":"poly","x":632,"y":153,"fx":1}         ← 固定墙（用户画的）
{"i":4,"k":"W","s":"poly","x":700.26,"y":335.53,"m":2.9993,"a":-0.9649}  ← 物体 A（3kg）
{"i":3,"k":"T","len":170,"anc":[1,1],"ancI":[4,2]}        ← 杆1：A ↔ 墙
{"i":5,"k":"T","len":173.05,"anc":[1,1],"ancI":[6,4]}     ← 杆2：A ↔ 物体 B
{"i":6,"k":"W","s":"poly","x":858.15,"y":476.74,"m":4.4955}  ← 物体 B（4.5kg）
```
录屏环境：W=1432 H=751 groundY=601 PX_PER_M=260 GRAV=2600 模式=uni。

## 判据（用户原话逐字）
④-a「第一个物体明明**右边受力**，但却**右边往上翘**，这不符合受力矩」
     ⇒ A 的姿态：杆2 挂在 A 的**右侧**、另一端吊着 B ⇒ 力矩方向应为**顺时针 =
        θ 增大（Matter y 向下、θ 顺时针为正）** ⇒ A 的**右侧下沉**。
④-b「后面这整个系统还**无故抽动**，**凭空获得大量动能**」
     ⇒ 总能量 E=KE+PE 正漂 ≤ 0.05×KE峰（标杆：静止基线 +0.0000）。

臂：
  W0 现状（产品原样）
  W1 对照：ROD_HINGE_TORQUE=true（旧行为）—— 应注能 FAIL，证明尺子有牙

用法： /d/python3.12.1/python.exe -u _diag_r265.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# ★★R131-64 入册改造：`verdict()` 只认最后一行 `ALL_OK: True`。本探针原先无该标记 ⇒
#   永远无法入册 ⇒「系统无故抽动/凭空获动能」这类注能 bug 没有在册守卫。
RESULTS = []


def _ok(name, val):
    RESULTS.append((name, bool(val)))


SCENE = r"""
  window.__tq=function(v){
    if(typeof v==='undefined'){try{return {val:ROD_HINGE_TORQUE,ok:true};}
                              catch(e){return {val:null,ok:false,e:String(e)};}}
    try{ROD_HINGE_TORQUE=!!v;return {val:ROD_HINGE_TORQUE,ok:true};}
    catch(e){return {val:null,ok:false,e:String(e)};}};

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
  window.__mkRod=function(x0,y0,x1,y1){
    var r=makeRod((x0+x1)/2,(y0+y1)/2);
    rodPlaceEnds(r,x0,y0,x1,y1,true);rodTryAnchor(r);return r;};

  /* ★ 逐字复现 rec_12-55-39 末帧的拓扑：
   *   墙(632,153) ── 杆1(len 170) ── A(700,336, m=3)
   *                                  └─ 杆2(len 173) ── B(858,477, m=4.5)
   * 用产品「把杆端放到宿主表面并吸附」的标准流程装配。 */
  window.__mkRec=function(){
    window.__clean();
    var WF=window.__box(632,153,60,15,true);         /* 用户画的固定墙 */
    /* 杆1：上端贴墙下沿(632,170)，下端贴 A 上侧（先给 A 一个初位） */
    var A=window.__box(700,336,26,26,false);
    var r1=makeRod(666,253);
    rodPlaceEnds(r1,632,171,700,310,true);rodTryAnchor(r1);
    /* 杆2：A 右侧面 → B */
    var r2=makeRod(779,406);
    rodPlaceEnds(r2,726,336,832,477,true);rodTryAnchor(r2);
    var B=window.__box(858,477,26,26,false);
    rodPlaceEnds(r2,726,336,832,477,true);rodTryAnchor(r2);
    window.__WF=WF;window.__A=A;window.__r1=r1;window.__r2=r2;window.__B=B;
    var ancR1=r1.anc.map(function(a){return a&&a.B?(a.B===WF?'WALL':(a.B===A?'A':'?')):null;});
    var ancR2=r2.anc.map(function(a){return a&&a.B?(a.B===A?'A':(a.B===B?'B':'?')):null;});
    return {r1:ancR1,r2:ancR2,thA:+(A.th||0).toFixed(4),
            r1len:+((r1.len!==undefined)?r1.len.toFixed(1):-1),
            r2len:+((r2.len!==undefined)?r2.len.toFixed(1):-1)};};

  window.__mkSamp=function(){
    window.__samp=function(){
      var A=window.__A,KE=0,PE=0,i;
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
              rd:+rd.toFixed(2),ath:+(A.th||0).toFixed(6),aw:+A.mb.angularVelocity.toFixed(6),
              ax:+A.x.toFixed(3),ay:+A.y.toFixed(3)};};};
"""


def run(frames, torque=None):
    with Rig(html=HTML) as r:
        pg = r.page
        pg.evaluate("()=>{" + SCENE + "}")
        info = pg.evaluate("()=>window.__mkRec()")
        tq = pg.evaluate("()=>window.__tq()")
        if torque is not None:
            tq = pg.evaluate("()=>window.__tq(%s)" % ("true" if torque else "false"))
        pg.evaluate("()=>{window.__mkSamp();window.__rec=[];window.__recOn=true;"
                    "window.__sampler=window.__samp;window.__tick(%d);window.__recOn=false;}" % frames)
        d = pg.evaluate("()=>window.__rec")
        err = pg.evaluate("()=>window.__rig.err")
    return info, d, err, tq


def main():
    print("=" * 130)
    print("_diag_r265 —— 用户录屏 rec_12-55-39 逐字复现（墙-杆1-A-杆2-B），1200 帧")
    print("=" * 130)

    # ★★判据（实测标定，2026-09-30）：
    #   W0（现状 ROD_HINGE_TORQUE=false）必须：④-a θA 正向下沉（Δ>0.02，实测 +0.5048）
    #                                    且 ④-b 能量正漂 ≤0.05（实测 +0.0035）
    #   W1（对照 τ=true）必须是**注能**（drift >0.05，实测 +1.1178）—— 这是**负对照**，
    #      它红了才证明这把尺子有牙（否则 W0 的绿是「尺子失效」而不是「产品正确」）。
    w0_good = False
    w1_bad_as_expected = False

    for tag, tq in [("W0 现状（ROD_HINGE_TORQUE=false）", None),
                    ("W1 对照：ROD_HINGE_TORQUE=true", True)]:
        info, d, err, tqv = run(1200, tq)
        if not d:
            print("   %s ⚠ 空" % tag)
            continue
        KE = [q["KE"] for q in d]; ET = [q["ET"] for q in d]
        th = [q["ath"] for q in d]
        ref = sum(ET[5:10]) / 5.0
        exc = max(e - ref for e in ET[5:])
        kp = max(KE)
        drift = exc / max(1.0, kp)
        sink_ok = (th[-1] - th[0]) > 0.02
        cons_ok = drift <= 0.05
        print("\n【%s】（开关读回=%s）" % (tag, tqv.get("val")))
        print("   装配：锚 r1=%s  r2=%s  杆长 r1=%.1f r2=%.1f  θA0=%+.4f"
              % (info["r1"], info["r2"], info["r1len"], info["r2len"], info["thA"]))
        print("   θA: 首 %+.4f → 末 %+.4f（Δ=%+.4f；**正=顺时针=右侧下沉**）"
              % (th[0], th[-1], th[-1] - th[0]))
        print("   θA 极值：min %+.4f max %+.4f 极值数=%d"
              % (min(th), max(th),
                 sum(1 for i in range(1, len(th) - 1)
                     if (th[i] - th[i - 1]) * (th[i + 1] - th[i]) < 0)))
        print("   KE峰=%12.1f  总能量正漂/KE峰=**%+.4f** %s  |  杆端残差峰=%.2f"
              % (kp, drift, "守恒 OK " if cons_ok else "**注能 FAIL**",
                 max(q["rd"] for q in d)))
        print("   ⇒ ④-a（右边受力应右沉）%s" % ("PASS" if sink_ok else "FAIL/需人工核对"))
        print("   ⇒ ④-b（能量守恒）%s" % ("PASS" if cons_ok else "FAIL"))
        if err:
            print("   ⚠ %s" % str(err)[:140])
        if tq is None:
            w0_good = sink_ok and cons_ok
        else:
            w1_bad_as_expected = (not cons_ok)

    _ok("W0现状守恒且右沉", w0_good)
    _ok("W1对照仍注能(尺子有牙)", w1_bad_as_expected)
    print("\n判据汇总：%s"
          % "  ".join("%s=%s" % (k, "PASS" if v else "FAIL") for k, v in RESULTS))
    print("R265_ALL_OK: %s" % (all(v for _, v in RESULTS) and len(RESULTS) == 2))
    print("\nDIAG_R265_DONE")


main()
