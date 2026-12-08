# -*- coding: utf-8 -*-
"""_gm_q_fxgate.py —— 量「碰撞特效（粒子 + 震屏）必须由**足够快的撞击**触发」（需求⑮）。

用户原话（2026-10-09）：
    「这个发射体即使在那些方块上面**平移**也会每隔 1 秒就爆发一次粒子（碰撞的那种粒子），
      屏幕也震动一次，所以现在修改一下，**只有发射体有一定速度撞在建筑物上，才会有这些
      碰撞效果**（速度为撞击使这些方块散架的速度的一半，或者你来定一个合适的速度）」。

## 判据挂哪个**产品级语义**（一句话一条）

  ① 「只有**有一定速度**撞在建筑物上，才会有这些碰撞效果」→ **效果次数 ≤ 合格命中数**，
     合格 = 该次命中的**相对速度** `rel ≥ EFFECT_VMIN`（= `V_SMASH × 0.5`）。
     这是一条**蕴含式**判据：`效果 fired ⇒ rel ≥ 门槛`。它是本支的**主判据 (F1)**，
     因为它对**两臂同时成立**（左端 0≤0、右端 1≤1），不需要额外假设。
  ② 「在方块上面**平移**（低速）时不该有特效」→ 低速臂 `fxN == 0`（F2），
     且该臂必须**真的发生了接触**（`命中数 ≥ 1`）——否则是夹具没碰到，**假绿**。
  ③ 「真撞上去仍要有特效」→ 高速臂 `fxN ≥ 1`（F3）。
     ②③ 合起来是标准的 **同一载荷 `0 → 非 0`** 骨架（中间只由**拉力**这一个旋钮切换）。
  ④ 「粒子与震屏**同生同灭**」→ `nParticle == nShake`（F4）。这是产品侧刻意的口径
     （两处共用同一个 `fxHit`）；只挂一处会得到"震了但没粒子"这种一眼假的组合。
  ⑤ ★★**用户 21:28 更正后的原话场景**：「**我前面指的是 m 和 M 这种**在那些物体上平移
     都会这样」⇒ 必须有一臂用**普通发射体**（不是 mv²/r）量「**跨过多块方块却不出效果**」
     → F5：C 臂（弹弓旁的 `m` 自由字符 + 一排方块地板）跨过 ≥ `--multi-c` 块、`rel` 全在
     门槛下 ⇒ 效果 **0** 次。

## 三臂的载荷与几何（各有各的理由，别混）

  | 臂 | 载荷 | 几何 | 量什么 |
  |---|---|---|---|
  | A | mv²/r 整颗体 | 单块 @ `sl.x+230`（**只一块**） | 慢速平移 ⇒ 0 效果 |
  | B | mv²/r 整颗体 | 同上（**同一座**） | 拉满 ⇒ ≥1 效果（`0→非0` 的右端） |
  | C | **弹弓旁的 m 自由字符** | **一排队方块地板** @ `cx=560, cols=8` | **跨 6 块 ⇒ 0 效果**（用户原话） |

  ★A/B 的塔**只能放一块**：首版放了 5 层 ⇒ 被慢速发射体推倒 ⇒ 方块自由落体砸到体上，
    `rel` 是**相对**速度 ⇒ 被抬到 **1044 px/s**（低速臂当场失去意义）。
  ★★C 的"地板"必须够长（`cols ≥ ~6`）：短了 `m` 会在**左壁**上被弹开（只 1 次接触）。
    铺成地板后 `m` 会落在方块顶上**滑行跨块**（实测 8 块地板 ⇒ 跨 6 块、199 次接触）。

## 仪器的两个坑（都踩过，都改了）

  1. **`impLog` 是环形缓冲（40 行）** —— `impact()` 里那句 `if(length>40)shift()` 会在
     命中一多时挤掉早期行。只看"末 40 行"会：① 把早先那次达标命中漏掉 ⇒
     `效果次数 ≤ 达标命中数` **假红**（实测 `maxRel=769` 却 `qual=0`）；
     ② **掩盖真相** —— C 臂在"只看末 40 行"时读数"只跨 1 块"，拼出整段后是**跨 6 块**。
     ⇒ 定版：`poll_log()` 在观察窗口内**每 120ms 轮询**并用「`prev` 的最长后缀 == `cur`
     的前缀」求重叠（**不能**用"找上一轮最后一行、取其后"：流水里大量**重复行**，
     那个定位法会把整段新行当旧行丢掉，实测 216 次命中只累积到 33 行）。
  2. **效果签名**：`burstParticles(_px,_py,12,0.9)` 与 `shake(…,0.28)` 在全文件**各自唯一**
     （已 grep 核实）⇒ 包装 `window.burstParticles` / `window.shake` 按签名计数，
     不会把别处的粒子（黑洞/爆开/碎块…）混进来。

## 为什么夹具要**自己造一座近塔 / 一条地板**

  · 出厂塔心在 `sl.x + TOWER_GAP = 1670`，而低速发射根本**够不到**（20° 出手时水平
    400px/s、重力 1170px/s²，飞 1500px 要落 5000px+）。
  · `__game.buildTower({cx,cols,rows})` 支持**指定塔心/列数/层数**（L16946 `var cx=opt.cx`）
    ⇒ A/B 在弹弓右侧造**一块**、C 在右侧造**一条 8 块的地板**。三臂都只换**拉力**或**载荷**。

## 实测（2026-10-09，产品 v7i-6）

  | 臂 | 拉力 | 命中 | 跨块 | `rel` 最大 | 效果 | 判定 |
  |---|---|---|---|---|---|---|
  | A | 32px | 51 | 1 | **434** | **0** | `F1-A`/`F2`/`F4-A` 绿 ✓ |
  | B | 132px(夹逼) | 4 | 4 | 1589 | **4** | `F3`/`F4-B` 绿 ✓ |
  | C | 32px | 214 | **6** | **488** | **0** | `F1-C`/`F5`/`F4-C` 绿 ✓ |

  **变异体**（把门退回 `firstContact`，单 hunk `_backups/_mutant_fxgate_f78a8ead.html`）
  ⇒ **`F1-A` / `F1-C` / `F2` / `F5` 四处红**、`FXGATE_BAD` ✓。
  ★其中 **`F5` 就是用户那条现象本身**：老代码下 `m` 跨过 6 块 ⇒ **爆 5 次效果**。

用法：
  D:/python3.12.1/python.exe _gm_q_fxgate.py --tag FXGATE
  D:/python3.12.1/python.exe _gm_q_fxgate.py --tag MUTFX --url file:///.../_mutant_*.html
"""
import argparse
import pathlib
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="FXGATE")
ap.add_argument("--url", default=None, help="可指向变异体/改前备份做负对照（必须报 FXGATE_BAD）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--tower-dx", type=float, default=230.0,
                help="近塔塔心相对弹弓的世界 x 偏移（230 ⇒ 低速接触发生在约 0.12s，尚在空中）")
