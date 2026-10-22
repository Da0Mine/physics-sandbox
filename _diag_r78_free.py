# -*- coding: utf-8 -*-
"""R78 自由振荡（不触底）长时程振幅体检（只打印数据，不改产品）。

疑点：`_probe_r78.py` 的 P1 段（len=380，全程不触底）区间振幅三次跑出
184.23 / 185.33 / **191.96**，而复位初值 |x0| 只有 180.0，`_diag_r78_frames.py` 单独跑
又测到 x 范围恰好 [−180.31, +180.35]。若振幅真的能长到 192（+6.7%，能量 +13.9%）那是
**自由弹簧自己在注能**，与本轮修法无关但是严重问题；若只是辛欧拉带宽（±ωh=±8% in E ⇒
±4% in A）在 dt 抖动下漂移，则最大只应到 ~187。

判据：分 6 个 100 帧桶报 max|x|（不触底时振幅应恒定）；同时报每帧 Δt（rAF 实测）与其分布。
跑法：D:/python3.12.1/python.exe _diag_r78_free.py [index.html] [NF] [LEN]
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
NF = int(sys.argv[2]) if len(sys.argv) > 2 else 600
LEN = int(sys.argv[3]) if len(sys.argv) > 3 else 380
VW, VH = 1400, 900

SETUP = r"""()=>{
  var LENV=%d, NFV=%d;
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
  springSetLen(S,LENV);
  var st=window.__ab={A:A,B2:B2,S:S,AX:AX,AY:AY,frames:0,done:false,rows:[],tPrev:null};
  var D0=LENV;
  function snap(){
    var p0=S.anc[0]?springAnchoredWorld(S,0):S.e0;
    var p1=S.anc[1]?springAnchoredWorld(S,1):S.e1;
    var d=Math.hypot(p1.x-p0.x,p1.y-p0.y);
    var vf=(B2.mb.velocity.x-A.mb.velocity.x);
    var tt=performance.now();
    var dtf=(st.tPrev==null)?null:(tt-st.tPrev); st.tPrev=tt;
    return [st.frames, d, vf, (dtf==null?0:dtf)];
  }
  function sample(){
    st.frames++;
    if(st.frames===2){
      springSetLen(S,LENV);
      Matter.Body.setPosition(A.mb,{x:AX,y:AY});  Matter.Body.setAngle(A.mb,0);
      Matter.Body.setPosition(B2.mb,{x:560,y:AY}); Matter.Body.setAngle(B2.mb,0);
      Matter.Body.setVelocity(A.mb,{x:0,y:0});    Matter.Body.setAngularVelocity(A.mb,0);
      Matter.Body.setVelocity(B2.mb,{x:0,y:0});   Matter.Body.setAngularVelocity(B2.mb,0);
      Matter.Sleeping.set(A.mb,false); Matter.Sleeping.set(B2.mb,false);
    } else if(st.frames>3){
      if(st.rows.length<3000) st.rows.push(snap());
    }
    if(st.frames<NFV)requestAnimationFrame(sample); else st.done=true;
  }
  requestAnimationFrame(sample);
  return {ks:S.ks,len:S.len,minLen:Math.max(8,S.len*0.12)};
}""" % (LEN, NF)

READ = r"""()=>{var st=window.__ab;return {done:!!st.done,rows:st.rows};}"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(800)
        st = pg.evaluate(SETUP)
        print("夹具: ks=%s len=%s minLen=%.1f  NF=%d" % (st["ks"], st["len"], st["minLen"], NF))
        for _ in range(60):
            pg.wait_for_timeout(300)
            r = pg.evaluate(READ)
            if r["done"]:
                break
        r = pg.evaluate(READ)
        rows = r["rows"]
        print("采到 %d 帧" % len(rows))
        if not rows:
            print("PAGEERRORS:", errs)
            br.close()
            return
        ln = st["len"]
        B = 100
        print("\n=== 每 %d 帧桶的振幅 max|x|（x = d − len；不触底 ⇒ 应当恒定）===" % B)
        print("   桶(帧)   |  max|x|  |  min|x|  |  |x|首  | 桶内 Δt 均值/最大 (ms)")
        for b0 in range(0, len(rows), B):
            seg = rows[b0:b0 + B]
            if len(seg) < 5:
                break
            xs = [abs(s[1] - ln) for s in seg]
            ts = [s[3] for s in seg if s[3] > 0]
            print("  %4d-%4d | %8.2f | %8.2f | %7.2f | %.1f / %.1f"
                  % (seg[0][0], seg[-1][0], max(xs), min(xs), xs[0],
                     sum(ts) / len(ts) if ts else 0, max(ts) if ts else 0))
        allx = [abs(s[1] - ln) for s in rows]
        x0 = abs(rows[0][1] - ln)
        print("\n  全段 max|x| = %.2f（初值 |x0| = %.2f，比 = %.4f）" % (max(allx), x0, max(allx) / x0))
        print("  理论：辛欧拉带宽 ±ωh = ±1/6 in E ⇒ 振幅上限 ≈ |x0|·√(1+1/6) = %.2f"
              % (x0 * (1 + 1.0 / 6) ** 0.5))
        ts = [s[3] for s in rows if s[3] > 0]
        ts.sort()
        if ts:
            n = len(ts)
            print("  帧时 Δt(ms): min=%.1f p50=%.1f p90=%.1f max=%.1f" % (ts[0], ts[n // 2], ts[int(n * .9)], ts[-1]))
        print("\nPAGEERRORS:", errs)
        br.close()


if __name__ == "__main__":
    main()
