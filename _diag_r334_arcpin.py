# -*- coding: utf-8 -*-
"""_diag_r334_arcpin.py —— 只量不改：a1 被压在 arcSetAngle 的 clamp 边界时位置发散。

## 假设（来自 _diag_r330 的两组对照）
· 臂 A（真实鼠标，th=141.73°）：a1 被压在 **MIN 边界 −36.41°（= a0+0.15rad）** ⇒ 位置
  887.93 → 3450 → 19019 → 15562 → −718044 → −5.9e6 …（发散）
· 臂 C（手工，th=45°）：a1 停在 178°（远离边界）⇒ 位置只在 ±50px 内摆动（收敛）

⇒ 「a1 触底」+「th≠0」两条同时成立时才发散？本支把两个因子拆开做 2×2：

    th=0°   / a1 正常      th=0°   / a1 触底
    th=141.7° / a1 正常    th=141.7° / a1 触底

指针固定不动（环闭合），逐次调用 pointermove 的 arcedit 分支，每次打印
    a1  x  y  lc=(lcx,lcy)  mb.position  pts 线段加权质心  wc 值（**几何真值**）
并把「世界椭圆圆心 wc」作为**真值量**（B.x 只是渲染用的原点，可以被重定位补偿搬走）。
"""
import math
import sys

from _harness import Suite

JS_SETUP = """(a)=>{
  // a = {thDeg, pinMin}
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
    if(B.kind==='W'){if(B.mb&&MW)Matter.Composite.remove(MW.wLayer,B.mb);B.dead=true;}}
  var r=shapeArcPts(560,420,150,150,0,Math.PI/2);
  var B=mkBoundary(r.pts,{shape:'arc',closed:false,ell:r.ell});
  if(!B)return null;
  window.__ARC=B;
  B.vx=0;B.vy=0;B.om=0;
  B.fixed=true; B.editLock=true;                 // ★模拟「按住手柄」：editLock 让重建后保持 static
  if(B.mb)Matter.Body.setStatic(B.mb,true);
  var th=a.thDeg*Math.PI/180;
  var bc=arcWorldCenter(B);
  B.th=th;if(B.mb)Matter.Body.setAngle(B.mb,th);
  var ac=arcWorldCenter(B);
  B.x+=bc.x-ac.x;B.y+=bc.y-ac.y;
  if(B.mb)Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});
  arcResample(B);
  return {x:B.x,y:B.y,lcx:B.ell.lcx,a1:B.ell.a1,a0:B.ell.a0};
}"""

JS_READ = """()=>{
  var B=window.__ARC;
  if(!B||B.dead)return null;
  var e=B.ell,c=Math.cos(B.th||0),s=Math.sin(B.th||0);
  var wcx=B.x+e.lcx*c-e.lcy*s, wcy=B.y+e.lcx*s+e.lcy*c;
  var L=0,mx=0,my=0;
  for(var i=0;i+1<B.pts.length;i++){
    var a=B.pts[i],b=B.pts[i+1];
    var d=Math.hypot(b[0]-a[0],b[1]-a[1]);
    if(d<0.01)continue;
    L+=d;mx+=d*(a[0]+b[0])/2;my+=d*(a[1]+b[1])/2;
  }
  if(L>0){mx/=L;my/=L;}
  var bad=0;
  for(var i=0;i<B.pts.length;i++){var p=B.pts[i];
    if(!isFinite(p[0])||!isFinite(p[1]))bad++;}
  return {x:B.x,y:B.y,th:B.th||0,a0:e.a0,a1:e.a1,lcx:e.lcx,lcy:e.lcy,
          wcx:wcx,wcy:wcy,smx:mx,smy:my,
          mbx:B.mb?B.mb.position.x:null,mby:B.mb?B.mb.position.y:null,
          npts:B.pts.length,badpts:bad,
          finite:isFinite(B.x)&&isFinite(B.y)&&isFinite(e.a1)&&isFinite(e.lcx)};
}"""

