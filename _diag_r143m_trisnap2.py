# -*- coding: utf-8 -*-
"""诊断（不入册）：三角形「拖角 90° 吸附 + 红色直角标记」—— **用户的拖法全覆盖扫描**。

用户第七批（2026-10-16 晚）：「这个功能怎么还是没有（拖角 90° 吸附 + 红色直角标记）」
—— 这是**连续第二轮**说"还是没有"（R143-k 首做、R143-l 扩窗到 10°+滞回）。

上一轮 `_diag_r143l_trisnap.py` 只测了**一个**顶点（角 0）、**一个**方向（朝对边中点），
三档步长全命中。所以"还是没有"只可能出在**别的顶点/别的方向**上 —— 本探针把
**三个顶点 × 两个方向**全扫一遍（共 6 档），每档记录角轨迹 + `_tri90` + `grab.tri90`。

★两个方向的定义（决定了"该角变大还是变小"）：
  · `toMid`  = 顶点朝**对边中点**走 ⇒ 顶点处的角**变大**（趋近 180°）⇒ 会扫过 90°（若可达）
  · `away`   = 反向走（远离对边中点）⇒ 该角**变小** ⇒ **永远碰不到 90°**
  ⇒ 若用户习惯"把顶点往外拉"，那他拖的就是 `away` 方向。这正是要量出来的东西。

末行：`R143M_TRISNAP2_MEASURED: True`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))
VW, VH = 1400, 900

SETUP = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;
  var r=shapeDefault('tri',620,400);          /* 产品默认三角形（与用户画出来的一模一样） */
  var B=mkBoundary(r.pts,{shape:'tri',closed:true});
  if(!B)return {err:'no-tri'};
  B.__id='tri';
  B.x=620;B.y=400;
  Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});
  Matter.Body.setAngle(B.mb,0);B.th=0;
  window.__T=B;
  paramBody=B;
  if(typeof wEnterEdit==='function')wEnterEdit(B,true);
  if(typeof renderParamPanel==='function')renderParamPanel();
  var hs=[];
  for(var i=0;i<3;i++){var w=wWorldOf(B,B.pts[i][0],B.pts[i][1]);
    hs.push([+w.x.toFixed(2),+w.y.toFixed(2)]);}
  return {ok:true,angles:wTriAngles(B),handles:hs,
          centroid:[+B.x.toFixed(2),+B.y.toFixed(2)],
          snapDeg:W_TRI_SNAP_DEG,snapOut:W_TRI_SNAP_OUT,wedit:!!B.wedit};
}"""

READ = r"""()=>{var B=window.__T;
  return {a:wTriAngles(B),t90:(B._tri90==null?null:B._tri90),
          g90:(grab&&grab.tri90!=null)?grab.tri90:null,
          gk:(grab&&grab.kind)?grab.kind:null,
          ge:(grab&&grab.edge)?grab.edge:null};}"""

RED = r"""()=>{
  var c=document.getElementById('cv'),g=c.getContext('2d');
  var W=c.width,H=c.height,d=g.getImageData(0,0,W,H).data,n=0;
  for(var i=0;i<d.length;i+=4){
    var r=d[i],gg=d[i+1],b=d[i+2],a=d[i+3];
    if(a>200&&r>120&&r<230&&gg<110&&b<110&&(r-gg)>60&&(r-b)>60)n++;
  }
  return n;}"""


def one(s, pg, qi, mode):
    st = pg.evaluate(SETUP)
    if st.get("err"):
        print("  ERR", st["err"]); return None
    hs = st["handles"]
    sx, sy = hs[qi]
    m1, m2 = hs[(qi + 1) % 3], hs[(qi + 2) % 3]
    mx, my = (m1[0] + m2[0]) / 2.0, (m1[1] + m2[1]) / 2.0
    ux, uy = mx - sx, my - sy
    L = math.hypot(ux, uy) or 1
    ux, uy = ux / L, uy / L
    if mode == "away":
        ux, uy = -ux, -uy
    pg.mouse.move(sx, sy)
    pg.wait_for_timeout(80)
    hov = pg.evaluate(READ)
    ready = (hov["gk"] is None)
    pg.mouse.down()
    pg.wait_for_timeout(60)
    traj, hits, marks, redmax = [], 0, set(), 0
    for i in range(1, 25):
        pg.mouse.move(sx + ux * 6 * i, sy + uy * 6 * i)
        pg.wait_for_timeout(22)
        r = pg.evaluate(READ)
        a = r["a"][qi]
        traj.append(a)
        if abs(a - 90.0) < 1e-6:
            hits += 1
        if r["t90"] is not None:
            marks.add(r["t90"])
        if r["t90"] is not None:
            redmax = max(redmax, pg.evaluate(RED))
    pg.mouse.up()
    pg.wait_for_timeout(60)
    return {"angles": st["angles"], "traj": traj, "hits": hits,
            "marks": sorted(marks), "red": redmax, "ready": ready}


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        st0 = pg.evaluate(SETUP)
        print("  默认三角形：角 = %s   顶点手柄 = %s"
              % ([round(v, 2) for v in st0["angles"]], st0["handles"]))
        print("  窗口：进 %s° / 出 %s°   wedit=%s"
              % (st0["snapDeg"], st0["snapOut"], st0["wedit"]))
        print("")
        for qi in (0, 1, 2):
            for mode in ("toMid", "away"):
                r = one(s, pg, qi, mode)
                if not r:
                    continue
                t = r["traj"]
                print("  顶点%d 角初值=%6.2f  %-5s ：角轨迹 %6.2f → %6.2f（min %.1f / max %.1f）"
                      "  命中90.000 的帧数=%2d  红标记=%s  红像素 max=%d"
                      % (qi, r["angles"][qi], mode, t[0], t[-1], min(t), max(t),
                         r["hits"], r["marks"] if r["marks"] else "无", r["red"]))
            print("")
        print("页内异常：", s.pageerrors[:3])
        print("R143M_TRISNAP2_MEASURED: True")


if __name__ == "__main__":
    main()
