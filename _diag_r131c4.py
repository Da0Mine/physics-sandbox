# -*- coding: utf-8 -*-
# _diag_r131c4.py —— 泵复现（复合体假设）：宿主是**画出来的开链墨迹**（复合体）vs 简单方块
#   REC 实证：摆锤自转 |ω|≈3.5rad/s 且轨道速度 419→875（泵）；我的单块方块臂一律衰减。
#   假设：墨迹体 = 多段复合体（segCompound），几何中心 ≠ 质心 / 惯量口径不同 ⇒ 位置相位的
#   Δth 与 setAngle 在复合体上制造幻影旋转 ⇒ 注能。
# 用法：python _diag_r131c4.py [html]
import os, sys
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE=cfg.mode;
  var g=placeDevice('ground',700,1400);
  var R=55, L=cfg.len||110;
  // 上宿主：简单方块（固定）
  var ap=[];for(var k=0;k<4;k++){var a=k/4*6.2832+0.7854;ap.push([600+Math.cos(a)*R*1.42,300+Math.sin(a)*R*1.42]);}
  var A=mkBoundary(ap,{shape:'poly',closed:true});
  A.fixed=true;if(A.mb)Matter.Body.setStatic(A.mb,true);
  // 下宿主：cfg.stroke ? 开链墨迹（~16 点折线） : 方块
  var PX=600+L*Math.sin(0.5), PY=300+R+L*Math.cos(0.5);
  var pts=[],B;
  if(cfg.stroke){
    for(k=0;k<17;k++){var t=k/16;
      pts.push([PX-60+120*t + Math.sin(t*6.2832*2)*8, PY+12+Math.cos(t*6.2832*2)*3]);}
    B=mkBoundary(pts,{closed:false});
  }else{
    for(k=0;k<4;k++){a=k/4*6.2832+0.7854;pts.push([PX+Math.cos(a)*R*1.42,PY+R*Math.cos(0.5)+Math.sin(a)*R*1.42]);}
    B=mkBoundary(pts,{shape:'poly',closed:true});
  }
  var rod=makeRod((600+PX)/2,(300+R+PY)/2);
  rodPlaceEnds(rod,600,300+R,PX,PY,true);
  rodTryAnchor(rod);
  Matter.Sleeping.set(B.mb,false);
  if(cfg.kick)Matter.Body.setVelocity(B.mb,{x:cfg.kick/60,y:0});
  if(cfg.spin)Matter.Body.setAngularVelocity(B.mb,cfg.spin/60);   // ★REC：摆锤自带 3.5rad/s 自转
  window.__A=A;window.__B=B;window.__S=[];
  return {ok:1,parts:B.mb?(B.mb.parts?B.mb.parts.length:1):0,
          mB:B.mb?+B.mb.mass.toFixed(2):null,
          dx:+(B.x-B.mb.position.x).toFixed(2),dy:+(B.y-B.mb.position.y).toFixed(2),
          a0:!!(rod.anc[0]&&rod.anc[0].B===A),a1:!!(rod.anc[1]&&rod.anc[1].B===B)};
}"""

STEP = r"""(n)=>{
  var B=window.__B,S=window.__S;
  for(var i=0;i<n;i++){
    stepPhysics(1/60);stepMatter(1/60);stepSprings(1/60);stepGravity(1/60);stepField(1/60);
    var v=Math.hypot(B.mb.velocity.x,B.mb.velocity.y)*60;
    var om=Math.abs(B.mb.angularVelocity*60);
    if(S.length===0)S.push({hi:B.y,vmax:v,omax:om});
    var cur=S[S.length-1];
    if(B.y<cur.hi)cur.hi=B.y;
    if(v>cur.vmax)cur.vmax=v;
    if(om>cur.omax)cur.omax=om;
    if(i>0&&i%60===59)S.push({hi:B.y,vmax:v,omax:om});
  }
  return null;
}"""

READ = r"""()=>{var S=window.__S,o=[];for(var i=0;i<S.length;i++)o.push({t:i,hi:+S[i].hi.toFixed(1),vmax:+S[i].vmax.toFixed(0),omax:+S[i].omax.toFixed(2)});return o;}"""

def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1400, "height": 1000})
        pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
        pg.wait_for_timeout(600)
        for mode in ("uni", "high"):
            for stroke in (False, True):
                for kick in (0, 400):
                    for spin in (0, 3.5):
                        cfg = {"mode": mode, "stroke": stroke, "kick": kick, "spin": spin}
                        r = pg.evaluate(SETUP, cfg)
                        tag = "%s/%s/kick%d/spin%.1f" % (mode, ("墨迹" if stroke else "方块"), kick, spin)
                        if not (r.get("a0") and r.get("a1")):
                            print("%-22s 锚定失败 %s" % (tag, r)); continue
                        pg.evaluate(STEP, 600)
                        rows = pg.evaluate(READ, {})
                        print("%-22s parts=%d m=%s 偏移=(%.1f,%.1f) | hi %.0f→%.0f→%.0f→%.0f | v %d→%d | ω %.2f→%.2f"
                              % (tag, r["parts"], r["mB"], r["dx"], r["dy"],
                                 rows[0]["hi"], rows[3]["hi"], rows[6]["hi"], rows[9]["hi"],
                                 rows[0]["vmax"], rows[-1]["vmax"], rows[0]["omax"], rows[-1]["omax"]))
        br.close()
    print("DONE")

main()
