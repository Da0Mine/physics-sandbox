# -*- coding: utf-8 -*-
"""诊断（不入册）：三角形「拖顶点 90° 吸附」到底能不能被**真鼠标**命中。

用户逐字（2026-10-16，第六批）：「那个三角形拖角：90° 吸附 这个需求**还是没有**」。

上一轮（R143-k ⑤）已经写了吸附：`wTriAngles(WBx)` 判 `|角−90|<=W_TRI_SNAP_DEG(4)` 就
`wSnapTri90`（沿 Thales 圆投影）。判据当时是绿的 —— 但那是**喂了一个精确落在窗口内的姿态**。
用户拖不出来 ⇒ 怀疑**窗口 vs 人手步长**不匹配（三角形边长 ~160px，一帧拖 10px ⇒ 角变 ~3.6°，
±4° 只在"拖得极慢"时才命中）。

本探针 = **真鼠标拖顶点**，步长分 3px / 10px / 22px 三档，每档记录拖动全程该顶点的角，
看是否出现过「恰好 90.000」（= 吸附真的生效）。

末行：`R143L_TRISNAP_MEASURED: True`
"""
import math
import os
import sys

from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

SETUP = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  PHYS_MODE='uni';TIME_SCALE=1;
  var r=shapeOutline('tri',480,360,600,480);
  var B=mkBoundary(r.pts,{shape:'tri',closed:true});
  if(!B)return {err:'no-tri'};
  B.x=640;B.y=300;
  Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});
  Matter.Body.setAngle(B.mb,0);B.th=0;
  paramBody=B;
  if(typeof wEnterEdit==='function')wEnterEdit(B,true);
  if(typeof renderParamPanel==='function')renderParamPanel();
  window.__T=B;
  var hs=[];
  for(var i=0;i<3;i++){var w=wWorldOf(B,B.pts[i][0],B.pts[i][1]);hs.push([+w.x.toFixed(2),+w.y.toFixed(2)]);}
  return {ok:true,angles:wTriAngles(B),handles:hs,hw:+B.hw.toFixed(1),hh:+B.hh.toFixed(1),
          snapDeg:(typeof W_TRI_SNAP_DEG!=='undefined')?W_TRI_SNAP_DEG:null,
          wedit:!!B.wedit,paramBodyOk:(paramBody===B)};
}"""

READ = r"""()=>{var B=window.__T;
  return {a:wTriAngles(B),tri90:(B._tri90==null?null:B._tri90),
          p0:[+B.pts[0][0].toFixed(3),+B.pts[0][1].toFixed(3)]};}"""


def drag(s, pg, start, end, step, verbose=False):
    """从 start 拖到 end，每走一步读一次角。返回 (轨迹, 是否出现过恰好 90)。"""
    sx, sy = start
    ex, ey = end
    d = math.hypot(ex - sx, ey - sy)
    n = max(1, int(d / step))
    pg.mouse.move(sx, sy)
    pg.wait_for_timeout(40)
    pg.mouse.move(sx, sy)
    pg.wait_for_timeout(20)
    pg.mouse.down()
    traj = []
    hit90 = False
    for i in range(1, n + 1):
        x = sx + (ex - sx) * i / n
        y = sy + (ey - sy) * i / n
        pg.mouse.move(x, y)
        pg.wait_for_timeout(16)
        r = pg.evaluate(READ)
        a0 = r["a"][0] if r["a"] else None
        traj.append((round(x, 1), round(y, 1), None if a0 is None else round(a0, 3), r["tri90"]))
        if a0 is not None and abs(a0 - 90.0) < 1e-6:
            hit90 = True
    pg.mouse.up()
    pg.wait_for_timeout(80)
    return traj, hit90


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        for step in (3.0, 10.0, 22.0):
            pg.goto(s.url)
            pg.wait_for_timeout(800)
            st = pg.evaluate(SETUP)
            if "err" in st:
                print("  ERR", st["err"]); continue
            h = st["handles"]
            a0 = st["angles"]
            # 顶点 0 沿「远离对边 V1V2」的方向往外拖 —— 角 0 必扫过 90°
            v1, v2 = h[1], h[2]
            mx, my = (v1[0] + v2[0]) / 2, (v1[1] + v2[1]) / 2      # 对边中点
            hx, hy = h[0]
            ux, uy = hx - mx, hy - my
            L = math.hypot(ux, uy) or 1
            ux, uy = ux / L, uy / L
            # ★方向：**朝对边中点**拖 ⇒ 顶点 0 到「对边中点」的距离从 134 减到 54，
            #   穿过 Thales 圆（半径 = 对边长/2 = 60）⇒ 角 0 从 44° 增大扫过 90° ✓
            #   （第一版朝**外**拖，角 0 反而从 44° 掉到 27° —— 永远碰不到 90°，探针自己白跑）
            target = (hx - ux * 80, hy - uy * 80)
            traj, hit = drag(s, pg, (hx, hy), target, step)
            angs = [t[2] for t in traj if t[2] is not None]
            near = [t[2] for t in traj if t[2] is not None and abs(t[2] - 90) <= 6]
            print("  · 步长 %.0fpx/步  三角形初始角=%s  手柄=%s"
                  % (step, [round(v, 2) for v in a0], h))
            print("     角0 轨迹: %s" % [round(v, 2) for v in angs])
            print("     |角0−90|≤6° 的采样点: %s  ⇒ **命中 90.000 = %s**" % (near, hit))
            print("     tri90 标记出现过: %s" % sorted({t[3] for t in traj},
                                                       key=lambda z: (z is None, z)))
        print("  snapDeg(常量) =", st.get("snapDeg"), " wedit =", st.get("wedit"))
        print("页内异常：", s.pageerrors[:3])
        print("R143L_TRISNAP_MEASURED: True")


if __name__ == "__main__":
    main()
