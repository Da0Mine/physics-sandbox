# -*- coding: utf-8 -*-
"""_diag_r143u_run.py —— 把录屏那一帧装进产品，**真跑**：看三组各自会往哪走。

三组（见 _diag_r143u_springchain.py 的注释）：
  A 1 圆 / B 2 圆 / C 3 圆，同一根 ks=250、len=110 的弹簧挂在天花板上。
跑法：build 那一帧 → TIME_SCALE=1 → 每 100ms 采一次（圆的心 y、弹簧的弹性伸长 d−len）。
第二组实验：把地面挪到 5000（排除「停在半空是地面托着」）。
"""
import io
import json
import os

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REC = r"D:/111临时文件/rec_2026-10-17-15-48-47.json"

rec = json.load(io.open(REC, encoding="utf-8"))
meta = rec["meta"]
init = rec["init"]

pagehtml = io.open(os.path.join(HERE, "index.html"), encoding="utf-8").read() \
    + "\n<script>\n" + io.open(os.path.join(HERE, "_repro_loader.js"), encoding="utf-8").read() \
    + "\n</script>\n"

JS = r"""(a) => {
  var rec=a.rec, lift=a.lift;
  SB.buildFrame({meta:rec.meta}, rec.init);
  if (lift) {
    /* 地面挪远：只动 Matter 的地面体与 groundY，场景里别的一律不碰 */
    groundY = 5000;
    if (MW && MW.ground) Matter.Body.setPosition(MW.ground, {x:W/2, y:5400});
  }
  /* 让物理跑起来 */
  TIME_SCALE = 1;
  return {ok:true, g:groundY};
}"""

SAMPLE = r"""() => {
  var o={t:+(performance.now()).toFixed(0), sp:{}, by:{}};
  for (var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(B.dead) continue;
    if(B.kind==='S' && !B.hinge){
      var d=Math.hypot(B.e1.x-B.e0.x, B.e1.y-B.e0.y);
      o.sp[i]=+(d-(B.len||0)).toFixed(1);
    }
    if(B.kind==='W' && !B.fixed) o.by[i]=+B.y.toFixed(1);
  }
  return o;
}"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    for lift in (0, 1):
        pg = br.new_page(viewport={"width": int(meta["W"]), "height": int(meta["H"])})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.set_content(pagehtml, wait_until="domcontentloaded")
        pg.wait_for_function("() => !!(window.__repro && window.__repro.buildFrame)", timeout=60000)
        pg.evaluate("()=>{SB=window.__repro;SB.pause();try{SB.setUIMode('desktop')}catch(e){}}")
        pg.evaluate(JS, {"rec": {"meta": meta, "init": init}, "lift": lift})
        print("===== 实验：%s =====" % ("地面挪到 5000（排除地面托住）" if lift else "保持原地面 601"))
        print("  ms |  sp1 伸长  sp5 伸长  sp6 伸长 |  圆3y   圆4y   圆2y   圆8y   圆9y   圆11y")
        for k in range(0, 21):
            s = pg.evaluate(SAMPLE)
            sp = s["sp"]; by = s["by"]
            print("  %4d |  %8s %8s %8s | %6s %6s %6s %6s %6s %6s" % (
                k * 100, sp.get("1"), sp.get("5"), sp.get("6"),
                by.get("3"), by.get("4"), by.get("2"), by.get("8"), by.get("9"), by.get("11")))
            pg.wait_for_timeout(100)
        print("  页内错误：", errs[:2])
        pg.close()
    br.close()
