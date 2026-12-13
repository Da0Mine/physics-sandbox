# -*- coding: utf-8 -*-
"""判据：m+g 与 M+g 都要能拼成（bug 1794117393831 / 1794117382334）。

★文件名注意：Windows 文件系统不区分大小写，`_probe_r_mg_drag.py` 与
  `_probe_r_Mg_drag.py` 是**同一个文件**（曾互相覆盖，导致「小写版」其实在测大写）。
  ⇒ 合并成一个判据，两种字符都在这里测。

背景：
  · 小写 m + g 本来就能合（mg 是既有预设）
  · 大写 M + g 合不了 —— 真因是 WHOLE_PRESETS 里只有 `mg`（mass:'m'），
    「M + g」不在任何合法多重集里 ⇒ mergeStaysInExpr 直接拒。
    修：新增 {name:'Mg', mass:'M', mem:['g']}。

判据：
  S1 小写：m 拖到 g 上 ⇒ mem={m,g}、massG='m'
  S2 小写反向：g 拖到 m 上 ⇒ 同样成立
  C1 大写：M 拖到 g 上 ⇒ mem={M,g}、massG='M'
  C2 大写反向：g 拖到 M 上 ⇒ 同样成立
  N1 无 JS 异常
"""
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
results = []


def ck(name, ok, detail=""):
    results.append((name, ok))
    print(("OK   " if ok else "FAIL ") + name + ("  | " + detail if detail else ""))


SETUP = """
(chars) => {
  clearAll();
  var a = GD(chars[0]); a.cat = 1; freeLetter(a, 320, 300, 0, 0, true);
  var b = GD(chars[1]); b.cat = 1; freeLetter(b, 520, 300, 0, 0, true);
  window.__A = a; window.__B = b;
  return {a: [Math.round(a.wx), Math.round(a.wy)], b: [Math.round(b.wx), Math.round(b.wy)]};
}
"""

STATE = """
() => {
  var out = { formulas: [], free: [] };
  for (var i = 0; i < bodies.length; i++) {
    var B = bodies[i];
    if (!B || B.dead || !B.mem || !B.mem.length) continue;
    out.formulas.push({
      mem: (B.mem || []).map(function (g) { return g.type; }).sort().join(''),
      massG: B.massG ? B.massG.type : null
    });
  }
  for (var j = 0; j < freeL.length; j++) {
    var d = freeL[j];
    if (d && !d.dead) out.free.push(d.ch);
  }
  return out;
}
"""


def drag(pg, src, dst):
    pg.mouse.move(src[0], src[1])
    pg.mouse.down()
    pg.wait_for_timeout(60)
    for i in range(1, 11):
        t = i / 10
        pg.mouse.move(src[0] + (dst[0] - src[0]) * t, src[1] + (dst[1] - src[1]) * t)
        pg.wait_for_timeout(25)
    pg.mouse.up()
    pg.wait_for_timeout(250)


def run_case(pg, mass, label, expect_mem, reverse=False):
    info = pg.evaluate(SETUP, [mass, "g"])
    if reverse:
        drag(pg, info["b"], info["a"])
    else:
        drag(pg, info["a"], info["b"])
    st = pg.evaluate(STATE)
    hit = [f for f in st["formulas"] if f["mem"] == expect_mem and f["massG"] == mass]
    free_ok = mass not in st["free"] and "g" not in st["free"]
    print("  %s: %s" % (label, json.dumps(st, ensure_ascii=False)[:150]))
    return len(hit) == 1, free_ok, st


with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={"width": 900, "height": 700}, has_touch=True)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto((HERE / "index.html").as_uri())
    pg.wait_for_timeout(1500)
    pg.evaluate("()=>{try{setUIMode('desktop');}catch(e){}}")

    ok1, f1, st1 = run_case(pg, "m", "m→g", "gm")
    ck("S1 小写 m 拖到 g 上 ⇒ mem={m,g}、massG='m'", ok1 and f1,
       json.dumps(st1["formulas"], ensure_ascii=False)[:160])

    ok2, f2, st2 = run_case(pg, "m", "g→m", "gm", reverse=True)
    ck("S2 小写反向 g 拖到 m 上 ⇒ 同样成立", ok2 and f2,
       json.dumps(st2["formulas"], ensure_ascii=False)[:160])

    ok3, f3, st3 = run_case(pg, "M", "M→g", "Mg")
    ck("C1 大写 M 拖到 g 上 ⇒ mem={M,g}、massG='M'", ok3 and f3,
       json.dumps(st3["formulas"], ensure_ascii=False)[:160])

    ok4, f4, st4 = run_case(pg, "M", "g→M", "Mg", reverse=True)
    ck("C2 大写反向 g 拖到 M 上 ⇒ 同样成立", ok4 and f4,
       json.dumps(st4["formulas"], ensure_ascii=False)[:160])

    ck("N1 无 JS 异常", len(errs) == 0, str(errs[:2]))
    br.close()

ok = all(x[1] for x in results)
print("\nMG_MERGE_ALL_OK:", ok)
sys.exit(0 if ok else 1)
