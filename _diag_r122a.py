# -*- coding: utf-8 -*-
"""_diag_r122a.py —— R122：**「4 倍惯量」不止圆** —— 全形状惯量口径的量测仪器

## 为什么有这个文件（R121 的遗留第一条）
R121 按用户授权（「按真实世界的物理规律来修改」）把**圆**的转动惯量写回物理值 `½mR²`，
并在 `index.html:9179` 留了明确的欠账注释：

    ⚠ 只改圆这一支：方块/公式体同一处 4 倍偏差**未处理**（无实测、无用户症状）；
      环（wshape==='ring'）是 48 段复合体、物性上更近薄圆环（λ'=1 ⇒ v_f=v₀/2），口径不同，
      同样留作未处理项。

根因是 Matter v0.20 的 `Body._inertiaScale = 4`：`Body.setVertices` 里写的是
`body.inertia = Body._inertiaScale * Vertices.inertia(vertices, mass)` ⇒ **每个**体的惯量都是
「纯几何惯量 × 4」。`Vertices.inertia` 本身是**正确的物理公式**（矩形给 m(w²+h²)/12、
48 边形给 ≈½mR²），所以「×4」就是全部偏差。

## 本文件量什么
对**每种形状**分别建一个体（走**产品自己的创建路径**：`TOOL.shape=…` + 真鼠标点画布 ⇒
`shapeDefault` ⇒ `mkBoundary`），然后**同时**读两个数：

  · `I`     = `mb.inertia`                        —— Matter 给实际求解器用的那个
  · `physI` = 纯几何物理惯量（见下）               —— 不含 `_inertiaScale`
  · `lam`   = `I / physI`                          —— **期望：圆 1.0（R121 已改）/ 其余 4.0**

`physI` 的算法（**不读 `mb.inertia`**，所以不会被被测对象污染）：
  对单 part：`Matter.Vertices.inertia(mb.vertices, mb.mass)` —— 库里的**纯几何**函数
  对复合体（trough/tub/ring 走 `segCompound`）：逐 part 取 `Vertices.inertia(part.vertices, part.mass)`
    再加**平行轴**项 `part.mass · d²`（d = part 中心到根质心的距离）
★ 用 `Vertices.inertia` 而不是手写解析式：它**就是**产品（Matter）心里的「物理惯量」定义，
  手写解析式反而会把自己的推导错误混进来。**它是对的**这一点本身要自证 —— 见 D0。

## ★本文件的性质：**断言「缺陷在位」的定位仪器（不入册）**
与 `_diag_r120d.py` 同性质：它的判据期望 `lam=4`（除圆），**修好之后必然红**。
按 R121 定下的纪律：
  · 断言「缺陷在位」的探针**不许入册**，但**不许删**（删掉 = 丢掉 A/B 证据）；
  · 修好之后要**重建**一个极性翻转的守卫探针（`_diag_r122b.py`），不是把本文件改绿。

## 用法
    python _diag_r122a.py [基线.html]
末行 `R122A_ALL_OK: <bool>`。
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- 造体：走产品自己的路径（与 A.DRAW_BALL 同款：先设 TOOL，再由真鼠标落体）----
SPAWN = r"""(arg)=>{
  TOOL.mode='shape';
  TOOL.shape=arg.t;
  TOOL.cont=false;                 // ★连续模式下「单击不落体」⇒ 必须显式关掉，否则点画布什么都不出
  TOOL.armedKey='shape:'+arg.t;
  return {armed:TOOL.armedKey, cont:TOOL.cont, mode:TOOL.mode};
}"""

# ---- 公式体（WHOLE_PRESETS 走另一条路：spawnWhole 直接摆到 (x,y)）----
SPAWN_WHOLE = r"""(arg)=>{
  if(typeof WHOLE_PRESETS==='undefined'||!WHOLE_PRESETS.length)return {err:'no-presets'};
  var ps=WHOLE_PRESETS[arg.ix%WHOLE_PRESETS.length];
  var B=spawnWhole(ps,arg.x,arg.y);
  return B?{ok:true,name:(B.label||B.wshape||'?')}:{err:'spawn-failed'};
}"""

# ---- 量测：惯量口径（★原子取数：所有字段在同一次 evaluate 内读完）----
PROBE = r"""()=>{
  // ---- 尺子的关键修正（R122 实测，见 _t122_ruler.py）----
  // ★`body.vertices` 是**世界坐标**，不是质心系！直接喂给 `Vertices.inertia` 会算成
  //   「关于坐标原点」的惯量（实测 120x80 矩形给 423040 = 解析值 16640 的 25.42 倍）。
  //   库内部算 `body.inertia` 时用的是**已减去质心**的那组顶点 ⇒ 尺子必须先减质心。
  //   减完：`Vertices.inertia` 给 16640 = 解析 m(w²+h²)/12 ⇒ 与 `mb.inertia`=66560 之比 = 4.0 ✓
  function cmInertia(p,mass){
    var cx=p.position.x,cy=p.position.y,vs=[];
    for(var i=0;i<p.vertices.length;i++){var v=p.vertices[i];vs.push({x:v.x-cx,y:v.y-cy});}
    return Matter.Vertices.inertia(vs,mass);
  }
  // ★ring 落体即 fixed ⇒ Matter 把 mass/inertia 换成 Infinity（原值存在 `_original`）。
  //   量「口径」要量的当然是**未静态化**的那份，否则读到 inf/nan。
  function massOf(o){return (o._original&&isFinite(o._original.mass))?o._original.mass:o.mass;}
  function inertiaOf(o){return (o._original&&isFinite(o._original.inertia))?o._original.inertia:o.inertia;}
  // 纯几何物理惯量（单 part 用顶点；复合体逐 part + 平行轴）—— **不读 mb.inertia**
  function physI(mb){
    var parts=(mb.parts&&mb.parts.length>1)?mb.parts.slice(1):[mb];
    var cx=mb.position.x,cy=mb.position.y,total=0,det=[];
    for(var i=0;i<parts.length;i++){
      var p=parts[i],m=massOf(p);
      var Ip=cmInertia(p,m);
      var dx=p.position.x-cx,dy=p.position.y-cy;
      total+=Ip+m*(dx*dx+dy*dy);
      if(i<2)det.push({Ip:+Ip.toFixed(3),m:+(+m).toFixed(4),d:+Math.hypot(dx,dy).toFixed(3)});
    }
    return {I:+total.toFixed(3),n:parts.length,det:det};
  }
  var out=[],kinds={};
  for(var i=0;i<bodies.length;i++){
    var b=bodies[i];
    kinds[b.kind||'null']=(kinds[b.kind||'null']||0)+1;
    if(!b.mb)continue;                       // ★不再限制 kind==='W'：公式体 kind=null
    var mb=b.mb;
    var ph=physI(mb);
    var I=inertiaOf(mb),m=massOf(mb);
    var lam=(ph.I>1e-9)?(I/ph.I):null;
    // ★复合体专属两个量（把两种偏差分开）：
    //   · sumPartI = Σ part.inertia —— 库内 `Body._totalProperties` 对复合体根就是**简单相加**，
    //     **不含平行轴项**（m·d²）。所以 roots.inertia 与「真实均质体惯量」本就差一截。
    //   · partLam  = 逐 part 的 inertia / 该 part 的纯几何惯量 ⇒ 这才是「4 倍」的干净读数。
    var sumPartI=0,physNoPar=0,partLam=[];
    if(mb.parts&&mb.parts.length>1){
      for(var k=1;k<mb.parts.length;k++){
        var pp=mb.parts[k],pm=massOf(pp);
        sumPartI+=inertiaOf(pp);
        var pl=cmInertia(pp,pm);
        physNoPar+=pl;
        // ★采样上限 3 → 8（R127）：复合体的 part 沿轮廓分布，前 8 个已经跨越整圈，
        //   判据「逐 part 全 ≈1.0」的牙因此更全（只抽查 3 个时，某具变异体可能恰好改到后面）。
        if(pl>1e-9&&partLam.length<8)partLam.push(+(inertiaOf(pp)/pl).toFixed(3));
      }
    }
    out.push({i:i,kind:(b.kind||'null'),wshape:b.wshape,rad:(b.rad==null?null:+b.rad),
      nparts:ph.n,m:+(+m).toFixed(4),
      I:+(+I).toFixed(3),physI:ph.I,
      lam:(lam==null?null:+lam.toFixed(4)),
      sumPartI:+(+sumPartI).toFixed(3),physNoPar:+(+physNoPar).toFixed(3),
      parShare:(ph.I>1e-9)?+((ph.I-physNoPar)/ph.I).toFixed(4):null,
      partLam:partLam,
      inv:+((mb.inverseInertia==null)?-1:+mb.inverseInertia).toFixed(6),
      fixed:!!b.fixed, det:ph.det,
      pos:[+mb.position.x.toFixed(1),+mb.position.y.toFixed(1)]});
  }
  return {n:out.length,list:out,kinds:kinds};
}"""

# ---- 自证 D0：Vertices.inertia 真的给「物理矩形惯量」吗？----
# 造一个**已知解析解**的矩形：w=120,h=80,m 由 Matter 按密度定 ⇒ I_phys 应为 m(w²+h²)/12。
# 用它来证明 physI 这把尺子本身是对的（而不是「我推的公式」）。
SELFCHECK = r"""(arg)=>{
  var b=Matter.Bodies.rectangle(arg.x,arg.y,arg.w,arg.h,{});
  // 两种读法**并排**：raw = 直接把世界坐标顶点喂进去（★错的读法，R122 踩过）；
  //                cm  = 先减质心（★正确读法，与库内部同口径）
  var cx=b.position.x,cy=b.position.y,vs=[];
  for(var i=0;i<b.vertices.length;i++){var v=b.vertices[i];vs.push({x:v.x-cx,y:v.y-cy});}
  var IpRaw=Matter.Vertices.inertia(b.vertices,b.mass);
  var IpCm=Matter.Vertices.inertia(vs,b.mass);
  var analytic=b.mass*(arg.w*arg.w+arg.h*arg.h)/12;
  return {m:+(+b.mass).toFixed(6),
          IpRaw:+IpRaw.toFixed(3),IpCm:+IpCm.toFixed(3),analytic:+analytic.toFixed(3),
          ratioRaw:+(IpRaw/analytic).toFixed(6),ratioCm:+(IpCm/analytic).toFixed(6),
          matterI:+(+b.inertia).toFixed(3),
          lamMatter:+(b.inertia/IpCm).toFixed(6),
          iscale:(Matter.Body&&Matter.Body._inertiaScale!=null)?Matter.Body._inertiaScale:null,
          verts:b.vertices.map(function(v){return [+v.x.toFixed(1),+v.y.toFixed(1)];})};
}"""


def spawn(pg, t, x, y, settle=450):
    """按产品路径造一个形状体，返回 {spawn, added}（added = 新出现的 W 体的惯量行）"""
    before = {r["i"] for r in pg.evaluate(PROBE)["list"]}
    sp = pg.evaluate(SPAWN, {"t": t})
    pg.mouse.click(x, y)                  # 按下+松开、几乎不动 ⇒ <12px ⇒ shapeDefault 落体
    pg.wait_for_timeout(settle)
    rows = pg.evaluate(PROBE)["list"]
    added = [r for r in rows if r["i"] not in before]
    return sp, added


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(A.URL)
        pg.wait_for_timeout(1000)
        pg.evaluate(A.SETUP, {"scn": "R122"})
        pg.wait_for_timeout(300)

        # ---- D0 尺子自证（先证尺子，再量产品）----
        print("== D0 尺子自证：Vertices.inertia(矩形 120x80) 必须等于 m(w²+h²)/12 ==")
        sc = pg.evaluate(SELFCHECK, {"x": 200, "y": 200, "w": 120, "h": 80})
        print("   m=%s   vertices=%s（★世界坐标！）" % (sc["m"], sc["verts"]))
        print("   解析 m(w²+h²)/12        = %s" % sc["analytic"])
        print("   ★错读法 直接喂世界坐标   = %s ⇒ 比值 %.6f（R122 踩过：算成了「关于坐标原点」）"
              % (sc["IpRaw"], sc["ratioRaw"]))
        print("   ★对读法 先减质心        = %s ⇒ 比值 %.6f  ★必须 ≈1" % (sc["IpCm"], sc["ratioCm"]))
        print("   同一个体 Matter 实际惯量 = %s（Body._inertiaScale=%s）⇒ lam=Matter/物理=%s  ★期望 4.0（未修）"
              % (sc["matterI"], sc["iscale"], sc["lamMatter"]))
        d0 = abs(sc["ratioCm"] - 1.0) <= 0.02

        # ---- 各形状：逐个造、逐个量 ----
        # 位置分开，避免互撞；y 取 300/560 两行（地面 720，体不会立刻叠在一起）
        plan = [("rect", 260, 300), ("tri", 520, 300), ("trough", 780, 300),
                ("tub", 300, 560), ("ring", 700, 560), ("circle", 1000, 560),
                ("arc", 1150, 300)]
        res = {}
        for t, x, y in plan:
            sp, added = spawn(pg, t, x, y)
            res[t] = added
            print("\n== 形状 %s（臂：%s）==" % (t, sp))
            if not added:
                print("   !! 点画布后场上没有新增 W 体 —— 该臂作废（夹具没造出体，不是产品行为）")
                continue
            for r in added:
                print("   kind=%-5s wshape=%-7s rad=%-6s parts=%d  m=%-9s I=%-10s physI=%-10s "
                      "★lam=%-8s invInertia=%s fixed=%s @(%s,%s)"
                      % (r["kind"], r["wshape"], r["rad"], r["nparts"], r["m"], r["I"], r["physI"],
                         r["lam"], r["inv"], r["fixed"], r["pos"][0], r["pos"][1]))
                if r["nparts"] > 1:
                    print("      ★复合体口径：Σpart.inertia=%-10s 根 I=%-10s ⇒ 根=Σ？%s   "
                          "Σpart纯几何=%-10s 平行轴占完整物理惯量 %.1f%%  逐 part lam(前8)=%s"
                          % (r["sumPartI"], r["I"],
                             "是" if abs(r["sumPartI"] - r["I"]) <= max(1e-6, 1e-3 * abs(r["I"])) else "否",
                             r["physNoPar"], (r["parShare"] or 0) * 100, r["partLam"]))
                if r["det"]:
                    print("      physI 明细（前 2 个 part）：%s" % r["det"])

        # ---- 公式体（另一条创建路径）----
        print("\n== 公式体（spawnWhole / WHOLE_PRESETS，另一条创建路径）==")
        base = pg.evaluate(PROBE)
        wb = {r["i"] for r in base["list"]}
        for ix in (0, 1):
            spw = pg.evaluate(SPAWN_WHOLE, {"ix": ix, "x": 1100, "y": 220 + 200 * ix})
            pg.wait_for_timeout(450)
            pr = pg.evaluate(PROBE)
            rows = pr["list"]
            added = [r for r in rows if r["i"] not in wb]
            wb = {r["i"] for r in rows}
            print("   whole[%d] %s ⇒ 新增 %d 个（场上 kind 分布：%s）"
                  % (ix, spw, len(added), pr["kinds"]))
            for r in added:
                print("      kind=%s wshape=%-7s parts=%d m=%-9s I=%-9s physI=%-9s ★lam=%s"
                      % (r["kind"], r["wshape"], r["nparts"], r["m"], r["I"], r["physI"], r["lam"]))
            if not added:
                print("      !! 该臂无可用读数：`spawnWhole` 走 `BODY()`（kind=null，会 push 进 bodies），"
                      "但它的 Matter 体是**懒创建**的 ⇒ 此刻 `b.mb` 还是 null ⇒ 量不到惯量。"
                      "本臂作废，**不得据此判 PASS/FAIL**（登记为「公式体待另找路径」）。")
            res["whole%d" % ix] = added

        br.close()

    # ---- 判定：本文件断言的是「缺陷在位」（lam=4）----
    print("\n== 判据（★本文件断言「缺陷在位」⇒ 修好后必然红 ⇒ 不入册）==")
    ok = True

    def chk(tag, cond, msg):
        nonlocal ok
        ok = ok and bool(cond)
        print("  [%s] %-4s %s" % ("OK" if cond else "FAIL", tag, msg))

    chk("D0", d0,
        "尺子自证：Vertices.inertia **先减质心**后才等于 m(w²+h²)/12（比值 %.6f，容差 2%%）"
        % sc["ratioCm"])

    def lam_of(key):
        rows = [r for r in res.get(key, []) if r["lam"] is not None]
        return rows[0] if rows else None

    # ★单 part 体：根 lam 就是「4 倍」本身 ⇒ 这是与圆**完全同类**的偏差
    for key, label in (("rect", "方块/矩形"), ("tri", "三角形")):
        r = lam_of(key)
        if r is None:
            print("  [SKIP] %-5s %s —— 该臂没造出体" % ("Lam" + key, label))
            continue
        chk("Lam" + key, (r["lam"] is not None) and 3.6 <= r["lam"] <= 4.4,
            "★%s 的 lam=%.4f（期望 ≈4.0 = 缺陷在位；修好后应 ≈1.0）" % (label, r["lam"]))

    # ★圆：**对照臂**（R121 已改）—— 证明这把尺子能分辨 1 与 4
    rc = lam_of("circle")
    if rc is not None:
        chk("Lamcircle", 0.9 <= rc["lam"] <= 1.1,
            "★圆 lam=%.4f（R121 已改成物理值 ⇒ 期望 ≈1.0）—— 这是**对照臂**："
            "同一把尺子在同一页面上同时读出 1.0 与 4.0，才说明它对两者都有分辨力" % rc["lam"])

    # ★复合体：根 lam 不能直接当「4 倍」用（根 = Σ part.inertia 且**不含平行轴**）
    #   ⇒ 判**逐 part** 的 lam ⇒ 那才是与圆同类的那个「4 倍」
    for key, label in (("trough", "半凹槽"), ("tub", "全凹槽"),
                       ("ring", "圆轨"), ("arc", "圆弧")):
        r = lam_of(key)
        if r is None:
            print("  [SKIP] %-9s %s —— 该臂没造出体" % ("Parts" + key, label))
            continue
        pl = r["partLam"] or []
        if not pl:
            print("  [SKIP] %-9s %s —— 不是复合体（parts=%d）" % ("Parts" + key, label, r["nparts"]))
            continue
        chk("Parts" + key, all(3.6 <= v <= 4.4 for v in pl),
            "%s（%d parts）逐 part lam=%s（★期望全 ≈4.0 ⇒ 「4 倍」在复合体上**逐 part 成立**）"
            % (label, r["nparts"], pl))

    # ★复合体根口径自证：根 inertia == Σ part.inertia ⇒ 库对复合体是简单相加（漏平行轴 m·d²）
    for key, label in (("ring", "圆轨"), ("tub", "全凹槽")):
        r = lam_of(key)
        if r is None or r["nparts"] <= 1:
            continue
        same = abs(r["sumPartI"] - r["I"]) <= max(1e-6, 1e-3 * abs(r["I"]))
        chk("Root" + key, same,
            "%s：Σpart.inertia=%.3f vs 根 I=%.3f ⇒ %s。★期望「相等」—— 库内 "
            "`Body._totalProperties` 对复合体就是**简单相加**，平行轴项 m·d² 被漏掉"
            "（本臂占完整物理惯量 %.1f%%）" 
            % (label, r["sumPartI"], r["I"], "相等" if same else "不等", (r["parShare"] or 0) * 100))

    print("\n== 页面异常 ==")
    print(errs[:5] if errs else "无")
    print("\nR122A_ALL_OK: %s" % (ok and not errs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
