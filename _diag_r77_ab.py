# -*- coding: utf-8 -*-
"""R77 诊断（A/B 对照）：同能量、同劲度、同 ω，只差「挡板是否生效」（只打印数据，不改产品）。

动机：`_diag_r77_sprmin.py` 的逐秒表里，控制段（d∈[200,565]，d 永远 > minLen=45.6，
**不触底**）能量守恒（后半/前半 = 1.0023），实验段（len=60 ⇒ minLen=8，必然触底）掉到平台。
两段只差「是否撞挡板」一件事 ⇒ 用**三段**把这件事钉死：

  段 | len | minLen | 复位锚距 d0 | E0 = ½k(d0−len)²        | 内侧转折点          | 挡板
  ---+-----+--------+------------+-------------------------+---------------------+-----
   P1| 380 |  45.6  |   195.35   | 25·184.65² = 852,250    | 380−184.65=195.35   | 不碰
   P2|  60 |   8    |   195.35   | 25·135.35² = 457,975    | 60−135.35 = −75.35 → 被挡板卡在 8 | **碰**
   P3| 200 |  24     |   335.35   | 25·135.35² = 457,975    | 200−135.35 = 64.65  | 不碰

P2 与 P3 **能量、振幅(135.35)、劲度、ω=10rad/s、力幅 |ks·(dEff−len)|≤6750 全部相同**，
唯一差别是 P2 的内侧转折点落到了挡板里 ⇒ 若 P2 掉能量而 P3 不掉，则损失**由挡板引起**；
若两段掉得一样多，则损失在弹力通道/积分器里，与挡板无关。这正是本轮先要分清的事。

口径与 `_diag_r77_sprmin.py` 完全一致：E = ½μ·v_rel² + ½k(dEff−len)²，μ=0.5（两个 60×60
方块的 JS 侧 h.mass 都实测为 1 ⇒ μ = 0.5 精确成立，见 `_diag_r77_attr.py` 口径自检）。
· GRAV=0、S.damp=0、frictionAir=0（实测 airA/airB 都是 0）⇒ 无任何耗散通道。
· d 用 `springAnchoredWorld` **实时**求（不读 S.cur/e0/e1 这种「上一帧同步过」的缓存值）。

跑法：D:/python3.12.1/python.exe _diag_r77_ab.py [index.html]
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
VW, VH = 1400, 900

SETUP = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  function rect(x,y,w,h){
    var p=[[x-w/2,y-h/2],[x+w/2,y-h/2],[x+w/2,y+h/2],[x-w/2,y+h/2]];
    return mkBoundary(p,{shape:'rect',closed:true});
  }
  wipe();
  GRAV=0; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=0;
  var AX=300, BX=560, AY=300;
  var A=rect(AX,AY,60,60), B2=rect(BX,AY,60,60);
  A.mb.collisionFilter.group=-7; B2.mb.collisionFilter.group=-7;
  var S=makeSpring(330,300,530,300);
  springTryAnchor(S);
  var anchored=[!!S.anc[0],!!S.anc[1]];
  Matter.Body.setVelocity(A.mb,{x:0,y:0}); Matter.Body.setVelocity(B2.mb,{x:0,y:0});
  S.damp=0;
  springSetLen(S,380);
  // 三段：PH 帧一段
  var PH=300;
  window.__ab={A:A,B2:B2,S:S,AX:AX,AY:AY,frames:0,phase:0,PH:PH,skip:0,done:false,
               samples:[],segs:[
                 {len:380,d0:195.35},
                 {len:60, d0:195.35},
                 {len:200,d0:335.35}
               ]};
  var st=window.__ab;
  function live(){
    var p0=S.anc[0]?springAnchoredWorld(S,0):S.e0;
    var p1=S.anc[1]?springAnchoredWorld(S,1):S.e1;
    var dx=p1.x-p0.x, dy=p1.y-p0.y, d=Math.hypot(dx,dy)||1e-6;
    var ux=dx/d, uy=dy/d;
    var av=A.mb.velocity||{x:0,y:0}, bv=B2.mb.velocity||{x:0,y:0};
    var vrel=((bv.x-av.x)*ux+(bv.y-av.y)*uy)*60;      // px/s
    var minLen=Math.max(8,S.len*0.12);
    var de=Math.max(d,minLen);
    return {d:d, vrel:vrel, minLen:minLen, E:0.25*vrel*vrel+0.5*S.ks*Math.pow(de-S.len,2)};
  }
  function sample(){
    st.frames++;
    var skipThis=(st.skip>0); if(st.skip>0)st.skip--;
    var seg=Math.floor(st.frames/PH);
    if(st.frames===2||(st.frames%PH===0&&seg<3)){
      var sg=st.segs[seg];
      // 显式复位：位置 + 速度 + 姿态一律归零，并**显式禁睡**（GRAV=0 下引擎会把静止体判睡，
      // 入睡时机取决于 rAF 对齐 ⇒ 有效初态每次不同，测能量守恒的夹具必须避免）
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
      if(st.samples.length<3000)
        st.samples.push([st.frames,st.phase,+L.d.toFixed(3),+L.vrel.toFixed(1),
                         +L.E.toFixed(1),+S.len.toFixed(0),+L.minLen.toFixed(1)]);
    }
    if(st.frames<900)requestAnimationFrame(sample); else st.done=true;
  }
  requestAnimationFrame(sample);
  return {anchored:anchored,ks:S.ks,damp:S.damp,PH:PH,segs:st.segs};
}"""

