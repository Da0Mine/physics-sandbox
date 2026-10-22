# -*- coding: utf-8 -*-
"""读 `_dbg_r77c/index.html` 的三处打点，把「每次触底到底改了什么」逐项列出来。

打点（见 `_mkinstr_r77c.py`）：
  A 进块： d, projG, cross, dEff, penG, vrelM, ux, v0, v1, sep
  B 位置修正后 / 反射前： sep2, v0b, v1b
  C 整块结束：            sep3, v0c, v1c, uxc
sep = 宿主间距（本夹具里 d = sep − 64.65）；v0/v1 = 两端沿稳定轴的**轴向**速度（Matter 单位）。

夹具与 `_diag_r77_ab.py` 的 P2 段相同（GRAV=0 / damp=0 / frictionAir=0，len=60，复位锚距 195.35）。
另跑一段 P3（len=200，不触底）作对照：__wall 应当**一条记录都没有**。

跑法：D:/python3.12.1/python.exe _diag_r77c.py
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.abspath(os.path.join(HERE, "_dbg_r77c", "index.html")).replace("\\", "/")
VW, VH = 1400, 900

SETUP = r"""()=>{
  if(window.__inst2)return {skip:true};
  window.__inst2=true;
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  function rect(x,y,w,h){
    var p=[[x-w/2,y-h/2],[x+w/2,y-h/2],[x+w/2,y+h/2],[x-w/2,y+h/2]];
    return mkBoundary(p,{shape:'rect',closed:true});
  }
  wipe();
  GRAV=0; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=0;
  var AX=300, AY=300;
  var A=rect(AX,AY,60,60), B2=rect(AX+260,AY,60,60);
  var S=makeSpring(330,300,530,300);
  springTryAnchor(S);
  Matter.Body.setVelocity(A.mb,{x:0,y:0}); Matter.Body.setVelocity(B2.mb,{x:0,y:0});
  S.damp=0; springSetLen(S,60);
  window.__c={A:A,B2:B2,S:S,AX:AX,AY:AY,PH:420,phase:0,skip:0,done:false};
  var st=window.__c;
  function sample(){
    var skipThis=(st.skip>0); if(st.skip>0)st.skip--;
    if(st.phase===0 && (window.__cf||0)>=300){
      st.phase=1;                       // 切到 P3：长弹簧，不触底
      springSetLen(S,200);
      Matter.Body.setPosition(A.mb,{x:AX,y:AY}); Matter.Body.setAngle(A.mb,0);
      Matter.Body.setPosition(B2.mb,{x:AX+400,y:AY}); Matter.Body.setAngle(B2.mb,0);
      Matter.Body.setVelocity(A.mb,{x:0,y:0}); Matter.Body.setAngularVelocity(A.mb,0);
      Matter.Body.setVelocity(B2.mb,{x:0,y:0}); Matter.Body.setAngularVelocity(B2.mb,0);
      Matter.Sleeping.set(A.mb,false); Matter.Sleeping.set(B2.mb,false);
      window.__wallN1=(window.__wall||[]).length;   // 记下 P2 结束时的触底条数
      st.skip=2; skipThis=true;
    }
    if(!skipThis&&window.__cf>4){
      var p0=S.anc[0]?springAnchoredWorld(S,0):S.e0;
      var p1=S.anc[1]?springAnchoredWorld(S,1):S.e1;
      var dx=p1.x-p0.x, dy=p1.y-p0.y, d=Math.hypot(dx,dy)||1e-6;
      var ux=dx/d, uy=dy/d;
      var av=A.mb.velocity||{x:0,y:0}, bv=B2.mb.velocity||{x:0,y:0};
      var de=Math.max(d,Math.max(8,S.len*0.12));
      st.last={fr:window.__cf,d:+d.toFixed(3),dEff:+de.toFixed(3),
               vrel:+((bv.x-av.x)*ux+(bv.y-av.y)*uy).toFixed(4),len:S.len};
    }
    if((window.__cf||0)<st.PH)requestAnimationFrame(sample); else st.done=true;
  }
  requestAnimationFrame(sample);
  return {ks:S.ks,len:S.len,minLen:Math.max(8,S.len*0.12),
          air:[A.mb.frictionAir,B2.mb.frictionAir],grp:[A.mb.collisionFilter.group,B2.mb.collisionFilter.group]};
}"""

READ = r"""()=>({wall:window.__wall||[],last:window.__c?window.__c.last:null,
                 phase:window.__c?window.__c.phase:0,cf:window.__cf||0,
                 wallN1:window.__wallN1})"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(800)
        if errs:
            print("!! 页面 JS 报错（注入把语法写坏了）：")
            for e in errs[:4]:
                print("   ", e)
            br.close(); return
        st = pg.evaluate(SETUP)
        print("夹具: ks=%s len=%s minLen=%s air=%s grp=%s" % (st["ks"], st["len"], st["minLen"],
              st["air"], st["grp"]))
        for _ in range(60):
            pg.wait_for_timeout(300)
            if pg.evaluate("()=>!!(window.__c&&window.__c.done)"):
                break
        r = pg.evaluate(READ)
        wall = r["wall"]
        print("触底块触发 %d 次；P2 结束时 %s 次（之后切到 P3 长弹簧，不触底）"
              % (len(wall), r["wallN1"]))
        print("P3 阶段末状态: %s" % r["last"])
        if not wall:
            print("！！一次都没触发 —— 夹具没撞到挡板，先查夹具")
            print("PAGEERRORS:", errs); br.close(); return

        print("\n=== 每次触底的三段速度（轴向，Matter 单位 = px/帧）+ 位置修正量 ===")
        print("  帧  |   d    | projG  |cross| penG  | sep→sep2→sep3         | v0 进→修正后→反射后 | v1 进→修正后→反射后 | 判")
        print("  ----+--------+--------+-----+-------+-----------------------+---------------------+---------------------+---")
        for w in wall[:16]:
            f = lambda k: float(w.get(k, 0))
            d0, d2, d3 = f("sep"), f("sep2"), f("sep3")
            verdict = []
            if abs(f("v0b") - f("v0")) > 0.02 or abs(f("v1b") - f("v1")) > 0.02:
                verdict.append("位置修正改了速度")
            hi = max(abs(f("v0")), abs(f("v1")))
            ho = max(abs(f("v0c")), abs(f("v1c")))
            if abs(d2 - d0) > 1.0:
                verdict.append("修位置%+.1f" % (d2 - d0))
            verdict.append("|v| %.4f→%.4f (%.3f)" % (hi, ho, ho / hi if hi else 0))
            print("  %4d | %6.2f | %+6.2f |  %d  | %6.2f | %6.2f→%6.2f→%6.2f | %+7.4f→%+7.4f→%+7.4f | %+7.4f→%+7.4f→%+7.4f | %s"
                  % (w["fr"], f("d"), f("projG"), w["cross"], f("penG"), d0, d2, d3,
                     f("v0"), f("v0b"), f("v0c"), f("v1"), f("v1b"), f("v1c"),
                     "; ".join(verdict)))

        print("\n=== 汇总：位置修正是否动速度 / 反射是否保幅值 ===")
        bad_p = 0; ratios = []
        for w in wall:
            f = lambda k: float(w.get(k, 0))
            if abs(f("v0b") - f("v0")) > 0.02 or abs(f("v1b") - f("v1")) > 0.02:
                bad_p += 1
            hi = max(abs(f("v0")), abs(f("v1"))); ho = max(abs(f("v0c")), abs(f("v1c")))
            if hi > 1e-6:
                ratios.append(ho / hi)
        print("  位置修正改动速度的事件数 = %d / %d" % (bad_p, len(wall)))
        if ratios:
            print("  反射后/反射前 |v| 比值：min=%.4f  中位=%.4f  max=%.4f"
                  % (min(ratios), sorted(ratios)[len(ratios) // 2], max(ratios)))
        print("\nPAGEERRORS:", errs)
        br.close()


if __name__ == "__main__":
    main()