ap.add_argument("--tower-cols", type=int, default=1)
ap.add_argument("--tower-rows", type=int, default=1,
                help="★只放**一块贴地**：多层的塔会被慢速发射体推倒 ⇒ 方块自由落体砸到体上，"
                     "把 **相对**速度 `rel` 抬到 1000+ px/s（实测 5 层时 max rel=1044），"
                     "低速臂当场失去意义。单块只会被**推着走**，不产生自由落体。")
ap.add_argument("--arm", default="all", choices=["all", "A", "B", "C"],
                help="A=低速(mv²/r) B=高速(mv²/r) C=**m 普通发射体**在方块上平移（用户原话场景）")
ap.add_argument("--dx-a", type=float, default=-30.0, help="低速臂：拉伸向量 x")
ap.add_argument("--dy-a", type=float, default=11.0, help="低速臂：拉伸向量 y（+y 向下）")
ap.add_argument("--dx-b", type=float, default=-130.0, help="高速臂：拉伸向量 x")
ap.add_argument("--dy-b", type=float, default=48.0, help="高速臂：拉伸向量 y")
ap.add_argument("--dx-c", type=float, default=-30.0, help="C 臂（m 平移）：拉伸向量 x")
ap.add_argument("--dy-c", type=float, default=11.0, help="C 臂（m 平移）：拉伸向量 y")
ap.add_argument("--cx-c", type=float, default=560.0,
                help="C 臂：**一排方块地板**的世界中心（标定见文件里 `--cols-c` 的注释）")
