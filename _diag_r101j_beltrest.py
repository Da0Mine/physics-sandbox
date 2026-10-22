# -*- coding: utf-8 -*-
"""_diag_r101j_beltrest.py —— 定性「_probe_r100 组 G 的 G5 为什么红」。

背景（先量后改，别猜）：
  R101② 把 BELT_GRIP_TAU 从 0.02 改成 0.004 之后，core 里 `_probe_r100.py` 的 G5 红了：
     稳定段 |Δy|=9.51（期望 y=559.35）
  而 G5 的「稳定段」定义是 `on_rows[-3:]`（末 3 个「球还在带面上」的采样点），
  采样间隔 100ms。G1/G4/G6 全绿（球被正向带走、末段 99% 带速、最终被带出远端）。

要回答的问题只有一个：**G5 的量到底是「球悬浮/骑在带面之上」（产品几何 bug），
还是「夹具窗口恰好落在落球弹跳的尾巴上」（瞬态污染）？**

办法：同一个 SETUP，只把球的出生点从**带面上方 144px** 改到**带面上方 6px**
（即「把球放到带面上」而不是「把球从高处砸到带面上」），再看 y 的轨迹。
  · 若 y 立刻贴住期望值且不再振荡 ⇒ 弹跳是唯一来源，G5 是夹具窗口问题；
  · 若 y 仍然离期望值一大截 ⇒ 是产品几何问题，回头查镜像板/圆半径。
另外打印「接触判据」用的期望值来源（beltTop − r − 2·BND_INK），并在 50ms 间隔下
看 200ms 的弹跳周期是否被打出来（100ms 采样会把它混叠成「缓慢跳」）。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R101j belt-rest diagnosis baseline: %s" % HTML)

SETUP = """(drop)=>{
  ensureMatter&&ensureMatter();clearAll();
  var B=placeDevice('belt',520,600);
  var r=26;
  var rest=B.y-B.hh-BND_INK-(r+BND_INK);      // 与 _probe_r100 的期望值同源
  var sy=rest-(drop||0);
  var pts=[];
  for(var i=0;i<32;i++){var t=i/32*6.2832;pts.push([470+Math.cos(t)*r,sy+Math.sin(t)*r]);}
  var K=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  window.__B=B;window.__K=K;window.__REST=rest;
  return {conv:B.conv,beltTop:+(B.y-B.hh).toFixed(1),hh:B.hh,rest:+rest.toFixed(2),
          spawnY:+sy.toFixed(2),r:r,bnd:BND_INK,
          lx:+beltEndWorld(B,1).x.toFixed(2),rx:+beltEndWorld(B,0).x.toFixed(2)};}"""

READ = """()=>{var K=window.__K;
  return {x:+K.x.toFixed(2),y:+K.y.toFixed(2),vy:+((K.mb?K.mb.velocity.y:0)*60).toFixed(1),
          mbvx:+((K.mb?K.mb.velocity.x:0)*60).toFixed(1),
          rest:window.__REST};}"""


def run(pg, drop, label, ms=1600, step=50):
    st = pg.evaluate(SETUP, drop)
    print("\n---- %s（出生点 = 带面上方 %dpx）----" % (label, drop))
    print("  SETUP %s" % st)
    print("   t(ms)      x       y      vy    mbvx    Δy(对期望 %.2f)" % st["rest"])
    rows = []
    t = 0
    lx, rx, r = float(st["lx"]), float(st["rx"]), float(st["r"])
    while t <= ms:
        rr = pg.evaluate(READ)
        rows.append((t, rr))
        on = (lx + r - 6 <= rr["x"] <= rx - r + 6)
        print("  %5d %8.2f %8.2f %7.1f %7.1f  %+7.2f %s"
              % (t, rr["x"], rr["y"], rr["vy"], rr["mbvx"],
                 rr["y"] - st["rest"], "on" if on else ""))
        pg.wait_for_timeout(step)
        t += step
    on_rows = [rr for tt, rr in rows if lx + r - 6 <= rr["x"] <= rx - r + 6]
    if len(on_rows) >= 3:
        last3 = on_rows[-3:]
        dy3 = max(abs(rr["y"] - st["rest"]) for rr in last3)
        dy_all = max(abs(rr["y"] - st["rest"]) for rr in on_rows)
        print("  在带采样 %d 个；末 3 点 max|Δy|=%.2f；全体在带 max|Δy|=%.2f"
              % (len(on_rows), dy3, dy_all))
    else:
        print("  在带采样只有 %d 个 —— 带子太短，看不到稳定段" % len(on_rows))
    return st


def main(viewport=(1400, 900), html=None):
    with Suite(viewport=viewport, html=html or HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        # A：复现 core 里的夹具（144px 落差）—— 应与 _probe_r100 的 G5 读数同源
        run(pg, 144, "A 复现 core 夹具：从带面上方 144px 落下（弹跳瞬态）", ms=1400, step=50)
        # B：只改出生高度（「把球放到带面上」）—— 观察是否立刻贴面
        run(pg, 6, "B 把球放到带面上（出生点只高 6px）", ms=1400, step=50)
        # C：负对照 —— 同 B 但把球放到带面**下方** 6px（应被推出/顶起，Δy 不该是 0）
        run(pg, -6, "C 负对照：出生点在带面**之下** 6px", ms=1000, step=50)

        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        s.skip_report()
    return not s.failed


if __name__ == "__main__":
    ok = main()
    print("R101J_BELTREST_DIAG_OK: %s" % ok)
