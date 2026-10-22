# -*- coding: utf-8 -*-
"""诊断：④「杆拖着画笔图形越摆越快」—— **用产品自己的场景装载器真回放**用户录屏。

用户第九批原话：
> 「那个**越摆越快**我指的是**底下的那个形状**，怎么？画笔的形状没有记录进那个 bug 的输出调试吗？
>   @"D:/111临时文件/rec_2026-10-16-05-26-06.json"」

录屏里三个体（`init.bs`）：
  · 0 = 横梁（`k:'W'`、`st:1` 静态、260×18）
  · 1 = **画笔形状**（`k:'W'`、`shp:'poly'`、56 点、质心 (855.1,314.78)、`m=9.2855`）← 用户说的"底下的那个形状"
  · 2 = **杆**（`k:'T'`、`len=170`、`anc=[1,1]`、`ancI=[1,0]`）⇒ 一端挂横梁(body0)、一端挂画笔(body1)

口径：
  ① 用 `scnBuild(init)` 装载（**产品自己的还原通路**，不是我手搓夹具）；
  ② 页面内 rAF 采样：位置 + 角度 ⇒ 用**有限差分**算真实速度（px/s）；
  ③ 能量 = ½m v² + ½I ω² + m·g·(groundY − y)（g=GRAV=2600，画布 y 向下）；
  ④ 报 E 的时间序列 + 等效高度 `ΔE/(m·g)`（参考无关）。
末行：`R143O_PEN_MEASURED: True`
"""
import json
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

REC = r"D:/111临时文件/rec_2026-10-16-05-26-06.json"
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

d = json.load(io.open(REC, encoding="utf-8"))
INIT = d["init"]
META = d["meta"]

LOAD = r"""(fr)=>{
  window.__FR=fr;
  TIME_SCALE=1;
  PHYS_MODE=fr.mode||'uni';
  if(typeof GRAV!=='undefined'&&fr.g)GRAV=fr.g;
  var r=scnBuild(fr);
  /* 找"画笔形状"：W 体里 pts 最多的那个 */
  var B=null,best=-1;
  for(var i=0;i<bodies.length;i++){
    var b=bodies[i];
    if(b.dead||b.kind!=='W')continue;
    var n=(b.pts||[]).length;
    if(n>best){best=n;B=b;}
  }
  window.__PB=B;
  var rods=[],bars=[];
  for(var j=0;j<bodies.length;j++){
    var b2=bodies[j];
    if(b2.dead)continue;
    if(b2.kind==='T')rods.push(j);
    else if(b2.kind==='W'&&b2!==B)bars.push(j);
  }
  window.__SAM=[];window.__ON=false;window.__T0=0;
  var last=null;
  function tick(){
    var B2=window.__PB;
    if(window.__ON&&B2&&!B2.dead){
      var now=performance.now();
      var x=B2.x,y=B2.y,th=B2.th||0;
      if(last){
        var dtw=(now-last.t)/1000;
        if(dtw>0){
          var v=Math.hypot(x-last.x,y-last.y)/dtw;
          var w=Math.abs(th-last.th)/dtw;
          window.__SAM.push([+(now-window.__T0).toFixed(1),+x.toFixed(3),+y.toFixed(3),
                             +th.toFixed(5),+v.toFixed(2),+w.toFixed(4),
                             +(B2.mb?(B2.mb.inertia||0):0).toFixed(2),
                             +(B2.mb?(B2.mb.mass||0):0).toFixed(4)]);
        }
      }
      last={t:now,x:x,y:y,th:th};
    }else{last=null;}
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
  return {ok:true,n:(r&&r.n),nbody:bodies.length,
          penIdx:(B?bodies.indexOf(B):-1),pts:(B&&B.pts)?B.pts.length:0,
          mass:(B&&B.mb)?B.mb.mass:null,inertia:(B&&B.mb)?B.mb.inertia:null,
          hw:B&&B.hw, hh:B&&B.hh, x:B&&B.x, y:B&&B.y, th:B&&B.th,
          rods:rods,bars:bars, grav:GRAV,
          anc:(function(){var o=[];for(var i2=0;i2<bodies.length;i2++){
                 var b3=bodies[i2];if(b3.dead)continue;
                 o.push(b3.kind+':'+((b3.anc&&b3.anc[0])?bodies.indexOf(b3.anc[0].B):'null')
                            +'/'+((b3.anc&&b3.anc[1])?bodies.indexOf(b3.anc[1].B):'null'));}
                 return o;})()};
}"""