READ = r"""()=>{var st=window.__ab;return {frames:st.frames,done:!!st.done,samples:st.samples};}"""


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(800)
        st = pg.evaluate(SETUP)
        print("夹具: ks=%s damp=%s PH=%s anchored=%s" % (st["ks"], st["damp"], st["PH"], st["anchored"]))
        print("运行时: air=%s" % pg.evaluate(
            "()=>({a:window.__ab.A.mb.frictionAir,b:window.__ab.B2.mb.frictionAir,"
            "g:MW.engine.gravity.y})"))
        for _ in range(60):
            pg.wait_for_timeout(300)
            r = pg.evaluate(READ)
            if r["done"]:
                break
        r = pg.evaluate(READ)
        sm = r["samples"]
        print("采样 %d 帧" % len(sm))
        names = ["P1 len=380 不碰挡板(E0=852250,d0=195.35,内侧转折 195.35)",
                 "P2 len= 60 **碰挡板**(E0=457975,d0=195.35,内侧转折 -75.35→卡 8)",
                 "P3 len=200 不碰挡板(E0=457975,d0=335.35,内侧转折 64.65)"]
        print("\n=== 每秒 E 平均（每段 300 帧 = 5s）===")
        for ph in range(3):
            ss = [s for s in sm if s[1] == ph]
            if not ss:
                continue
            print("\n  [%s]" % names[ph])
            print("   秒(段内) |   E 平均   |  d 范围        (len=%s minLen=%s)"
                  % (ss[0][5], ss[0][6]))
            for k in range(5):
                w = [s for s in ss if k * 60 <= (s[0] -1) % 300 < (k + 1) * 60]
                if not w:
                    continue
                es = [s[4] for s in w]
                ds = [s[2] for s in w]
                print("     %d      | %10.0f | [%.1f, %.1f]" % (k, mean(es), min(ds), max(ds)))

        print("\n=== 末段/首段（每段都跳过前 60 帧的注入/复位瞬态）===")
        print("  段                      |   E 首(平均)  |   E 末(平均)  |  比值")
        summ = {}
        for ph in range(3):
            ss = [s for s in sm if s[1] == ph and (s[0] - 1) % 300 > 60]
            if len(ss) < 120:
                continue
            head = [s[4] for s in ss[:60]]
            tail = [s[4] for s in ss[-60:]]
            summ[ph] = (mean(head), mean(tail), mean(tail) / mean(head) if mean(head) else 0)
            print("  %-24s | %12.0f | %12.0f | %.4f"
                  % (names[ph][:24], mean(head), mean(tail), summ[ph][2]))

        if 1 in summ and 2 in summ:
            print("\n=== 判定 ===")
            print("  P2 比值=%.4f   P3 比值=%.4f" % (summ[1][2], summ[2][2]))
            print("  P2 与 P3 输入能量完全相同（%d / %d），唯一差别是 P2 撞挡板。"
                  % (summ[1][0], summ[2][0]))
            print("  ⇒ P2 明显低于 P3 = 损失由挡板引起；两段接近 = 损失与挡板无关。")

        # 逐周期转折点（d 的局部极值）—— 给出「每次触底掉多少」
        print("\n=== 转折点序列（d 的局部极值, 用 ±3 帧窗口判据）===")
        for ph in (1, 2):
            ss = [s for s in sm if s[1] == ph]
            ext = []
            for i in range(3, len(ss) - 3):
                win = [ss[j][2] for j in range(i - 3, i + 4)]
                if ss[i][2] == max(win) or ss[i][2] == min(win):
                    if abs(ss[i][3]) < 260:
                        if not ext or ss[i][0] - ext[-1][0] > 8:
                            ext.append(ss[i])
            print("  [%s]" % names[ph][:24])
            print("     帧  |   d    | |vrel| |    E     | E/E0")
            e0 = ext[0][4] if ext else 1
            for e in ext[:12]:
                print("   %5d | %6.2f | %6.1f | %8.0f | %.4f"
                      % (e[0], e[2], abs(e[3]), e[4], e[4] / e0))
        print("\nPAGEERRORS:", errs)
        br.close()


if __name__ == "__main__":
    main()