ap.add_argument("--cols-c", type=int, default=8,
                help="C 臂：一排几块。★★标定出来的值 8：少于 ~6 时 m 会在**左壁**上被弹开"
                     "（只 1 次接触、F5 判 INCONCLUSIVE）；铺成一条**地板**后 m 会落在"
                     "方块顶上**滑行**（实测 239 次接触、rel 恒 38、跨过 ≥2 块）—— "
                     "这才是用户原话「在那些物体上平移」的几何")
ap.add_argument("--rows-c", type=int, default=1, help="C 臂：几层（**只放一层**，理由同 A/B）")
ap.add_argument("--wait-a", type=int, default=3000, help="低速臂松手后观察窗口(ms)")
ap.add_argument("--wait-b", type=int, default=3000, help="高速臂松手后观察窗口(ms)")
ap.add_argument("--wait-c", type=int, default=3600, help="C 臂松手后观察窗口(ms)")
ap.add_argument("--multi-c", type=int, default=3, help="F5：C 臂至少要连跨几块")
ap.add_argument("--shot", default=None, help="存低速臂末态截图到 <路径>.png")
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()

CAM_JS = "()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode,x:g.CAM.x}:null;}"

GEOM_JS = """()=>{
  const g=window.__game; if(!g) return null;
  let B=null;
  for(let i=0;i<bodies.length;i++){const b=bodies[i];
    if(b&&!b.dead&&b._ammoMv2r&&b.orb){B=b;break;}}
  if(!B) return null;
  return {camx:g.CAM.x, camMode:g.CAM.mode, rx:g.sl.rx, ry:g.sl.ry, R:(B.orb.R||120),
          bx:B.x, by:B.y, hw:B.hw, hh:B.hh, vsmash:g.V_SMASH,
          loadWhole:!!g.sl.loadWhole, loadB:(g.sl.loadB===B)};}"""

# ★★第二十九批-fix（用户 2026-10-09 21:28 亲自更正）：现象在 **m / M** 这种**普通**发射体上
#   一样发生 —— 我第一版把原因写成"mv²/r 那个旋转的墨迹点扫到新块"是**错的**。
#   真正的根因是 `firstContact` 的**判重口径**：`_hitSet` 按**方块身份号**记，而方块是各自
#   独立的刚体 ⇒ **"跨过一块"就算一次"首触"** ⇒ 贴着方块滑行时每跨一块爆一次粒子+震屏，
#   节奏 = `块长 / 滑行速度` ≈ 1 秒。⇒ C 臂**必须用 m 这种普通发射体**，不是 mv²/r。
GEOM_M_JS = """()=>{
  const g=window.__game; if(!g) return null;
  let d=null, A=g.ammo||[];
  for(let i=0;i<A.length;i++){if(A[i]&&!A[i].dead&&A[i].ch==='m'){d=A[i];break;}}
  if(!d) return null;
  /* 自由字符的世界位 `gx/gy` 与屏幕位 `wx/wy` **两只都给**：抓取用屏幕位、
   *  越界/几何判断用世界位（两套账差 CAM.x，见 ⑯-b）。 */
  return {camx:g.CAM.x, camMode:g.CAM.mode, rx:g.sl.rx, ry:g.sl.ry, R:0,
          bx:(d.wx!=null?d.wx:0), by:(d.wy!=null?d.wy:0), isLetter:true,
          hw:d.w, hh:d.h, gx:d.gx, gy:d.gy, vsmash:g.V_SMASH,
          loadWhole:!!g.sl.loadWhole, loadL:(g.sl.load===d)};}"""

# ★★包装两个效果出口，**按签名**计数（签名在全文件唯一，已 grep 核实）。
FXINSTALL_JS = """()=>{
  if(window.__FXI)return 'already';
  if(typeof window.burstParticles!=='function'||typeof window.shake!=='function')
    return 'missing:'+(typeof window.burstParticles)+'/'+(typeof window.shake);
  const st=window.__FX={p:0,s:0,pAll:0,sAll:0,pg:[],sg:[]};
  const bp=window.burstParticles;
  window.burstParticles=function(x,y,n,sp){
    st.pAll++;
    /* 签名：产品 `impact()` 的粒子出口 = burstParticles(px,py,12,0.9) */
    if(n===12&&sp===0.9){st.p++; if(st.pg.length<60)st.pg.push([Math.round(x),Math.round(y)]);}
    return bp.apply(this,arguments);};
  const sh=window.shake;
  window.shake=function(a,d){
    st.sAll++;
    /* 签名：产品 `impact()` 的震屏出口 = shake(min(10,3+sp/400),0.28)。0.28 是它的专属时长。 */
    if(d===0.28){st.s++; if(st.sg.length<60)st.sg.push([+a.toFixed(2),d]);}
    return sh.apply(this,arguments);};
  window.__FXI=1; return 'ok';
}"""