# ★逐字复刻 pointermove 的 grab.kind==='arcedit' 分支（指针固定 px,py）
JS_STEP = """(pt)=>{
  var Ab=window.__ARC;
  var wcA=arcWorldCenter(Ab);
  var dxA=pt[0]-wcA.x, dyA=pt[1]-wcA.y;
  var waA=Math.atan2(dyA,dxA);
  arcSetAngle(Ab,1,arcParamFromWorldAng(Ab,snapAngle90(waA)));
  return 1;
}"""


def run(pg, label, th_deg, pin, n=24):
    print("\n===== %s（th=%g°, pin=%s）=====" % (label, th_deg, pin))
    st = pg.evaluate(JS_SETUP, {"thDeg": th_deg, "pinMin": pin})
    pg.wait_for_timeout(80)
    if st is None:
        print("  建体失败"); return None
    print("  初始: x=%.3f y=%.3f lcx=%.3f a0=%.3f° a1=%.3f°"
          % (st["x"], st["y"], st["lcx"], math.degrees(st["a0"]), math.degrees(st["a1"])))
    r0 = pg.evaluate(JS_READ)
    # 指针：让 param 角落在 (a0, a0+MIN) 里（触底）或 a0+40°（正常）
    tgt_param = (r0["a0"] + 0.06) if pin else (r0["a0"] + math.radians(40))
    tgt_world = tgt_param + r0["th"]
    R = 150.0
    px = r0["wcx"] + math.cos(tgt_world) * R
    py = r0["wcy"] + math.sin(tgt_world) * R
    print("  指针=(%.2f,%.2f) 目标 param 角=%.2f°（世界 %.2f°）"
          % (px, py, math.degrees(tgt_param), math.degrees(tgt_world)))

    print("  %-4s %10s %14s %14s | %12s %12s | %14s %14s | %12s %12s"
          % ("k", "a1°", "x", "y", "lcx", "lcy", "mb.x", "mb.y", "wc.x", "wc.y"))
    last = r0
    bad = None
    for k in range(n):
        pg.evaluate(JS_STEP, [px, py])
        r = pg.evaluate(JS_READ)
        if k < 5 or k % 4 == 3 or (not r["finite"]):
            print("  %-4d %10.3f %14.3f %14.3f | %12.3f %12.3f | %14.3f %14.3f | %12.3f %12.3f%s"
                  % (k, math.degrees(r["a1"]) if r["finite"] else float('nan'),
                     r["x"], r["y"], r["lcx"], r["lcy"],
                     r["mbx"] or 0, r["mby"] or 0, r["wcx"], r["wcy"],
                     "  ★NaN" if not r["finite"] else ""))
        last = r
        if not r["finite"] and bad is None:
            bad = k
            break
    return last


def main():
    with Suite(viewport=(1400, 900)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        res = {}
        res["th0_norm"] = run(pg, "A  th=0°   a1 正常", 0.0, False)
        res["th0_pin"] = run(pg, "B  th=0°   a1 触底", 0.0, True)
        res["th142_norm"] = run(pg, "C  th=141.7° a1 正常", 141.73, False)
        res["th142_pin"] = run(pg, "D  th=141.7° a1 触底", 141.73, True)

        print("\n=== 摘要 ===")
        for k, r in res.items():
            if r is None:
                print("  %-12s None" % k); continue
            fin = r["finite"]
            print("  %-12s x=%14.4g y=%14.4g a1=%9.3f° wc=(%10.3f,%10.3f) %s"
                  % (k, r["x"], r["y"], math.degrees(r["a1"]) if fin else float('nan'),
                     r["wcx"], r["wcy"], "" if fin else "★NaN"))
        print("pageerrors:", [x for x in s.pageerrors if 'ResizeObserver' not in x][:3])
        print("R334_DIAG_DONE")
        return 0


if __name__ == "__main__":
    sys.exit(main())