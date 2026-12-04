# -*- coding: utf-8 -*-
"""_probe_bh_low_speed.py —— 黑洞吸附**低速段**的卡顿判据。

为什么单独做一条：`_probe_bh_stutter.py` 把物体放得离黑洞很近（322px），速度很快，
测不到用户报的区间。录屏 bug 1792837834728 的分档统计显示：
    速度 0~50px/s  → 0 位移帧占 38%
    速度 ≥50px/s   → 0 位移帧占 0%
即卡顿**几乎全在低速段**（远距离、吸力还小的时候）。

本探针把物体放在距离黑洞 ~1100px 处（reach≈1793），让速度增长很慢，专门量低速段。

判据（固定 dt 直驱，排除无头浏览器 rAF 抖动）：
  L1  低速段（<60px/s）的 0 位移帧比例 < 10%（旧版实测高）
  L2  全程 Σ位移÷Σ(v·dt) ∈ 0.85~1.15
  L3  前提：确实进入了低速推进（低速帧数 ≥ 30）
"""
import json
import math
import pathlib
import sys

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
results = []


def ck(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("OK   " if ok else "FAIL ") + name + ("  | " + detail if detail else ""))


SETUP = """
() => {
  clearAll(); ensureMatter();
  // 黑洞放右下角
  TOOL.cont=false; TOOL.mode='shape'; TOOL.shape='circle';
  TOOL.drag={x0:1200,y0:600,x1:1260,y1:660}; finishShapeDrag();
  var BH=bodies[bodies.length-1];
  // 大三角放左上角 → 距离 ~1100px，吸力小、加速慢
  TOOL.shape='tri';
  TOOL.drag={x0:80,y0:80,x1:300,y1:300}; finishShapeDrag();
  var W=bodies[bodies.length-1];
  TOOL.mode=null; TOOL.shape=null;
  BH.fixed=true; if(BH.mb)Matter.Body.setStatic(BH.mb,true);
  BH.bh={stage:1,r:105,R:210,t:0,age:0,spin:0,seed:0,dead:false};
  BH.x=1230; BH.y=630; if(BH.mb)Matter.Body.setPosition(BH.mb,{x:1230,y:630});
  W.x=190; W.y=190; if(W.mb){Matter.Sleeping.set(W.mb,false);Matter.Body.setPosition(W.mb,{x:190,y:190});}
  window.__BW=W; window.__BBH=BH;
  return {dist:Math.round(Math.hypot(W.x-BH.x,W.y-BH.y)), wHw:Math.round(W.hw||0)};
}
"""

LOOP = """
() => {
  var W=window.__BW;
  var out=[];
  for(var f=0; f<420; f++){
    try{ stepMatter(1/60); }catch(e){}
    try{ stepBlackHole(1/60); }catch(e){}
    var mb=W.mb; if(!mb) break;
    out.push({x:mb.position.x, y:mb.position.y, vx:mb.velocity.x*60, vy:mb.velocity.y*60});
  }
  return out;
}
"""


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1432, "height": 751})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto((HERE / "index.html").as_uri())
        pg.wait_for_timeout(1200)

        info = pg.evaluate(SETUP)
        print("场景:", json.dumps(info, ensure_ascii=False))
        fx = pg.evaluate(LOOP)
        print("采样帧:", len(fx))

        slow = []   # 低速段相邻对
        allp = []
        for k in range(1, len(fx)):
            dd = math.hypot(fx[k]["x"]-fx[k-1]["x"], fx[k]["y"]-fx[k-1]["y"])
            sp = math.hypot(fx[k]["vx"], fx[k]["vy"])
            allp.append((dd, sp))
            if sp < 60.0:
                slow.append((dd, sp))

        szero = sum(1 for dd, sp in slow if dd < 1e-6)
        spct = 100.0 * szero / len(slow) if slow else 0.0
        sv = sum(sp for dd, sp in allp) / 60.0
        sd = sum(dd for dd, sp in allp)
        ratio = (sd/sv) if sv > 0 else 0.0

        ck("L3 前提：确实在低速段推进（<60px/s 的帧 ≥ 30）", len(slow) >= 30,
           "低速帧=%d / 总%d" % (len(slow), len(allp)))
        ck("L1 低速段 0 位移帧比例 < 10%（用户报的卡顿区间）", spct < 10.0,
           "0位移=%.1f%%（%d/%d）" % (spct, szero, len(slow)))
        ck("L2 全程 Σ位移÷Σ(v·dt) ∈ 0.85~1.15", 0.85 <= ratio <= 1.15, "比值=%.3f" % ratio)
        ck("C 无 JS 异常", len(errs) == 0, str(errs[:2]))
        br.close()

    ok = all(r[1] for r in results)
    print("\nBH_LOWSPEED_ALL_OK:", ok)
    if not ok:
        print("失败项：", [r[0] for r in results if not r[1]])
        sys.exit(1)


if __name__ == "__main__":
    main()