# 造近塔 + 报告它的世界 AABB（只取 x<900 的那几块 = 近塔，出厂塔在 1670）
BUILD_JS = """(arg)=>{
  const g=window.__game;
  const made=g.buildTower({cx:arg.cx,cols:arg.cols,rows:arg.rows});
  const bs=[];
  for(let i=0;i<bodies.length;i++){const b=bodies[i];
    if(!b||b.dead||!b._tower||b.x>=900)continue;
    const hw=(b.hw||32),hh=(b.hh||32);
    bs.push({x:+b.x.toFixed(2),y:+b.y.toFixed(2),
             x0:+(b.x-hw).toFixed(2),x1:+(b.x+hw).toFixed(2),
             y0:+(b.y-hh).toFixed(2),y1:+(b.y+hh).toFixed(2)});}
  return {made:made, camx:g.CAM.x, near:bs, lbCx:(g.BOOT&&g.BOOT.lastBuild)?g.BOOT.lastBuild.cx:null};
}"""

# 重置：只动**探针自己的**计数器；产品侧只**取快照**（impacts/impLog.length），不写。
RESET_JS = """()=>{
  const g=window.__game, st=window.__FX;
  st.p=0; st.s=0; st.pAll=0; st.sAll=0; st.pg.length=0; st.sg.length=0;
  return {i0:g.stats.impacts, n0:(g.stats.impLog||[]).length};}"""

READ_JS = """(i0)=>{
  const g=window.__game, st=window.__FX, log=g.stats.impLog||[];
  const contacts=Math.max(0,(g.stats.impacts||0)-i0);
  const keep=Math.min(contacts, log.length);
  return {fx:{p:st.p,s:st.s,pAll:st.pAll,sAll:st.sAll,pg:st.pg,sg:st.sg},
          contacts:contacts, impacts:g.stats.impacts, maxRel:g.stats.maxRel,
          smashed:g.stats.smashed, maxPen:+(g.stats.maxPen||0).toFixed(2),
          vsmash:g.V_SMASH,
          tail:(keep?log.slice(log.length-keep):[])};}"""


def _rowkey(e):
    """一行命中流水的**可比较指纹**（`impLog` 里没有 id）。"""
    return (e.get("rel"), e.get("sm"), e.get("v0"), e.get("v1"), e.get("v1x"),
            e.get("bx"), e.get("by"), e.get("pen"))


def _new_rows(prev, cur):
    """`cur` 是 `prev` 之后又读到的窗口 ⇒ 返回 `cur` 里**真正新增**的那一段。

    用「`prev` 的最长**后缀** == `cur` 的**前缀**」求重叠长度：环形缓冲只会**整体平移**
    ⇒ 这个重叠就是重复的那一段，取**最长**的那个匹配。
    ★★为什么不能"找上一轮最后一行、取它之后的"：命中流水里**大量重复行**（贴着一个方块
      反复接触时 `rel/bx/by` 完全相同）⇒ 那个"最后一行"在窗口里出现多次，取最后一个
      会把**整段新行都当成旧行丢掉**（实测：210 次命中只累积到 33 行）。取最长前后缀
      匹配没有这个歧义。
    """
    if prev is None:
        return list(cur)
    K = [_rowkey(e) for e in prev]
    C = [_rowkey(e) for e in cur]
    best = 0
    for m in range(min(len(K), len(C)), 0, -1):
        if K[len(K) - m:] == C[:m]:
            best = m
            break
    return list(cur[best:])


