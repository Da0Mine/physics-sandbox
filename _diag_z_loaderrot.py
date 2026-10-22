# -*- coding: utf-8 -*-
"""_diag_z_loaderrot.py —— `_repro_loader.js` 的**双旋转**验证（不修产品，先量尺子）。

可疑点（`_repro_loader.js` 185~213）：
  `mkBoundaryFromRec` 把 `a` **烘进世界点**（`wp = R(a)·pts + (x,y)`），建体时 `B.th` 留 0；
  随后 `alignTo()` 又调 `Matter.Body.setAngle(mb, n.a)` —— **同一旋转做两遍**。
  若成立：录屏里所有**转过角**的 W 体，Matter 碰撞箱比看到的图形多转了一个 `a`。
  这正好能解释：回放 bar0(57.67°) 时球「停在 13px 深处」，而实拍是一帧被甩出去 1501px/s。

判据（两条独立来源）：
  ① mb 顶点边长角  vs  B.pts 边长角（同一体的两套几何，应与 `a` 无关地相等）
  ② 预期：正确 = a；双旋转 = 2a
"""
import json
import math
import os

from _harness import Suite

HERE = os.path.dirname(os.path.abspath(__file__))
REC = "D:/111临时文件/rec_2026-10-19-11-10-00.json"
rec = json.load(open(REC, encoding="utf-8"))
# 取 t≈2394 的那一帧
frame = min(rec["frames"], key=lambda f: abs(f["t"] - 2394))

SETUP = r"""([rec,frame])=>{
  window.__repro.buildFrame({meta:rec.meta,build:frame,t0:frame},frame);
  var out=[];
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(!B||!B.mb||!B.pts||B.pts.length<2)continue;
    var a1=Math.atan2(B.pts[1][1]-B.pts[0][1],B.pts[1][0]-B.pts[0][0]);
    var v=B.mb.vertices;
    var a2=Math.atan2(v[1].y-v[0].y,v[1].x-v[0].x);
    var mnx=1e9,mxx=-1e9,mny=1e9,mxy=-1e9;
    for(var q=0;q<v.length;q++){mnx=Math.min(mnx,v[q].x);mxx=Math.max(mxx,v[q].x);
                                mny=Math.min(mny,v[q].y);mxy=Math.max(mxy,v[q].y);}
    out.push({i:i,s:B.wshape||'poly',B_th:+(B.th||0).toFixed(4),
              mb_angle:+B.mb.angle.toFixed(4),
              ang_pts:+a1.toFixed(4),ang_mb:+a2.toFixed(4),
              dbl:+(a2-a1).toFixed(4),
              bbox_w:+((mxx-mnx)/2).toFixed(2),bbox_h:+((mxy-mny)/2).toFixed(2),
              hw:+(B.hw||0).toFixed(2),hh:+(B.hh||0).toFixed(2),
              nv:v.length});
  }
  return out;
}"""

s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(600)
    pg.add_script_tag(path=os.path.join(HERE, "_repro_loader.js"))
    r = pg.evaluate(SETUP, [rec, frame])
    print("frame t=%s" % frame["t"])
    print(" i  shape   B.th    mb.angle  ang(pts)  ang(mb)   Δ      bbox(mb)      hw/hh(pts)   nv")
    for d in r:
        print("%2d  %-6s %7.4f  %8.4f  %8.4f  %8.4f  %+7.4f  %6.1f×%6.1f  %6.1f×%6.1f  %d"
              % (d["i"], d["s"], d["B_th"], d["mb_angle"], d["ang_pts"], d["ang_mb"], d["dbl"],
                 d["bbox_w"], d["bbox_h"], d["hw"], d["hh"], d["nv"]))
    print("PAGEERRORS:", s.pageerrors[:3])
