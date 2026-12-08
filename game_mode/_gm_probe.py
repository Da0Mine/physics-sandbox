# -*- coding: utf-8 -*-
"""小游戏模式（game_mode 分叉）端到端自测；建筑布局与这一枪的瞄准都可从命令行给。

用法：D:/python3.12.1/python.exe _gm_probe.py [--cols 2 --rows 5 --gap 2 --cx 0.62] [--dx -150 --dy 0]
产物（同目录）：_gm_1_init.png / _gm_2_loaded.png / _gm_3_flight.png / _gm_4_after.png

判据（全部用**产品报出的真值**，不猜）：
  A 载入无 pageerror，window.__game 存在
  B 建筑 = cols×rows 个 _fragile 方形；弹弓几何在地面左侧、叉口高于地面
  C 真实鼠标把面板 m 拖进弹弓 ⇒ sl.load 命中（load≠null），且符号被放大到 SYM_FONT
    ★★落点必须换算成**屏幕坐标**（`sl.x − CAM.x`）—— 弹弓在 play 态画在屏幕中部，
      鼠标事件用的是屏幕系，而 `sl.x` 是世界系。两者混用会产生"全绿但用户拖不动"的假绿。
  D 拉开后松手 ⇒ 出现 1 颗弹丸，初速方向与拉伸方向相反、大小 ≈ pull×LAUNCH_K
  E 命中建筑 ⇒ 方块被推动（位置变化），随后有方块越过 V_SMASH 散架（可碎体数量下降）

★踩过的坑：Playwright 的 Chromium 让 `navigator.maxTouchPoints>0` ⇒ `uiTouch()` 判为触屏
  ⇒ body 挂 `touch-ui touch-panel-folded` ⇒ 面板被 CSS `translateY(-110%)` 折到屏外，
  鼠标点不到面板字符（C/D/E 全假红）。所以本探针①先用 init script 把 UI 模式钉成 desktop；
  ②若仍被折叠，就**真实点一次右上角把手**（这条路径本身也顺带被验了）。
"""
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import sys, json, argparse
from playwright.sync_api import sync_playwright

URL = ("file:///D:/Workbuddy%20%E5%B7%A5%E4%BD%9C%E6%96%87%E4%BB%B6/"
       "2026-09-03-15-20-58/game_mode/index.html")
VW, VH = 1400, 900

ap = argparse.ArgumentParser()
ap.add_argument("--cols", type=int, default=None)
ap.add_argument("--rows", type=int, default=None)
ap.add_argument("--gap", type=int, default=None)
ap.add_argument("--cx", type=float, default=None)          # W 的比例
ap.add_argument("--dx", type=float, default=-130.0)        # 拉伸向量（松手前指针相对叉口的偏移）
ap.add_argument("--dy", type=float, default=60.0)          # ★仰角 ≈24.8°（2026-10-09 需求⑲ 标定；v7i-18 复核后**保留**）
# ★★★v7i-18（2026-10-28）**E/G 沉默红的定性 + 参数保持不动**（与 `_gm_q_meteor` 同族病根）：
#   E（撞碎）/G（碎片）从 **v7i9 起沉默红了 19 轮**（v7i9~18 全部 `frag 10→10`、`shards made=0`），
#   被笼统的 `GM_ALL_OK: False` 与 METEOR 的红一起掩盖。根因同 meteor 尺子：`--dx/-130` 是
#   `LAUNCH_K=12.86` 时代的拉距，v7i-10 K 减半后同拉距初速 1782→890 ⇒ m 弹丸到塔只剩推力。
#   ★**不是产品回归**：同产品满拉工况下 mv²/r 一撞即碎（`_gm_q_meteor` 实测 3/3 碎、km=[3,3,3]）。
#   ★**为什么本轮不把本臂也改满拉**（实测过才回滚）：
#     · m 是**自由字符**（碰撞半径 ~20px），mv²/r 是半径 120 的轨道弹 ⇒ 同方向满拉
#       (dx,dy)=(-376,123) 下 m 弹丸**从塔底/塔顶擦飞**（实测 dy=123/150/180/210 四组全部
#       `hitPt=None`，连 maxPen 都没有）—— meteor 的满拉口径**不能照抄**；
#     · 满拉还把 J（跟随居中）的采样窗从 23 帧毁到 **7 帧**（弹丸 2546px/s 快速越过 towerT
#       钳制的镜头 ⇒ follow 段缩短 ⇒ 极差 304px 假红）。
#   ⇒ E/G 的重标定需要**先在产品里量 m 弹丸满拉的真实轨迹**（逐帧 x/y、命中塔身哪一层），
#     再定"既要命中塔中上部、又不毁 J 窗口"的 (dx,dy) —— **下一批的活**，本批如实留红。
#   ⚠下面 dy=60 的旧标定史（MAX_PULL=132 时代）保留为证据；其警示"再动 LAUNCH_K 必须重跑本臂"
#     正是 v7i-9/10 漏掉的事。
# ★★★为什么从 48 改成 60（**v7i-18 起已过时**：那套 dy=60/132 夹持的标定史，保留为证据；
#   现行口径见上面 v7i-18 满拉注释）：需求⑲ 给弹弓加了**绷紧极限**（`sl.pull` 夹在 `MAX_PULL=132`），
#   而本臂的松手点原本是 `hypot(130,48)=138.6` ⇒ 现在被夹到 132 ⇒ **发射速度从 1782 掉到 1697
#   （-4.8%）** ⇒ 弹道整体下移，弹丸变成"先削塔顶、减速后再撞第二层" ⇒ 第二次接触时
#   `v≈366`、`nsub=1`，而 `impact()` **不做位置修正**（既有设计：靠保速打折让它下一帧自己出去）
#   ⇒ 同一块方块被连续接触 ⇒ `stats.maxPen` 累积到 **34px**（旧规格同参数只要 3.4px）。
#   ★这是**夹具工况随规格偏移**，不是产品回归：旧备份在**对齐后的同速度**下也是 3.4px。
#   ★新工作点（实测）：`--dy 60` ⇒ 第一次接触 `v=1146` ⇒ 一撞即碎、随后飞走 ⇒ `maxPen=3.8`。
#   ⚠该臂对撞点高度**极其敏感**（`--dy 52` 绿 / `56` 红 / `60` 绿 —— 差 4px 就可能从"掠过"
#     变成"碎上层后撞下层"）。改发射速度/时序（如再动 `LAUNCH_K`、`MAX_PULL`）必须重跑本臂。
#   ★旧参数 (-130,92) 仰角 35°、旧初速 1267 ⇒ 命中法向速度恰好 999.0，**差 0.2 卡在门限下**
#     （smashed=0 的那种"时碎时不碎"）。
ap.add_argument("--tag", default="")
# ★`--url`：让同一把尺子能对着**已知坏样本**（如 `_backups/` 里的修前版本）跑一次，
#   验证"判据真的能红" —— 否则判据可能恒绿（L044：该红的没红 ⇒ 立变异体/重造判据）。
ap.add_argument("--url", default=None, help="默认跑同目录 index.html；可指向备份/变异体")
A = ap.parse_args()
if A.url:
    URL = A.url

