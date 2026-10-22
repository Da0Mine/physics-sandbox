# -*- coding: utf-8 -*-
"""_diag_r337_arcrho.py —— 只量不改：定位「重建后世界墨迹被整体平移」的那一项。

## 已定量闭合的模型（_diag_r336 + 解析对账）
真实鼠标拖端点 = 每帧一次 `arcSetAngle(…, arcParamFromWorldAng(…))`，闭环里：
    δ_world,n = B.x_n − mb.position_n        （buildMatterBody 重定位补偿的世界位移）
    local 几何平移 δ_local,n = R(−θ)·δ_world,n
    B.x_{n+1} = mb.position_n = B.x_n + ρ̄_n  （ρ̄ = **本地几何的质量加权质心**）
⇒ ρ̄_{n+1} = ρ̄_n + δ_local,n = (I − R(−θ))·ρ̄_n
解析序列与实测 ΔB.x **逐位吻合**：
    实测 43.470 106.984 226.756 427.610 717.088 1033.498 1129.644
    预测 43.470 106.983 226.754 427.607 717.086 1033.498 1129.654
θ=0 时 (I−R(0)) = 0 ⇒ 一轮即归零（正是 th=0 臂「一个像素都不动」）。

## 本支要回答的两个问题
Q1 ρ̄ 是否真的按 (I−R(−θ)) 乘性增长？（Q1 否 ⇒ 模型还漏了一项）
Q2 **渲染几何（bndPts/traceWPath 读的 pts+ell）与物理几何（mb.bounds）是否同步**？
   用户说的是「不断抽搐 + 最后飞出屏幕」—— 抽搐的典型成因就是这两者脱节。

## 判据口径（每轮一次 evaluate 内原子取全）
  · R_c   渲染世界 bbox 中心 = bndPts(B) 的 bbox 中心（翻译/旋转后逐点算，非平均）
  · P_c   物理世界 bbox 中心 = B.mb.bounds 的中心
  · |R_c − P_c| 应恒小；一旦随轮次增长 ⇒ 渲染与物理解耦（抽搐源）
  · ρ̄ = Σm_i·part_i.position / Σm_i − mb.position（i≥1，跳过 parts[0] 这个根）
"""
import math
import os
import sys

from _harness import Suite

TARGET = os.environ.get("R337_HTML", "index.html")

JS_SETUP = r"""(thDeg)=>{
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
    if(B.kind==='W'){if(B.mb&&MW)Matter.Composite.remove(MW.wLayer,B.mb);B.dead=true;}}
  var r=shapeArcPts(560,420,150,150,0,Math.PI/2);
  var B=mkBoundary(r.pts,{shape:'arc',closed:false,ell:r.ell});
  if(!B)return null;
  window.__ARC=B;B.vx=0;B.vy=0;B.om=0;B.fixed=true;B.editLock=true;
  if(B.mb)Matter.Body.setStatic(B.mb,true);
  var th=thDeg*Math.PI/180;
  var bc=arcWorldCenter(B);
  B.th=th;if(B.mb)Matter.Body.setAngle(B.mb,th);
  var ac=arcWorldCenter(B);
  B.x+=bc.x-ac.x;B.y+=bc.y-ac.y;         // 姿态变化不该移动几何：把世界椭圆圆心摆回原位
  if(B.mb)Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});
  arcResample(B);
  return {x:B.x,y:B.y,a0:B.ell.a0,a1:B.ell.a1};
}"""

JS_STEP = r"""(pt)=>{
  var Ab=window.__ARC;
  var wcA=arcWorldCenter(Ab);
  var waA=Math.atan2(pt[1]-wcA.y, pt[0]-wcA.x);
  arcSetAngle(Ab,1,arcParamFromWorldAng(Ab,snapAngle90(waA)));
  return 1;
}"""

