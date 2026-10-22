# -*- coding: utf-8 -*-
"""R78 长时程平台诊断（只打印数据，不改产品）。

目的：R78 修复后 A/B 的 P2 比值 = 0.9592（基线 0.3040），但转折点序列仍从 456226 缓降到
390900（7 个周期 0.857）。必须区分两种可能：
  ① 收敛到**不动点**（剩余缓降只是 1D 复刻里 p 模式的那段瞬态，之后 E 恒定）；
  ② 持续塌缩（只是变慢了，最终仍会吃到 ½ks(minLen−len)² = 67600 的极限环）。
基线是 ②（吃到刚好够不到挡板为止）。判据：跑 1400 帧（≈37 个周期），看转折点 E 序列
末段是否横向（差分 → 0），而不是单调递减。

口径与 `_diag_r77_ab.py` 完全一致（同一 live()、同一转折点判据）。
跑法：D:/python3.12.1/python.exe _diag_r78_plateau.py [index.html] [NF]
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
NF = int(sys.argv[2]) if len(sys.argv) > 2 else 1400
VW, VH = 1400, 900

SETUP = r"""()=>{
  var NF=%d;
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
  Matter.Body.setVelocity(A.mb,{x:0,y:0}); Matter.Body.setVelocity(B2.mb,{x:0,y:0});
  S.damp=0;
  springSetLen(S,60);
  var st=window.__ab={A:A,B2:B2,S:S,AX:AX,AY:AY,frames:0,done:false,samples:[],NF:NF};
  var D0=195.35;
  function live(){
    var p0=S.anc[0]?springAnchoredWorld(S,0):S.e0;
    var p1=S.anc[1]?springAnchoredWorld(S,1):S.e1;
    var dx=p1.x-p0.x, dy=p1.y-p0.y, d=Math.hypot(dx,dy)||1e-6;
    var ux=dx/d, uy=dy/d;
    var av=(A&&!A.dead)?(A.mb.velocity||{x:0,y:0}):{x:0,y:0};
    var bv=(B2&&!B2.dead)?(B2.mb.velocity||{x:0,y:0}):{x:0,y:0};
    var vrel=((bv.x-av.x)*ux+(bv.y-av.y)*uy)*60;
    var minLen=Math.max(8,S.len*0.12);
    var de=Math.max(d,minLen);
    return {d:d, vrel:vrel, minLen:minLen, E:0.25*vrel*vrel+0.5*S.ks*Math.pow(de-S.len,2)};
  }
  var started=false;
  function sample(){
    st.frames++;
    if(st.frames===2){
      springSetLen(S,60);
      Matter.Body.setPosition(A.mb,{x:AX,y:AY});  Matter.Body.setAngle(A.mb,0);
      Matter.Body.setPosition(B2.mb,{x:AX+D0+64.65,y:AY}); Matter.Body.setAngle(B2.mb,0);
      Matter.Body.setVelocity(A.mb,{x:0,y:0});    Matter.Body.setAngularVelocity(A.mb,0);
      Matter.Body.setVelocity(B2.mb,{x:0,y:0});   Matter.Body.setAngularVelocity(B2.mb,0);
      Matter.Sleeping.set(A.mb,false); Matter.Sleeping.set(B2.mb,false);
      started=true;
    } else if(started){
      var L=live();
      var tt=performance.now();
      var dtf=(st.tPrev==null)?null:(tt-st.tPrev);
      st.tPrev=tt;
      if(st.samples.length<4000)
        st.samples.push([st.frames,+L.d.toFixed(3),+L.vrel.toFixed(1),+L.E.toFixed(1),+L.minLen.toFixed(1),
                         dtf==null?0:+dtf.toFixed(2)]);
    }
    if(st.frames<NF)requestAnimationFrame(sample); else st.done=true;
  }
  requestAnimationFrame(sample);
  return {ks:S.ks,damp:S.damp};
}""" % NF

READ = r"""()=>{var st=window.__ab;return {frames:st.frames,done:!!st.done,samples:st.samples};}"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(800)
        st = pg.evaluate(SETUP)
        print("夹具: ks=%s damp=%s  NF=%d" % (st["ks"], st["damp"], NF))
        for _ in range(120):
            pg.wait_for_timeout(300)
            r = pg.evaluate(READ)
            if r["done"]:
                break
        r = pg.evaluate(READ)
        sm = r["samples"]
        print("采样 %d 帧 (=%.1f s)" % (len(sm), len(sm) / 60.0))
        if not sm:
            print("PAGEERRORS:", errs)
            br.close()
            return
        # 转折点：d 的局部极大（外侧转折；此处 v≈0 ⇒ E≈25(d−len)²），且用 |vrel|<300 排掉
        # d 的局部极小被「挡板硬停」污染的点（那里 |vrel| 大，不是转折）。判据与 _diag_r77_ab 一致。
        ext = []
        for i in range(3, len(sm) - 3):
            win = [sm[j][1] for j in range(i - 3, i + 4)]
            if sm[i][1] == max(win) and abs(sm[i][2]) < 300:
                if not ext or sm[i][0] - ext[-1][0] > 8:
                    ext.append(sm[i])
        print("\n=== 外侧转折点（d 局部极大, |vrel|<300）序列 ===")
        print("     帧  |   d    | |vrel| |    E     |  E/E0  |  相邻 ΔE")
        e0 = ext[0][3] if ext else 1
        prev = None
        for e in ext:
            dE = "" if prev is None else "%+9.0f" % (e[3] - prev)
            print("   %5d | %6.2f | %6.1f | %8.0f | %.4f |%s" % (e[0], e[1], abs(e[2]), e[3], e[3] / e0, dE))
            prev = e[3]
        if len(ext) >= 10:
            tail = ext[-9:]
            dh = [tail[i + 1][3] - tail[i][3] for i in range(len(tail) - 1)]
            print("\n=== 平台判据（末 9 个转折点）===")
            print("  末 E = %.0f   (基线塌缩平台 = 67600 = ½ks(minLen−len)²)" % tail[-1][3])
            print("  相邻 ΔE = [%s]" % ", ".join("%+.0f" % x for x in dh))
            print("  |ΔE| 均值 = %.1f px·u/周期   (若 →0 则已到不动点，非持续塌缩)" % (sum(abs(x) for x in dh) / len(dh)))

        # 帧时体检：dt 是本工程 frame() 里 [8,33]ms 夹取后的变步长；若「大跌」总与 dt 尖峰
        # 同时发生，则跌是**掉帧/hiccup 造成的变步长误差**（测量环境产物），与产品能耗无关。
        print("\n=== 帧时体检（每个周期内的 Δt 与 ΔE）===")
        byf = {int(s[0]): s[5] for s in sm}
        print("  周期(转折点帧)  | 该周期内 max Δt | ΣΔt     | 帧数 |   ΔE")
        all_dt = [s[5] for s in sm if s[5] > 0]
        all_dt.sort()
        if all_dt:
            n = len(all_dt)
            print("  Δt 分布(ms): min=%.1f p50=%.1f p90=%.1f p99=%.1f max=%.1f"
                  % (all_dt[0], all_dt[n // 2], all_dt[int(n * 0.9)], all_dt[int(n * 0.99)], all_dt[-1]))
        for i in range(1, len(ext)):
            f0, f1 = int(ext[i - 1][0]), int(ext[i][0])
            seg = [byf.get(k, 0) for k in range(f0, f1)]
            seg = [x for x in seg if x > 0]
            if not seg:
                continue
            print("  %5d→%-5d (%3d) | %12.1f | %7.1f | %4d | %+9.0f"
                  % (f0, f1, f1 - f0, max(seg), sum(seg), len(seg), ext[i][3] - ext[i - 1][3]))
        print("\nPAGEERRORS:", errs)
        br.close()


if __name__ == "__main__":
    main()
