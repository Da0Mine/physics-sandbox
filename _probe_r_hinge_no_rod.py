# -*- coding: utf-8 -*-
"""判据 for bug 1794064645097：杆与铰链「不能相连」（用户明确的设计口径）。

用户 2026-12-14：「我们不是杆和铰链是不能相连的吗」
产品注释里也早写着这个后果（「杆 —— 锚上去等于把两根连接件的动力学耦合在一起
⇒ 持续抽搐」），但守卫 `_pcB=(B.kind==='S'&&!B.hinge&&!B.rope)` 把**铰链排除在外**了
⇒ 「铰链主动拖到杆上」这条路没被拦住（`rodTryAnchor` 那边是拦着的，所以只漏一半）。

判据：
  L1 铰链拖到**杆**上 ⇒ **不**锚（本次修复的目标）
  L2 铰链拖到**弹簧**上 ⇒ 不锚（器件族）
  L3 铰链拖到**方块**上 ⇒ **能**锚（不能误伤正常用法：铰链本来就该连两个物体）
  L4 弹簧拖到**杆**上 ⇒ 不锚（既有行为，回归）
  L5 无 JS 异常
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


# 建一个器件 + 一个方块，返回它们的位置；再把「连接件」拖到目标上
SETUP = """
(kind) => {
  clearAll();
  // 方块（可锚的「物体」）
  var r = shapeOutline('rect', 520, 300, 640, 380);
  var box = mkBoundary(r.pts, { shape: r.shape, closed: true });

  // 目标器件
  var target = null, targetPos = null;
  if (kind === 'rod') {
    target = makeRod(300, 340, 460, 340);
    targetPos = [380, 340];
  } else if (kind === 'spring') {
    target = makeSpring(300, 340, 460, 340);
    targetPos = [380, 340];
  } else {                       // box
    target = box;
    targetPos = [580, 340];
  }

  // 被拖的连接件：铰链 或 弹簧
  var mover = null;
  if (kind === '_hingeToRod' || kind === 'rod' || kind === 'spring' || kind === 'box') {
    mover = makeHinge(200, 500);
  }
  window.__T = target; window.__M = mover;
  return { target: target ? (target.kind || 'W') : null, targetPos: targetPos,
           mover: mover ? (mover.hinge ? 'hinge' : 'spring') : null };
}
"""

MAKE_AND_DRAG = """
(arg) => {
  clearAll();
  var r = shapeOutline('rect', 520, 300, 640, 380);
  var box = mkBoundary(r.pts, { shape: r.shape, closed: true });

  var target = null, tp = null;
  if (arg.target === 'rod') {
    target = makeRod(300, 340, 460, 340); tp = [380, 340];
  } else if (arg.target === 'spring') {
    target = makeSpring(300, 340, 460, 340); tp = [380, 340];
  } else {
    target = box; tp = [580, 340];
  }

  var mover = (arg.mover === 'hinge') ? makeHinge(200, 500) : makeSpring(180, 500, 220, 500);
  window.__T = target; window.__M = mover;

  // 把连接件「拖到」目标点上：直接调锚定入口（等价于松手）
  var before = [!!mover.anc[0], !!mover.anc[1]];
  // 先把连接件挪到目标位置
  if (mover.hinge) { mover.e0 = {x: tp[0], y: tp[1]}; mover.e1 = {x: tp[0], y: tp[1]}; }
  else { mover.e0 = {x: tp[0], y: tp[1]}; mover.e1 = {x: tp[0] + 40, y: tp[1]}; }
  refreshSpringGeom(mover);

  // 走产品真实的锚定入口
  try { springTryAnchor(mover); } catch (e) {}
  try { if (typeof springTryAnchorByHost === 'function') springTryAnchorByHost(target); } catch (e) {}

  var after = [!!mover.anc[0], !!mover.anc[1]];
  var hosts = [];
  for (var i = 0; i < 2; i++) {
    if (mover.anc[i] && mover.anc[i].B) hosts.push(mover.anc[i].B.kind || 'W');
  }
  return { before: before, after: after, hosts: hosts,
           targetKind: target.kind || 'W' };
}
"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={"width": 900, "height": 700})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto((HERE / "index.html").as_uri())
    pg.wait_for_timeout(1500)
    pg.evaluate("()=>{try{setUIMode('desktop');}catch(e){}}")

    def case(mover, target, label):
        r = pg.evaluate(MAKE_AND_DRAG, {"mover": mover, "target": target})
        print("  %s: %s" % (label, json.dumps(r, ensure_ascii=False)))
        return r

    r1 = case("hinge", "rod", "铰链→杆")
    anchored_rod = any(h == "T" for h in r1["hosts"])
    ck("L1 铰链拖到**杆**上 ⇒ 不锚（本次修复）", not anchored_rod, json.dumps(r1, ensure_ascii=False)[:160])

    r2 = case("hinge", "spring", "铰链→弹簧")
    anchored_sp = any(h == "S" for h in r2["hosts"])
    ck("L2 铰链拖到**弹簧**上 ⇒ 不锚（器件族）", not anchored_sp, json.dumps(r2, ensure_ascii=False)[:160])

    r3 = case("hinge", "box", "铰链→方块")
    anchored_box = any(h == "W" for h in r3["hosts"])
    ck("L3 铰链拖到**方块**上 ⇒ **能**锚（不误伤正常用法）", anchored_box,
       json.dumps(r3, ensure_ascii=False)[:160])

    r4 = case("spring", "rod", "弹簧→杆")
    anchored_rod2 = any(h == "T" for h in r4["hosts"])
    ck("L4 弹簧拖到**杆**上 ⇒ 不锚（既有行为，回归）", not anchored_rod2,
       json.dumps(r4, ensure_ascii=False)[:160])

    ck("L5 无 JS 异常", len(errs) == 0, str(errs[:2]))
    br.close()

ok = all(x[1] for x in results)
print("\nHINGE_NO_ROD_ALL_OK:", ok)
sys.exit(0 if ok else 1)