def energy(rows, groundY, g):
    """返回每帧 (t, E, 等效高度)。"""
    out = []
    if not rows:
        return out
    m = rows[0][7]
    I = rows[0][6]
    for r in rows:
        t, x, y, th, v, w = r[0], r[1], r[2], r[3], r[4], r[5]
        E = 0.5 * m * v * v + 0.5 * I * w * w + m * g * (groundY - y)
        out.append((t, E, E / (m * g)))
    return out


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        st = pg.evaluate(LOAD, INIT)
        if not st or not st.get("ok"):
            print("  装载失败：", st)
            return
        print("  真回放装载（scnBuild）：bodies=%d  画笔体 idx=%d（%d 点 / m=%.4f / I=%.1f / hw=%.0f hh=%.0f）"
              % (st["nbody"], st["penIdx"], st["pts"], st["mass"] or 0, st["inertia"] or 0,
                 st["hw"] or 0, st["hh"] or 0))
        print("  锚定关系（kind: 宿主0/宿主1）：%s" % st["anc"])
        print("  杆下标 %s ｜ 其它 W 体下标 %s ｜ GRAV=%s  groundY=%s"
              % (st["rods"], st["bars"], st["grav"], META["groundY"]))

        # ── 自由演化 12s ──
        pg.wait_for_timeout(600)
        pg.evaluate("()=>{window.__SAM=[];window.__T0=performance.now();window.__ON=true;}")
        pg.wait_for_timeout(12000)
        rows = pg.evaluate("()=>{window.__ON=false;return window.__SAM;}")
        E = energy(rows, META["groundY"], META["GRAV"])
        print("")
        print("  ── 自由演化（不碰鼠标）12s：%d 帧 ──" % len(rows))
        if E:
            es = [e[2] for e in E]
            print("     等效高度 h_eq = ΔE/(mg)：%s" % "  ".join("%.1f" % v for v in es[::max(1, len(es) // 12)]))
            print("     首 %.1f → 末 %.1f ｜ 最大 %.1f ｜ 最小 %.1f  （净变化 %+.1f px）"
                  % (es[0], es[-1], max(es), min(es), es[-1] - es[0]))
            print("     速度：首 %.1f → 末 %.1f px/s ｜ 最大 %.1f"
                  % (rows[0][4], rows[-1][4], max(r[4] for r in rows)))

        # ── 真鼠标拖动画笔形状 6s，再观察 8s ──
        gp = pg.evaluate("()=>{var B=window.__PB;return {x:B.x,y:B.y};}")
        pg.mouse.move(gp["x"], gp["y"])
        pg.wait_for_timeout(120)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        pg.evaluate("()=>{window.__SAM=[];window.__T0=performance.now();window.__ON=true;}")
        import math
        for k in range(1, 41):
            th = -1.2 + k * 0.09
            pg.mouse.move(gp["x"] + 150 * math.sin(th), gp["y"] - 60 * math.cos(th))
            pg.wait_for_timeout(40)
        pg.mouse.up()
        pg.wait_for_timeout(8000)
        rows2 = pg.evaluate("()=>{window.__ON=false;return window.__SAM;}")
        E2 = energy(rows2, META["groundY"], META["GRAV"])
        print("")
        print("  ── 真鼠标拖动画笔形状 6s + 松手观察 8s：%d 帧 ──" % len(rows2))
        if E2:
            es2 = [e[2] for e in E2]
            print("     等效高度 h_eq：%s" % "  ".join("%.1f" % v for v in es2[::max(1, len(es2) // 14)]))
            print("     首 %.1f → 末 %.1f ｜ 最大 %.1f ｜ 最小 %.1f" % (es2[0], es2[-1], max(es2), min(es2)))
            print("     速度：最大 %.1f px/s ｜ 角速度最大 %.2f rad/s"
                  % (max(r[4] for r in rows2), max(r[5] for r in rows2)))

        print("")
        print("  判读：h_eq 若**单调上升**（且速度不断变大）= 真的在注能；若下降/收敛 = 正常耗散。")
        print("页内异常：", s.pageerrors[:3])
        print("R143O_PEN_MEASURED: True")


if __name__ == "__main__":
    main()
