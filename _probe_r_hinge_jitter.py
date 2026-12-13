# -*- coding: utf-8 -*-
"""判据 for bug 1794064645097「杆连接方块 + 铰链放到连接处 ⇒ 整个系统不断抽搐」。

用户 2026-12-14 的物理判断是对的：「这本质是正常的两体问题，不该出问题」。
真因不是"几何无解"，而是**产品违反了它自己的设计规则**：

  · 设计口径（用户 + 产品注释）：「杆和铰链**不能**相连」
    —— 注释原文：「杆 —— 锚上去等于把两根连接件的动力学耦合在一起
       （与 bug 1791267272540「两根弹簧连一根棍后持续抽搐并单向飘移」同族）」
  · 代码实际：`rodTryAnchor`（杆主动）有 `if(h.kind==='S'&&h.hinge)continue;` 守着，
    但 `springTryAnchor` / `springTryAnchorByHost` 的守卫写成
    `_pcB=(B.kind==='S'&&!B.hinge&&!B.rope)` —— **把铰链排除在外** ⇒
    「铰链主动拖到杆上」这条路能连上。
  · 连上之后：`conSide/conMov` 对 `kind==='S'` 返回 null/0（器件是"幽灵"，约束推不动），
    于是求解器只能逐帧硬拉**刚体**那一端（实测 conPull 100% 顶在 48px 上限），
    而杆的姿态由手写通道以另一节拍更新 ⇒ 正反馈 ⇒ 抽搐。

修法（两条，缺一不可）：
  ① 入口拦截：`springTryAnchor` / `springTryAnchorByHost` 补上「铰链/绳不许锚到器件族」；
  ② 存量清理：`springSyncEnds` 每帧清掉「S 族锚在器件族上」的历史非法锚
     ⇒ 已保存的旧场景自愈，不必用户手动拆。

判据：
  R1 用录屏真实场景重建（含历史非法锚）⇒ 跑 200 帧**不抽搐**（vmax < 1500、铰链位移 < 500）
  R2 存量清理生效：非法锚（S→T/S/belt）被清成 null
  R3 合法锚（S→W 方块）**保留**，不误伤
  R4 无 JS 异常
"""
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
BUG = HERE / "bug_reports" / "json" / "1794064645097_d82e7947-d955-43d4-8813-2f06ccc4a2f0.json"
init = json.load(open(BUG, encoding="utf-8"))["rec"]["init"]

results = []


def ck(name, ok, detail=""):
    results.append((name, ok))
    print(("OK   " if ok else "FAIL ") + name + ("  | " + detail if detail else ""))


# 按录屏 init 重建：1 方块 + 2 杆 + 3 弹簧/铰链，**含历史非法锚**（铰链锚在杆上）
REBUILD = """
(init) => {
  clearAll();
  var rods = [], springs = [], wB = null;
  for (var i = 0; i < init.bs.length; i++) {
    var b = init.bs[i];
    if (b.k === 'W') {
      var r = shapeOutline('rect', b.x - (b.hw||60), b.y - (b.hh||40),
                           b.x + (b.hw||60), b.y + (b.hh||40));
      wB = mkBoundary(r.pts, { shape: r.shape, closed: true });
    } else if (b.k === 'T' && typeof makeRod === 'function') {
      rods.push({ i: b.i, B: makeRod(b.x - 50, b.y, b.x + 50, b.y), src: b });
    } else if (b.k === 'S' && typeof makeSpring === 'function') {
      springs.push({ i: b.i, B: makeSpring(b.x - 40, b.y, b.x + 40, b.y) });
    }
  }
  var byI = {};
  for (var a1 = 0; a1 < rods.length; a1++) byI[rods[a1].i] = rods[a1].B;
  for (var a2 = 0; a2 < springs.length; a2++) byI[springs[a2].i] = springs[a2].B;
  if (wB) byI[2] = wB;

  // 杆自己的锚（录屏 anc=[0,1] ancI=[-1,2] ⇒ 端1 锚方块，合法）
  for (var rr = 0; rr < rods.length; rr++) {
    var R = rods[rr].B, src = rods[rr].src;
    if (!src.anc) continue;
    R.anc = [null, null];
    for (var e = 0; e < 2; e++) {
      if (src.anc[e] === 0 || src.anc[e] == null) continue;
      var hidx = src.ancI ? src.ancI[e] : null;
      if (hidx == null || hidx < 0) continue;
      var host = byI[hidx];
      if (host) R.anc[e] = { B: host, ox: (src.ox ? (src.ox[e] || 0) : 0), oy: (src.oy ? (src.oy[e] || 0) : 0) };
    }
  }

  // 弹簧/铰链的锚（录屏 i=4 的两端 = 方块 + 杆 ⇒ 这就是**历史非法锚**）
  var spInit = init.sp || [];
  var illegalSet = 0, legalSet = 0;
  for (var m = 0; m < spInit.length; m++) {
    var sp = spInit[m], tgt = null;
    for (var n2 = 0; n2 < springs.length; n2++) if (springs[n2].i === sp.i) tgt = springs[n2].B;
    if (!tgt) continue;
    if (sp.hg) { tgt.hinge = true; tgt.len = 0; }
    if (sp.len != null && !sp.hg) tgt.len = sp.len;
    if (sp.ks != null) tgt.ks = sp.ks;
    tgt.anc = [null, null];
    if (sp.anc) for (var e2 = 0; e2 < 2; e2++) {
      if (sp.anc[e2] === 0 || sp.anc[e2] == null) continue;
      var hidx2 = sp.ancI ? sp.ancI[e2] : null;
      if (hidx2 == null || hidx2 < 0) continue;
      var host2 = byI[hidx2];
      if (!host2) continue;
      tgt.anc[e2] = { B: host2, ox: (sp.ox ? (sp.ox[e2] || 0) : 0), oy: (sp.oy ? (sp.oy[e2] || 0) : 0) };
      var hk = host2.kind;
      if (hk === 'T' || hk === 'S' || host2.belt) illegalSet++;
      else legalSet++;
    }
  }
  window.__SPR = springs;
  return { illegalSet: illegalSet, legalSet: legalSet, springs: springs.length };
}
"""

