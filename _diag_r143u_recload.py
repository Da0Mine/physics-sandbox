# -*- coding: utf-8 -*-
"""_diag_r143u_recload.py —— 拿用户录屏的 init 直接重跑物理，验「忠实度」。

上一次的结论是「从录屏 init 重跑物理不可信（天花板瞬移 655px）」。`_repro_loader.js` 的
`bindAnchors` 后来补了「录屏 ox/oy 是宿主本地系、注入器把世界点烘进 pts 且 th=0 ⇒ 要预旋转」。
本脚本先量**忠实度**：build 完立刻读三组弹簧的伸长 / 天花板位置 / 各体坐标，与录屏 init
记下的值逐项对账；再跑 1s，看有没有整体瞬移。
  · 忠实 ⇒ 可以拿它当端到端夹具
  · 不忠实 ⇒ 记录偏差量，夹具改回「产品构造器从零搭 + 走产品自己的锚定入口」
运行：`python _diag_r143u_recload.py`
"""
import io
import json
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REC = os.path.join(HERE, "fixtures", "rec_2026-10-17-15-48-47.json")
if not os.path.exists(REC):
    REC = r"D:/111临时文件/rec_2026-10-17-15-48-47.json"

rec = json.load(io.open(REC, encoding="utf-8"))
meta = rec["meta"]
init = rec["init"]

pagehtml = io.open(os.path.join(HERE, "index.html"), encoding="utf-8").read() \
    + "\n<script>\n" + io.open(os.path.join(HERE, "_repro_loader.js"), encoding="utf-8").read() \
    + "\n</script>\n"

READ = r"""()=>{
  var out={spr:[],bod:[]};
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(!B||B.dead)continue;
    if(B.kind==='S'&&!B.hinge){
      out.spr.push({len:+(B.len||0).toFixed(1),
                    cur:+Math.hypot(B.e1.x-B.e0.x,B.e1.y-B.e0.y).toFixed(2),
                    ext:+((Math.hypot(B.e1.x-B.e0.x,B.e1.y-B.e0.y))-(B.len||0)).toFixed(2),
                    ks:B.ks});
    }
    if(B.kind==='W')
      out.bod.push({x:+(B.x||0).toFixed(1),y:+(B.y||0).toFixed(1),
                    th:+((B.th||0)).toFixed(3),fixed:!!B.fixed,rad:B.rad||0});
  }
  out.GRAV=(typeof GRAV!=='undefined')?GRAV:null;
  return out;
}"""


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": int(meta["W"]), "height": int(meta["H"])})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.set_content(pagehtml, wait_until="domcontentloaded")
        pg.wait_for_function("() => !!(window.__repro && window.__repro.buildFrame)", timeout=60000)
        pg.evaluate("()=>{SB=window.__repro;SB.pause();try{SB.setUIMode('desktop')}catch(e){}}")
        pg.evaluate("(rec)=>{SB.buildFrame({meta:rec.meta},rec.init);}", rec)
        pg.wait_for_timeout(120)
        a0 = pg.evaluate(READ)
        print("=" * 96)
        print(" 录屏 init 重建忠实度 ｜ %s" % REC)
        print("=" * 96)
        print("  GRAV=%s  弹簧 %d 根 / 物体 %d 个" % (a0["GRAV"], len(a0["spr"]), len(a0["bod"])))
        print("  建完立刻：")
        for i, s in enumerate(a0["spr"]):
            print("    spring%-2d len=%7.1f cur=%7.2f 伸长=%8.2f ks=%s" % (
                i, s["len"], s["cur"], s["ext"], s["ks"]))
        for i, o in enumerate(a0["bod"]):
            print("       体%-2d (%7.1f,%7.1f) th=%6.3f fixed=%s rad=%s" % (
                i, o["x"], o["y"], o["th"], o["fixed"], o["rad"]))
        # 录屏 init 自己记的值（对照）
        print("  录屏 init 记的物体坐标：")
        for i, o in enumerate((init.get("bod") or init.get("bodies") or [])[:14]):
            try:
                print("       rec%-2d (%7.1f,%7.1f) %s" % (i, o.get("x", 0), o.get("y", 0), o.get("k", "")))
            except Exception:
                pass
        # ★静场：把录屏里记的速度全部清零 ⇒ 只留「重力 + 弹簧力」，才能判断重建是否忠实
        pg.evaluate(r"""()=>{
          for(var i=0;i<bodies.length;i++){
            var B=bodies[i]; if(!B||B.dead)continue;
            if(B.mb&&!B.mb.isStatic){Matter.Body.setVelocity(B.mb,{x:0,y:0});
                                     Matter.Body.setAngularVelocity(B.mb,0);}
            B.vx=0;B.vy=0;B.om=0;
          }
        }""")
        pg.wait_for_timeout(150)
        a0 = pg.evaluate(READ)
        print("  （速度清零后）弹簧伸长：%s" % [s["ext"] for s in a0["spr"]])
        pg.evaluate("()=>{TIME_SCALE=1;}")
        pg.wait_for_timeout(1000)
        a1 = pg.evaluate(READ)
        print("  跑 1s 后：")
        for i, s in enumerate(a1["spr"]):
            print("    spring%-2d cur=%7.2f 伸长=%8.2f" % (i, s["cur"], s["ext"]))
        print("  位移最大的体：")
        n = min(len(a0["bod"]), len(a1["bod"]))
        mv = sorted([(abs(a1["bod"][i]["x"] - a0["bod"][i]["x"]) +
                      abs(a1["bod"][i]["y"] - a0["bod"][i]["y"]), i) for i in range(n)],
                    reverse=True)[:5]
        for d, i in mv:
            print("    体%-2d 起点(%7.1f,%7.1f) → (%7.1f,%7.1f) ｜Δ|=%6.1f" % (
                i, a0["bod"][i]["x"], a0["bod"][i]["y"],
                a1["bod"][i]["x"], a1["bod"][i]["y"], d))
        print("  页内错误：%s" % errs[:3])
        print("R143U_RECLOAD_DIAG_DONE: True")
        b.close()


if __name__ == "__main__":
    main()
