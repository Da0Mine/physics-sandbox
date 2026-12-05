# -*- coding: utf-8 -*-
"""_probe_formula_all_follow.py —— 「全部公式」的跟随预览判据（2026-12-05 用户要求）。

用户原话：「还有其他的公式也是一样的啊，你就修了一个吗」
⇒ 不能只验 `2GM/c²`（史瓦西）一条，必须**全部 10 个预设公式**都验：
  · 跟随中：字母不许被吞/不许提前爆炸/不许提前坍塌/正常大小（`tf=matrix(1,…)`）
  · 放下后：该变的还得变（例如 `mc²` 仍要爆炸、`2GM/c²` 仍要变黑洞）

判据：
  A1 跟随 1.5s 内，全部 10 个公式的字母数不变（n1 == n0）
  A2 全部 10 个公式都不 `dead`、`infl` 恒为 1（无提前膨胀）、transform 为 1.0 倍
  A3 放下后 `mc²` 仍能正常爆炸（n 归零）
  A4 无 JS 异常
"""
import json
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
  window.__T = [];
  for (var i = 0; i < WHOLE_PRESETS.length; i++) {
    var ps = WHOLE_PRESETS[i];
    var B = spawnWhole(ps, 700, 330);
    // 与「点公式项后进入跟随态」完全同款的状态
    B.fixed = true; B._follow = true; B.vx = 0; B.vy = 0; B.om = 0;
    if (B.mb) { Matter.Body.setStatic(B.mb, true); Matter.Body.setVelocity(B.mb, {x:0,y:0}); }
    (B.glyphs || []).forEach(function (g) {
      if (g && g.el) { g.el.style.opacity = '0.55'; g.el.style.pointerEvents = 'none'; }
    });
    window.__T.push({ name: ps.name, n0: (B.glyphs || []).length, B: B });
  }
  return window.__T.map(function (t) { return { name: t.name, n0: t.n0 }; });
}
"""

READ = """
() => window.__T.map(function (t) {
  var B = t.B;
  var g0 = (B.glyphs || [])[0], e0 = g0 && g0.el;
  var tf = e0 ? (getComputedStyle(e0).transform || '') : '';
  return {
    name: t.name, n0: t.n0, n1: (B.glyphs || []).length,
    pop: B.pop, infl: B.infl, dead: !!B.dead,
    tf1: tf.indexOf('matrix(1,') === 0,
    exploding: !!B.exploding, follow: !!B._follow
  };
})
"""

LAND = """
() => {
  var ps = null;
  for (var i = 0; i < WHOLE_PRESETS.length; i++) {
    if ((WHOLE_PRESETS[i].name || '').indexOf('mc') === 0) { ps = WHOLE_PRESETS[i]; break; }
  }
  if (!ps) return { err: 'no mc2' };
  var B = spawnWhole(ps, 700, 330);
  B.fixed = true; B._follow = true;
  if (B.mb) Matter.Body.setStatic(B.mb, true);
  window.__M = B;
  return { name: ps.name, n: (B.glyphs || []).length };
}
"""


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1432, "height": 751}, has_touch=True)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto((HERE / "index.html").as_uri())
        pg.wait_for_timeout(1200)
        pg.evaluate("()=>{try{setUIMode('desktop');}catch(e){}}")

        info = pg.evaluate(SETUP)
        print("公式数:", len(info))
        pg.wait_for_timeout(1500)
        rows = pg.evaluate(READ)

        bad = [r for r in rows
               if r["n1"] != r["n0"] or r["dead"] or not r["tf1"]
               or abs((r["infl"] or 0) - 1) > 0.01]
        ck("A1 跟随 1.5s 后**全部 %d 个公式**字母数不变、未死、正常大小、无膨胀" % len(rows),
           len(rows) == 10 and not bad,
           "FAIL: %s" % json.dumps(bad, ensure_ascii=False)[:260] if bad
           else ", ".join("%s(%d)" % (r["name"], r["n1"]) for r in rows))

        # mc² 放下后仍要爆
        m = pg.evaluate(LAND)
        print("mc² 建:", json.dumps(m, ensure_ascii=False))
        pg.wait_for_timeout(300)
        before = pg.evaluate("()=>({n:(window.__M.glyphs||[]).length, follow:!!window.__M._follow})")
        pg.evaluate("()=>{var B=window.__M;B._follow=false;B.fixed=false;if(B.mb)Matter.Body.setStatic(B.mb,false);}")
        pg.wait_for_timeout(1400)
        after = pg.evaluate("()=>({n:(window.__M.glyphs||[]).length, infl:window.__M.infl, inBodies:bodies.indexOf(window.__M)>=0})")
        ck("A2 跟随中 mc² 保持（n=%s）" % before.get("n"), before.get("n") == 3,
           json.dumps(before, ensure_ascii=False))
        ck("A3 **放下后** mc² 仍正常爆炸（字母归零或体被移出）",
           after.get("n") == 0 or not after.get("inBodies"),
           json.dumps(after, ensure_ascii=False))

        ck("A4 无 JS 异常", len(errs) == 0, str(errs[:2]))
        br.close()

    ok = all(r[1] for r in results)
    print("\nFORMULA_ALL_FOLLOW_ALL_OK:", ok)
    if not ok:
        print("失败项：", [r[0] for r in results if not r[1]])
        sys.exit(1)


if __name__ == "__main__":
    main()