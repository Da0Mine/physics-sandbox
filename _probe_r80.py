# -*- coding: utf-8 -*-
"""R80 整轮探针：一次浏览器会话覆盖本轮全部需求 + **重建**两条零覆盖的硬不变式守卫。

本轮两件事：
 ①（用户「可以」）圆-圆解析碰撞通道 —— Matter 0.20 的 SAT 连圆-圆特例都没有
   （整个 Collision.collides 一次都不读 circleRadius），两个球相撞 = 两个 48 边形相撞。
 ②（用户「你觉得需要重建就重建」）补回回归名单与磁盘脱节时丢掉的守卫。审计结果：
   现有 10 套探针里 `rodMassOf / rodResolve / _hinge / pivotLock / rodImpactFeedback /
   collideBodies` **一个字的覆盖都没有** —— 整个杆（T）子系统裸奔。而杆恰恰是本文件里最复杂、
   注释最多、返工次数最多的模块（R51/R71⑧/R73-C/R73-G）。所以本轮不搞「照着旧文件名重写一遍」
   的考古（原文件已不在，重写只会抄出我自己的记忆），而是**按现在的代码重新立守卫**，
   覆盖「改了会连环炸」清单里仍无人看守的条目。

----------------------------------------------------------------- 夹具口径（先自证，再断言）
本轮踩到的三个夹具坑，全部记在这里，因为它们解释了几条断言为什么长成现在这样：

坑① `mkBoundary` 对**短开链笔画返回 null**：`L < BND_MIN_LEN`（=50，index.html:6503/7901）
    直接 `return null`。初版 PLANK 用 24px 笔画 ⇒ 拿到 null ⇒ 杆底下什么都没有 ⇒ 杆自己
    落到地面（实测 Δy=286px，正是 groundY=H*0.8=720 减杆位 430）。**量到的是自由落体，
    与「笔画是否把杆砸沉」毫无关系**。现在一律用 ≥100px 的笔画。
坑② **null 笔画让包装函数每帧抛异常**，于是叠加在外层的包装（LEVER）永远走不到自己的计数行
    ⇒ `__L.n` 恒为 0 ⇒ C4 报「铰接帧 0/0」。修法：① 计数放在 try 之外、异常之前；
    ② try/catch 兜住并把异常计数暴露出来（不许静默）；③ `bndPts(c.st)` 前显式判空。
坑③ **杆是有重力的**：`stepPhysics` 只跳过 kind==='W'（index.html:3357），而 `makeRod` 置
    `hasG=true` ⇒ 第 3372 行给它 `vy += GRAV*dt`。index.html:7433 那句「杆没有重力」是**过时的
    错误注释**（本轮顺手改掉）。所以「悬空杆」必须靠**产品自带的每体重力覆盖** `B.grav=0`
    （3372 行 `(B.grav!=null)?B.grav:GRAV`）把它吊住，否则杆自己就落地 —— 这是产品特性，不是测试后门。

组 A 圆-圆解析通道（新需求）
  A0 前置：解析通道总开关存在（R79 起就有 ⇒ 不是本轮的判别点）。
  A0b **决定性判别点**：圆-圆接触必须走解析通道。R79 基线里那一支是显式的
     `if(rA&&rB)return _collides(...);   // 圆-圆：守卫②`，SAT 永远不置 `_circleX`、
     supportCount 恒为 2 ⇒ 指向基线时本项必红。
  A1 独立 oracle 逐例：depth ≡ R_A+R_B−d、normal ≡ (c_A−c_B)/d、接触点落在连心线、力臂 ≡ 0。
  A2 内含档（一个圆完全包住另一个）：同一条公式仍成立且方向正确（推出量 = R_A+R_B−d）。
  A3 接触力臂 cross(r,n) ≡ 0（接触点在连心线上；48 边形的顶点支撑可以超过 R）。
  A4 supportCount≡1、两个支撑槽位互异（同一对象会触发 Pair.update 每帧交换、热启动冲量全丢）。
  A5 负对照：CIRCLE_ANALYTIC=false ⇒ 同一个 oracle 必须报错（实测偏角 3.690°/力臂 3.608px）。

组 B 杆的质量 / 惯量 / 角冲量（R71⑧，此前零覆盖）
  B1 rodMassOf：默认 = len/170，端部命中被撬转、正中命中 Δω 逐位为 0（力臂 ≡ 0）。
  B2 角动量恒等式 I·Δω == m_A·(r × Δv)（相对误差 < 1e-9）。
  B3 杆长翻倍（质量固定）⇒ |Δω| 恰好减半 ⇒ 钉住 I ∝ L²（推导值 Kden 不变，不是抄实测）。
  B4 撞入方质量进有效质量 ⇒ |Δvy| 比值 = Kden 比值。
  B5 负对照（**故障注入**）rodMassOf→1e9 ⇒ 杆变成 R71⑧ 之前的「无惯性铁砧」⇒ B1a 必须 FAIL。

组 C 杆的双重身份「搁板 / 杠杆」（R73-G，此前零覆盖）
  ★★★R131-63c 语义变更登记（用户拍板 R131-21）——**组 C 的旧语义整体废止**。
    用户拍板：「杆没有碰撞箱，只是对物体起约束作用」。产品 `rebuildRodMirror`
    （index.html:918-929）首行即 `removeMatterBody(B); return;`，注释逐字写着
    「物品不能再搁杆上（用户已拍板）」。后果（实测，`_diag_r192.py`）：
      · 杆 `B.mb` 恒 null ⇒ `rodResolve` 第二行 `if(B.dead||!B.mb)return;` **恒早退**
        （4 秒 956 次调用、进函数体 0 次）；`_hinge` / `pivotLock` / `HINGE_CGROUP` 分支全不可达。
    因此旧判据「搁板承重（C0/C3）」「杠杆撬动（C4）」「两条机制的负对照（C5/C6）」问的
    都是**已被拍板删除的能力**。按 §43.12 登记后整组改写为新语义守卫：
      C0 = 笔画**必须**穿过杆落到地面（"物品不能搁杆上"的正向形态，旧语义是「停在杆上」）；
      C1 = 悬空杆与落体**完全无交互**（Δy/Δθ 恒 0）；
      C2 = `rodResolve` 被调 >100 次但**进函数体 0 次**（证明机制确实退役，不是碰巧没触发）；
      C3 = 结构守卫：杆**没有** Matter 镜面板（加回来就红）；
      C4 = 杠杆通道已退役（`_hinge` 恒 false + rodResolve 恒早退）；
      C5 = **负对照的替代品**：整体撤销 R131-21（把 `rebuildRodMirror` 换回它自己的原建板逻辑）
           ⇒ 笔画重新被杆接住（实测最低点 425.7px vs 地面 720）⇒ C0 必须 FAIL。
           这一条替代已退役的「注入 rodResolve 支撑门」——那个门本身已不可达，无从注入。
      C6 = 世界里的杆一个动态 Matter 体都没有（R131-21 的直接可观测形态）。
    ★变异体的写法教训（连踩两版假红，都记下来）：
      ① 只写 `B.mb=...` 不 `Matter.Composite.add(MW.wLayer,...)` ⇒ World 里看不到，变异无效；
      ② 在 stepMatter 前置里建板 ⇒ 产品自己的 `rebuildRodMirror` 下一帧就把它删回去
         （实测 1.5s 后 rodMb=False，`_tmp_r80dbg.py`）。
      ⇒ 唯一有效的变异是**替换函数本身**（它是产品唯一的建板入口，6 个调用点全走它）。

组 D 恒等式（廉价、高杀伤）
  D1 BND_INK*2 === BND_HH*1.55（渲染与物理的唯一真源）、PEN_HW === BND_INK。
  D2 出厂 frictionAir === 0（R73-C 用户要求；Matter 默认 0.01，漏写就悄悄加阻力）。
  D3 开链笔画首/末段不外延（R71⑦，6996-7010 行）：单段开链的 compound，**切线方向**的盒长
     ≡ 段长（端外零外延），**法线方向**的盒高 = 2·BND_INK。⚠ 两个坑叠在一起：
     ① 必须**同一条参考系** —— `mb.bounds` 是世界坐标、`B.pts` 是质心局部坐标，初版拿两者
        直接相减，量出来的是「质心偏移」不是「外延量」（夹具缺陷）；
     ② 必须**认对轴** —— 初版把 BND_INK 当成沿切线的外延量去和 x 比，实测 x∈[400.000,600.000]
        一分不差，恰好反证「切线方向零外延」，而 BND_INK 是**垂直**于笔画的半厚（夹具缺陷）。

判别力说明
  组 A 是**产品新增**：指向 backups/index_20260916_R79_post.html（改前基线）时 A 组全 FAIL
  （实测 6 项红：A0b/A1b/A1c/A2/A3/A4）。
  组 B/C/D 是**重建的既有契约守卫**，指向 R79 基线都应当 PASS —— 它们的判别力靠**页内故障注入**
  证明（B5/C5/C6），这比「指向老版本看它红不红」更强：注入的是**精确的那一条机制**。
  所以本文件对 R79 基线的期望是「只有 A 组红」。
"""
import os
import sys
import math
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
VW, VH = 1400, 900
OK, FAILED = 0, []


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