JS_READ = r"""()=>{
  var B=window.__ARC;
  if(!B||B.dead||!B.mb)return null;
  var e=B.ell,mb=B.mb,c=Math.cos(B.th||0),s=Math.sin(B.th||0);
  /* ---- 渲染几何：与 drawBoundaries 同源（translate(B.x,B.y)→rotate(B.th)→traceWPath(B.pts)） ---- */
  var wp=bndPts(B),rx0=1e9,ry0=1e9,rx1=-1e9,ry1=-1e9;
  for(var i=0;i<wp.length;i++){
    if(wp[i][0]<rx0)rx0=wp[i][0];if(wp[i][0]>rx1)rx1=wp[i][0];
    if(wp[i][1]<ry0)ry0=wp[i][1];if(wp[i][1]>ry1)ry1=wp[i][1];
  }
  /* ---- 物理几何 ---- */
  var bd=mb.bounds;
  /* ---- 本地质量加权质心 ρ̄（跳过 parts[0]＝根） ---- */
  var sm=0,cx=0,cy=0,np=0;
  for(var k=1;k<mb.parts.length;k++){
    var p=mb.parts[k],m=isFinite(p.mass)?p.mass:0;
    sm+=m;cx+=m*p.position.x;cy+=m*p.position.y;np++;
  }
  var rho_x=sm>0?cx/sm-mb.position.x:0, rho_y=sm>0?cy/sm-mb.position.y:0;
  /* ---- 本地 pts 等权质心（与 ρ̄ 同口径的独立算法，用于交叉验证） ---- */
  var px=0,py=0;
  for(var j=0;j<B.pts.length;j++){px+=B.pts[j][0];py+=B.pts[j][1];}
  if(B.pts.length){px/=B.pts.length;py/=B.pts.length;}
  var wcx=B.x+e.lcx*c-e.lcy*s, wcy=B.y+e.lcx*s+e.lcy*c;
  return {bx:B.x,by:B.y,th:B.th||0,a0:e.a0,a1:e.a1,lcx:e.lcx,lcy:e.lcy,
          mpx:mb.position.x,mpy:mb.position.y,mang:mb.angle,
          Rcx:(rx0+rx1)/2,Rcy:(ry0+ry1)/2,Rw:rx1-rx0,Rh:ry1-ry0,
          Pcx:(bd.min.x+bd.max.x)/2,Pcy:(bd.min.y+bd.max.y)/2,Pw:bd.max.x-bd.min.x,Ph:bd.max.y-bd.min.y,
          rho_x:rho_x,rho_y:rho_y,ptscx:px,ptscy:py,npts:B.pts.length,nparts:mb.parts.length,
          hw:B.hw,hh:B.hh,wcx:wcx,wcy:wcy};
}"""


def run(pg, label, th_deg, n=8):
    print("\n===== %s（th=%g°）=====" % (label, th_deg))
    st = pg.evaluate(JS_SETUP, th_deg)
    pg.wait_for_timeout(80)
    if st is None:
        print("  建体失败"); return
    r = pg.evaluate(JS_READ)
    tgt_param = r["a0"] + math.radians(40)
    tgt_world = tgt_param + r["th"]
    px = r["wcx"] + math.cos(tgt_world) * 150.0
    py = r["wcy"] + math.sin(tgt_world) * 150.0
    print("  指针=(%.2f,%.2f) 目标 param=%.2f°" % (px, py, math.degrees(tgt_param)))
    print("  %-3s | %-13s %-13s | %-13s %-13s | %-12s %-12s | %-8s %-8s | %-7s %-7s %-7s | %-6s %-6s"
          % ("k", "B.x", "mb.x", "渲染Cx", "物理Cx", "ρ̄_x", "ρ̄_y",
             "pts_cx", "pts_cy", "a1°", "hw", "nparts", "wc.x", "脱节"))
    for k in range(n):
        pg.evaluate(JS_STEP, [px, py])
        r = pg.evaluate(JS_READ)
        if r is None:
            print("  %-3d <无体>" % k); break
        dR = math.hypot(r["Rcx"] - r["Pcx"], r["Rcy"] - r["Pcy"])
        print("  %-3d | %-13.3f %-13.3f | %-13.3f %-13.3f | %-12.3f %-12.3f | (%-6.3f,%-6.3f) %-7.3f | %-7.3f %-7.3f | %-6s  脱节=%.3f"
              % (k, r["bx"], r["mpx"], r["Rcx"], r["Pcx"], r["rho_x"], r["rho_y"],
                 r["ptscx"], r["ptscy"], math.degrees(r["a1"]) if math.isfinite(r["a1"]) else float('nan'),
                 r["hw"], r["nparts"], r["wcx"], dR))
        if k in (0, 1, 2, 3) or not math.isfinite(r["bx"]):
            print("      | 渲染bbox=(%.2f,%.2f %.1fx%.1f) 物理bbox=(%.2f,%.2f %.1fx%.1f) mb.angle=%.3f° Δy(R−P)=%.3f"
                  % (r["Rcx"], r["Rcy"], r["Rw"], r["Rh"], r["Pcx"], r["Pcy"], r["Pw"], r["Ph"],
                     math.degrees(r["mang"]), r["Rcy"] - r["Pcy"]))
            print("      | ρ̄ 逐轮递推检验: (I−R(−θ))·ρ̄_prev = (%.3f, %.3f)"
                  % (rho_next(r["rho_x"], r["rho_y"], th_deg, 0),
                     rho_next(r["rho_x"], r["rho_y"], th_deg, 1)))
        if not (abs(r["bx"]) < 1e12):
            print("  ★ 已越界，提前停"); break


def rho_next(rx, ry, th_deg, comp):
    """(I − R(−θ))·ρ̄ 的两个分量（comp=0 取 x，comp=1 取 y）。"""
    th = math.radians(th_deg)
    c, s = math.cos(th), math.sin(th)
    # R(−θ) = [[c, s], [−s, c]]
    ax, ay = c * rx + s * ry, -s * rx + c * ry
    return (rx - ax) if comp == 0 else (ry - ay)


def main():
    with Suite(viewport=(1400, 900)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        run(pg, "A  th=0°（对照）", 0.0, n=3)
        run(pg, "B  th=141.73°（发散臂）", 141.73, n=8)
        print("\npageerrors:", [x for x in s.pageerrors if 'ResizeObserver' not in x][:3])
        print("R337_DIAG_DONE")
        return 0


if __name__ == "__main__":
    sys.exit(main())