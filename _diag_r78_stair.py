# -*- coding: utf-8 -*-
"""R78 阶梯现象归因（只打印数据，不改产品）。

现象：R78 修复后的长时程曲线不是单调塌缩，而是「衰减 → 长平台 → 突然大跌 → 再衰减」的阶梯
（`_diag_r78_plateau.py`：平台处相邻 ΔE≈±200 完全平，然后在 25 帧内掉 49000）。

必须区分两种解释：
  ⓐ 真的又被吸能了（修复不彻底）；
  ⓑ 能量只是**转移**到了别的自由度（力施加在锚点上 ⇒ 有力矩 ⇒ 转动；或横向摆动），
     而 `_diag_r78_plateau.py` 的 E 只统计「轴向相对速度 + 弹簧势能」，看不到这部分。

判据：同时记录转动动能与横向相对速度。若「突然大跌」处 w/横向量同步跃升 ⇒ ⓑ。

跑法：D:/python3.12.1/python.exe _diag_r78_stair.py [index.html] [NF]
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
  var D0=195.35;
  var st=window.__ab={A:A,B2:B2,S:S,AX:AX,AY:AY,frames:0,done:false,samples:[],NF:NF};
  function live(){
    var p0=S.anc[0]?springAnchoredWorld(S,0):S.e0;
    var p1=S.anc[1]?springAnchoredWorld(S,1):S.e1;
    var dx=p1.x-p0.x, dy=p1.y-p0.y, d=Math.hypot(dx,dy)||1e-6;
    var ux=dx/d, uy=dy/d, nx=-uy, ny=ux;           // n = 横向单位向量
    var av=(A&&!A.dead)?(A.mb.velocity||{x:0,y:0}):{x:0,y:0};
    var bv=(B2&&!B2.dead)?(B2.mb.velocity||{x:0,y:0}):{x:0,y:0};
    var rvx=bv.x-av.x, rvy=bv.y-av.y;
    var vax=(rvx*ux+rvy*uy)*60, vtr=(rvx*nx+rvy*ny)*60;
    var wa=(A&&!A.dead)?(A.mb.angularVelocity||0):0;
    var wb=(B2&&!B2.dead)?(B2.mb.angularVelocity||0):0;
    var minLen=Math.max(8,S.len*0.12);
    var de=Math.max(d,minLen);
    var Eax=0.25*vax*vax+0.5*S.ks*Math.pow(de-S.len,2);
    // 总动能（含转动）：μ=0.5 ⇒ 每个 60×60 方块 m=1, 绕心 I = m*(w²+h²)/12 = 600
    var mA=(A&&!A.dead)?(A.mb.mass||1):1, mB=(B2&&!B2.dead)?(B2.mb.mass||1):1;
    var iA=(A&&!A.dead)?(A.mb.inertia||600):600, iB=(B2&&!B2.dead)?(B2.mb.inertia||600):600;
    var vt=0.5*mA*Math.pow(Math.hypot(av.x,av.y)*60,2)+0.5*mB*Math.pow(Math.hypot(bv.x,bv.y)*60,2);
    vt+=0.5*iA*Math.pow(wa*(1/60)*60*(1/60),2)*3600;   // 转动动能 ½Iω²，ω 单位 rad/帧 → rad/s 需 ×60
    var Erot=0.5*iA*Math.pow(wa*60,2)+0.5*iB*Math.pow(wb*60,2);
    return {d:d,vax:vax,vtr:vtr,wa:wa,wb:wb,Eax:Eax,vt:vt,Erot:Erot,Etot:vt+Erot,
            m0:mA,i0:iA};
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
      if(st.samples.length<4000)
        st.samples.push([st.frames,+L.d.toFixed(3),+L.vax.toFixed(1),+L.vtr.toFixed(1),
                         +L.wa.toFixed(5),+L.wb.toFixed(5),+L.Eax.toFixed(0),
                         +L.Etot.toFixed(0),+L.Erot.toFixed(0)]);
    }
    if(st.frames<NF)requestAnimationFrame(sample); else st.done=true;
  }
  requestAnimationFrame(sample);
  return {ks:S.ks,damp:S.damp,mA:null};
}""" % NF

READ = r"""()=>{var st=window.__ab;var A=st.A.a, B=st.B2.a;return {frames:st.frames,done:!!st.done,samples:st.samples,
  m:window.__ab.A.mb.mass, I:window.__ab.A.mb.inertia};}"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(800)
        st = pg.evaluate(SETUP)
        print("夹具: ks=%s damp=%s NF=%d" % (st["ks"], st["damp"], NF))
        for _ in range(120):
            pg.wait_for_timeout(300)
            r = pg.evaluate(READ)
            if r["done"]:
                break
        r = pg.evaluate(READ)
        print("方块 m=%s  I=%s  采样 %d 帧 (=%.1f s)" % (r["m"], r["I"], len(r["samples"]), len(r["samples"]) / 60.0))
        sm = r["samples"]
        if not sm:
            print("PAGEERRORS:", errs)
            br.close()
            return
        # 每 25 帧打一行，看「突然大跌」处横向/转动量是否同步跃升
        print("\n=== 时间线（每 25 帧）===")
        print("   帧  |    d   |  v轴   |  v横   |    ωA     |    ωB     |   E轴   |  E转   |  E总")
        for i in range(0, len(sm), 25):
            s = sm[i]
            print("  %5d | %6.2f | %6.1f | %6.1f | %+9.5f | %+9.5f | %7.0f | %6.0f | %7.0f"
                  % (s[0], s[1], s[2], s[3], s[4], s[5], s[6], s[8], s[7]))
        print("\n=== 首/末（跳过前 25 帧瞬态）===")
        head = sm[1:26]
        tail = sm[-25:]
        def mn(rows, k):
            return sum(x[k] for x in rows) / len(rows)
        print("  E轴  首=%.0f  末=%.0f" % (mn(head, 6), mn(tail, 6)))
        print("  E转  首=%.0f  末=%.0f" % (mn(head, 8), mn(tail, 8)))
        print("  |ωA| 首=%.5f 末=%.5f   |ωB| 首=%.5f 末=%.5f"
              % (mn([abs(x[4]) for x in head] and head, 4), mn(tail, 4), mn(head, 5), mn(tail, 5)))
        print("\nPAGEERRORS:", errs)
        br.close()


if __name__ == "__main__":
    main()