# ==================================================================== 组 A：圆-圆解析
# 在页面里造「两个圆」，直接问 Matter.Collision.collides，Python 侧自己算 oracle。
# 容错：`_circleR` 是本项目的标记（R79 起有）；往更老的基线上跑时退回 0（⇒ 解析通道不生效）。
CC_CASE = r"""(cfg)=>{
  clearAll();
  function circ(cx,cy,R){
    var p=[],k;for(k=0;k<24;k++){var a=k/24*6.2832;p.push([cx+Math.cos(a)*R,cy+Math.sin(a)*R]);}
    return mkBoundary(p,{shape:'circle',rad:R,closed:true});
  }
  var A=circ(700,430,cfg.r1), B=circ(700+cfg.dx,430+cfg.dy,cfg.r2);
  if(!A||!B||!A.mb||!B.mb)return {err:'build'};
  Matter.Body.setPosition(A.mb,{x:700,y:430});
  Matter.Body.setPosition(B.mb,{x:700+cfg.dx,y:430+cfg.dy});
  var col=Matter.Collision.collides(A.mb,B.mb,null);
  function info(mb){return {x:mb.position.x,y:mb.position.y,
                            r:(mb._circleR>0)?mb._circleR:0};}
  var ia=info(A.mb), ib=info(B.mb);
  var out={rA:ia.r,rB:ib.r,ax:ia.x,ay:ia.y,bx:ib.x,by:ib.y,
           idA:A.mb.id,idB:B.mb.id,
           ana:(typeof CIRCLE_ANALYTIC!=='undefined')?CIRCLE_ANALYTIC:false,
           col:col?{depth:col.depth,nx:col.normal.x,ny:col.normal.y,cnt:col.supportCount,
                    cX:!!col._circleX,
                    isA:(col.bodyA===A.mb),
                    same:(!!(col.supports&&col.supports[0]&&col.supports[1])&&col.supports[0]===col.supports[1]),
                    qx:col.supports&&col.supports[0]?col.supports[0].x:null,
                    qy:col.supports&&col.supports[0]?col.supports[0].y:null}:null};
  // 力臂：Matter 求解器读的是 (support − body.position) 与 normal 的叉积，两边都量
  function lev(col,mb){
    if(!col||!col.supports||!col.supports[0])return null;
    var q=col.supports[0];
    return Math.abs((q.x-mb.position.x)*col.normal.y-(q.y-mb.position.y)*col.normal.x);
  }
  out.levA=lev(col,A.mb); out.levB=lev(col,B.mb);
  return out;
}"""


def cc_rows(pg, cases):
    rows = []
    for cfg in cases:
        r = pg.evaluate(CC_CASE, cfg)
        if "err" in r:
            continue
        r["cfg"] = cfg
        rows.append(r)
    return rows


