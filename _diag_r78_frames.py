# -*- coding: utf-8 -*-
"""R78 夹具口径体检（只打印数据，不改产品）。

疑点：`_diag_r78_stair.py` 的时间线显示 d 在 25 个 rAF 帧里只变化几像素，而同一行打印的
`mb.velocity` 给出 |vrel| = 1255 px/s（≈20.9 px/帧）。若速度是真的，25 帧该走 500px。
必须查清「位置推进」与「上报速度」的对应关系 —— 否则一切以能量为判据的长时程结论
（包括阶梯现象）都建立在坏口碑上。

做法：复位 P2 夹具（len=60, d0=200），然后**逐帧**（不抽样）记录 60 帧：
  帧号 | d | mb.velocity.x (A,B) | mb.position.x (A,B) | Δpos/Δframe (A,B) | S.cur | S.len
并直接算出「Δpos 是否等于 velocity」以及真实帧率。
跑法：D:/python3.12.1/python.exe _diag_r78_frames.py [index.html]
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
LEN = int(sys.argv[2]) if len(sys.argv) > 2 else 60
VW, VH = 1400, 900

SETUP = r"""()=>{
  var LENV=%d;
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
  var st=window.__ab={A:A,B2:B2,S:S,AX:AX,AY:AY,BX:BX,frames:0,done:false,rows:[],t0:0,t1:0};
  function snap(){
    var p0=S.anc[0]?springAnchoredWorld(S,0):S.e0;
    var p1=S.anc[1]?springAnchoredWorld(S,1):S.e1;
    var d=Math.hypot(p1.x-p0.x,p1.y-p0.y);
    var e0=S.e0||{}, e1=S.e1||{};
    return {d:d, ax:A.mb.position.x, ay:A.mb.position.y, bx:B2.mb.position.x, by:B2.mb.position.y,
            vax:A.mb.velocity.x, vbx:B2.mb.velocity.x,
            e0x:(p0.x), e1x:(p1.x), cur:(S.cur==null?null:S.cur), len:S.len,
            msleep:(A.mb.isSleeping?1:0)+(B2.mb.isSleeping?2:0),
            inWorld:(MW.engine.world.bodies.indexOf(A.mb)>=0?1:0)+(MW.engine.world.bodies.indexOf(B2.mb)>=0?2:0),
            m:A.mb.mass};
  }
  var started=false;
  function sample(){
    st.frames++;
    if(st.frames===2){
      springSetLen(S,LENV);
      Matter.Body.setPosition(A.mb,{x:AX,y:AY});  Matter.Body.setAngle(A.mb,0);
      Matter.Body.setPosition(B2.mb,{x:BX,y:AY}); Matter.Body.setAngle(B2.mb,0);
      Matter.Body.setVelocity(A.mb,{x:0,y:0});    Matter.Body.setAngularVelocity(A.mb,0);
      Matter.Body.setVelocity(B2.mb,{x:0,y:0});   Matter.Body.setAngularVelocity(B2.mb,0);
      Matter.Sleeping.set(A.mb,false); Matter.Sleeping.set(B2.mb,false);
      started=true; st.t0=performance.now();
    } else if(started){
      var s=snap(); s.f=st.frames;
      st.rows.push([s.f,+s.d.toFixed(3),+s.ax.toFixed(3),+s.bx.toFixed(3),
                    +s.vax.toFixed(3),+s.vbx.toFixed(3),+s.cur,+s.len,s.msleep,s.inWorld,+s.m.toFixed(4),
                    +s.e0x.toFixed(3),+s.e1x.toFixed(3)]);
      if(st.rows.length>=70){st.done=true;st.t1=performance.now();return;}
    }
    requestAnimationFrame(sample);
  }
  requestAnimationFrame(sample);
  return {ks:S.ks,damp:S.damp};
}""" % LEN

READ = r"""()=>{var st=window.__ab;return {done:!!st.done,rows:st.rows,t0:st.t0,t1:st.t1,
  worldBodies:MW.engine.world.bodies.length};}"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(800)
        st = pg.evaluate(SETUP)
        print("夹具: ks=%s damp=%s" % (st["ks"], st["damp"]))
        for _ in range(40):
            pg.wait_for_timeout(200)
            r = pg.evaluate(READ)
            if r["done"]:
                break
        r = pg.evaluate(READ)
        rows = r["rows"]
        print("world 里的刚体数 = %s（应含 A、B2）" % r["worldBodies"])
        if rows:
            span = (r["t1"] - r["t0"]) / 1000.0
            print("采到 %d 帧，耗时 %.3f s ⇒ %.1f 帧/s（rAF）" % (len(rows), span, len(rows) / span if span else 0))
        print("\n   帧  |     d     |   xA     |   xB     |   vAx    |   vBx    |  S.cur | S.len | sleep | ΔxA/Δt | ΔxB/Δt")
        prev = None
        for s in rows:
            f, d, ax, bx, vax, vbx, cur, ln, ms, iw, m, e0x, e1x = s
            if prev:
                dxa = ax - prev[2]
                dxb = bx - prev[3]
                print("  %4d | %9.3f | %8.3f | %8.3f | %+8.3f | %+8.3f | %6s | %5s | %d/%d   | %+7.3f | %+7.3f"
                      % (f, d, ax, bx, vax, vbx, cur, ln, ms, iw, dxa, dxb))
            else:
                print("  %4d | %9.3f | %8.3f | %8.3f | %+8.3f | %+8.3f | %6s | %5s | %d/%d   |   --    |   --"
                      % (f, d, ax, bx, vax, vbx, cur, ln, ms, iw))
            prev = s
        print("\n（列尾 sleep=0 表示未睡、inWorld=3 表示两个都在 Matter world 里）")
        print("m(A)=%s" % (rows[0][10] if rows else "?"))
        # H̃ 不变量体检：辛欧拉（位置先、力后）的精确不变量 H̃ = ½ks x² + ½μ v² + ½ks·x·v
        # 页面上 μ_eff = ks/ω² = 50·36 = 1800，而 0.25·vrel(px/s)² = 900·vf² = ½·1800·vf² ✓
        # ⇒ E_naive = 900·vf² + 25x²，H̃ = E_naive + 25·x·vf（vf 单位 px/帧）
        xs, En, Hs, vfs = [], [], [], []
        for r in rows:
            d, vax, vbx = r[1], r[4], r[5]
            vf = vbx - vax
            x = d - LEN
            xs.append(x); vfs.append(vf)
            En.append(900.0 * vf * vf + 25.0 * x * x)
            Hs.append(900.0 * vf * vf + 25.0 * x * x + 25.0 * x * vf)
        def rng(v, nm):
            m = sum(v) / len(v)
            print("  %-10s 首=%14.1f 末=%14.1f 极差/|均值|=%.6f" % (nm, v[0], v[-1], (max(v) - min(v)) / abs(m) if m else 0))
        print("\n=== 不变量体检（%d 帧）===" % len(rows))
        rng(En, "E 朴素")
        rng(Hs, "H̃ 不变量")
        print("  x 范围 [%.2f, %.2f]；vf 范围 [%.2f, %.2f] px/帧" % (min(xs), max(xs), min(vfs), max(vfs)))
        print("PAGEERRORS:", errs)
        br.close()


if __name__ == "__main__":
    main()
