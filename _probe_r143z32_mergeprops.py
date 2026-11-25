# -*- coding: utf-8 -*-
"""_probe_r143z32_mergeprops.py —— 组合体必须继承成员的性质。

用户 2026-11-25：「组合后的组合体也要有改变了的性质，比如把 g 改小，那个组合体的加速度
也应该变小，其他的也是一样，你一一查明」。

判据：
  P1 g 参数（= 全局 GRAV）降到 1/2 时，mg 的下落加速度也降到约 1/2（±8%）
  P2 GRAV=600 时 mg 位移 / GRAV=2600 时位移 ≈ 600/2600（±10%）
  P3 负对照：mv（不含 g）在 GRAV=600 下**不落**（dy=0）—— 证明「没 g 的公式不落」仍成立
  P4 各组合体的语义标记与成员一致：含 g⇒hasG、含 v⇒hasV、含 a⇒hasA
"""
import pathlib, sys, json
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
TARGET = HERE / "index.html"
if len(sys.argv) > 1:
    TARGET = pathlib.Path(sys.argv[1]).resolve()

OK = 0; FAILED = []
def chk(name, cond, msg=""):
    global OK
    if cond: OK += 1; print("  OK   %s | %s" % (name, msg))
    else: FAILED.append(name); print("  FAIL %s | %s" % (name, msg))

S = r"""()=>{
  function preset(nm){ for(var i=0;i<WHOLE_PRESETS.length;i++){if(WHOLE_PRESETS[i].name===nm)return WHOLE_PRESETS[i];} return null; }
  function fall(nm,gravRaw){
    clearAll();
    var B=spawnWhole(preset(nm),600,200);
    if(!B)return null;
    GRAV=gravRaw; if(MW)MW.engine.gravity.y=GRAV/1000;
    var y0=(B.mb?B.mb.position.y:B.y), vy0=(B.mb?B.mb.velocity.y*60:B.vy);
    for(var i=0;i<20;i++){ try{stepPhysics(1/60);}catch(e){} }
    var y1=(B.mb?B.mb.position.y:B.y), vy1=(B.mb?B.mb.velocity.y*60:B.vy);
    return {dy:+(y1-y0).toFixed(1), dvy:Math.round((vy1-vy0)/(20/60))};
  }
  function marks(nm){
    clearAll();
    var B=spawnWhole(preset(nm),600,400);
    if(!B)return null;
    return {hasG:!!B.hasG, hasV:!!B.hasV, hasA:!!B.hasA,
            mem:(B.mem||[]).map(function(g){return g.type;}).join(''),
            massG:B.massG?B.massG.type:null};
  }
  return {
    a2600: fall('mg',2600), a1200: fall('mg',1200), a600: fall('mg',600),
    mv600: fall('mv',600),
    marks: {mg:marks('mg'), ma:marks('ma'), mv:marks('mv'), mgu:marks('m(g+gμ)'), mc2:marks('mc²')}
  };
}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(); pg=br.new_page(viewport={"width":1200,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(900)
    r=pg.evaluate(S); br.close()

a26, a12, a6 = r["a2600"], r["a1200"], r["a600"]
print("  mg: GRAV2600→acc %s ｜ GRAV1200→acc %s ｜ GRAV600→acc %s" % (a26["dvy"], a12["dvy"], a6["dvy"]))
chk("P1 g 减半 ⇒ 加速度也减半（±8%）",
    abs(a12["dvy"] - a26["dvy"]/2) <= a26["dvy"]*0.08,
    "2600→%s, 1200→%s（期望≈%s）" % (a26["dvy"], a12["dvy"], round(a26["dvy"]/2)))
chk("P2 位移比 ≈ g 比（600/2600，±10%）",
    abs(a6["dy"]/max(1e-6,a26["dy"]) - 600/2600) <= 0.10*(600/2600),
    "dy600=%s dy2600=%s 比=%.3f 期望=%.3f" % (a6["dy"], a26["dy"], a6["dy"]/max(1e-6,a26["dy"]), 600/2600))
chk("P3 负对照：无 g 的 mv 在 GRAV=600 下不落",
    abs(r["mv600"]["dy"]) < 0.5, "dy=%s" % r["mv600"]["dy"])
m = r["marks"]
chk("P4a 含 g 的组合体都有 hasG（mg / m(g+gμ)）", m["mg"]["hasG"] and m["mgu"]["hasG"],
    "mg.hasG=%s mgu.hasG=%s" % (m["mg"]["hasG"], m["mgu"]["hasG"]))
chk("P4b ma 有 hasA、mv 有 hasV", m["ma"]["hasA"] and m["mv"]["hasV"],
    "ma.hasA=%s mv.hasV=%s" % (m["ma"]["hasA"], m["mv"]["hasV"]))
chk("P4c mc² 两个 c 都在 mem、质量字母是 m",
    "cc" in m["mc2"]["mem"] and m["mc2"]["massG"] == "m",
    "mem=%s massG=%s" % (m["mc2"]["mem"], m["mc2"]["massG"]))
chk("P5 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z32: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z32_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)