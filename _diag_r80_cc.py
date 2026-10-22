# -*- coding: utf-8 -*-
"""R80 先量：圆-圆现在走的是哪条路、误差多大。

用户已批准「圆-圆也做解析」。改之前先量清楚现状（禁止「我记得」当结论）：
  · 现在是 SAT（两个 48 边形）还是已有解析？
  · 法线偏离「连心线」多少度？接触力臂多大？（理论上限 R·sin(π/48)）
  · depth 与精确值 RA+RB−d 差多少？
口径：几何量全部在**接触生成那一刻**读（采样时读会平白多出假力臂）。
"""
import os, math, statistics
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))

CASE = r"""(cfg)=>{
  clearAll();
  var R1=cfg.r1, R2=cfg.r2, px=700+cfg.dx, py=430+cfg.dy;
  function circ(cx,cy,R){
    var p=[],k;for(k=0;k<24;k++){var a=k/24*6.2832;p.push([cx+Math.cos(a)*R,cy+Math.sin(a)*R]);}
    return mkBoundary(p,{shape:'circle',rad:R,closed:true});
  }
  var B1=circ(700,430,R1), B2=circ(px,py,R2);
  if(!B1||!B2||!B1.mb||!B2.mb)return {err:'build'};
  B1.isStatic=false;
  var col=Matter.Collision.collides(B1.mb,B2.mb,null);
  function lev(c,a){
    if(!c||!c.supports||!c.supports[0])return null;
    var q=c.supports[0];
    return Math.abs((q.x-a.position.x)*c.normal.y-(q.y-a.position.y)*c.normal.x);
  }
  return {hit:!!col,
          depth:col?col.depth:null, nx:col?col.normal.x:null, ny:col?col.normal.y:null,
          cnt:col?col.supportCount:null,
          isA:col?(col.bodyA===B1.mb):null,
          levA:lev(col,B1.mb), levB:lev(col,B2.mb),
          x1:B1.mb.position.x,y1:B1.mb.position.y,x2:B2.mb.position.x,y2:B2.mb.position.y,
          r1:B1.mb._circleR||0, r2:B2.mb._circleR||0};
}"""

rows = []
with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1400, "height": 900})
    pg.goto("file:///" + os.path.abspath("index.html").replace("\\", "/"))
    pg.wait_for_timeout(800)
    print("CIRCLE_ANALYTIC =", pg.evaluate("()=>CIRCLE_ANALYTIC"))
    print("两圆时 _circleR：", pg.evaluate("()=>'见每例输出'"))
    i = 0
    while i < 30:
        cfg = {"r1": 14 + (i % 5) * 4, "r2": 16 + (i % 4) * 5,
               "dx": 8 + (i % 7) * 3, "dy": -4 + (i % 6) * 2}
        r = pg.evaluate(CASE, cfg)
        i += 1
        if "err" in r or not r["hit"]:
            continue
        rows.append(r)
    br.close()

print("\n有效相交用例 %d" % len(rows))
print("%-26s %-10s %-10s %-10s %-9s %-9s" % ("(d, R1, R2)", "depth", "精确值", "Δdepth", "法线偏角°", "力臂max"))
bad = []
for r in rows:
    d = math.hypot(r["x2"] - r["x1"], r["y2"] - r["y1"])
    exact = r["r1"] + r["r2"] - d
    # 精确法线 = 由 B 指向 A（Matter 约定），A/B 按 id 排序
    ux, uy = (r["x1"] - r["x2"]) / d, (r["y1"] - r["y2"]) / d
    if not r["isA"]:
        ux, uy = -ux, -uy
    ang = math.degrees(math.acos(max(-1, min(1, r["nx"] * ux + r["ny"] * uy))))
    lv = max([x for x in (r["levA"], r["levB"]) if x is not None] or [0])
    bad.append((ang, lv, abs(r["depth"] - exact)))
    if len(rows) <= 8:
        print("%-26s %-10.4f %-10.4f %-10.4f %-9.3f %-9.4f"
              % ("d=%.1f R=%.0f/%.0f" % (d, r["r1"], r["r2"]), r["depth"], exact,
                 abs(r["depth"] - exact), ang, lv))
if rows:
    print("\n汇总（%d 例）：法线偏角 max=%.3f° / 均值 %.3f°   力臂 max=%.4f / 均值 %.4f   Δdepth max=%.4f"
          % (len(rows), max(b[0] for b in bad), statistics.mean(b[0] for b in bad),
             max(b[1] for b in bad), statistics.mean(b[1] for b in bad),
             max(b[2] for b in bad)))
    print("supportCount 取值：", sorted(set(r["cnt"] for r in rows)))
    print("理论上限：法线偏角 π/48 = %.3f°，力臂 R·sin(π/48) ≈ %.4f（R≈22.3）"
          % (math.degrees(math.pi / 48), 22.325 * math.sin(math.pi / 48)))
