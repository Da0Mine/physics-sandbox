# -*- coding: utf-8 -*-
"""窗口宽度解耦验证（用户原话：「这两个弹弓和那些建筑的召唤位置，会受到窗口宽度的
影响，有时会离的很近，解决一下」）。

判据：在 1024~1920 之间取多个宽度，**弹弓中心 x 必须恒等于 SLING_X**，
且「塔中心 − 弹弓」的水平距离**恒等于 TOWER_GAP**。

★第三批后判据变严了：以前塔位带一个 `W-towerW/2-40` 的上界夹逼（窗口一窄塔就被拽回来
  贴住弹弓），所以老版本只能要求"放得下时相等"。用户要求「建筑和这边的弹弓离远一些」后
  上界已删 —— 塔位现在**完全与窗口无关**，放不下就保持在视野外（由视角系统平移过去看）。
  因此这里要求**所有宽度下 dist 都严格等于 TOWER_GAP**，不再有"允许变小"的豁免。

这是只量不改的诊断脚本（按项目纪律 `_diag_*` 只报 DONE、不入册）。
"""
import pathlib
import json
from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

JS = """()=>{
  const g=window.__game;
  const fr=bodies.filter(b=>b._fragile&&!b.dead);
  const xs=fr.map(b=>b.x);
  if(!xs.length) return {W:W, slX:Math.round(g.sl.x), nFrag:0};
  const lo=Math.min.apply(null,xs), hi=Math.max.apply(null,xs);
  const cx=(lo+hi)/2;
  return {W:Math.round(W), slX:Math.round(g.sl.x), restY:Math.round(g.sl.restY),
          groundY:Math.round(groundY), nFrag:fr.length,
          towerLo:Math.round(lo), towerHi:Math.round(hi), towerCx:Math.round(cx),
          dist:Math.round(cx-g.sl.x),           // ★要看的量
          edgeR:Math.round(W-hi),               // 塔右边缘到窗口右边
          /* 期望间距**由产品自己报**（`__game.TOWER_GAP`），脚本里不复刻常数，
           * 免得"脚本里的数"和"产品里的数"两边各自漂（上一版这里写死 560，
           * 产品改成 1500 后它就一直在比一个过期的期望）。 */
          gap:g.TOWER_GAP, K:g.LAUNCH_K};
}"""

rows = []
with sync_playwright() as p:
    br = p.chromium.launch()
    for vw in (1024, 1280, 1400, 1600, 1920):
        ctx = br.new_context(viewport={"width": vw, "height": 900})
        ctx.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop');}catch(e){}")
        pg = ctx.new_page()
        pg.goto(URL)
        pg.wait_for_timeout(1200)
        r = pg.evaluate(JS)
        rows.append(r)
        print("vw=%4d  %s" % (vw, json.dumps(r, ensure_ascii=False)))
        ctx.close()
    br.close()

gaps = None
ok_sling = all(r["slX"] == rows[0]["slX"] for r in rows)
# 上界夹逼已删 ⇒ 所有宽度下塔距都必须**严格等于**产品自报的 TOWER_GAP（不再有豁免）
ok_gap = all(r.get("dist") == r.get("gap") for r in rows)
print()
print("弹弓 x 恒定（=SLING_X）：%s  ->  %s" % (ok_sling, sorted({r["slX"] for r in rows})))
print("塔距 == TOWER_GAP(%s)  ：%s  ->  %s"
      % (rows[0].get("gap"), ok_gap, [r.get("dist") for r in rows]))
print("（参考：各宽度下塔右边缘离屏幕右边还有 %s px）"
      % [r.get("edgeR") for r in rows])
print("GM_WIDTH_OK: %s" % (ok_sling and ok_gap))