def poll_log(pg, wait_ms, step=120):
    """在观察窗口内**轮询 `impLog` 并把整段流水累积起来**（纯读，不改产品）。

    ★★为什么必须这样：`stats.impLog` 是**环形缓冲** —— `impact()` 里那句
      `if(stats.impLog.length>40)stats.impLog.shift()` 会在命中一多时把**早期行挤掉**。
      只看"末 40 行"会把**早先那次达标命中**漏掉，于是判据 `效果次数 ≤ 达标命中数`
      会**假红**（实测：`--dx-c -48` 那组 `maxRel=769` 却 `qual=0`、F1-C 误报 FAIL）；
      更糟的是**它会掩盖真相** —— C 臂在"只看末 40 行"时读数"只跨过 1 块"，
      拼出整段后是**跨过 6 块**（用户原话场景其实完全复现了，是仪器把它藏起来了）。
    """
    rows = []
    prev = None
    t = 0
    lost = 0
    while t < wait_ms:
        pg.wait_for_timeout(step)
        t += step
        cur = pg.evaluate("()=>{const g=window.__game;"
                          "return (g&&g.stats&&g.stats.impLog)?g.stats.impLog:[];}")
        if not cur:
            continue
        added = _new_rows(prev, cur)
        if prev is not None and not added and len(cur) >= 40:
            lost += 1                      # 窗口被挤穿（新增行数 ≥ 40）⇒ 这一段丢了
        rows.extend(added)
        prev = list(cur)
    return rows, lost


