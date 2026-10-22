# -*- coding: utf-8 -*-
"""R78 整轮探针（1 条用户需求 / 8 条断言），一次浏览器启动跑完。

用户需求（⑤）：「弹簧压缩到最小后碰撞吸能」—— 弹簧连两个物体、压到最短后被硬挡板拦住，
每次触底都要吃掉一部分能量，越弹越小。

根因（1D 复刻 `_replica_r77_scheme.py` + 页面 A/B `_diag_r77_ab.py` 双向钉死）：
  `frame()` 的次序是「stepMatter 推进位置（用上一帧末的速度）→ stepSprings 施力 → 触底块」，
  所以触底判定成立时位置**已推进过整整一帧**、弹力也已按「整帧压在挡板上」结算了一份幅值固定的
  冲量 f=ks(minLen−len)。旧代码反射时把这份**施力后**的轴向速度当碰撞速度用 ⇒ 每弹一次多扣
  一份整帧触底冲量（实测 ks=50/len=60/minLen=8 时每弹 ΔH̃=−47001，9 个转折点就掉 79%）。
修法：反射作用在**施力前**的轴向速度上（`B._sv0/_sv1`，见 index.html 触底块长注释）。

═══════════════ 度量口径（这一节是三轮试错的结论，改探针前务必读完）═══════════════
夹具：两个 60×60 方块用一根 ks=50、damp=0 的弹簧连起来，GRAV=0、frictionAir=0（无耗散通道）。
四段各 300 帧（PH=300），每段开头复位（位置+姿态+速度全部归零、显式禁睡）：
  预热段 len=380  ——  只用来让页面进入稳定期，不参与任何断言
  P1     len=380  —— 不触底（自由振荡）
  P2     len= 60  —— **触底**（minLen=8，内侧转折点被挡板截断）
  P3     len=200  —— 不触底，与 P2 **同能量同劲度**，只差「挡板是否生效」

⚠ 为什么必须有预热段：页面刚加载的 ~100 帧 rAF 间隔不规则 ⇒ `frame()` 的
  dt=clamp((now−lastT)/1000, 0.008, 0.033) 逐帧变化 ⇒ 离散映射**非自治**，线性振子的
  绝热不变量是 E/ω 而不是 E，振幅会漂到另一个值。实测同一夹具固定 len=380：
  预热期测量的那一段读数 180.5→195.0 / →205.3 / →165.3（初值 180，`_diag_r78_free.py`），
  而 600 帧之后测量则稳定到 0.1%（P3 三次 0.9994/0.9995/1.0009）。这是**既有**性质
  （pre 基线同样漂，1.0000 vs 1.0260），不是 R78 引入的，但会污染夹具 ⇒ 测量段一律放稳定期。

⚠ 保留比一律用「区间振幅 max|d−len|」，不要用能量单点读数。踩过的三个坑：
  ① 朴素 E=½ksx²+½μv²：`frame()` 是「位置先、力后」的辛欧拉，E 以 ωh 量级有界振荡
     （实测极差/均值 0.47）；转折点检测偏开峰值 1 帧，读数就偏 ±16% ⇒ 同一版本三次
     1.0015 / 1.0883 / 0.8832，阈值无从谈起。
  ② 不变量 H̃=½ksx²+½μv²+½ks·x·v：固定步长下精确守恒（离散映射 600 帧极差/均值 =
     0.00000000），但 dt 抖动一样破坏它（页面实测 0.326）。
  ③ 「采样到的 d 最值再平方」：错在拿单点当峰值。
  max|d−len| 是**极值**，区间盖住完整周期就必然采到（偏 0.5 帧只差 0.35%），与对齐无关。

组 A —— 触底吸能（核心，判别力来源）
  A1  P2 区间振幅保留比 ≥ 0.70
      ← 同口径实测：post 0.8678 / 0.8681 / 0.8693（三次）/ pre 基线 0.1988 / 0.1985
  A2a P3（不触底、同能量）保留比 ≥ 0.97（post 0.9995/0.9984/0.9976 / pre 0.9999~1.0029，两侧都该过）
  A2b P3 − P2 ≤ 0.20（P2/P3 只差挡板 ⇒ A1 的损失只能归因于挡板；post 0.1297~0.1314 / pre 0.8011~0.8044）
  A3  P2 末段相邻转折点 |ΔA|/A ≤ 3%（已是近无损轨道，而非「变慢的持续塌缩」；post 0.0205~0.0209 / pre 0.1385）

组 B —— 撞击振子的周期物理（防止「用改坏动力学换能量守恒」）
  B1  实测撞板周期 ∈ [T_解析 − 1, T_解析 + 1] 帧，
      T_解析 = 2·arccos(−(len−minLen)/A)/ω，ω 由 P1 自由振荡实测 —— 两者都实测，不硬编码 ω。
      （post 实测 24.00 vs 23.91~23.92，差 0.08~0.09 帧；pre 因振幅快速塌缩差 2.24 帧）
  B2  P1（不触底）自由段振幅保留比 ∈ [0.95, 1.06]（既不该衰减也不该增长）
      （post 0.9972~1.0015 / pre 1.0010~1.0013 ⇒ 这条是「守卫」而非判别项）

组 C —— 触底响应语义（直接钉 R78 的修法本身）
  C1  每次触底的**轴向速度反射比** |v_out|/|v_in| ∈ [0.97, 1.03]
      —— SPR_STOP_E=1 的挡板语义，与「施力前/施力后」无关地直接量到反射结果。
      post 10 次全部 1.0000（三次复现）；pre 均值 0.7425 / 最差 0.4436（越弹越弱）。
  C2  触底确实发生过：P2 的 min(d) ≤ minLen + 0.5，且检测到 ≥ 8 次反射，否则 A 组空转。
      （顺带对 pre 有判别力：pre 能量塌得太快，全程只检出 6 次明显反射。）

判别力小结：pre 基线 2/8（通过的恰是 A2a/B2 两条「未触及路径」守卫），post 8/8（三次连过）。

print 末尾必须是 `R78_ALL_OK: True`（_reg_all.sh 的 verdict 正则认这一行）。
跑法：D:/python3.12.1/python.exe _probe_r78.py [index.html]
"""
import math
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
VW, VH = 1400, 900