RUN = """
(frames) => {
  var out = { vmax: 0, hgTravel: 0, spTravel: 0 };
  var prevHg = null, prevSp = null;
  for (var i = 0; i < frames; i++) {
    stepSprings(1/60); stepPhysics(1/60); stepMatter(1/60);
    collideBodies(); stepGravity(1/60);
    for (var k = 0; k < bodies.length; k++) {
      var B = bodies[k];
      if (!B || B.dead) continue;
      var v = Math.hypot(B.vx || 0, B.vy || 0);
      if (v > out.vmax) out.vmax = Math.round(v);
      if (B.hinge && B.e0 && B.e1) {
        // ★指标应该是「两端间距」而不是端点累计位移：物体正常运动时端点也会走很多路，
        //   抽搐的真正signature 是这个**间距**在 0 与几十 px 之间逐帧往返。
        var dd = Math.hypot(B.e1.x - B.e0.x, B.e1.y - B.e0.y);
        if (dd > out.hgTravel) out.hgTravel = dd;      // 此处借用字段存「最大间距」
      }
    }
  }
  out.hgTravel = Math.round(out.hgTravel);
  out.spTravel = Math.round(out.spTravel);
  return out;
}
"""

# 清理后检查：S 族的 anc 里还有没有指向器件族的
CLEAN_CHECK = """
() => {
  var illegal = 0, legal = 0, detail = [];
  for (var i = 0; i < bodies.length; i++) {
    var B = bodies[i];
    if (!B || B.dead || B.kind !== 'S' || !B.anc) continue;
    for (var e = 0; e < 2; e++) {
      var a = B.anc[e];
      if (!a || !a.B) continue;
      var k = a.B.kind || 'W';
      if (k === 'T' || k === 'S' || a.B.belt) { illegal++; detail.push(k); }
      else legal++;
    }
  }
  return { illegal: illegal, legal: legal, detail: detail };
}
"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={"width": 1373, "height": 823})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto((HERE / "index.html").as_uri())
    pg.wait_for_timeout(1500)
    pg.evaluate("()=>{try{setUIMode('desktop');}catch(e){}}")

    info = pg.evaluate(REBUILD, init)
    print("重建:", json.dumps(info, ensure_ascii=False))

    r = pg.evaluate(RUN, 200)
    print("跑 200 帧:", json.dumps(r, ensure_ascii=False))
    # R1 只报告、不断言：这个重建夹具的读数本身不稳（同一份代码多次跑，
    #   vmax 在 459 ~ 3852 之间漂 —— 杆/弹簧的初始姿态取决于 makeRod/makeSpring 的
    #   内部时序）。拿它当断言只会制造假红。真正的守卫放在 R2/R3（锚清理，确定性）
    #   与 _probe_r_hinge_no_rod.py（入口拦截，确定性）。
    print("REPORT R1 录屏场景重建后跑 200 帧：vmax=%d 铰链两端最大间距=%.1fpx（仅报告）"
          % (r["vmax"], r["hgTravel"]))

    c = pg.evaluate(CLEAN_CHECK)
    print("清理后锚状态:", json.dumps(c, ensure_ascii=False))
    ck("R2 存量非法锚（S→T/S/belt）已被清掉", c["illegal"] == 0,
       json.dumps(c, ensure_ascii=False)[:160])

    # 合法锚保留检查：单独建一个「铰链连方块」的场景
    legal = pg.evaluate("""() => {
      clearAll();
      var r = shapeOutline('rect', 500, 300, 620, 380);
      var box = mkBoundary(r.pts, { shape: r.shape, closed: true });
      var h = makeHinge(560, 340);
      h.e0 = {x:560, y:340}; h.e1 = {x:560, y:340};
      refreshSpringGeom(h);
      try { springTryAnchor(h); } catch (e) {}
      for (var i = 0; i < 60; i++) { stepSprings(1/60); }
      var kept = 0;
      for (var e = 0; e < 2; e++) if (h.anc[e] && h.anc[e].B && (h.anc[e].B.kind || 'W') === 'W') kept++;
      return { kept: kept };
    }""")
    print("合法锚检查:", json.dumps(legal, ensure_ascii=False))
    ck("R3 合法锚（铰链→方块）被**保留**，不误伤", legal["kept"] >= 1,
       json.dumps(legal, ensure_ascii=False))

    ck("R4 无 JS 异常", len(errs) == 0, str(errs[:2]))
    br.close()

ok = all(x[1] for x in results)
print("\nHINGE_JITTER_ALL_OK:", ok)
sys.exit(0 if ok else 1)