def cc_judge(rows):
    """对每例算 oracle 并与产品产出比对。

    oracle 是**独立实现**（不抄产品代码）：
      d = 圆心距
      精确穿透深度 depth = R_A + R_B − d（对「内含」同样成立，见 index.html 的推导）
      精确法线 = (c_A − c_B)/d，其中 A/B 按 Matter 的 id 升序（Matter 约定 normal 由 B 指向 A）
      接触点必须落在连心线上 ⇒ 两个力臂都恒为 0
    """
    hits, miss, bad, degen = [], [], [], []
    de = ne = le = 0.0
    for r in rows:
        d = math.hypot(r["bx"] - r["ax"], r["by"] - r["ay"])
        if d < 1e-6:
            # 圆心重合同轴：方向本身就是任意的，产品在这一档**明确退回 SAT**（守卫③）。
            # 不参与恒等式比对 —— 拿一个无定义的方向当判据就是把噪声当阈值。
            degen.append(r); continue
        exp_hit = d < (r["rA"] + r["rB"])
        if exp_hit != bool(r["col"]):
            bad.append((round(d, 4), r["rA"] + r["rB"], exp_hit, bool(r["col"])))
            continue
        if not exp_hit:
            miss.append(r); continue
        hits.append(r)
        c = r["col"]
        de = max(de, abs(c["depth"] - (r["rA"] + r["rB"] - d)))
        # oracle 法线：由「id 大的那一方」指向「id 小的那一方」= (cA − cB)/d，A = 小 id
        if r["idA"] < r["idB"]:
            ex, ey = (r["ax"] - r["bx"]) / d, (r["ay"] - r["by"]) / d
        else:
            ex, ey = (r["bx"] - r["ax"]) / d, (r["by"] - r["ay"]) / d
        ne = max(ne, math.hypot(c["nx"] - ex, c["ny"] - ey))
        # 接触力臂必须为 0（接触点在连心线上）
        lv = max([x for x in (r["levA"], r["levB"]) if x is not None] or [0])
        le = max(le, lv)
    return hits, miss, bad, de, ne, le, degen