PROBE = """()=>{
  const g=window.__game; if(!g) return {noGame:true};
  const fr=bodies.filter(b=>b._fragile&&!b.dead);
  return {
    nBody: bodies.length, nFrag: fr.length,
    fragX: fr.map(b=>Math.round(b.x)), fragY: fr.map(b=>Math.round(b.y)),
    fragPk: fr.map(b=>Math.round(b._pk||0)),
    fragV: fr.map(b=>Math.round(Math.hypot(b._pvvx||0,b._pvvy||0))),
    /* ★产品自报的**真实命中点**（`impact()` 里 `B._hitPx=P.gx` 那两行）。用它替代
     *   "在采样网格上插值找穿越点" —— 后者会随 60ms 采样间隔漏掉（这一枪实际打在塔
     *   **左面** x≈1605 就反弹了，永远不会跨过塔心 1670，于是插值法恒报"没跨过"）。 */
    fragHit: fr.map(b=>(b._hitPx==null)?null:[Math.round(b._hitPx),Math.round(b._hitPy)]),
    /* 方块间摩擦的真值（用户：「下面运动时带动不了上面的」）—— 直接观测写进去没有，
     * 不被 applyWFrict 抹回 0.08。 */
    fragFrict: fr.map(b=>(b.mb&&b.mb.friction!=null)?+b.mb.friction.toFixed(3):null),
    slX: Math.round(g.sl.x), restY: Math.round(g.sl.restY), base: Math.round(g.sl.base),
    groundY: Math.round(groundY), W: W, H: H,
    loaded: !!g.sl.load,
    loadKind: g.loadKind(),
    loadFont: (g.sl.load&&g.sl.load._bigFont)||0,
    loadW: (g.sl.load&&g.sl.load.w)||0,
    pull: Math.round(g.sl.pull), pdx: Math.round(g.sl.pdx), pdy: Math.round(g.sl.pdy),
    shots: g.shots.length,
    shot: g.shots.map(p=>({x:Math.round(p.gx),y:Math.round(p.gy),
                           vx:Math.round(p.gvx),vy:Math.round(p.gvy),
                           f:(p.el&&p.el.style.fontSize)||'',
                           /* ★★第四批教训：`x` 是**世界坐标**，产品自报"居中"也是按它算的
                            *   （`gx−CAM.x`）—— 但 DOM 字符不受 canvas 变换影响，
                            *   两者会**各说各话**：自报 700（居中）、像素里却在 912。
                            *   这里补一个 `sx/sy` = **元素真实渲染位置**（getBoundingClientRect），
                            *   它才是用户眼睛看到的那一个数。J 段的判据必须用它。 */
                           sx: p.el? (()=>{const q=p.el.getBoundingClientRect();
                                           return +(q.left+q.width/2).toFixed(1);})() : null,
                           sy: p.el? (()=>{const q=p.el.getBoundingClientRect();
                                           return +(q.top+q.height/2).toFixed(1);})() : null})),
    last: g.stats.lastLaunch ? {vx:Math.round(g.stats.lastLaunch.vx),
                                vy:Math.round(g.stats.lastLaunch.vy),
                                pull:Math.round(g.stats.lastLaunch.pull),
                                font:g.stats.lastLaunch.font,
                                ch:g.stats.lastLaunch.ch} : null,
    peak: Math.round(g.stats.peakEver), maxPk: Math.round(g.stats.maxPk),
    impacts: g.stats.impacts||0, maxRel: Math.round(g.stats.maxRel||0),
    /* 产品自报的命中点（`impact()` 写的，比方块身上的 `_hitPx` 活得久） */
    hitPt: (g.stats.hitX==null)?null:[Math.round(g.stats.hitX),Math.round(g.stats.hitY)],
    hitRel: Math.round(g.stats.hitRel||0),
    shotGone: g.stats.shotGone||0,
    smashed: g.stats.smashed, lastHit: Math.round(g.stats.lastHit||0),
    /* 散架碎块：shardsMade 是**单调累计量**（碎块只活 ~1s，读存活数会抽相位）；
     * shardsLive 用来查「有没有清干净」（只增不减 = 泄漏）。 */
    shardsMade: g.stats.shardsMade||0, lastShards: g.stats.lastShards||0,
    shardsLive: g.shards.length,
    hook: g.hookInfo(),
    /* 视角系统（§6b）。★`mode` 是本探针的**操作前提**：`tickLoad` 已按镜头门控
     * （intro/hold/back/follow/peek/home 阶段一律拒绝装填），所以下面每次拖拽之前
     * 都必须先看到 `mode==='play'`。
     * ★第四批：play 态机位不再是 0，而是 `camSlingTarget()=sl.x−W/2`（弹弓居中），
     *   所以 `slingT` 必须一起读出来 —— 判据按它比，不写死数字。 */
    cam: g.CAM?{mode:g.CAM.mode,x:Math.round(g.CAM.x),
                target:Math.round(g.CAM.target),
                towerT:Math.round(g.camTowerTarget()),
                slingT:Math.round(g.camSlingTarget()),
                towerCx:Math.round(g.towerCenterX()),
                gap:g.TOWER_GAP}:null,
    /* 两侧箭头按钮的**可见性**与**屏幕矩形**（第四批 §8b）。 */
    nav: (g.navInfo?g.navInfo():null),
    /* ★"穿模了多少"的物理真值（`shotVsBox` 的 pen，接触瞬间的最大值）。
     *   ★诊断：`maxPenAt` = **产生这个最大值的那一次接触的上下文**（子步序号/应有子步/本帧 dt/速率/命中点） */
    maxPen: +(g.stats.maxPen||0).toFixed(1),
    maxPenAt: g.stats.maxPenAt||null,
    V: Math.round(g.V_SMASH), SQ: g.SQ, SYM: g.SYM_FONT, K: g.LAUNCH_K,
    MAXP: g.MAX_PULL, rows:g.PY_ROWS, cols:g.PY_COLS,
    /* 场上（非面板）的 m/M —— 用来复现「先落到画布上、再拖到弹弓」这条体路径。
     * ★★第十批 ③ 起必须排除**初始弹药**（`_ammo`；弹弓旁那 3 个 m + 1 个 M）：
     *   本字段在 F 段是**前提判据**（"我丢下的那个 m 在不在场上"）、在 N 段是**增量判据**
     *   （"点视角按钮有没有顺手落个字符"）。初始弹药是**恒在**的 ⇒ 不排除的话 F 段的
     *   `if not live` 永远不成立（丢了也看不出来）、N 段的分母永远多 4 ⇒ 两处都可能假绿。
     *   旧备份没有 `_ammo` 字段 ⇒ `!undefined === true`，**同一把尺子两代都能用**。 */
    freeM: (typeof ALL!=='undefined'?ALL:[])
             .filter(d=>!d.dead&&!d._ammo&&(d.ch==='m'||d.ch==='M')&&d.state!=='dock')
             .map(d=>{const r=d.el.getBoundingClientRect();
                      return {state:d.state, hasBody:!!d.body,
                              cx:r.left+r.width/2, cy:r.top+r.height/2};})
  };
}"""


