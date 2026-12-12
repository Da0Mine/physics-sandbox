# -*- coding: utf-8 -*-
"""判据 for bug 1794703661735「圆过小放字符进去概率抽搐 / 闪身步」。

真因（已用录屏 rec_2026-11-15 对齐）：
  自由字母 m 的 `L.body` 非空（录屏快照 `bd:1`）却仍留在 freeL 里 ⇒
  `syncGlyphs()` 按**体**摆它（398.7,1312.1），`stepPhysics` 的自由字母积分又按
  `wx/wy + vx/vy` 推它 ⇒ 两套位置来源逐帧对拉，y 在 1312.1/1318.0 之间每帧跳 5.9px。

修：`stepPhysics` 的 freeL 段加 `if(d.body)continue;`（位置以体为准）。

判据：
  J1 该脏态下跑 200 帧，m 抖动幅度 < 2px 且方向翻转 < 5 次（不抽搐）
  J2 m 稳定在录屏位置附近（398.7±3, 1312.1±3）—— 证明是「按体摆」的值
  J3 正常自由字母（body 为空）仍然会动（没把物理一起关掉）
"""
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
BUG = HERE / "bug_reports" / "json" / "1794703661735_b30a8f63-b444-496f-9201-6ddd14545476.json"
rec = json.load(open(BUG, encoding="utf-8"))["rec"]
circles = [b for b in rec["init"]["bs"] if b.get("k") == "W" and b.get("shp") == "circle"]
small = min(circles, key=lambda b: b.get("rad") or 1e9)

results = []


def ck(name, ok, detail=""):
    results.append((name, ok))
    print(("OK   " if ok else "FAIL ") + name + ("  | " + detail if detail else ""))


SETUP = """
(arg) => {
  var b = arg.circle;
  var r = shapeOutline('circle', b.x - b.rad, b.y - b.rad, b.x + b.rad, b.y + b.rad);
  var cir = mkBoundary(r.pts, { shape: r.shape, rad: r.rad, closed: true });
  var g = GD('g'); g.cat = 1; g.pop = 0;
  var gB = promoteFreeLetter(g);
  if (gB) { gB.x = b.x + 19.3; gB.y = b.y + 5.5; refresh(gB); }
  var m = GD('m'); m.cat = 1;
  freeLetter(m, b.x + 18, b.y + 0.6, 0, 0, true);
  if (gB) m.body = gB;          // 复刻录屏 bd:1 的脏态
  m.state = 'free';
  window.__M = m;
  return { rad: cir && cir.rad, dirty: !!m.body };
}
"""

RUN = """
() => {
  var m = window.__M, out = [];
  for (var i = 0; i < 200; i++) {
    stepPhysics(1/60); stepGravity(1/60); collideBodies(); syncGlyphs();
    out.push([Math.round(m.wx*100)/100, Math.round(m.wy*100)/100]);
  }
  return out;
}
"""

FREE_RUN = """
() => {
  // 正常自由字母（body 为空）：应受重力/阻尼影响而移动
  var d = GD('x'); d.cat = 1;
  freeLetter(d, 480, 400, 120, 0, true);   // 给初速度：产品设计上自由字母不加重力
  var p0 = [d.wx, d.wy];
  for (var i = 0; i < 120; i++) { stepPhysics(1/60); stepGravity(1/60); collideBodies(); syncGlyphs(); }
  return { moved: Math.abs(d.wx - p0[0]) + Math.abs(d.wy - p0[1]), y0: p0[1], y1: d.wy };
}
"""


def flips(pts):
    f, prev = 0, None
    for i in range(1, len(pts)):
        dy = pts[i][1] - pts[i-1][1]
        s = 1 if dy > 0.05 else (-1 if dy < -0.05 else 0)
        if s != 0 and prev is not None and s != prev:
            f += 1
        if s != 0:
            prev = s
    return f


with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={"width": 980, "height": 1674}, has_touch=True)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto((HERE / "index.html").as_uri())
    pg.wait_for_timeout(1500)
    pg.evaluate("()=>{try{setUIMode('desktop');}catch(e){}}")

    info = pg.evaluate(SETUP, {"circle": small})
    print("场景:", json.dumps(info, ensure_ascii=False))
    pts = pg.evaluate(RUN)
    ys = [p[1] for p in pts]
    span = max(ys) - min(ys)
    f = flips(pts)
    ck("J1 脏态下跑 200 帧不抽搐（跨度<2px, 翻转<5）", span < 2.0 and f < 5,
       "跨度=%.2f 翻转=%d" % (span, f))
    ck("J2 稳定在录屏位置附近（398.7±3, 1312.1±3）",
       abs(pts[-1][0] - 398.7) < 3 and abs(pts[-1][1] - 1312.1) < 3,
       "落点=(%.2f,%.2f)" % (pts[-1][0], pts[-1][1]))

    fr = pg.evaluate(FREE_RUN)
    print("正常自由字母:", json.dumps(fr, ensure_ascii=False))
    ck("J3 正常自由字母仍会按速度运动（没把积分关掉）", fr["moved"] > 1.0,
       "位移=%.2f (%.1f -> %.1f)" % (fr["moved"], fr["y0"], fr["y1"]))

    ck("J4 无 JS 异常", len(errs) == 0, str(errs[:2]))
    br.close()

ok = all(r[1] for r in results)
print("\nSMALLCIRCLE_ALL_OK:", ok)
sys.exit(0 if ok else 1)