def run_arm(pw, arm, out):
    """跑一臂；返回一个 dict（含 INCONCLUSIVE 标记）。

    ★两条**不同的载荷**：A/B 用 **mv²/r 整颗体**，C 用 **弹弓旁的 m 自由字符**
      （用户 21:28 更正：现象在 m / M 上一样发生 ⇒ C 臂才是他原话指向的那个场景）。
    """
    res = {"arm": arm, "inconclusive": None}
    letter = (arm == "C")
    if arm == "A":
        dx, dy, wait = A.dx_a, A.dy_a, A.wait_a
    elif arm == "B":
        dx, dy, wait = A.dx_b, A.dy_b, A.wait_b
    else:
        dx, dy, wait = A.dx_c, A.dy_c, A.wait_c
    GEOM = GEOM_M_JS if letter else GEOM_JS

    br = pw.chromium.launch()
    ctx = br.new_context(viewport={"width": A.vw, "height": A.vh}, device_scale_factor=1)
    ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
    ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))

    def done(tag, msg=None, shot=None):
        res["inconclusive"] = tag
        if msg:
            out("[%s] %s臂 INCONCLUSIVE：%s" % (A.tag, arm, msg))
        if shot and A.shot:
            pg.screenshot(path=shot)
        res["errors"] = errs[:2]
        br.close()
        return res

    pg.goto(URL)
    pg.wait_for_timeout(A.settle)
    if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
        pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
        pg.wait_for_timeout(420)
    t = 0
    while t < 15000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
        pg.wait_for_timeout(150)
        t += 150
    if (pg.evaluate(CAM_JS) or {}).get("m") != "play":
        return done("CAM", "开场视角没回到 play")

    fx = pg.evaluate(FXINSTALL_JS)
    if fx != "ok":
        return done("FXINSTALL", "效果计数器没装上（%s）" % fx)
    out("[%s] %s臂 效果计数器已装上（按签名计数：粒子 12/0.9 ｜ 震屏 0.28）" % (A.tag, arm))

    g0 = pg.evaluate(GEOM)
    if not g0:
        return done("GEOM", "找不到载荷（%s）" % ("弹弓旁的 m 自由字符" if letter else "mv²/r 弹药体"))

    # ---- 造近塔（自己算塔心）----
    #   A/B：单块 @ sl.x + tower_dx；C：**一排** @ cx_c（要让 m 能**连跨 ≥2 块**）
    if letter:
        cx = A.cx_c; cols = A.cols_c; rows = A.rows_c
    else:
        cx = g0["rx"] + A.tower_dx; cols = A.tower_cols; rows = A.tower_rows
    b0 = pg.evaluate(BUILD_JS, {"cx": cx, "cols": cols, "rows": rows})
    out("[%s] %s臂 近塔：cx=%.0f cols=%d rows=%d ⇒ 造出 %s 块 ｜ lastBuild.cx=%s"
        % (A.tag, arm, cx, cols, rows, b0.get("made"), b0.get("lbCx")))
    near = b0.get("near") or []
    if not near:
        return done("NOTOWER", "近塔一块都没造出来（cx=%.0f）" % cx)
    nx0 = min(b["x0"] for b in near); nx1 = max(b["x1"] for b in near)
    ny0 = min(b["y0"] for b in near); ny1 = max(b["y1"] for b in near)
    out("[%s] %s臂 近塔世界 AABB x=[%.1f,%.1f] y=[%.1f,%.1f]（%d 块）"
        % (A.tag, arm, nx0, nx1, ny0, ny1, len(near)))

    # ---- 挂上弹弓 ----
    #   整颗体：抓**可见圆心**（= 墨迹点，`by − R`）；自由字符：抓它的**渲染中心**（`wx/wy`）。
    g1 = pg.evaluate(GEOM)
    if letter:
        px, py = g1["bx"], g1["by"]
        out("[%s] %s臂 载荷 = 弹弓旁的 m 自由字符 ｜ 字符屏幕中心=(%.1f,%.1f)"
            % (A.tag, arm, px, py))
    else:
        px, py = g1["bx"] - g1["camx"], g1["by"] - g1["R"]
    SX, SY = g1["rx"] - g1["camx"], g1["ry"]
    out("[%s] %s臂 抓取点(屏幕)=(%.1f,%.1f) ｜ 锚点(屏幕)=(%.1f,%.1f) ｜ camx=%s"
        % (A.tag, arm, px, py, SX, SY, g1["camx"]))
    for nm, v in (("抓取点", (px, py)), ("锚点", (SX, SY)),
                  ("近塔", (nx0 - g1["camx"], nx1 - g1["camx"]))):
        if not (-20 <= v[0] <= A.vw + 20):
            return done("OFFSCREEN", "%s 的屏幕 x=%s 超出视口 [0,%d]（camx=%s，需要另配 tower-dx）"
                        % (nm, round(v[0], 1), A.vw, g1["camx"]))
    pg.mouse.move(px, py)
    pg.wait_for_timeout(60)
    pg.mouse.down()
    pg.wait_for_timeout(80)
    for i in range(1, 21):
        pg.mouse.move(px + (SX - px) * i / 20.0, py + (SY - py) * i / 20.0)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(300)
    def loaded(st):
        """挂载成立？★两条路径的字段**不同**（整颗体认 `sl.loadWhole/loadB`，
        自由字符认 `sl.load`）—— 用错一边会一直判"没挂上"。"""
        return bool(st.get("loadL")) if letter else bool(st["loadWhole"] and st["loadB"])

    st = pg.evaluate(GEOM)
    if not loaded(st):
        pg.mouse.move(SX, SY + 6)
        pg.wait_for_timeout(300)
        st = pg.evaluate(GEOM)
    if not loaded(st):
        pg.mouse.up()
        return done("NOTLOAD", "载荷没被弹弓挂上（%s）"
                    % ("loadL=%s" % st.get("loadL") if letter
                       else "loadWhole=%s loadB=%s" % (st["loadWhole"], st["loadB"])))
    out("[%s] %s臂 挂载成立（%s）"
        % (A.tag, arm, "loadL=True" if letter
           else "loadWhole=%s loadB=%s" % (st["loadWhole"], st["loadB"])))

    # ---- 拉开 → 松手 ----
    snap = pg.evaluate(RESET_JS)
    tx, ty = SX + dx, SY + dy
    pull = (dx * dx + dy * dy) ** 0.5
    out("[%s] %s臂 拉伸向量 (%.0f,%.0f) ⇒ pull=%.1f px（MAX_PULL=132 会夹逼；<16 会取消）"
        % (A.tag, arm, dx, dy, pull))
    for i in range(1, 14):
        pg.mouse.move(SX + (tx - SX) * i / 13.0, SY + (ty - SY) * i / 13.0)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(120)
    pg.mouse.up()

    # ★观察窗口内**轮询累积整段命中流水**（环形缓冲会丢早期行，见 `poll_log` 的注释）。
    rows, lost = poll_log(pg, wait)

    r = pg.evaluate(READ_JS, snap["i0"])
    res.update(r)
    res["tail"] = rows                     # ★覆盖 READ_JS 的末 40 行切片：这里是**整段**
    res["lost"] = lost
    res["near"] = {"x0": nx0, "x1": nx1, "y0": ny0, "y1": ny1, "n": len(near)}
    res["pull"] = pull
    res["errors"] = errs[:2]
    res["vmin"] = (r.get("vsmash") or 0) * 0.5

    log = r.get("tail") or []
    qual = [e for e in log if (e.get("rel") or 0) >= res["vmin"]]
    rels = [e.get("rel") for e in log]
    out("[%s] %s臂 视野内接触 %d 次（impacts %s→%s）｜ 效果：粒子 %d / 震屏 %d"
        % (A.tag, arm, len(log), snap["i0"], r.get("impacts"), r["fx"]["p"], r["fx"]["s"]))
    out("[%s] %s臂 全量效果调用 粒子 %d / 震屏 %d（含非撞击来源，供交叉参考）"
        % (A.tag, arm, r["fx"]["pAll"], r["fx"]["sAll"]))
    out("[%s] %s臂 逐条 rel = %s（门槛 EFFECT_VMIN = V_SMASH*0.5 = %.1f）"
        % (A.tag, arm, rels, res["vmin"]))
    out("[%s] %s臂 合格命中（rel≥门槛）%d 条 ｜ maxRel=%s ｜ smashed=%s ｜ maxPen=%s"
        % (A.tag, arm, len(qual), r.get("maxRel"), r.get("smashed"), r.get("maxPen")))
    out("[%s] %s臂 效果落点(屏幕) = %s" % (A.tag, arm, r["fx"]["pg"][:6]))
    if A.shot and arm == "A":
        pg.screenshot(path=A.shot)
        out("[%s] %s臂 末态截图 %s" % (A.tag, arm, A.shot))
    out("[%s] %s臂 errors = %s" % (A.tag, arm, res["errors"] if res["errors"] else "无"))
    br.close()
    return res