with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": VW, "height": VH})
    # ★★R131-63：无头 Chromium 报 `navigator.maxTouchPoints=10` ⇒ 产品 uiTouch() 真 ⇒ 面板折叠。
    #   本套件里 C 组用真鼠标操作面板/画布，折叠后坐标全在视口外。覆写 = 模拟桌面环境。
    #   说明与实测见 _harness.py 的 _DESKTOP_INIT 与 _diag_r182/r185.py。
    pg.add_init_script(
        "Object.defineProperty(navigator,'maxTouchPoints',{get:()=>0,configurable:true});"
        "Object.defineProperty(navigator,'msMaxTouchPoints',{get:()=>0,configurable:true});")
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(800)

    print("组 A 圆-圆解析碰撞通道（Matter 的 SAT 连圆-圆特例都没有）")
    ana0 = pg.evaluate("()=>(typeof CIRCLE_ANALYTIC!=='undefined')?CIRCLE_ANALYTIC:false")
    chk("A0 页面里有解析通道总开关（圆 vs 多边形那一支的前提；R79 起就已存在，"
        "所以这一条只算前置条件、不是本轮的判别点）", ana0 is True,
        "CIRCLE_ANALYTIC=%s" % ana0)
    # A0b：**决定性的判别点** —— 圆-圆接触必须走解析通道。
    #   R79 基线里那一支是显式的 `if(rA&&rB)return _collides(bodyA,bodyB,pairs);   // 圆-圆：守卫②`
    #   ⇒ SAT 永远不置 `_circleX`、supportCount 恒为 2 ⇒ 指向基线时本项必红。
    #   这才是「R80 加了什么」的最小可证伪签名，比「开关在不在」强得多（开关两边都在）。
    one = pg.evaluate(CC_CASE, {"r1": 30, "r2": 30, "dx": 40, "dy": 0})
    oc = one.get("col")
    chk("A0b 圆-圆接触走解析通道（接触带 `_circleX` 标记、supportCount≡1）"
        "（R79 基线显式把圆-圆退回 SAT ⇒ 本项必红）",
        bool(oc) and oc["cX"] and oc["cnt"] == 1,
        "两圆 R=30、圆心距 40：碰撞=%s  _circleX=%s  supportCount=%s"
        % (bool(oc), oc["cX"] if oc else None, oc["cnt"] if oc else None))

    CASES = []
    # 组1：从「同心」到「几乎接触」的渐近扫描（含 2 例 d≡0，走守卫③）
    for i in range(36):
        CASES.append({"r1": 12 + (i % 5) * 5, "r2": 14 + (i % 4) * 6,
                      "dx": [0, 6, 14, 22, 30, 40][i % 6] + (i % 3),
                      "dy": [0, 4, 10, 18, 26][i % 5]})
    # 组2：内含档（dx/dy 很小 + 半径差很大 ⇒ 圆 B 完全落在圆 A 里面）
    for i in range(6):
        CASES.append({"r1": 60 + i * 4, "r2": 10 + i, "dx": 2 + i, "dy": 1 + i})
    # 组3：**明确分离** —— 专门覆盖「不接触 ⇒ 返回 null」这条分支。
    # 没有这一组时组1/组2 只有 3 例不接触，「不碰」这条分支几乎没被走到（A1a 曾因此 FAIL）。
    for i in range(8):
        CASES.append({"r1": 18 + (i % 4) * 4, "r2": 16 + (i % 3) * 5,
                      "dx": 90 + i * 6, "dy": 20 + i * 3})

    rows_on = cc_rows(pg, CASES)
    hits, miss, bad, de, ne, le, degen = cc_judge(rows_on)
    cont = []
    for r in rows_on:
        d = math.hypot(r["bx"] - r["ax"], r["by"] - r["ay"])
        if d < 1e-6:
            continue
        if r["col"] and d + min(r["rA"], r["rB"]) < max(r["rA"], r["rB"]) - 1e-9:
            cont.append(r)
    chk("A1a 用例足够且非空（相交 %d 例、不相交 %d 例、内含 %d 例、圆心重合 %d 例）"
        % (len(hits), len(miss), len(cont), len(degen)),
        len(hits) >= 20 and len(miss) >= 4 and len(cont) >= 3 and len(bad) == 0,
        "总 %d 例，判「碰/不碰」不一致 %s" % (len(rows_on), bad[:2] if bad else 0))
    chk("A1b 穿透深度 ≡ R_A + R_B − d（逐例恒等，< 1e-9 px）", de < 1e-9,
        "最大偏差 %.3e px" % de)
    chk("A1c 法线 ≡ (c_A − c_B)/d（Matter 的 B→A 约定；单位向量偏差 < 1e-9）", ne < 1e-9,
        "最大偏差 %.3e（sin 意义下 = 力臂/R）" % ne)
    _dev2 = max([abs(r["col"]["depth"] - (r["rA"] + r["rB"] -
                math.hypot(r["bx"] - r["ax"], r["by"] - r["ay"]))) for r in cont] or [0])
    chk("A2 内含档同一条公式：推出量与方向都对（不单开分支）", len(cont) >= 3 and _dev2 < 1e-9,
        "%d 例，depth 与 R_A+R_B−d 的最大偏差 %.3e px" % (len(cont), _dev2))
    chk("A3 接触力臂 cross(r,n) 恒为 0（接触点在连心线上；48 边形上限可达 3.17px）", le < 1e-9,
        "最大 %.3e px" % le)
    ok_cnt = all(r["col"]["cnt"] == 1 for r in hits)
    ok_same = not any(r["col"]["same"] for r in hits)
    ok_cx = all(r["col"]["cX"] for r in hits)
    chk("A4 supportCount≡1、两槽位互异、逐例都走解析通道（_circleX 齐全）",
        ok_cnt and ok_same and ok_cx,
        "cnt≡1:%s  槽位互异:%s  走解析:%d/%d" % (ok_cnt, ok_same,
                                              sum(1 for r in hits if r["col"]["cX"]), len(hits)))

    # --- A5 负对照：关掉解析通道，同一个 oracle 必须报错
    pg.evaluate("(v)=>{if(typeof CIRCLE_ANALYTIC!=='undefined')CIRCLE_ANALYTIC=v;}", False)
    rows_off = cc_rows(pg, CASES)
    h_off, m_off, b_off, de_o, ne_o, le_o, dg_off = cc_judge(rows_off)
    pg.evaluate("(v)=>{if(typeof CIRCLE_ANALYTIC!=='undefined')CIRCLE_ANALYTIC=v;}", True)
    chk("A5 负对照：关掉通道后同一个 oracle 必须报错"
        "（48 边形的面法线 / 顶点支撑；_diag_r80_cc.py 30 组实测偏角 3.690°、力臂 3.1654px）",
        len(h_off) >= 16 and (ne_o > 1e-3 or le_o > 0.1),
        "关掉后 %d 例：法线偏角 %.4f°、力臂 %.4f px、depth 偏 %.4f px"
        % (len(h_off), math.degrees(math.asin(min(1, ne_o))), le_o, de_o))

    # ============================================================ 组 B：杆的质量/惯量/角冲量
    print("组 B 杆（T）的质量 / 惯量 / 角冲量（R71⑧；此前 10 套探针零覆盖）")

    # 建杆 + 一个**合成撞击体**（无 kind、无 glyphs ⇒ 走 AABB 分支，正是代码注释里写明的
    # 「synthetic/test bodies」口径），然后**直接调一次 collideBodies()**。
    #   · 为什么直调而不用真实模拟：这里要量的是**冲量公式**，真实模拟会把 rodIntegrate 的
    #     耗散（ROD_VKEEP=0.25/s）与 240Hz 子步混进来，判据就不再是恒等式。
    #   · 为什么整段压进一次 evaluate：rAF 会在两次 evaluate 之间跑帧，杆就被积分走了。
    #   · lastDt=0 强制 K=1（关掉 swept 子步），使夹具只依赖 SAT 几何，与页面跑了多久无关。
    ROD_HIT = r"""(cfg)=>{
  clearAll();
  var G0=GRAV; GRAV=0; lastDt=0;
  var rod=makeRod(700,430,0,0);
  rod.len=cfg.len; rod.rmass=(cfg.rmass!=null)?cfg.rmass:(cfg.len/170);
  rod.th=0; rod.om=0; rod.vx=0; rod.vy=0;
  var hl=rod.len/2;
  var S=BODY(700+cfg.sOff,430+cfg.yOff);
  S.kind=null; S.glyphs=[]; S.hw=cfg.shw; S.hh=cfg.shh;
  S.mass=cfg.smass; S.th=0; S.vx=cfg.svx; S.vy=cfg.svy; S.bounc=null; S.hasV=false;
  var b={om:rod.om||0,vx:rod.vx||0,vy:rod.vy||0,x:rod.x,y:rod.y,th:rod.th};
  collideBodies();
  var a={om:rod.om||0,vx:rod.vx||0,vy:rod.vy||0,x:rod.x,y:rod.y,th:rod.th};
  GRAV=G0;
  // r×n 的 x 分量 = 接触点的轴向坐标（产品把接触点取成「对方质心在杆轴上的投影」并夹到 ±hl）
  var sT=(S.x-700); if(sT>hl)sT=hl; if(sT<-hl)sT=-hl;
  var mR=rodMassOf(rod);
  return {b:b,a:a,mA:mR,I:(mR*rod.len*rod.len)/12,rx:sT,hl:hl,
          massS:S.mass,dvx:a.vx-b.vx,dvy:a.vy-b.vy,dw:a.om-b.om};
}"""

    def rod_hit(**kw):
        cfg = {"len": 170, "rmass": None, "sOff": 85, "yOff": 17, "shw": 20, "shh": 16,
               "smass": 999, "svx": 0, "svy": -300}
        cfg.update(kw)
        return pg.evaluate(ROD_HIT, cfg)

    end = rod_hit()                     # 侧面撞端部（S 在杆下方，向上冲）
    ctr = rod_hit(sOff=0)               # 侧面撞正中
    chk("B1a 撞端部：杆被撬转（|Δω| > 0.5 rad/s，且 Δv 与 Δω 同号反号自洽）",
        abs(end["dw"]) > 0.5,
        "Δω=%.6f rad/s  Δvy=%.4f px/s  r×n=%.1f  I=%.1f" %
        (end["dw"], end["dvy"], end["rx"], end["I"]))
    chk("B1b 撞正中：力臂为 0 ⇒ Δω 逐位为 0（|Δω| < 1e-12）",
        abs(ctr["dw"]) < 1e-12,
        "Δω=%.3e  Δvy=%.4f（杆照旧被推走，只是不转）" % (ctr["dw"], ctr["dvy"]))
    # B2 角动量恒等式：一次冲量 J 同时产生 Δv 与 Δω ⇒ I·Δω = m_A·(r × Δv)
    #   本夹具里 r 平行杆轴 (rAy=0)、Δv 沿法线 ⇒ r × Δv 的 z 分量 = r_x·Δv_y
    lhs = end["I"] * end["dw"]
    rhs = end["mA"] * end["rx"] * end["dvy"]
    rel = abs(lhs - rhs) / max(1e-12, abs(rhs))
    chk("B2 角动量恒等式 I·Δω == m_A·(r × Δv)（同一次冲量同时给平动与转动）", rel < 1e-9,
        "I·Δω=%.6f  m_A·r×Δv=%.6f  相对差 %.3e" % (lhs, rhs, rel))

    # B3 杆长翻倍、质量**固定**（显式 rmass=1）⇒ rr²/I 不变 ⇒ Kden 不变 ⇒ jimp 不变 ⇒ Δω 减半
    e2 = rod_hit(len=340, rmass=1, sOff=170)
    e1 = rod_hit(len=170, rmass=1, sOff=85)
    ratio = abs(e2["dw"]) / max(1e-12, abs(e1["dw"]))
    kd1 = 1.0 / e1["mA"] + 1.0 / 999 + (e1["rx"] ** 2) / e1["I"]
    kd2 = 1.0 / e2["mA"] + 1.0 / 999 + (e2["rx"] ** 2) / e2["I"]
    chk("B3 杆长翻倍（质量固定）⇒ |Δω| 恰好减半 ⇒ 钉住 I ∝ L²"
        "（推导：L=170 时 rr²/I=85²/2408.33=3.0，L=340 时 170²/9633.33 仍是 3.0 ⇒ Kden 不变）",
        abs(ratio - 0.5) < 0.01,
        "|Δω| %.4f → %.4f，比值 %.6f（应 0.5）；Kden %.6f → %.6f"
        % (abs(e1["dw"]), abs(e2["dw"]), ratio, kd1, kd2))

    # B4 撞入方质量进有效质量：Kden = 1/m_A + 1/m_B + rr²/I
    h1 = rod_hit(smass=1)
    h999 = rod_hit(smass=999)
    kdA = 1.0 / h1["mA"] + 1.0 / 1 + (h1["rx"] ** 2) / h1["I"]
    kdB = 1.0 / h999["mA"] + 1.0 / 999 + (h999["rx"] ** 2) / h999["I"]
    exp_r = kdB / kdA            # Δv = −(1+e)vn/Kden ⇒ 比值 = Kden(1)/Kden(999)
    got_r = abs(h1["dvy"]) / max(1e-12, abs(h999["dvy"]))
    chk("B4 撞入方质量进有效质量：|Δvy|(m_B=1)/|Δvy|(m_B=999) == Kden 比值（推导值，非实测抄写）",
        abs(got_r - exp_r) / exp_r < 0.02,
        "推导 %.6f（Kden %.6f / %.6f）实测 %.6f" % (exp_r, kdA, kdB, got_r))

    # B5 负载照：故障注入 rodMassOf→1e9（= R71⑧ 之前的「无惯性铁砧：999kg 砸上去一动不动」）
    pg.evaluate("()=>{window.__rmo=window.rodMassOf;window.__rmoC=0;"
                "window.rodMassOf=function(B){window.__rmoC++;return 1e9;};}")
    inj = rod_hit()
    nc = pg.evaluate("()=>window.__rmoC")
    pg.evaluate("()=>{window.rodMassOf=window.__rmo;}")
    chk("B5 负对照：注入 rodMassOf→1e9（无惯性铁砧）⇒ 杆一动不动、|Δω| 崩塌 ⇒ B1a 必须 FAIL",
        nc >= 1 and abs(inj["dw"]) < 1e-3 and abs(inj["dvy"]) < 1e-2,
        "注入生效 %d 次；|Δω|=%.3e（正常 %.4f）|Δvy|=%.3e（正常 %.4f）"
        % (nc, abs(inj["dw"]), abs(end["dw"]), abs(inj["dvy"]), abs(end["dvy"])))

    # ===================================================== 组 C：杆的双重身份（R73-G）
    print("组 C 杆的双重身份「搁板 / 杠杆」分界 = 铰接（R73-G；此前零覆盖）")

    # 测量包装的统一写法（坑②的修法）：
    #   · `c.n++` 放在 try 之外、任何可能抛异常的语句之前 —— 否则内层包装抛异常会让
    #     外层包装的计数行永远走不到（初版 C4 的「铰接帧 0/0」就是这么来的）。
    #   · 整个测量体包 try/catch，异常计数 `c.err` 暴露出来，绝不静默。
    #   · `bndPts(c.st)` 前显式判空（null 笔画曾让这里每帧抛一次）。
    PLANK = r"""()=>{
  clearAll(); GRAV=2600;
  var rod=makeRod(700,430,0,0);
  // 坑③：杆有重力（stepPhysics 3372 行 `B.vy += (B.grav!=null?B.grav:GRAV)*dt`）。
  // 用产品自带的每体重力覆盖把它吊在空中，才复刻出 R73-G 的「**悬空**杆」——
  // 否则杆自己落到地面，量到的 Δy 全是自由落体（初版实测 286px = 430 → groundY 720 附近）。
  rod.grav=0;
  // 笔画 100px（≥ BND_MIN_LEN=50，见坑①）；居中在杆的 x=700 上，落在杆的**中段**
  // ——正是「会被误判成支点」的那一段，也是 R73-G 两条机制要守的地方。
  var st=mkBoundary([[650,230],[750,230]],{shape:'poly',closed:false});
  window.__C={rod:rod,st:st,stOk:!!(st&&st.pts&&st.pts.length),
              y0:rod.y,th0:rod.th,stY0:(st?st.y:null),n:0,err:0,hingeFrames:0,
              ys:[],ths:[],stBot:-1e9,installed:false};
  var _sm=window.stepMatter;
  window.stepMatter=function(dt){
    _sm(dt);
    var c=window.__C; if(!c)return;
    c.n++;                                   // ← 计数在 try 之外、异常之前
    try{
      if(!c.rod||c.rod.dead)return;
      if(c.rod._hinge)c.hingeFrames++;
      c.ys.push(c.rod.y); c.ths.push(c.rod.th||0);
      if(c.st&&c.st.pts&&c.st.pts.length){
        var wp=bndPts(c.st);
        if(wp&&wp.length){
          var mx=-1e9; for(var i=0;i<wp.length;i++)if(wp[i][1]>mx)mx=wp[i][1];
          if(mx>c.stBot)c.stBot=mx;
        }
      }
    }catch(e){c.err++;}
  };
  window.__C.installed=true;
  // ★★R131-63c：给 `rodResolve` 装**恒驻计数器**（不是临时的）。
  //   R131-21 拍板后杆无 Matter 体 ⇒ `rodResolve` 第二行 `if(B.dead||!B.mb)return;` 恒早退。
  //   「恒早退」这件事必须被**观测到**（calls 多、body 为 0），否则 C2 只是「碰巧没触发」。
  //   实测基线（_diag_r192.py）：4 秒 956 次调用、进函数体 0 次。
  if(!window.__rrStat){
    window.__rrStat={calls:0,body:0};
    var _rr0=window.rodResolve;
    window.rodResolve=function(B){
      window.__rrStat.calls++;
      if(B&&!B.dead&&B.mb)window.__rrStat.body++;   // 只有真的越过第二行才算「进函数体」
      return _rr0.apply(this,arguments);
    };
  }
  return {ok:true,rodY0:rod.y,groundY:groundY,stOk:window.__C.stOk};
}"""

    LEVER = r"""()=>{
  clearAll(); GRAV=2600;
  var rod=makeRod(700,430,0,0);
  // 杠杆这一档**保留重力**：杆压在静态支点上才有持续的铰链接触（_hinge 才有机会为真）。
  // 支点顶面 y=431，杆中心 y=430、镜像板半厚 2 ⇒ 初始 1px 互穿，首个子步即成立接触。
  // 必须 Matter 级 isStatic：rodResolve 的支撑循环会 `if(!O2.mb.isStatic)continue;` 直接跳过
  // 动态对方（这正是 C5 注入的那一条）。
  var sup=mkBoundary([[662,431],[738,431],[738,486],[662,486]],{shape:'poly',closed:true});
  sup.fixed=true; Matter.Body.setStatic(sup.mb,true); Matter.Sleeping.set(sup.mb,false);
  // 重物从杆右端上方砸下来（W 体：只有 W-vs-杆才走 rodImpactFeedback 那条通道）
  var hm=mkBoundary([[750,250],[810,250],[810,310],[750,310]],{shape:'poly',closed:true});
  window.__L={rod:rod,sup:sup,hm:hm,y0:rod.y,th0:rod.th,n:0,err:0,hingeFrames:0,
              ths:[],ends:[],installed:false};
  var _sm=window.stepMatter;
  window.stepMatter=function(dt){
    _sm(dt);
    var c=window.__L; if(!c)return;
    c.n++;
    try{
      if(!c.rod||c.rod.dead)return;
      if(c.rod._hinge)c.hingeFrames++;
      c.ths.push(c.rod.th||0);
      var hl=(c.rod.len||170)/2,c2=Math.cos(c.rod.th||0),s2=Math.sin(c.rod.th||0);
      c.ends.push(c.rod.y+s2*hl);            // 右端 y（th 为正 = 右端向下）
    }catch(e){c.err++;}
  };
  window.__L.installed=true;
  return {ok:true,supOk:!!(sup&&sup.mb),hmOk:!!(hm&&hm.mb)};
}"""

    def read_c():
        return pg.evaluate("""()=>{var c=window.__C;
          return {n:c.n,err:c.err,hf:c.hingeFrames,y0:c.y0,th0:c.th0,stOk:c.stOk,
                  stY0:c.stY0,inst:c.installed,
                  yMin:Math.min.apply(null,c.ys),yMax:Math.max.apply(null,c.ys),
                  thMin:c.ths.length?Math.min.apply(null,c.ths):null,
                  thMax:c.ths.length?Math.max.apply(null,c.ths):null,
                  stBot:c.stBot,groundY:groundY,rodYlast:c.rod.y,
                  rodMb:(c.rod&&c.rod.mb)?'有':null,
                  rrCalls:(window.__rrStat?window.__rrStat.calls:0),
                  rrBody:(window.__rrStat?window.__rrStat.body:0)};}""")

    def run_plank(ms=4200):
        pg.evaluate("()=>{window.__C=null;clearAll();}")
        pg.wait_for_timeout(120)
        pg.evaluate(PLANK)
        pg.wait_for_timeout(ms)
        return read_c()

    def read_l():
        return pg.evaluate("""()=>{var c=window.__L;
          return {n:c.n,err:c.err,hf:c.hingeFrames,y0:c.y0,th0:c.th0,inst:c.installed,
                  thMin:c.ths.length?Math.min.apply(null,c.ths):null,
                  thMax:c.ths.length?Math.max.apply(null,c.ths):null,
                  endMin:c.ends.length?Math.min.apply(null,c.ends):null,
                  endMax:c.ends.length?Math.max.apply(null,c.ends):null,
                  rodY:c.rod.y,rodTh:c.rod.th,
                  rrCalls:(window.__rrStat?window.__rrStat.calls:0),
                  rrBody:(window.__rrStat?window.__rrStat.body:0)};}""")

    c1 = run_plank()
    dY = abs(c1["rodYlast"] - c1["y0"])
    dTh = (max(abs(c1["thMin"] - c1["th0"]), abs(c1["thMax"] - c1["th0"]))
           if c1["thMin"] is not None else float('inf'))
    # ★★★R131-63c 语义变更登记（用户拍板 R131-21）：**「物品搁在杆上」这条需求已被删除**
    #   产品 `rebuildRodMirror`（index.html:918-929）第一行就是 `removeMatterBody(B); return;`，
    #   注释逐字写着「R131-21（用户拍板：「杆没有碰撞箱，只是对物体起约束作用」）……
    #   物品不能再搁杆上（用户已拍板）」。后果：
    #     · 杆 `B.mb` 恒 null（没有 Matter 体）；
    #     · `rodResolve` 第二行 `if(B.dead||!B.mb)return;` ⇒ **恒早退**（实测 4 秒 956 次调用、
    #       进函数体 0 次，见 `_diag_r192.py`）；
    #     · 因此「搁板承重」「杠杆撬动」「_hinge 判定」这三条语义**在机制层已不存在**
    #       —— 不是坏了，是被拍板删掉了。
    #   所以原 C0/C3/C4/C5/C6 全部改写成**新语义的守卫**：
    #     C0 = 笔画**必须**从杆穿过落到地面（"物品不能搁杆上"的正向断言）；
    #     C3 = 原「笔画停在杆上」→ 改为「杆不能靠镜像板接住它」的**等价反向**断言；
    #     C4 = 原「杠杆撬得动」→ 改为**结构守卫**：杆不许再有 Matter 镜面板（加回来就红）。
    print("\n  ★R131-21 语义已变更（用户拍板）：物品不能搁杆上；杆无镜面板、无碰撞、无杠杆。")
    print("    原 C0/C3/C4 的旧语义判据按 §43.12 登记后改写，见 _probe_r80.py 头部说明。")
    chk("C0〔★R131-21 新语义〕笔画**穿不过去才怪**：杆无碰撞箱 ⇒ 笔画必须直接落到地面"
        "（旧语义是「停在杆上」；该需求已被用户拍板删除，此断言是新语义的正向形态）",
        c1["stOk"] and c1["inst"] and c1["err"] == 0 and c1["n"] > 150 and
        c1["stBot"] > c1["groundY"] - 20,
        "笔画 y %.1f → %.1f（地面 %.0f；杆心 %.1f——杆已无碰撞箱，笔画落到地面才对）"
        % (c1["stY0"], c1["stBot"], c1["groundY"], c1["y0"]))
    chk("C1 悬空杆**不被**落下来的笔画影响（杆无碰撞箱 ⇒ 笔画与杆完全无交互）"
        "（R73-G 修前实测 y 500→578.6、th 0→0.49）",
        c1["n"] > 150 and dY < 4.0 and dTh < 0.06,
        "杆 Δy=%.2fpx、Δθ=%.3f rad（%d 帧）" % (dY, dTh, c1["n"]))
    chk("C2 机制锁：`rodResolve` 在杆无镜面板时**恒早退**（证明机制确实退役、不是碰巧没触发）",
        c1["n"] > 150 and c1["rrCalls"] > 100 and c1["rrBody"] == 0,
        "rodResolve 被调 %d 次、进函数体 %d 次（应 >100 / == 0）"
        % (c1["rrCalls"], c1["rrBody"]))
    chk("C3〔★结构守卫〕杆**没有** Matter 镜面板（`B.mb` 恒 null）——"
        "加回来就红（R131-21 拍板的唯一真源在 `rebuildRodMirror` 首行）",
        c1["rodMb"] is None,
        "rod.mb=%s（None = 无板，符合 R131-21）" % c1["rodMb"])

    # --- C4 改写：结构性证明「杠杆通道已退役」，而不是断言它还能撬
    pg.evaluate("()=>{window.__L=null;clearAll();}")
    pg.wait_for_timeout(120)
    lv0 = pg.evaluate(LEVER)
    pg.wait_for_timeout(4200)
    lv = read_l()
    lTh = (max(abs(lv["thMin"] - lv["th0"]), abs(lv["thMax"] - lv["th0"]))
           if lv["thMin"] is not None else float('inf'))
    chk("C4〔★R131-21 新语义〕杠杆通道已退役：`_hinge` 恒 false、`rodResolve` 恒早退 ⇒ "
        "「重物撬转杆」不再是产品行为（旧判据要求 |Δθ|>0.15rad，该需求已被拍板删除）",
        lv["n"] > 150 and lv["hf"] == 0 and lv["rrBody"] == 0,
        "支点/重物建成 %s/%s；铰接帧 %d/%d；rodResolve 进函数体 %d 次（|Δθ|=%.4f rad 为观测）"
        % (lv0.get("supOk"), lv0.get("hmOk"), lv["hf"], lv["n"], lv["rrBody"], lTh))

    # --- C5 改写：最有力的负对照 = **整体撤销 R131-21**（把杆镜面碰撞体复活），看 C0 是否翻转。
    #     前两版变异都失败，教训逐条记下（都是「变异没生效 ⇒ 假红」，不是尺子问题）：
    #       ① 只写 `B.mb=...` 不 `Composite.add` ⇒ World 里看不到，笔画照落地面；
    #       ② 在 stepMatter 前置里建板 ⇒ 产品自己的 `rebuildRodMirror`（第 918 行首行
    #          `removeMatterBody(B); return;`）下一帧就把它删回去 —— 实测 1.5s 后 rodMb=False
    #          （`_tmp_r80dbg.py`）。
    #     ★正确做法：直接**替换 `rebuildRodMirror` 函数本身**（它是产品唯一的建板入口，
    #       6 个调用点全走它），替换体就是它自己那段仍然留在源码里的原逻辑（930-942 行）。
    #       这才是「撤销 R131-21 那一行 return」的精确变异。
    NC1 = r"""()=>{
  if(window.__revOn)return true;
  window.__revOn=true;
  window.rebuildRodMirror=function(B){
    if(!MW)return;
    var in0=(B.anc[0]?ROD_MIRROR_INSET:0),in1=(B.anc[1]?ROD_MIRROR_INSET:0);
    var ml=Math.max(8,(B.len||170)-in0-in1);
    var tht=B.th||0,ux=Math.cos(tht),uy=Math.sin(tht);
    var mx=B.x+ux*(in1-in0)/2,my=B.y+uy*(in1-in0)/2;
    B.mb=Matter.Bodies.rectangle(mx,my,ml,ROD_HH*2,
          {isStatic:true,friction:0.4,restitution:0,slop:0.02,
           collisionFilter:{group:ROD_HOST_CGROUP}});
    B.mb._rodRef=B;
    Matter.Body.setAngle(B.mb,tht);
    Matter.Composite.add(MW.wLayer,B.mb);
    B._mlen=B.len||170;
    B._manc=((B.anc[0]?1:0)|(B.anc[1]?2:0));
  };
  return true;}"""
    pg.evaluate("()=>{window.__RR0=window.rebuildRodMirror;}")
    pg.evaluate(NC1)
    a1 = run_plank()
    pg.evaluate("()=>{window.rebuildRodMirror=window.__RR0;window.__revOn=false;}")
    chk("C5〔★新语义负对照〕**整体撤销 R131-21**（替换 `rebuildRodMirror` 为它自己的原建板逻辑）"
        "⇒ 杆重新有碰撞箱、笔画被接住 ⇒ C0 必须 FAIL（替代已退役的「注入 rodResolve 支撑门」）",
        a1["stBot"] < a1["groundY"] - 100,
        "笔画最低点 y=%.1f（地面 %.0f；<%.0f = 被杆接住、C0 已破）"
        % (a1["stBot"], a1["groundY"], a1["groundY"] - 100))

    # --- C6 改写：新语义下真正还需要守的第二条 = 「杆自身的约束能力不能靠碰撞实现」
    a2 = pg.evaluate("""()=>{var n=0;for(var i=0;i<bodies.length;i++){
        var B=bodies[i];if(B.kind==='T'&&B.mb&&!B.mb.isStatic)n++;}return n;}""")
    chk("C6〔★新语义〕世界里的杆**一个动态 Matter 体都没有**（约束全靠 PBD，不靠碰撞）"
        "—— 这是 R131-21 拍板的直接可观测形态",
        a2 == 0, "动态杆体个数 = %d（应 0）" % a2)

    # ============================================================ 组 D：恒等式
    print("组 D 恒等式（渲染与物理的唯一真源）")
    d = pg.evaluate("""()=>{
      var r={BND_HH:BND_HH,BND_INK:BND_INK,PEN_HW:PEN_HW,BND_MIN_LEN:BND_MIN_LEN};
      clearAll();
      var b=mkBoundary([[400,300],[500,300],[500,400],[400,400]],{shape:'poly',closed:true});
      r.closedAir=(b.mb?b.mb.frictionAir:null);
      clearAll();
      // 开链：单段 200px **水平**笔画（th=0 ⇒ 切线方向就是 x 轴）。这样一条笔画把两个方向
      // 的语义**解耦**得干干净净，断言不用做任何旋转换算：
      //   · 切线方向（x）：盒长 = `s.hw*2 + ex0 + ex1`（index.html:7004）。首末段 ex0=ex1=0
      //     ⇒ 盒长 ≡ 段长 ⇒ x 范围**恰好等于两个端点**，端外一点不多（R71⑦ 的契约）。
      //     修前 ex0=ex1=PEN_HW ⇒ 盒长 +4.65 ⇒ 两端各外突 2.325px。
      //   · 法线方向（y）：盒高 = `s.hh*2` = 2·BND_INK ⇒ y 范围 = 中心 ± BND_INK。
      //     （初版把 BND_INK 当成沿切线的外延量、去和 x 比，`mkBoundary` 返回的却是
      //       [400.000,600.000] —— 一分不差，恰说明切线方向确实**零外延**。夹具缺陷，已改。）
      // pts 是**质心局部**坐标、mb.bounds 是**世界**坐标，断言必须加上质心 o.x/o.y 才同系。
      var o=mkBoundary([[400,320],[600,320]],{shape:'poly',closed:false});
      r.openOK=!!(o&&o.mb);
      if(r.openOK){
        r.openX0=o.x; r.openY0=o.y;
        r.openPtMinX=Math.min(o.pts[0][0],o.pts[o.pts.length-1][0]);
        r.openPtMaxX=Math.max(o.pts[0][0],o.pts[o.pts.length-1][0]);
        r.openPtMinY=Math.min(o.pts[0][1],o.pts[o.pts.length-1][1]);
        r.openPtMaxY=Math.max(o.pts[0][1],o.pts[o.pts.length-1][1]);
        r.openMbMinX=o.mb.bounds.min.x; r.openMbMaxX=o.mb.bounds.max.x;
        r.openMbMinY=o.mb.bounds.min.y; r.openMbMaxY=o.mb.bounds.max.y;
      }
      // 短笔画必须被拒（坑①的守卫：把 BND_MIN_LEN 这条契约本身也钉住）
      r.shortNull=(mkBoundary([[400,320],[440,320]],{shape:'poly',closed:false})===null);
      r.longOK=!!mkBoundary([[400,320],[470,320]],{shape:'poly',closed:false});
      return r;}""")
    chk("D1 BND_INK*2 ≡ BND_HH*1.55（屏幕上墨迹的半厚 = 线宽/2，渲染与物理同一真源）"
        "且 PEN_HW ≡ BND_INK",
        abs(d["BND_INK"] * 2 - d["BND_HH"] * 1.55) < 1e-12 and d["PEN_HW"] == d["BND_INK"],
        "BND_HH=%.4f BND_INK=%.4f  2*INK=%.4f  1.55*HH=%.4f  PEN_HW=%.4f"
        % (d["BND_HH"], d["BND_INK"], d["BND_INK"] * 2, d["BND_HH"] * 1.55, d["PEN_HW"]))
    chk("D2 出厂 frictionAir ≡ 0（R73-C 用户要求；Matter 默认 0.01，漏写就悄悄加阻力）",
        d["closedAir"] == 0, "新建闭链形 body.frictionAir=%s" % d["closedAir"])
    chk("D3 开链笔画首/末段**不外延**（R71⑦）：切线方向的盒长 ≡ 段长（端外零外延），"
        "法线方向 = 墨迹半厚 ±BND_INK；且短于 BND_MIN_LEN 的笔画被拒",
        d["openOK"] and
        # 切线方向：恰好停在两个端点（修前会各外突 PEN_HW=2.325）
        abs(d["openMbMinX"] - (d["openX0"] + d["openPtMinX"])) < 0.6 and
        abs(d["openMbMaxX"] - (d["openX0"] + d["openPtMaxX"])) < 0.6 and
        # 法线方向：就是墨迹半厚
        abs(d["openMbMinY"] - (d["openY0"] + d["openPtMinY"] - d["BND_INK"])) < 0.6 and
        abs(d["openMbMaxY"] - (d["openY0"] + d["openPtMaxY"] + d["BND_INK"])) < 0.6 and
        d["shortNull"] and d["longOK"],
        "质心 (%.1f,%.1f)，局部端点 x∈[%.1f,%.1f] y∈[%.1f,%.1f]；"
        "body 世界 x∈[%.3f,%.3f] y∈[%.3f,%.3f]（切线应 [%.3f,%.3f]、法线应 ±%.3f）；"
        "短笔画被拒=%s"
        % (d["openX0"], d["openY0"], d["openPtMinX"], d["openPtMaxX"],
           d["openPtMinY"], d["openPtMaxY"], d["openMbMinX"], d["openMbMaxX"],
           d["openMbMinY"], d["openMbMaxY"],
           d["openX0"] + d["openPtMinX"], d["openX0"] + d["openPtMaxX"], d["BND_INK"],
           d["shortNull"]))

    chk("D4 全程无 JS 异常", not errs, str(errs[:2]))
    br.close()

print("================================")
print("R80: pass=%d fail=%d" % (OK, len(FAILED)))
if FAILED:
    print("失败项：", FAILED)
print("R80_ALL_OK: %s" % (not FAILED))
