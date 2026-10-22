# -*- coding: utf-8 -*-
"""R133f 一次性诊断台：**R133f 回归** —— 自由落体的公式体落完后 `__W.trail` 变成 0 点。

★结论（结案）：这是**初版残影设计**引入的回归，不是尺子问题。真因 = `trailRetire` 把
  `ent.trail` 置 null、把点数搬进 `ghostTrails` 快照。现行为 `retiredTrails[]`（登记实体本身、
  **不碰 `ent.trail`**、外观走活链），C/G/I 已全绿。本文件保留作**回归定位过程的证据**；
  其中 `ghostTrails` 字样是历史（现名 `retiredTrails`）。

已确证是**回归**（不是尺子问题）：
  · 同一把 `_verify_r133_trail.py` 跑 `backups/index_20261007_R133f_pre-5fix.html`（R133e 末态）
    ⇒ 全绿，C 点=38、I 点=38；
  · 跑当前 `index.html`（R133f）⇒ C/G/I 红，**点数恒 0**。
所以本诊断台**同时**跑两份产品，逐帧对比「点数什么时候掉到 0」，定位是哪一步掉的。

用法：python _diag_r133f_trailloss.py [产品路径]   （默认 index.html）
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REL = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = "file:///" + os.path.join(HERE, REL).replace("\\", "/")

JS_MAKE = r"""
()=>{
  var belt=makeBelt(760,300);
  var w=spawnWhole(WHOLE_PRESETS[0],300,110);
  window.__W=w; window.__BELT=belt;
  TRAIL_CFG.on=true;
  TRAIL_CFG.color='#111111'; TRAIL_CFG.dash=false;
  TRAIL_CFG.fade=true; TRAIL_CFG.life=8;
  return {beltFrozen:trailFrozen(belt), wholeFrozen:trailFrozen(w),
          wholeFixed:!!w.fixed, isFrac:!!w.frac, inBodies:bodies.indexOf(w)};
}
"""

JS_PROBE = r"""
()=>{
  var W=window.__W, n=-1;
  try{ n = (W&&W.trail)?W.trail.length:(W&&W.trail===null?-2:-1); }catch(e){ n=-9; }
  var owners=0, ownersIdx=[];
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(B&&B.trail&&B.trail.length){owners++;ownersIdx.push(i);}
  }
  var fr=0, frIdx=[];
  for(var j=0;j<freeL.length;j++){
    var d=freeL[j];
    if(d&&d.trail&&d.trail.length){fr++;frIdx.push(j);}
  }
  return {tt:+(typeof trailTime==='number'?trailTime.toFixed(2):-1),
          nW:n, tOn:(W?W.trailOn:'-'), dead:!!(W&&W.dead),
          inBodies:bodies.indexOf(W), bodiesN:bodies.length, freeLN:freeL.length,
          ghosts:(typeof ghostTrails!=='undefined')?ghostTrails.length:-1,
          gpts:(typeof ghostTrails!=='undefined'&&ghostTrails.length)?ghostTrails[0].trail.length:0,
          owners:owners, ownersIdx:ownersIdx, fr:fr, frIdx:frIdx,
          wx:Math.round(W?W.x:0), wy:Math.round(W?W.y:0)};
}
"""


def run(rel, label):
    url = "file:///" + os.path.join(HERE, rel).replace("\\", "/")   # ★必须按 rel 重建，别用全局 URL
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 860})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url)
        pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
        pg.wait_for_timeout(600)
        mk = pg.evaluate(JS_MAKE)
        print("[%s] 夹具 %s" % (label, mk))
        prev = None
        for k in range(26):                 # ~3.9s 墙钟；每 150ms 采一次
            pg.wait_for_timeout(150)
            try:
                pr = pg.evaluate(JS_PROBE)
            except Exception as ex:
                print("  [%s] 采样异常 %s" % (label, ex))
                continue
            # 只在「点数变化」或「关键字段变化」时打印，避免刷屏
            key = (pr["nW"], pr["ghosts"], pr["inBodies"], pr["owners"], pr["fr"])
            if key != prev:
                print("  [%s] t=%-5s nW=%-3s inBodies=%-3s dead=%-5s bodies=%-3s freeL=%-3s"
                      " ghosts=%-2s gpts=%-3s owners=%-2s%s freeTr=%-2s%s  pos=(%s,%s)"
                      % (label, pr["tt"], pr["nW"], pr["inBodies"], pr["dead"], pr["bodiesN"],
                         pr["freeLN"], pr["ghosts"], pr["gpts"], pr["owners"],
                         pr["ownersIdx"], pr["fr"], pr["frIdx"], pr["wx"], pr["wy"]))
                prev = key
        print("[%s] PAGEERRORS: %s" % (label, errs if errs else "无"))
        b.close()


print("=" * 100)
print("A) R133e 末态（backups/index_20261007_R133f_pre-5fix.html）—— 期望 nW 稳定在 ~38")
print("=" * 100)
run("backups/index_20261007_R133f_pre-5fix.html", "OLD")
print()
print("=" * 100)
print("B) R133f 当前（index.html）—— nW 掉到 0 的那一帧就是线索")
print("=" * 100)
run(REL, "NEW")
print()
print("DIAG_R133F_TRAILLOSS_DONE")
