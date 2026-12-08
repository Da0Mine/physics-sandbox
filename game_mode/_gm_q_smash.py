# -*- coding: utf-8 -*-
"""一次性诊断（第五批）：量「m/M 撞碎 vs 推动」的**两层手感**。

用户原话：「更改一下 m 和 M 撞击的效果，如果将物体撞碎，则只损失一部分能量，会继续往后飞，
并将物体破碎的阈值速度提高一些，确保一般弹弓撞击只能撞碎第一层物体，到了第二层往往只能推动一些」。

这个脚本回答三个问题（全部要**实测**，不靠推断）：
  ① 第 1 层（左列）到底碎没碎？入射相对速度 `rel` 是多少、离阈值 `V_SMASH` 多远？
  ② 穿过第 1 层后弹丸还剩多少速度（`v1`）？够不够碰第 2 层？
  ③ 第 2 层被撞时 `rel` 是否 **< V_SMASH**（⇒ 只被推动、不碎）？弹丸最远冲到哪？

数据来源：产品里 `stats.impLog` 的逐次命中流水（见 index.html 的 impact()）。
★与探针的关系：探针 E 段只看「碎了几块」这个**总数**，看不出"哪一层碎"。
  本脚本补的正是**分层**这一维 —— 所以它是 §十七 那类"尺子够不够细"的检查，
  而不是重复劳动。

用法：D:/python3.12.1/python.exe _gm_q_smash.py [--dx -130 --dy 48 --tag X --wait 2600]
"""
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import argparse
import pathlib

from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

ap = argparse.ArgumentParser()
ap.add_argument("--dx", type=float, default=-130.0, help="拉伸向量 x（探针默认 -130 = 满拉）")
ap.add_argument("--dy", type=float, default=48.0, help="拉伸向量 y（+y 向下；48 ⇒ 仰角 ≈20°）")
ap.add_argument("--tag", default="SMASH")
ap.add_argument("--wait", type=int, default=2600, help="松手后观察窗口（ms）")
# ★`--url`：与探针同一套用法 —— 让同一把尺子对着**已知坏样本**（变异体/备份）跑一次，
#   验证"它真的会红"。本轮的坏样本 = `_backups/index_20261007_mut-bounce.html`
#   （把"撞碎 ⇒ 穿透"这一支改回原先的"一律反弹"）。
ap.add_argument("--url", default=None, help="默认跑同目录 index.html；可指向备份/变异体")
# ★★第六批：**扫参数**用的覆盖口。`TUNE` 是 `__game` 暴露出来的**同一个对象**
#   （不是副本）⇒ 页内改它等于改产品当时的手感参数，产品文件本身一字不动。
#   这是 TUNE 注释里写明的用法（「手感可调、探针据此扫参数」），
#   目的是**先量响应面、再决定动哪个旋钮**，而不是拍脑袋调数字。
#   只对「发射前」生效（必须在 tryLaunch 之前改完）。
ap.add_argument("--knock", type=float, default=None, help="覆盖 TUNE.knock（撞击给方块的速度系数）")
ap.add_argument("--keep", type=float, default=None, help="覆盖 TUNE.smashKeep（撞碎后速度保留率）")
ap.add_argument("--smashk", type=float, default=None, help="覆盖 TUNE.smashK（破碎阈值倍率）")
ap.add_argument("--shock", type=float, default=None, help="覆盖 TUNE.shock（撞碎冲量前传比例）")
# ★★`--shot`：观察窗口结束时存一张截图。用途：子目标②是**手感**判据，
#   位移数字（+16px vs +33px vs +343px）`要配图才判得出"够不够明显"`。
ap.add_argument("--shot", default=None, help="存一张末态截图到该路径")
A = ap.parse_args()
if A.url:
    URL = A.url

# ★★落点必须是弹弓的**屏幕位**（世界 x=170 会被相机平移）—— 见 FORK.md §十七。
REST_JS = """()=>{const g=window.__game;
  return {restX:g.sl.rx-g.CAM.x, restY:g.sl.ry, W:innerWidth,
          V:Math.round(g.V_SMASH), V0:Math.round(Math.sqrt(2*2600*3*g.SQ)),
          TUNE:g.TUNE, MAXP:g.MAX_PULL, K:g.LAUNCH_K};}"""

CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode,x:Math.round(g.CAM.x)}:null;}"""

# 场上「可碎方块」的存活清单（用来判"哪一层还在"）
# ★`bodies` 是主程序顶层 `var` ⇒ **全局**，与探针同一口径（探针也是直接用 `bodies`）。
FRAG_JS = """()=>{
  const out=bodies.filter(b=>b&&!b.dead&&b._fragile)
                  .map(b=>Math.round(b.x)+","+Math.round(b.y));
  return {n:out.length, pts:out};}"""

# ============================================================================
# ★★第六批新增：**按列分组的位移量**（把「推不动后面的」变成可量判据）
# ----------------------------------------------------------------------------
# 为什么需要它：`FRAG_JS` 只给"松手前后各有哪些块、在哪"，两张位置清单一比
# 只能靠肉眼 —— 10 个 `"x,y"` 字符串里挑出「哪个是第二层的哪一块」是人眼在算，
# 不是尺子在量。子目标②要回答的是**一个数**：后面那一列被推了多远。
#
# 做法（**零侵入**）：`PROBE_SNAP_JS` 把 10 个方块对象的**引用**存进页内闭包
# `window.__pb`（`bodies` 是主程序顶层 var ⇒ 全局可见；`__probe*` 前缀在
# index.html 里 `grep` 计数为 **0** ⇒ 与产品零耦合）。
# 列号由**发射前**的 x 聚类得出（塔静止时两列相差 66px，`(min+max)/2` 就是塔心，
# 与 `buildTower` 的 `cx=sl.x+TOWER_GAP` 同源 —— 这里不依赖产品暴露塔心）。
# 读回时用 `bodies.indexOf(b)>=0` 判活：`stepSmash` → `annihBody` 走的是
# `bodies.splice`，被移除的块**对象还在**（引用有效）但已不在数组里。
# ⇒ 存活数、位移、每行明细都能逐块对上，不用给产品写任何字段
#   （纪律：**夹具绝不能替产品赋值**）。
PROBE_SNAP_JS = """()=>{
  const arr=bodies.filter(b=>b&&!b.dead&&b._fragile);
  if(!arr.length)return {n:0};
  const xs=[...new Set(arr.map(b=>Math.round(b.x)))].sort((a,b)=>a-b);
  const cx=(xs[0]+xs[xs.length-1])/2;
  window.__pb=arr.map(b=>({b:b,col:(b.x<cx)?0:1,x0:Math.round(b.x),y0:Math.round(b.y)}));
  return {n:arr.length,xs:xs,cx:Math.round(cx),
          /* ★把"身份"一并回给 Python：**数组下标即身份**（`__pb` 与这里同源同序）。
           *   不能靠 `_gid`：它是产品**懒惰发放**的，发射前塔块还没有。 */
          rows:window.__pb.map(r=>({col:r.col,x0:r.x0,y0:r.y0}))};}"""
PROBE_READ_JS = """()=>{
  const out=[];
  (window.__pb||[]).forEach(r=>{
    const b=r.b, alive=!!(b&&!b.dead&&bodies.indexOf(b)>=0);
    out.push({col:r.col,y0:r.y0,alive:alive,
              x:alive?Math.round(b.x):null,y:alive?Math.round(b.y):null});
  });
  return out;}"""


def _col_report(tag, pre, post):
    """把逐块读数折成「按列」的一组数 —— 子目标②的判据就在这张表里。
    返回 {列号: (存活, 总数, 前移均值, 前移最大, |Δx|均值, Δy均值)} 供最后打一行摘要。"""
    dig = {}
    if not pre or not post:
        print("[%s] 列位移：夹具没建成（__pb 为空）" % tag)
        return dig
    by_gid = {}
    for i, r in enumerate(post):
        by_gid[i] = r
    print("[%s] 塔心 x=%s；列分布 %s" % (tag, pre.get("cx"), pre.get("xs")))
    for c in (0, 1):
        idx = [i for i, r in enumerate(pre["rows"]) if r["col"] == c]
        # ★身份 = 数组下标（`__pb` 与 `pre["rows"]` 同源同序，`post` 也同序）
        #   ⇒ 存活块与它的发射前坐标是**一一配对**的，不会错位。
        pairs = [(i, by_gid[i]) for i in idx
                 if by_gid.get(i) and by_gid[i]["alive"]]
        n0, n1 = len(idx), len(pairs)
        if pairs:
            dxs = [r["x"] - pre["rows"][i]["x0"] for i, r in pairs]
            dys = [r["y"] - pre["rows"][i]["y0"] for i, r in pairs]
            mean_dx = sum(dxs) / len(dxs)
            max_dx = max(dxs)
            mean_abs = sum(abs(v) for v in dxs) / len(dxs)
            mean_dy = sum(dys) / len(dys)
            dig[c] = (n1, n0, mean_dx, max_dx, mean_abs, mean_dy)
            s = ("存活 %d/%d | 前移均值 %+.1fpx 最大 %+.1fpx  |Δx|均值 %.1f | Δy均值 %+.1f"
                 % (n1, n0, mean_dx, max_dx, mean_abs, mean_dy))
        else:
            dig[c] = (0, n0, None, None, None, None)
            s = "存活 0/%d（整列没了）" % n0
        name = "第1列(迎弹面)" if c == 0 else "第2列(背面)"
        print("[%s]   %s：%s" % (tag, name, s))
    # 逐行明细：按 y0 从下往上升序，两列并排，方便肉眼复核
    print("[%s]   逐块（y0 升序 = 底→顶）：" % tag)
    rows = sorted(range(len(pre["rows"])), key=lambda i: -pre["rows"][i]["y0"])
    for i in rows:
        r0 = pre["rows"][i]
        r1 = by_gid.get(i) or {}
        if r1.get("alive"):
            print("        col%d y0=%-4s  %s,%s → %s,%s   Δ(%+d,%+d)"
                  % (r0["col"], r0["y0"], r0["x0"], r0["y0"], r1["x"], r1["y"],
                     r1["x"] - r0["x0"], r1["y"] - r0["y0"]))
        else:
            print("        col%d y0=%-4s  %s,%s → ✗碎" % (r0["col"], r0["y0"], r0["x0"], r0["y0"]))
    return dig


def _digest_line(tag, dig, shockN):
    """一行摘要 = 扫参数时唯一要看的数（子目标②的判据）。★`shockN` 由调用方传入
    （它是产品侧 `stats` 的读数，不属于 `_col_report` 的产物）。"""
    if not dig or 1 not in dig:
        print("[%s] ★摘要：列位移不可用" % tag)
        return
    n1, n0, m, mx, ma, my = dig[1]
    c0 = dig.get(0, (0, 0, None))
    print("[%s] ★第二列(背面) 存活 %d/%d | 前移均值 %+.1f | 最大 %+.1f | Δy均值 %+.1f"
          "   ‖ 第一列(迎弹面) 存活 %d/%d 前移均值 %+.1f   ‖ shockN=%s"
          % (tag, n1, n0, m if m is not None else 0, mx if mx is not None else 0,
             my if my is not None else 0, c0[0], c0[1], c0[2] or 0, shockN))

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
    ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
    ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(1500)

    # ★★第十六批 ①（#62）：桌面档托盘从此**恒折起且点不开**（用户口径「折起+锁死，
    #   完全同手机版」）⇒ 原「点一次把手展开」这条兜底在正臂上必然空转。而本支要测的是
    #   **别的机制**，它需要一个符号上场 ⇒ 只把**纯表现层**的那个类摘掉（`#panel` 的折起
    #   就是这一条 CSS 规则，没有任何玩法代码读它），玩法状态一个都没动。托盘自身的行为
    #   由 `_gm_q_panel.py` 专管，那一支不许用这段。
    #   ★对上一代（没有这个类的备份臂）是**空操作** ⇒ 老校准臂继续有效。
    if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
        pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
        pg.wait_for_timeout(420)

    R = pg.evaluate(REST_JS)
    print("[%s] 屏宽 %d | V_SMASH=%d（原口径 %d，倍率 %.2f）"
          % (A.tag, R["W"], R["V"], R["V0"], R["TUNE"]["smashK"]))
    print("[%s] TUNE=%s  MAXP=%s K=%s" % (A.tag, R["TUNE"], R["MAXP"], R["K"]))

    # ★★第六批：扫参数覆盖（必须在 tryLaunch 之前；`sl.load` 还没建）
    ov = {}
    if A.knock is not None: ov["knock"] = A.knock
    if A.keep is not None: ov["smashKeep"] = A.keep
    if A.smashk is not None: ov["smashK"] = A.smashk
    if A.shock is not None: ov["shock"] = A.shock
    if ov:
        R2 = pg.evaluate("""(o)=>{const g=window.__game;
            for(const k in o){ if(!(k in g.TUNE)) return {bad:k}; g.TUNE[k]=o[k]; }
            return {TUNE:g.TUNE, V:Math.round(g.V_SMASH)};}""", ov)
        if R2.get("bad"):
            raise SystemExit("TUNE 里没有这个键：%s" % R2["bad"])
        print("[%s] ★覆盖后 TUNE=%s V_SMASH=%s" % (A.tag, R2["TUNE"], R2["V"]))

    # 等开场运镜走完（装填被 CAM.mode!=='play' 门控）
    t = 0
    while t < 15000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
        pg.wait_for_timeout(150)
        t += 150
    assert (pg.evaluate(CAM_JS) or {}).get("m") == "play", \
        "开场视角没回到 play：%s" % pg.evaluate(CAM_JS)

    # ★★屏幕锚点必须**等相机到位之后**读 —— 开场运镜期间 CAM.x 还在塔位，
    #   那时读到的是 -785（塔在屏中），落点会完全错开（第一次跑就踩了）。
    R = pg.evaluate(REST_JS)
    restX, restY = R["restX"], R["restY"]
    print("[%s] 弹弓屏幕位 x=%.0f y=%.0f（CAM.x=%s）"
          % (A.tag, restX, restY, (pg.evaluate(CAM_JS) or {}).get("x")))

    # 从面板拖一个 m 挂上弹弓
    PM = pg.evaluate("""()=>{const els=[...document.querySelectorAll('#panel .char')];
        const e=els.find(x=>x.textContent==='m')||els[0];
        const r=e.getBoundingClientRect();
        return {x:r.left+r.width/2,y:r.top+r.height/2};}""")
    pg.mouse.move(PM["x"], PM["y"])
    pg.mouse.down()
    for i in range(1, 17):
        pg.mouse.move(PM["x"] + (restX - PM["x"]) * i / 16, PM["y"] + (restY - PM["y"]) * i / 16)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(120)
    assert pg.evaluate("()=>!!window.__game.sl.load"), "m 没挂上弹弓（见 _gm_q_loadscreen.py）"

    f0 = pg.evaluate(FRAG_JS)
    print("[%s] 发射前：可碎块 %s 块 %s" % (A.tag, f0.get("n"), f0.get("pts")))
    # ★★第六批：在**发射前**把 10 个方块对象的引用存进页内闭包 —— 列号由此刻的 x 定，
    #   "身份"用数组下标（`__pb` 与返回的 `rows` 同源同序）。
    snap = pg.evaluate(PROBE_SNAP_JS)
    pre = {"cx": snap.get("cx"), "xs": snap.get("xs"), "rows": snap.get("rows") or []}
    print("[%s] 列快照：%d 块 / 列 x = %s / 塔心 %s"
          % (A.tag, snap.get("n", 0), snap.get("xs"), snap.get("cx")))

    # 按 (dx,dy) 拉开 → 松手
    px, py = restX + A.dx, restY + A.dy
    for i in range(1, 14):
        pg.mouse.move(restX + (px - restX) * i / 13, restY + (py - restY) * i / 13)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(80)
    pg.mouse.up()

    # 观察窗口内每 50ms 轮询一次（只为"等它飞完"；最右 x 走产品侧真值，见下）
    t = 0
    while t < A.wait:
        pg.wait_for_timeout(50)
        t += 50

    f1 = pg.evaluate(FRAG_JS)
    st = pg.evaluate("""()=>{const g=window.__game;return {smashed:g.stats.smashed,
        impacts:g.stats.impacts,maxRel:Math.round(g.stats.maxRel),shockN:g.stats.shockN||0,
        shotMaxX:Math.round(g.stats.shotMaxX),log:g.stats.impLog};}""")
    # ★★最右 x 取产品逐帧真值 `stats.shotMaxX`，**不用浏览器轮询** ——
    #   轮询 50ms 一次，弹丸 1146px/s ⇒ 每次间隔走 57px，只会取到随机相位（漏峰值）。
    maxx = st["shotMaxX"] if st["shotMaxX"] > -1e8 else None

    print("[%s] 松手后：可碎块 %s 块（%s）" % (A.tag, f1.get("n"), f1.get("pts")))
    print("[%s] 弹丸最远 x = %s（塔区间 1605~1735 ⇒ %s）"
          % (A.tag, "None" if maxx is None else "%.0f" % maxx,
             "穿出去了" if (maxx or 0) > 1735 else "没穿出去"))
    print("[%s] smashed=%s impacts=%s maxRel=%s shockN=%s"
          % (A.tag, st["smashed"], st["impacts"], st["maxRel"], st.get("shockN")))
    print("[%s] 命中流水（rel=相对速度 sm=碎 v0=入射 v1=响应后 v1x=响应后横向速度 "
          "（★>0 = 继续往后飞）vn=法向 bx,by=命中块 pen=穿透px）：" % A.tag)
    for e in st["log"]:
        arrow = "→ 继续往后飞" if e["v1x"] > 0 else ("← 被弹回" if e["v1x"] < 0 else "· 停住")
        print("      rel=%-5s sm=%d  v0=%-5s v1=%-5s v1x=%-6s %s  vn=%-6s @(%s,%s) pen=%s"
              % (e["rel"], e["sm"], e["v0"], e["v1"], e["v1x"], arrow,
                 e["vn"], e["bx"], e["by"], e["pen"]))

    lost = f0.get("n", 0) - f1.get("n", 0)
    print("[%s] ⇒ 本轮碎了 %s 块（场上 %s → %s）" % (A.tag, lost, f0.get("n"), f1.get("n")))
    # ★★第六批：子目标②（「打碎第一个物体后推不动后面的」）的**判据读数**
    post = pg.evaluate(PROBE_READ_JS)
    _digest_line(A.tag, _col_report(A.tag, pre, post), st.get("shockN"))
    print("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
    if A.shot:
        # ★★切到产品自带的**建筑视图**（`CAM.mode='towerhold'`）再拍。
        #   第一版直接写 `g.CAM.x=g.camTowerTarget()` ⇒ 拍到的只有草地和弹弓：
        #   `case 'play': CAM.target=slingT;`（index.html 20805）**每帧**把 target
        #   拉回弹弓位，我们写的 CAM.x 下一帧就被平滑覆盖掉了 —— 400ms 后已经
        #   回到弹弓（`k` 是一阶收敛，几百毫秒就到位）。
        #   `towerhold` 才是产品自己的"停在塔位"状态：该分支只写 `CAM.target=towerT`，
        #   相机平滑到位后**不会自己走** ⇒ 截图稳定、且取景口径与产品一致。
        # ★注意 `towerCenterX()` 是**存活可碎块的 x 均值**（20730）⇒ 残局不同则取景
        #   中心略不同（BASE/FINAL 只差 ~9px，不影响对照）。
        pg.evaluate("""()=>{const g=window.__game;
            if(g&&g.CAM)g.CAM.mode='towerhold';}""")
        pg.wait_for_timeout(1500)
        cs = pg.evaluate(CAM_JS) or {}
        pg.screenshot(path=A.shot)
        print("[%s] 截图已存 %s（CAM.x=%s mode=%s）" % (A.tag, A.shot, cs.get("x"), cs.get("m")))
    br.close()