def main():
    lines = []
    FAIL = []
    INC = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_fxgate_%s.txt" % A.tag).write_text("\n".join(lines), encoding="utf-8")
        sys.exit(code)

    rA = rB = rC = None
    with sync_playwright() as pw:
        if A.arm in ("all", "A"):
            rA = run_arm(pw, "A", out)
        if A.arm in ("all", "B"):
            rB = run_arm(pw, "B", out)
        if A.arm in ("all", "C"):
            rC = run_arm(pw, "C", out)

    def check(tag, ok, msg):
        out("[%s]   %s %s : %s" % (A.tag, "OK  " if ok else "FAIL", tag, msg))
        if not ok:
            FAIL.append(tag)

    def inc(tag, msg):
        out("[%s]   %s INCONCLUSIVE : %s" % (A.tag, tag, msg))
        INC.append(tag)

    # ---------------- 判据 ----------------
    ARMS = [r for r in (rA, rB, rC) if r]
    vmin = None
    for r in ARMS:
        if r.get("vmin"):
            vmin = r["vmin"]
    out("[%s] 产品门槛回源：V_SMASH=%s ⇒ EFFECT_VMIN=V_SMASH*0.5=%.2f px/s（与产品同一条推导）"
        % (A.tag, (ARMS[0] if ARMS else {}).get("vsmash"), vmin or 0))

    # F1（主判据）：效果次数 ≤ 合格命中数 —— 对每一臂都成立
    for r in ARMS:
        if not r:
            continue
        arm = r["arm"]
        if r["inconclusive"]:
            inc("F1-" + arm, "该臂夹具未成立（%s）" % r["inconclusive"])
            continue
        log = r.get("tail") or []
        qual = [e for e in log if (e.get("rel") or 0) >= r["vmin"]]
        fxN = r["fx"]["p"]
        check("F1-" + arm, fxN <= len(qual),
              "效果次数 %d ≤ 合格命中数 %d（蕴含式：出效果 ⇒ rel ≥ %.1f）"
              % (fxN, len(qual), r["vmin"]))

    # F2：低速臂 fxN == 0 且**确实接触过** 且 rel 全在门槛下
    if rA and not rA["inconclusive"]:
        log = rA.get("tail") or []
        rels = [e.get("rel") or 0 for e in log]
        if not log:
            inc("F2", "低速臂一次都没碰到近塔（夹具没打中 ⇒ 无法判定）")
        elif max(rels) >= rA["vmin"]:
            inc("F2", "低速臂的接触速度 %s 已达到门槛 %.1f（夹具没能造出「低速接触」⇒ 无法判定）"
                % (max(rels), rA["vmin"]))
        else:
            check("F2", rA["fx"]["p"] == 0,
                  "低速平移：接触 %d 次（rel 最大 %s < 门槛 %.1f）而效果 = %d 次"
                  % (len(log), max(rels), rA["vmin"], rA["fx"]["p"]))
    else:
        inc("F2", "低速臂未跑或夹具未成立")

    # F3：高速臂 fxN ≥ 1 且有合格命中
    if rB and not rB["inconclusive"]:
        log = rB.get("tail") or []
        qual = [e for e in log if (e.get("rel") or 0) >= rB["vmin"]]
        if not qual:
            inc("F3", "高速臂没有一条命中达到门槛（rel 最大 %s；载荷没打到或没到速）"
                % (max([e.get("rel") or 0 for e in log]) if log else None))
        else:
            check("F3", rB["fx"]["p"] >= 1,
                  "高速撞击：合格命中 %d 条 ⇒ 效果 %d 次（≥1）" % (len(qual), rB["fx"]["p"]))
    else:
        inc("F3", "高速臂未跑或夹具未成立")

    # F5（★★用户 21:28 更正后的**原话场景**）：**m/M 这种普通发射体**在方块上平移
    #   ⇒ 应当**连跨多块**（≥ --multi-c）却**一次效果都不出**。
    #   ★为什么单独立一条：A 臂用的是 mv²/r —— 用户明确指出"我指的是 m 和 M"，
    #     所以"普通发射体滑过一排方块"必须有自己的判据，不能靠 A 臂代劳。
    if rC and not rC["inconclusive"]:
        log = rC.get("tail") or []
        rels = [e.get("rel") or 0 for e in log]
        # ★★"跨了几块"必须按**方块坐标去重**数，不能拿 `len(log)` 当块数：
        #   `impact()` 是**每子步**调一次（`stats.impacts` 因此远大于块数 —— 实测 239），
        #   而 `impLog[].bx/by` 记的是**被撞方块的质心** ⇒ 去重后才等于"跨过几块"。
        keys = set((e.get("bx"), e.get("by")) for e in log)
        out("[%s] F5 读数：接触 %d 次 ｜ **不同方块 %d 块** %s ｜ rel 最大 %s"
            % (A.tag, len(log), len(keys), sorted(keys)[:8], max(rels) if rels else None))
        if len(keys) < A.multi_c:
            inc("F5", "m 臂只跨过 %d 块（< %d）⇒ 量不到「连跨多块却不出效果」"
                % (len(keys), A.multi_c))
        elif max(rels) >= rC["vmin"]:
            inc("F5", "m 臂的接触速度 %s 已达到门槛 %.1f（夹具没造出低速平移 ⇒ 无法判定）"
                % (max(rels), rC["vmin"]))
        else:
            check("F5", rC["fx"]["p"] == 0,
                  "★**m 在方块上平移**：跨过 %d 块（rel 最大 %s < 门槛 %.1f）而效果 = %d 次"
                  % (len(keys), max(rels), rC["vmin"], rC["fx"]["p"]))
    else:
        inc("F5", "m 臂未跑或夹具未成立")

    # F4：粒子与震屏同生同灭
    for r in ARMS:
        if not r or r["inconclusive"]:
            continue
        check("F4-" + r["arm"], r["fx"]["p"] == r["fx"]["s"],
              "粒子 %d == 震屏 %d（两处共用同一个 fxHit，必须同生同灭）"
              % (r["fx"]["p"], r["fx"]["s"]))

    for r in ARMS:
        if r.get("errors"):
            out("[%s] 注意：%s臂 pageerror = %s" % (A.tag, r["arm"], r["errors"]))

    if INC:
        out("[%s] INCONCLUSIVE 项：%s" % (A.tag, INC))
    if FAIL:
        out("[%s] 未过项：%s" % (A.tag, FAIL))
    out("[%s] VERDICT: %s" % (A.tag, "FXGATE_OK" if not FAIL else "FXGATE_BAD"))
    finish(0)


main()