A1_TH = 0.70       # post 0.868~0.869 / pre 0.1985 ⇒ 两侧余量 1.24 倍 / 3.52 倍
B2_LO, B2_HI = 0.95, 1.06

# 相位：0=预热（不参与断言），1=P1(len380 不触底)，2=P2(len60 触底)，3=P3(len200 不触底同能量)
SETUP = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  function rect(x,y,w,h){
    var p=[[x-w/2,y-h/2],[x+w/2,y-h/2],[x+w/2,y+h/2],[x-w/2,y+h/2]];
    return mkBoundary(p,{shape:'rect',closed:true});
  }
  wipe();
  GRAV=0; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=0;
  var AX=300, AY=300;
  var A=rect(AX,AY,60,60), B2=rect(560,AY,60,60);
  A.mb.collisionFilter.group=-7; B2.mb.collisionFilter.group=-7;
  var S=makeSpring(330,300,530,300);
  springTryAnchor(S);
  var anchored=[!!S.anc[0],!!S.anc[1]];
  Matter.Body.setVelocity(A.mb,{x:0,y:0}); Matter.Body.setVelocity(B2.mb,{x:0,y:0});
  S.damp=0;
  // ★R118：默认 ks 50→100（用户点名 100n/m）。本探针的全部解析判据（A 组 H̃ 不变量、
  //   A3 逐转折点 3%、B1 撞板周期、C 组反射比）都是在 ks=50 工作点标定的——夹具一直
  //   浮在出厂值上，R118 把工作点漂了。这里把自由变量显式钉回 50，判据一字不改。
  S.ks=50;
  springSetLen(S,380);
  var PH=300;
  // 第一项是预热段（相位 0），之后才是参与断言的 P1/P2/P3
  var SEGS=[{len:380,d0:195.35},{len:380,d0:195.35},{len:60,d0:195.35},{len:200,d0:335.35}];
  var NF=PH*SEGS.length;
  window.__ab={A:A,B2:B2,S:S,AX:AX,AY:AY,frames:0,phase:0,PH:PH,skip:0,done:false,samples:[],
               segs:SEGS,nf:NF};
  var st=window.__ab;
  function live(){
    var p0=S.anc[0]?springAnchoredWorld(S,0):S.e0;
    var p1=S.anc[1]?springAnchoredWorld(S,1):S.e1;
    var dx=p1.x-p0.x, dy=p1.y-p0.y, d=Math.hypot(dx,dy)||1e-6;
    var ux=dx/d, uy=dy/d;
    var av=A.mb.velocity||{x:0,y:0}, bv=B2.mb.velocity||{x:0,y:0};
    var vrel=((bv.x-av.x)*ux+(bv.y-av.y)*uy)*60;      // px/s，>0 = 两端在分离
    var minLen=Math.max(8,S.len*0.12);
    var de=Math.max(d,minLen);
    var x=de-S.len, vf=vrel/60;
    return {d:d, vrel:vrel, minLen:minLen, E:0.25*vrel*vrel+0.5*S.ks*x*x,
            H:0.5*S.ks*x*x + 0.25*vrel*vrel + 0.5*S.ks*x*vf};
  }
  function sample(){
    st.frames++;
    var skipThis=(st.skip>0); if(st.skip>0)st.skip--;
    var seg=Math.floor(st.frames/PH);
    if(st.frames===2||(st.frames%PH===0&&seg<SEGS.length)){
      var sg=SEGS[seg];
      springSetLen(S,sg.len);
      Matter.Body.setPosition(A.mb,{x:AX,y:AY});  Matter.Body.setAngle(A.mb,0);
      Matter.Body.setPosition(B2.mb,{x:AX+sg.d0+64.65,y:AY}); Matter.Body.setAngle(B2.mb,0);
      Matter.Body.setVelocity(A.mb,{x:0,y:0});    Matter.Body.setAngularVelocity(A.mb,0);
      Matter.Body.setVelocity(B2.mb,{x:0,y:0});   Matter.Body.setAngularVelocity(B2.mb,0);
      Matter.Sleeping.set(A.mb,false); Matter.Sleeping.set(B2.mb,false);
      st.phase=seg; st.skip=1; skipThis=true;
    }
    if(!skipThis&&st.frames>4){
      var L=live();
      if(st.samples.length<4000)
        st.samples.push([st.frames,st.phase,+L.d.toFixed(3),+L.vrel.toFixed(1),
                         +L.E.toFixed(1),+S.len.toFixed(0),+L.minLen.toFixed(2),+L.H.toFixed(1)]);
    }
    if(st.frames<NF)requestAnimationFrame(sample); else st.done=true;
  }
  requestAnimationFrame(sample);
  return {anchored:anchored,ks:S.ks,damp:S.damp,PH:PH,nf:NF,segs:SEGS};
}"""

READ = r"""()=>{var st=window.__ab;return {frames:st.frames,done:!!st.done,samples:st.samples};}"""


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def out_turnings(rows, vmax=300.0):
    """外侧转折点：d 的局部极大且 |vrel| 小。仅用于测周期与逐转折点振幅趋势。"""
    ext = []
    for i in range(3, len(rows) - 3):
        win = [rows[j][2] for j in range(i - 3, i + 4)]
        if rows[i][2] == max(win) and abs(rows[i][3]) < vmax:
            if not ext or rows[i][0] - ext[-1][0] > 8:
                ext.append(rows[i])
    return ext


def seg_amp(rows, ln, skip=12):
    """区间振幅 = max|d − len|（极值，对采样对齐不敏感；见文件头「度量口径」）。"""
    xs = [abs(r[2] - ln) for r in rows[skip:]]
    return max(xs) if xs else 0.0


def seg_retention(rows, ln):
    """保留比 = (后 1/3 振幅 / 前 1/3 振幅)²。"""
    n = len(rows)
    if n < 30:
        return None, None, None
    k = n // 3
    a0 = seg_amp(rows[:k], ln)
    a1 = seg_amp(rows[-k:], ln)
    if a0 <= 0:
        return None, a0, a1
    return (a1 / a0) ** 2, a0, a1


def main():
    checks = []

    def ck(name, ok, detail):
        checks.append((name, bool(ok), detail))
        print("  [%s] %-54s %s" % ("PASS" if ok else "FAIL", name, detail))

    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(800)
        st = pg.evaluate(SETUP)
        print("夹具: ks=%s damp=%s PH=%s anchored=%s 总帧=%s（含 300 帧预热）"
              % (st["ks"], st["damp"], st["PH"], st["anchored"], st["nf"]))
        for _ in range(80):
            pg.wait_for_timeout(300)
            r = pg.evaluate(READ)
            if r["done"]:
                break
        r = pg.evaluate(READ)
        sm = r["samples"]
        print("采样 %d 帧\n" % len(sm))
        if len(sm) < 800:
            print("R78_ALL_OK: False  (采样不足，可能页面报错)")
            print("PAGEERRORS:", errs)
            br.close()
            sys.exit(1)

        # 相位 1/2/3 = P1/P2/P3，相位 0 = 预热（丢弃）
        segs = {i: [s for s in sm if s[1] == i] for i in (1, 2, 3)}
        LEN = {1: 380.0, 2: 60.0, 3: 200.0}
        NAM = {1: "P1 len=380 不碰挡板", 2: "P2 len= 60 **碰挡板**", 3: "P3 len=200 不碰挡板(同能量)"}
        ext = {i: out_turnings(segs[i]) for i in (1, 2, 3)}
        ret = {i: seg_retention(segs[i], LEN[i]) for i in (1, 2, 3)}

        print("=== 组 A：触底吸能（口径 = 区间振幅 max|d−len|）===")
        for i in (1, 2, 3):
            rt, a0, a1 = ret[i]
            print("  %-30s 转折点 %2d 个  振幅 %.2f→%.2f  保留比 %s"
                  % (NAM[i], len(ext[i]), a0 if a0 else -1, a1 if a1 else -1,
                     "%.4f" % rt if rt is not None else "n/a"))
        print("  --- 首末转折点明细（帧, d, |vrel|, 朴素E, H̃, S.len）---")
        for i in (1, 2, 3):
            for e in (ext[i][:1] + ext[i][-1:]):
                print("     P%d 帧%4d  d=%7.2f |v|=%6.1f  E朴=%8.0f  H̃=%8.0f  len=%4.0f  |d-len|=%6.2f"
                      % (i, e[0], e[2], abs(e[3]), e[4], e[7], e[5], abs(e[2] - LEN[i])))
        r1, r2, r3 = ret[1][0], ret[2][0], ret[3][0]
        ck("A1 P2(碰挡板) 区间振幅保留比 >= %.2f" % A1_TH, r2 is not None and r2 >= A1_TH,
           "实测 %s（pre 基线同口径 0.1985~0.1988）" % ("%.4f" % r2 if r2 else -1))
        ck("A2a P3(不碰挡板,同能量) 保留比 >= 0.97", r3 is not None and r3 >= 0.97,
           "实测 %s" % ("%.4f" % r3 if r3 else -1))
        ck("A2b P3 - P2 <= 0.20（损失只能归因于挡板）",
           (r2 is not None and r3 is not None and (r3 - r2) <= 0.20),
           "差 %s" % ("%.4f" % (r3 - r2) if (r2 and r3) else -1))

        a2 = [abs(e[2] - 60.0) for e in ext[2] if e[0] > 420]
        rel = [abs(a2[i + 1] - a2[i]) / a2[i] for i in range(len(a2) - 1) if a2[i] > 0]
        ck("A3 P2 末段相邻转折点 |ΔA|/A <= 3%", bool(rel) and max(rel) <= 0.03,
           "最差 %.4f（pre 基线 0.1385）" % (max(rel) if rel else -1))

        # B：周期物理
        print("\n=== 组 B：撞击振子周期 ===")
        Tfree = Tmeas = Tan = None
        if len(ext[1]) >= 3:
            Tfree = mean([ext[1][i + 1][0] - ext[1][i][0] for i in range(len(ext[1]) - 1)])
        if len(ext[2]) >= 3:
            Tmeas = mean([ext[2][i + 1][0] - ext[2][i][0] for i in range(len(ext[2]) - 1)])
            A2m = mean([abs(e[2] - 60.0) for e in ext[2]])
            if Tfree and A2m > 52.5:
                Tan = 2 * math.acos(-(60 - 8) / A2m) / (2 * math.pi / Tfree)
                print("  P1 自由周期 T_free = %.2f 帧；P2 撞板周期 T_meas = %.2f 帧（振幅 A=%.2f）"
                      % (Tfree, Tmeas, A2m))
                print("  T_解析 = 2·arccos(-(len-minLen)/A)/ω = %.2f 帧" % Tan)
        ck("B1 撞板周期与解析撞击振子一致（±1 帧）",
           (Tan is not None and Tmeas is not None and abs(Tmeas - Tan) <= 1.0),
           "|%.2f - %.2f| = %.2f" % (Tmeas or -1, Tan or -1, abs((Tmeas or 0) - (Tan or 0))))
        ck("B2 P1(不触底) 自由段保留比 ∈ [%.2f, %.2f]" % (B2_LO, B2_HI),
           r1 is not None and B2_LO <= r1 <= B2_HI, "实测 %s" % ("%.4f" % r1 if r1 else -1))

        # C：触底响应语义 —— 直接量「每次触底的轴向速度反射比」
        print("\n=== 组 C：触底响应语义（反射速度比）===")
        rows = segs[2]
        refl = []
        for i in range(1, len(rows)):
            if rows[i - 1][3] * rows[i][3] < 0 and rows[i][2] < 8 + 6:
                v_in, v_out = abs(rows[i - 1][3]), abs(rows[i][3])
                if v_in > 1:
                    refl.append((rows[i][0], v_in, v_out, v_out / v_in))
        print("  检出 %d 次触底反射：" % len(refl))
        for f, vi, vo, rr in refl[:12]:
            print("     帧 %4d  |v_in|=%7.1f  |v_out|=%7.1f  比 %.4f" % (f, vi, vo, rr))
        rr_mean = mean([x[3] for x in refl])
        rr_worst = min([x[3] for x in refl]) if refl else 0
        ck("C1 触底轴向速度反射比 ∈ [0.97, 1.03]",
           bool(refl) and 0.97 <= rr_worst and all(x[3] <= 1.03 for x in refl),
           "均值 %.4f 最差 %.4f（pre 基线 0.7425 / 0.4436）" % (rr_mean, rr_worst))
        dmin = min([s[2] for s in rows]) if rows else 999
        ck("C2 触底确实发生（min(d) <= minLen+0.5 且反射 >= 8 次）",
           dmin <= 8.5 and len(refl) >= 8, "min(d)=%.3f，反射 %d 次" % (dmin, len(refl)))

        npass = sum(1 for c in checks if c[1])
        print("\n===== 汇总: %d/%d =====" % (npass, len(checks)))
        for n, ok, d in checks:
            if not ok:
                print("  FAILED: %s  (%s)" % (n, d))
        print("PAGEERRORS:", errs)
        print("R78_ALL_OK: %s" % ("True" if npass == len(checks) and not errs else "False"))
        br.close()
        sys.exit(0 if npass == len(checks) and not errs else 1)


if __name__ == "__main__":
    main()