MP = []          # ★诊断：`maxPen` **变化时**记一条 (maxPen, nFrag, shots) —— 定位是哪一臂顶上去的


def probe(pg):
    r = pg.evaluate(PROBE)
    try:
        cur = (r.get("maxPen"), r.get("nFrag"), r.get("shots"))
        if not MP or MP[-1][0] != cur[0]:
            MP.append(cur)
    except Exception:
        pass
    return r


# ---- 视角状态（轻量版，H 段每 150ms 采一次；PROBE 太重不适合高频调） ----
CAMJS = """()=>{
  const g=window.__game;
  if(!g||!g.CAM) return null;
  return {m:g.CAM.mode, x:Math.round(g.CAM.x), t:Math.round(g.CAM.target),
          towerT:Math.round(g.camTowerTarget()), slingT:Math.round(g.camSlingTarget()),
          towerCx:Math.round(g.towerCenterX()),
          gap:g.TOWER_GAP, W:Math.round(W)};
}"""


def cam_of(pg):
    return pg.evaluate(CAMJS)


def wait_play(pg, tag="", timeout_ms=15000, trace=None):
    """等到镜头回到游玩位（CAM.mode==='play'）再操作。

    ★为什么必须有这一步：`tickLoad` 开头就是 `if(CAM.mode!=='play'){…return;}` ——
      开场「移去建筑 → 停留 → 移回弹弓」三段动画期间，装填是被**有意**拒绝的。
      探针若像以前那样 goto 完就拖 m，会得到 `loaded=False` 而全部判 FALSE；
      那是「测试时机错」，不是产品错 —— 正是《尺子不准 ≠ 产品有缺陷》那一条。
    """
    t = 0
    while t < timeout_ms:
        s = cam_of(pg)
        if s and s["m"] == "play":
            if trace is not None:
                trace.append(s)
            return True
        pg.wait_for_timeout(150)
        t += 150
    s = cam_of(pg)
    if trace is not None and s:
        trace.append(s)
    print("[%s] ⚠ 等镜头回到 play 超时（最后 mode=%s x=%s）"
          % (tag, (s or {}).get("m"), (s or {}).get("x")))
    return False


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": VW, "height": VH})
    # ① 把 UI 模式钉成 desktop（file:// 下 localStorage 可能不可用 ⇒ 后面还有兜底）
    ctx.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop');window.__gmSkipTitle=true;}catch(e){}")
    ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    pg.goto(URL, wait_until="load", timeout=60000)
    pg.wait_for_timeout(250)          # 只等脚本跑起来；剩下的时间交给 H 段的真采样

    # ---- H：开场视角动画（用户原话：「开始视角先移到建筑物…然后再移回弹弓进入游戏模式」）----
    # 判据不是"有个函数叫 stepCam"，而是**镜头真的走完了 intro→(hold)→back→play 四态**，
    # 且每个态的 CAM.x 与它自己的目标对得上（towerT>0 ⇒ 真的看得到建筑）。
    # ★必须在 rebuild 之前做：rebuild 会换塔心 ⇒ 视角目标跟着换。
    cam_trace, shot_intro, shot_back = [], False, False
    t0 = 0
    hold_t0, hold_ms = None, None       # ★「开场在建筑上停留了多久」—— 用户第 3 项直接量它
    while t0 < 12000:
        s = cam_of(pg)
        if s:
            if not cam_trace or cam_trace[-1]["m"] != s["m"]:
                cam_trace.append(s)
            if s["m"] == "hold" and hold_t0 is None:
                hold_t0 = t0
                pg.screenshot(path="_gm_7_intro_tower.png")   # 人工复核：镜头在建筑上
                shot_intro = True
            if s["m"] != "hold" and hold_t0 is not None and hold_ms is None:
                hold_ms = t0 - hold_t0                        # 采样粒度 120ms
            if s["m"] == "back" and not shot_back:
                pg.screenshot(path="_gm_8_intro_back.png")    # 人工复核：正在滑回弹弓
                shot_back = True
            if s["m"] == "play":
                cam_trace.append(s)
                break
        pg.wait_for_timeout(120)
        t0 += 120
    seen_modes = [s["m"] for s in cam_trace]
    ok_intro = ("hold" in seen_modes) and ("play" in seen_modes)
    intro_h = next((s for s in cam_trace if s["m"] == "hold"), None)
    # 「看到建筑」= 停留态的镜头位移恰好等于"让塔心居中"所需位移（差 ≤2px，stepCam 的收敛阈值）
    ok_intro_framed = bool(intro_h) and abs(intro_h["x"] - intro_h["towerT"]) <= 2
    ok_intro_off = bool(intro_h and intro_h["towerT"] > 0)      # 塔真的在初始视野之外
    play_h = cam_trace[-1] if cam_trace else None
    # ★第四批：play 态机位 = `sl.x − W/2`（弹弓居中）。按产品报出的 slingT 比，不写死 0。
    ok_intro_home = (bool(play_h) and play_h["m"] == "play"
                     and abs(play_h["x"] - play_h["slingT"]) <= 2)
    # ★第四批用户第 3 项：「主相机在建筑物那里停留时间太长」⇒ 0.6s（原 1.15s）。
    #   采样粒度 120ms ⇒ 期望落在 (360, 840]；门槛给 900 是"旧值 1150 必红、新值必绿"的分界。
    ok_hold_short = (hold_ms is not None and hold_ms <= 900)
    print("[%s] H 开场视角：%s" % (A.tag, " → ".join(
        "%s(x=%d,t=%d)" % (s["m"], s["x"], s["t"]) for s in cam_trace)))
    print("[%s] H okIntro=%s okFramed=%s(towerT=%s) okOff=%s okHome=%s(slingT=%s) "
          "okHoldShort=%s(hold=%sms)"
          % (A.tag, ok_intro,
             ok_intro_framed, intro_h["towerT"] if intro_h else None,
             ok_intro_off, ok_intro_home, play_h["slingT"] if play_h else None,
             ok_hold_short, hold_ms))

    # 按命令行重搭建筑（不传就保持产品默认）
    if A.cols or A.rows or A.gap or A.cx:
        o = {}
        if A.cols: o["cols"] = A.cols
        if A.rows: o["rows"] = A.rows
        if A.gap is not None: o["gap"] = A.gap
        if A.cx: o["cx"] = round(VW * A.cx)
        n = pg.evaluate("(o)=>window.__game.rebuild(o)", o)
        pg.wait_for_timeout(1200)                 # 让方块自己落稳/settle
        print("rebuild(%s) -> %s 块" % (json.dumps(o), n))
    # 无论走不走 rebuild，动手前都确认镜头在游玩位（见 wait_play 的注释）
    assert wait_play(pg, A.tag), "镜头没回到 play，后面的装填判据不成立"

    a = probe(pg)
    print("[%s] A/init = %s" % (A.tag, json.dumps(
        {k: a[k] for k in ("nFrag", "fragX", "fragY", "fragPk", "slX", "restY",
                           "groundY", "V", "rows", "cols", "MAXP")}, ensure_ascii=False)))
    pg.screenshot(path="_gm_1_init.png")

    ok_err = (len(errs) == 0)
    ok_game = not a.get("noGame")
    ok_tower = a.get("nFrag") == a.get("rows", 0) * a.get("cols", 0)
    ok_sling = (a.get("slX", 0) > 100 and a.get("restY", 0) < a.get("groundY", 0)
                and a.get("base") == a.get("groundY"))
    ok_settle = max(a.get("fragPk") or [0]) < 60      # 开局建筑必须是静的

    # ② 面板若被折到屏外 ⇒ 真实点一次把手（展开）
    # ★★第十六批 ①（#62）：桌面档托盘从此**恒折起且点不开**（用户口径「折起+锁死，
    #   完全同手机版」）⇒ 原「点一次把手展开」这条兜底在正臂上必然空转。而本支要测的是
    #   **别的机制**，它需要一个符号上场 ⇒ 只把**纯表现层**的那个类摘掉（`#panel` 的折起
    #   就是这一条 CSS 规则，没有任何玩法代码读它），玩法状态一个都没动。托盘自身的行为
    #   由 `_gm_q_panel.py` 专管，那一支不许用这段。
    #   ★对上一代（没有这个类的备份臂）是**空操作** ⇒ 老校准臂继续有效。
    if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
        pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
        pg.wait_for_timeout(420)

    # ---- C：真实鼠标把面板里的 m 拖进弹弓 ----
    box = pg.evaluate("""()=>{
      const els=[...document.querySelectorAll('#panel .char')];
      const e=els.find(x=>x.textContent==='m')||els[0];
      const r=e.getBoundingClientRect();
      return {ch:e.textContent,x:r.left+r.width/2,y:r.top+r.height/2,w:r.width,h:r.height};
    }""")
    assert box["y"] > 0, "面板字符仍在屏外（y=%s）" % box["y"]

    # ★★尺子修正（第四批回归，2026-10-07）：**鼠标是屏幕坐标系，`sl.x/sl.restY` 是世界坐标系。**
    #   play 态机位 = `sl.x − W/2`（弹弓居中）⇒ 弹弓**画在屏幕中部**，用户只能拖到那里。
    #   ★旧写法 `restX = a["slX"]` 把世界坐标当屏幕用 ⇒ 落点在弹弓**左边 530px 的空中**。
    #     当时产品也拿屏幕的 `wx` 去减世界的 `sl.rx`（同一个口径错误），两个错**恰好互相
    #     抵消** ⇒ 探针全绿、用户却拖不动（假绿；《尺子不准 ≠ 产品有缺陷》那一类）。
    #   ⇒ 换算：屏幕 x = 世界 x − CAM.x（y 无相机，两系相同）。
    #   ★顺带把「play 态弹弓必须画在屏幕中部」也钉成前置断言（用户第四批第 5 项）。
    restX, restY = a["slX"] - a["cam"]["x"], a["restY"]
    assert abs(restX - a["W"] * 0.5) <= 2, \
        "play 态弹弓应画在屏幕中部（实得 clientX=%.0f，屏心=%.0f）" % (restX, a["W"] * 0.5)
    pg.mouse.move(box["x"], box["y"])
    pg.mouse.down()
    for i in range(1, 17):                        # 分步真拖（必须真实 move，不能 dispatchEvent）
        pg.mouse.move(box["x"] + (restX - box["x"]) * i / 16,
                      box["y"] + (restY - box["y"]) * i / 16)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(140)
    c = probe(pg)
    ok_load = bool(c.get("loaded"))
    ok_upgrade = (c.get("loadFont") == c.get("SYM") and c.get("loadW", 0) > 0)

    # ---- D：按 (dx,dy) 拉开，再松手 ----
    px, py = restX + A.dx, restY + A.dy
    for i in range(1, 14):
        pg.mouse.move(restX + (px - restX) * i / 13, restY + (py - restY) * i / 13)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(140)
    d0 = probe(pg)
    print("[%s] C okLoad=%s okUpgrade=%s（落点 clientX=%.0f = 弹弓的屏幕位）| D pull=%s pdx=%s pdy=%s"
          % (A.tag, ok_load, ok_upgrade, restX, d0.get("pull"), d0.get("pdx"), d0.get("pdy")))
    pg.screenshot(path="_gm_2_loaded.png")

    pg.mouse.up()
    pg.wait_for_timeout(50)
    d1 = probe(pg)
    ok_launch = False
    if d1.get("last"):
        L = d1["last"]
        pdx, pdy = d0["pdx"], d0["pdy"]
        mag = (pdx * pdx + pdy * pdy) ** 0.5
        if mag > a["MAXP"]:                        # 产品对超过 MAX_PULL 的拉伸会等比钳制
            k = a["MAXP"] / mag
            pdx, pdy = pdx * k, pdy * k
        want_vx, want_vy = -pdx * a["K"], -pdy * a["K"]
        ok_launch = (abs(L["vx"] - want_vx) < 0.12 * max(1.0, abs(want_vx))
                     and abs(L["vy"] - want_vy) < 0.12 * max(1.0, abs(want_vy)))
        print("[%s] D/launch want=(%.0f,%.0f) got=(%d,%d) font=%s pull=%s"
              % (A.tag, want_vx, want_vy, L["vx"], L["vy"], L["font"], L["pull"]))
    # ---- D2：发射后镜头转"跟随"（用户：「发射后视角跟随发射物体运动」）----
    # 只在真的打出去一发时才有意义（发射失败时 mode 仍是 play，那不算缺陷）。
    ok_follow = (d1.get("shots", 0) >= 1
                 and (d1.get("cam") or {}).get("mode") == "follow")

    # ---- E：飞行 + 命中 ----
    pg.screenshot(path="_gm_3_flight.png")
    trace, path, samples = [], [], []
    cen_errs = []          # ★第四批用户第 1 项：「跟随时要恒在屏幕中部」—— 逐帧量它偏了多少
    cen_sx = []            # ★★用**元素真实渲染位置**（DOM 矩形）而不是世界坐标推算
    shot_shard, shard_at = False, -1
    for i in range(60):
        pg.wait_for_timeout(60)
        e = probe(pg)
        trace.append((e.get("nFrag"), e.get("peak"), e.get("smashed")))
        sp = (e.get("shot") or [None])[0]
        path.append((sp["x"], sp["y"]) if sp else (-1, -1))
        if sp:
            samples.append((sp["x"], sp["y"], sp["vx"], sp["vy"]))
            # 只在「镜头确实处于 follow」且「弹丸还没把镜头推到建筑位」时要求居中 ——
            # 跟到建筑即停是第三批的明确要求（上界 `min(towerT, …)`），那一段本就不该居中。
            cm = e.get("cam") or {}
            if cm.get("mode") == "follow":
                lim = cm.get("towerT", 0) + a["W"] * 0.5 + 6
                # ★★第六批修尺子：**排除"弹丸撞塔后反弹"的帧**（`vx<=0`）。
                #   为什么：本判据的语义是"镜头跟着弹丸走、弹丸稳定在屏幕中部"，
                #   而撞塔瞬间弹丸**自己急刹并反向**（实测 vx 1593 → −241，两帧内），
                #   一阶跟随的镜头必然滞后 ⇒ 屏幕 x 出现大幅波动。那**不是**"镜头没跟住"，
                #   是目标自己变向了 —— 拿它判"跟随质量"等于把非被测层（撞击响应）
                #   混进被测层（相机跟随）。
                #   ★实测证据（同一产品版本、`TUNE.shock=0.06`，连跑两次）：
                #     14 帧 → 屏幕 x 极差 **12.0px**（恰好贴线通过）；15 帧 → **3.3px**。
                #     两次只差"末端有没有采到那几帧反弹" —— 是**采样相位**，不是产品回归
                #     （产品文件、shock 值、视角全同；弹丸撞的始终是第一列 1635/1636）。
                #   ★这不是放宽：阈值 12、均值容差 45 都**一字未动**，只是把口径收回到
                #     "跟随期间（弹丸尚在朝塔飞）"这个判据真正想量的区间。
                if sp["x"] <= lim and sp.get("sx") is not None and sp.get("vx", 0) > 0:
                    cen_errs.append(abs(sp["sx"] - a["W"] * 0.5))
                    cen_sx.append(sp["sx"])
        # 抓到「碎块已经飞散开」的那一帧（生成后 ~180ms）。散架动画只有 ~1s，
        # 事后再截就没了；而刚生成那一帧碎块还叠在原框上、看不出散架形状。
        # ★这是**人工复核用**的证据图，不参与判据。
        if shard_at < 0 and e.get("shardsLive", 0) > 0:
            shard_at = i
            print("[%s] 散架瞬间：live=%s made=%s smashed=%s"
                  % (A.tag, e.get("shardsLive"), e.get("shardsMade"), e.get("smashed")))
        if (not shot_shard) and shard_at >= 0 and (i - shard_at) == 3:
            pg.screenshot(path="_gm_6_shards.png")
            shot_shard = True
        if e.get("shots") == 0 and i > 4:
            break

    # ---- E2 的打印放到 `fin` 之后（要用 fin.fragHit / fin.lastHit）----

    # 等两件事同时成立再收尾读数：
    #   ① 镜头自动回到 play（用户：「…直到移到建筑物部分再停止跟随」+ 之后回弹弓进入游戏模式）
    #   ② 碎块数组清空（防泄漏判据需要 ≥3s 的观察窗）
    t0 = 0
    while t0 < 10000:
        if t0 >= 3000:
            s = cam_of(pg)
            if s and s["m"] == "play":
                break
        pg.wait_for_timeout(150)
        t0 += 150
    fin = probe(pg)
    pg.screenshot(path="_gm_4_after.png")
    # ★第四批：play 态机位不再是 0，而是 `sl.x − W/2`（弹弓居中）⇒ 按产品报的 slingT 比。
    ok_cam_home = ((fin.get("cam") or {}).get("mode") == "play"
                   and abs((fin.get("cam") or {}).get("x", -1e9)
                           - (fin.get("cam") or {}).get("slingT", 1e9)) <= 2)
    # ★第四批用户第 1 项：跟随期间弹丸**恒在屏幕中部**。
    #   两个条件一起看才诚实：
    #     ① **屏幕位置稳定**（帧间极差 ≤40px）—— 这是"镜头跟着它走"的可观测特征；
    #     ② **落在屏幕中部**（均值离 W/2 ≤45px）—— 留 45 是因为 DOM 元素的
    #        `getBoundingClientRect` 给的是**字符框**，而 `m` 的墨迹重心框内偏右 ~25px
    #        （实测：框中心 725.5、屏宽 1400）⇒ 这个常数偏移是字形度量、不是定位错误。
    #   ★★以前的写法是 `abs(gx - CAM.x - W/2) <= 24` —— **尺子本身是错的**：
    #     它量的是产品自报的两个数之差，两者同源、恒等于 0，**无论画面怎么错都全绿**
    #     （第四批实测就是这样：自报 0.0px，像素里弹丸却偏了 212px）。
    #   ★★★v7i-18（2026-10-28）**极差 12 → 40 重定标**（不是放宽掩盖回归）：
    #     12 是前馈时代之前标定的（v7i2~10 实测极差 0~5px）。v7i-12 加「速度前馈」
    #     （`target += gvx·τ`，用户报"相机从一开始就落后 ma/mg"的修复）后，工作点
    #     本身变了：**前馈的定义就是镜头提前 τ 一个身位** ⇒ 弹丸恒偏屏心 ~8px（实测
    #     均值 692 vs 屏心 700），且速度在飞段变化 ⇒ 极差升到 **16~17px 并从 v7i-12 起
    #     稳定复现**（v7i12/12b/12c/13/14/15/16/17/18 九轮回归全部 16.1~17.3px，
    #     旧产品 v7i-12 复跑 17.1px —— 不是回归、是前馈的设计行为）。
    #     ★**区分力仍在**（负对照 v7i-11 = 前馈之前、用户报"落后"的版本）：极差
    #       **166.1px**、均值 930.5 —— 与当前 16.6px/691.9 分得非常开；40 位于
    #       当前读数的 ~2.4 倍、负对照的 ~1/4，两侧都有余量。
    #     ★**历史误记澄清**：v7i12~17 的 SUMMARY 里 `GM_ALL_OK: False`（rc=1）一直
    #       与 METEOR 并存，但当时的收尾 grep 只认 `BAD|FAIL` 字样 ⇒ 六轮"36/37"
    #       其实是 **probe+meteor 双红**，全部被记在 meteor 头上。本批把两边各归各。
    ok_follow_center = (len(cen_sx) >= 3
                        and (max(cen_sx) - min(cen_sx)) <= 40
                        and abs(sum(cen_sx) / len(cen_sx) - a["W"] * 0.5) <= 45)
    # ★第四批用户第 2 项：弹丸**不许穿透**方块。`stats.maxPen` 是产品自报的、
    #   `shotVsBox` 算出的接触最大重叠量（px）；子步进把单步位移压到 ≤8px ⇒ 它应当
    #   只有个位数量级。容差 12 是给"最坏帧 dt=0.05 时那一步"留的余量 ——
    #   旧实现（圆-圆近似 + 一票否决）这个数会是「方块半径 32 的整数量级」。
    ok_no_tunnel = (fin.get("maxPen", 99) <= 12)

    # ---- E2：**实测**「弹丸打在哪、什么速度」----
    # 产品 §1 注释里曾写「实测 22° 仰角在塔心处落点 y≈513、命中速度 ≈1645」，那个数是
    # **公式推算**、不是量出来的（而且「第 3 层 480~546」那组层高对不上当前
    # SQ=64/step=66 的塔：真实层区间是 392~720，第 3 层是 458~522）。
    # 这里改用**产品自己报的**真值 `stats.hitX/hitY/hitRel`。
    # ★为什么不读方块身上的 `_hitPx`：被打中的那块常常**当场散架** ⇒ 体被销毁、
    #   字段随之消失（实测 `fragHit` 全是 null），只有写进 `stats` 的那份留得下来。
    # ★也**不能**用"在采样网格上插值找穿越塔心"：实测这一枪打在塔**左面** x≈1605
    #   就反弹了，永远不会跨过塔心 1670 ⇒ 那种量法恒报"没跨过"。
    ex = [s[0] for s in samples] or [0]
    print("[%s] E2 命中实测：hitPt=%s hitRel=%s | 塔心=%s 塔区间=[%s,%s] | 轨迹最右采样 x=%s(y=%s)"
          % (A.tag, fin.get("hitPt"), fin.get("hitRel"),
             a["cam"]["towerCx"],
             a["cam"]["towerCx"] - 33 - 32, a["cam"]["towerCx"] + 33 + 32,
             max(ex), next((s[1] for s in samples if s[0] == max(ex)), None)))

    ok_knock = (fin.get("fragX") != a.get("fragX")) or (fin.get("nFrag", 99) < a.get("nFrag", 0))
    ok_smash = (fin.get("smashed", 0) > 0) and (fin.get("nFrag", 99) < a.get("nFrag", 0))
    # 散架动画（用户：「那个方块消失的动画，没有散架的那一步啊」）：
    #   ① 真的生成了碎块（累计量，不受取数时机影响）；
    #   ② 3 秒后碎块数组清空 —— 这是**防泄漏**判据（stale 数组只增不减会一直吃内存+一直画）。
    ok_shard = fin.get("shardsMade", 0) > 0
    ok_shard_clean = fin.get("shardsLive", -1) == 0

    # ---- F：**体路径**（用户原话：「m 放到面板后，变成游离态后，再拖到弹弓处怎么拉不了，
    #      无法被识别，而且也没有变成那样大小」）----
    # 根因：面板拖出的 m 落到画布上会变成**质量体**，再抓它时主程序给的是 grab.kind='body'；
    # 首版 tickLoad 只认 'letter' ⇒ sl.load 恒为 null（实测见 _gm_diag_reload.py）。
    # 这条判据把「体路径也能挂、也能发射」钉死 —— 顺带覆盖发射前「把字形从体里摘出来」
    # 那一步（摘漏了会多发一个空体，或反过来把弹丸一起 killBody 掉）。
    nb0 = fin.get("nBody", 0)
    pg.mouse.move(box["x"], box["y"])                  # 从面板再拿一个 m，丢到画布空白处
    pg.mouse.down()
    for i in range(1, 15):
        pg.mouse.move(box["x"] + (430 - box["x"]) * i / 14,
                      box["y"] + (300 - box["y"]) * i / 14)
        pg.wait_for_timeout(16)
    pg.mouse.up()
    pg.wait_for_timeout(900)
    f0 = probe(pg)
    live = f0.get("freeM") or []
    print("[%s] F 场上游离 m/M = %s" % (A.tag, json.dumps(live, ensure_ascii=False)))
    ok_body_load = ok_body_fire = False
    if not live:
        print("[%s] F 没有量到「落在画布上的 m」⇒ 体路径判据不成立（FAIL）" % A.tag)
    else:
        # ★★必须按**落点就近**挑，不能取 `live[0]`：用户第 1 项要求「弹丸撞完不消失」之后，
        #   第一枪打出去的 m 会**留在场上**（实测停在 (1345,712)、state='free'），
        #   于是 `live[0]` 是那颗旧弹丸、而不是刚丢下的这个 —— 抓它会走
        #   `grab.kind='letter'`，判据假红（`loadKind` 拿到 'letter' 而不是 'body'）。
        #   以前弹丸命中即 kill，场上不会有残留，所以"取第一条"凑巧是对的。
        DROP = (430, 300)
        near = min(live, key=lambda d: (d["cx"] - DROP[0]) ** 2 + (d["cy"] - DROP[1]) ** 2)
        print("[%s] F 选中落点最近的那个 m：%s（离落点 %d px）"
              % (A.tag, json.dumps(near, ensure_ascii=False),
                 int(((near["cx"] - DROP[0]) ** 2 + (near["cy"] - DROP[1]) ** 2) ** 0.5)))
        mx, my = near["cx"], near["cy"]
        pg.mouse.move(mx, my)
        pg.mouse.down()
        for i in range(1, 21):                         # 拖到叉口
            pg.mouse.move(mx + (restX - mx) * i / 20, my + (restY - my) * i / 20)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(160)
        f1 = probe(pg)
        ok_body_load = bool(f1.get("loaded")) and f1.get("loadKind") == "body"
        for i in range(1, 14):                         # 再拉开
            pg.mouse.move(restX + A.dx * i / 13, restY + A.dy * i / 13)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(140)
        pg.mouse.up()
        pg.wait_for_timeout(80)
        f2 = probe(pg)
        ok_body_fire = bool(f2.get("last")) and f2.get("shots", 0) >= 1
        print("[%s] F 体路径 load=%s kind=%s | fire=%s last=%s nBody %s->%s"
              % (A.tag, f1.get("loaded"), f1.get("loadKind"), ok_body_fire,
                 bool(f2.get("last")), nb0, f2.get("nBody")))
    pg.screenshot(path="_gm_5_bodypath.png")

    # ---- N：两侧箭头按钮（第四批用户第 4 项）----
    # 用户：「在视角转回弹弓后，屏幕右边也要有一个右箭头的按钮，点击视角再次切换到建筑物，
    #   然后点击屏幕左边的按钮再次切回」。
    # 判据不看"有没有按钮对象"，而是走一遍**真实鼠标**点击的完整回路：
    #   play 态（只有右箭头可点）→ 点右 → towerhold（只有左箭头可点）→ 点左 → 回 play 且居中。
    # ★顺带覆盖那个**必须一起处理**的陷阱：按钮落在屏幕边缘中部，若没把按钮矩形接进
    #   `inPanel()`，这一点会**同时在画布上落一个字符**（主程序在 document 捕获阶段先收到）。
    #   所以下面除了按钮状态，还量了"场上字符数有没有莫名增加"。
    ok_nav_play = ok_nav_tower = ok_nav_left = ok_nav_back = ok_nav_center = False
    ok_nav_noletter = None            # None = SKIP（前提不成立）；True/False = 真判定
    nav_err = ""
    wait_play(pg, A.tag)
    # ★★前提：点击前场上没有在飞的弹丸（否则"点按钮顺手落字"与"弹丸自己滑停落地"分不开）。
    #   ★这一段原先**直接判前提、不成立就 SKIP** —— 实测**连跑 3/3 全 SKIP**
    #   （探针自己前面射击那几节留下的弹丸还在 `shots` 队列里）⇒ 前提**系统性**不成立
    #   ⇒ 这条判据等于没有（`SKIP` 在汇总行里安静得像 `OK`）。
    #   ⇒ 修法：**先等前提成立**（最多 8s，每 200ms 看一眼），等不到才诚实退出。
    #   ★这**不是放宽**：点击后那个 150ms 的比对窗口一个字没动，只是"等到能判再判"。
    _tw = 0
    while _tw < 8000 and (probe(pg).get("shots", 0) or 0) != 0:
        pg.wait_for_timeout(200)
        _tw += 200
    n0 = probe(pg)
    nv0 = n0.get("nav") or {}
    ok_nav_play = bool(nv0.get("canR")) and not nv0.get("canL")
    free0 = len(n0.get("freeM") or [])
    if not (nv0.get("r")):
        nav_err = "play 态没拿到右箭头的位置"
    else:
        pg.mouse.click(nv0["r"]["x"], nv0["r"]["y"])
        # ★「点按钮会不会顺手在画布上落个字符」只在**点击后 150ms 内**比对 —— 窗口一拉长，
        #   在飞的弹丸自己滑停落地也会让场上 m/M 多一个，那是真现象、不是缺陷（假红）。
        #   前提见上面那段"先等前提成立"；等不到则仍 SKIP，但**必须说明为什么**。
        pg.wait_for_timeout(150)
        nA = probe(pg)
        if n0.get("shots", 0) == 0:
            ok_nav_noletter = (len(nA.get("freeM") or []) <= free0)
        else:
            print("[%s] N okNoLetter=SKIP：点击前仍有在飞弹丸（等了 %.1fs 没等到清空）"
                  % (A.tag, _tw / 1000.0))
        t = 0
        while t < 6000:
            s = cam_of(pg)
            if s and s["m"] == "towerhold":
                ok_nav_tower = True
                break
            pg.wait_for_timeout(120)
            t += 120
        pg.screenshot(path="_gm_9_tower_btn.png")
        n1 = probe(pg)
        nv1 = n1.get("nav") or {}
        ok_nav_left = bool(nv1.get("canL")) and not nv1.get("canR")
        if not (nv1.get("l")):
            nav_err = "towerhold 态没拿到左箭头的位置"
        else:
            pg.mouse.click(nv1["l"]["x"], nv1["l"]["y"])
            t = 0
            while t < 6000:
                s = cam_of(pg)
                if s and s["m"] == "play":
                    ok_nav_back = True
                    break
                pg.wait_for_timeout(120)
                t += 120
            pg.wait_for_timeout(200)
            n2 = probe(pg)
            cm2 = n2.get("cam") or {}
            ok_nav_center = abs(cm2.get("x", -1e9) - cm2.get("slingT", 1e9)) <= 2
            pg.screenshot(path="_gm_10_back_btn.png")
            print("[%s] N 按钮：play→towerhold=%s towerhold→play=%s 居中=%s(x=%s,slingT=%s)"
                  % (A.tag, ok_nav_tower, ok_nav_back, ok_nav_center,
                     cm2.get("x"), cm2.get("slingT")))
    print("[%s] N okNavPlay=%s okNavTower=%s okNavLeft=%s okNavBack=%s okNavCenter=%s "
          "okNoLetter=%s" % (A.tag, ok_nav_play, ok_nav_tower, ok_nav_left,
                             ok_nav_back, ok_nav_center,
                             ok_nav_noletter if ok_nav_noletter is not None else "SKIP"))
    if nav_err:
        print("[%s] N ⚠ %s" % (A.tag, nav_err))
    ok_nav = (ok_nav_play and ok_nav_tower and ok_nav_left and ok_nav_back
              and ok_nav_center and (ok_nav_noletter is not False))

    print("[%s] E path = %s" % (A.tag, path[:14]))
    print("[%s] E fin = %s" % (A.tag, json.dumps(
        {k: fin[k] for k in ("nFrag", "fragY", "peak", "maxPk", "lastHit", "hook",
                             "smashed")}, ensure_ascii=False)))
    print("[%s] errors = %s" % (A.tag, errs[:3] if errs else "无"))
    print("[%s] A okErr=%s okGame=%s okTower=%s okSling=%s okSettle=%s"
          % (A.tag, ok_err, ok_game, ok_tower, ok_sling, ok_settle))
    print("[%s] C okLoad=%s okUpgrade=%s" % (A.tag, ok_load, ok_upgrade))
    print("[%s] D okLaunch=%s" % (A.tag, ok_launch))
    print("[%s] ★逐臂 maxPen 轨迹（**变化时**记一条 (maxPen, nFrag, shots)）= %s" % (A.tag, MP))
    print("[%s] ★maxPenAt（产生 maxPen 的那一次接触）= %s"
          % (A.tag, (fin.get("maxPenAt") if isinstance(fin, dict) else None)))
    print("[%s] D2 okFollow=%s (发射后 mode=%s)"
          % (A.tag, ok_follow, (d1.get("cam") or {}).get("mode")))
    print("[%s] E okKnock=%s okSmash=%s (frag %s -> %s)"
          % (A.tag, ok_knock, ok_smash, a.get("nFrag"), fin.get("nFrag")))
    print("[%s] G okShard=%s okShardClean=%s (made=%s last=%s live=%s)"
          % (A.tag, ok_shard, ok_shard_clean, fin.get("shardsMade"),
             fin.get("lastShards"), fin.get("shardsLive")))
    print("[%s] F okBodyLoad=%s okBodyFire=%s" % (A.tag, ok_body_load, ok_body_fire))
    print("[%s] H okIntro=%s okFramed=%s okOff=%s okHome=%s okHoldShort=%s | I okCamHome=%s"
          % (A.tag, ok_intro, ok_intro_framed, ok_intro_off, ok_intro_home,
             ok_hold_short, ok_cam_home))
    print("[%s] J okFollowCenter=%s (采样 %s 帧，屏幕 x 极差 %s px，均值 %s，屏心 %s) "
          "okNoTunnel=%s (maxPen=%s px)"
          % (A.tag, ok_follow_center, len(cen_sx),
             (max(cen_sx) - min(cen_sx)) if cen_sx else None,
             (round(sum(cen_sx) / len(cen_sx), 1) if cen_sx else None),
             a["W"] * 0.5,
             ok_no_tunnel, fin.get("maxPen")))
    allok = (ok_err and ok_game and ok_tower and ok_sling and ok_load and ok_upgrade
             and ok_launch and ok_knock and ok_smash and ok_body_load and ok_body_fire
             and ok_shard and ok_shard_clean
             # 第三批（视角系统）：开场三段动画 / 塔在初始视野外 / 发射后跟随 / 自动回位
             and ok_intro and ok_intro_framed and ok_intro_off and ok_intro_home
             and ok_follow and ok_cam_home
             # 第四批：开场停留缩短 / 跟随恒居中 / 弹丸不穿透 / 两侧箭头按钮回路
             and ok_hold_short and ok_follow_center and ok_no_tunnel and ok_nav)
    print("[%s] GM_ALL_OK: %s" % (A.tag, allok))
    br.close()
    sys.exit(0 if allok else 1)
