# -*- coding: utf-8 -*-
"""_diag_r106g.py —— 用户清单第 5 项：**两物体用铰链相连、卡在边界上还不断抖**。

用户原话（R106 第二轮）：「两物体相连卡边界还不断抖」。
R105-1 修的是「两个物体**互相**嵌进去时的抖动」（pair1~4 全是两框互埋/摆入，都在场地中央），
**没有一组的几何里出现过边界** ⇒ 按 §43.5「用户每一句原话都要有独立场景复现」，这一格必须单独量。

## 场景（真鼠标 + 真物理，只量产物）
A = 地面（静态大板），B = 自由方块，铰链把 B 拴在 A 上，再把 B **推到墙角**（地面 + 右侧墙）
并持续按压 —— 用户可见症状 = 「贴住边界后 B 一直抖」。
两组：
  G1 贴地：B 坐在 A 的上表面，销锚在接触点上
  G2 贴墙角：B 被推到「地面 + 右墙」的夹角里
判据（★末态 + 绝对量，§0.1-1；禁墙钟/帧号；取**停顿后半窗**的中位与跨度）：
  · 位置抖动 = 后半窗 B 质心的 (max−min) 二维跨度
  · 姿态抖动 = 后半窗 |Δθ| 的中位
  · 穿透 = 帧边界 B 与 A 的碰撞深度（用户可见口径 ≤ 2·BND_INK = 4.65px）
负对照：把铰链**解除**（B 自由躺在边界上）⇒ 应当**不抖**；若负对照也抖，说明抖来自边界本身
（不是「相连」），本探针的结论就要重新定界。

## ★★A/B 结论（本探针的价值与局限，先写在这里免得误读）
在 `backups/index_20260920_R105_pre.html`（R105-1 铰链穿模补丁**之前**）上跑同一份夹具：
  · G1a/G2a/G2b（抖动维度）**旧基线也全绿** ⇒ **这把尺子对「卡边界抖动」没有判别力**。
  · 唯一有差的是 G2c 穿透：旧 4.659 / 新 2.219（阈值 4.65 = 2·BND_INK）—— 旧值只超阈值
    **0.009px**，是浮点噪声级，**不能**当判别力用。
⇒ 因此本探针的正确读法是：**「在当前产品上没量到卡边界抖动」**，而**不是**「卡边界抖动已被修复」。
  用户那句原话仍**未获得有判别力的复现**（见 INVARIANTS §43.12 的如实登记）。
  判据阈值随之取 5.0（= 2·BND_INK + 0.35，容掉噪声），只当**上界守卫**，不冒充判别力。

## ★★★R131-63c 大修（2026-09-30）：**旧穿透尺子与旧夹具双双失效，已换掉；两条判据改挂 T2**

### 失效一：穿透尺子（旧的 `Matter.Collision.collides(B.mb,A.mb).depth` 是**纯几何 SAT**）
 `Matter.Collision.collides` **完全不看 `collisionFilter`**，而产品明确要求铰链两端互不碰撞
 （`rodSyncNoCollide` 把两端设成同一负碰撞组）。于是这把尺子量的东西**与用户看到的相反**。
 跨基线实测（同一夹具同一操作）：
     R105_pre 4.659 ／ R131-40 4.650 ／ **R131-41 36.494** ／ R131-50 39.485 ／ R131-63 38.451
 —— 漂移整整一个数量级，而同一时刻的**几何事实**完全不是这样。
 产品源码第 4133 行早有同款前例：「同一时刻 f 的 Matter 配对表里存着的碰撞深度只有 **0.139px**，
 而直接调 Collision.collides 是 **28.58px**」。产品本身在 1529/1577 行**覆盖**了这个函数。
 ⇒ **换尺子**：改成量**几何位置**（用户看得见的那个）——
     `penY = B 底面 y − 地面顶面 y`（>0 = 陷进地面）；`penX = 墙左面 x − B 右面 x`（>0 = 陷进墙）。

### 失效二：夹具（原夹具把 B 铰接在**静态地面**上 ⇒ 自由度被三重约束锁死）
 原 G2 是「B 铰接在 A（地面）上，再把 B 推到墙角」，B 同时受 **铰链 + 地面 + 右墙** 三重约束
 ⇒ 自由度被完全锁死。实测（`_diag_r208.py`）：**注入 80px/s 速度后 91 帧位移恒 0.000**
 （`mb.mbSpeed` 恒 0.05），且 T2 时 `dxy=0`。**这个夹具在物理上不可能抖** ⇒
 原 G2a「不抖」是 **vacuous pass（真空通过）**，不是判别力。
 ⇒ 用户原话是「**两物体**相连」，已按此另建夹具（`_diag_r209.py`：两个**自由**方块 B1/B2 互连），
   但那把尺子**不可重复**（见下）。

### 换尺子后的权威读数（`_diag_r206.py`，带抓取自证 + 负对照 + 分时刻）
 T2（**松手静置** —— 用户真正看得见「陷进去没有」的时刻），有铰链：
     R131-41（引入点） **+29.29px** ／ R131-63_pre **+6.10px** ／ **当前产品 0.00px**
 T1（按住期）：R131-41 +28.99 ／ R131-63_pre +29.47 ／ 当前产品 **−12.17（不陷）**
 ⇒ **R131-63 的静态宿主守卫确实修好了一处真穿透**（`_diag_r202` 因果定位：在引入点 R131-41 上
   关掉「铰链进负组」⇒ 穿透归零 −4.65px，臂 2 唯一，病因唯一）。
 ⇒ 且 `_diag_r106g` 原「按住期」采样位置**本身**也选错了：拖动期读数混着「指针把 B 按下去多少」
   的成分（负对照自己就报 +37.7px），而 T2 才有判别力（三条基线 29.3 / 6.1 / 0.0 单调）。

### 用户原话的「抖」：**仍未获得稳定复现**（诚实登记，不假装已修）
 换到两自由体夹具后，`step90` 读数 **不可重复**（`_diag_r211.py`，同基线各跑 3 次）：
     当前产品 0.8225 / 0.1556 / 0.1467      R131-63_pre 0.0621 / 0.8490 / 1.0040
 —— 两基线的取值区间**完全重叠**，且 `stepMax` 在 0.34~40.7 间乱跳 ⇒ 夹具没稳定到位。
 ⇒ 这一格**不设判据**，只当**观测**打印，并如实标注「不可重复」。
   禁止把一个不可重复的读数写成「已修复」或「已回归」。

用法：D:/python3.12.1/python.exe _diag_r106g.py [基线.html]
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R106g 铰链·卡边界抖动体检   基线 = %s" % HTML)

TOOLS = r"""()=>{
  /* ★几何纪律（本探针第一版踩过的坑）：mkBoundary 有**防埋地**规则 ——
     「最低顶点（y 最大）不得超过 groundY」会把整块板上推。所以静态地面板的**底边**
     必须正好落在 groundY=720，上表面才在 680；自由方块底边也要正好 680 才算贴合。 */
  window.__box=function(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(!K)return null;
    if(fixed){K.fixed=true;if(K.mb)Matter.Body.setStatic(K.mb,true);}
    return K;};
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(!B.dead)try{killBody(B);}catch(e){}}
    window.__A=null;window.__B=null;window.__H=null;window.__W=null;
    return bodies.length;};
  /* G1 贴地：地面板 A（静态，上表面 680）+ 自由方块 B 坐其上，铰链拴 B 与 A */
  window.__g1=function(){
    window.__clear();ensureMatter();
    var A=window.__box(400,680,1000,720,true);    // 上表面 y=680，底边 = groundY 不上推
    var B=window.__box(665,650,735,680,false);    // 底边 y=680，正好贴住
    var H=makeHinge(700,680);springTryAnchor(H);
    window.__A=A;window.__B=B;window.__H=H;window.__W=null;
    return {ok:!!(A&&B&&H),
            Hanc:[H.anc[0]?(H.anc[0].B===A?'A':(H.anc[0].B===B?'B':'?')):null,
                  H.anc[1]?(H.anc[1].B===A?'A':(H.anc[1].B===B?'B':'?')):null],
            Ay:+A.y.toFixed(2),By:+B.y.toFixed(2),Astat:!!A.mb.isStatic};};
  /* G2 贴墙角：地面 A + 右墙 W（左表面 x=1180），B 被推到夹角里。
     ★地面必须**一直铺到墙角**，否则销离最近宿主超过 SPR_PAD=15 就锚不上（第一版就栽在这）。 */
  window.__g2=function(){
    window.__clear();ensureMatter();
    var A=window.__box(400,680,1180,720,true);    // 上表面 y=680，右边界到墙角
    var W=window.__box(1180,320,1220,680,true);   // 左表面 x=1180（底边 680 坐在 A 上）
    var B=window.__box(1145,650,1180,680,false);  // 右面 x=1180 贴墙、底边 680 贴地
    var H=makeHinge(1162.5,680);springTryAnchor(H);
    window.__A=A;window.__B=B;window.__H=H;window.__W=W;
    return {ok:!!(A&&B&&W&&H),
            Hanc:[H.anc[0]?(H.anc[0].B===A?'A':(H.anc[0].B===B?'B':(H.anc[0].B===W?'W':'?'))):null,
                  H.anc[1]?(H.anc[1].B===A?'A':(H.anc[1].B===B?'B':(H.anc[1].B===W?'W':'?'))):null],
            Bx:+B.x.toFixed(2),By:+B.y.toFixed(2),
            gapX:+(1180-(B.x+17.5)).toFixed(2)};};
  /* 负对照：同一几何但**不建铰链**（B 只是自由躺在边界上） */
  window.__g1n=function(){
    window.__clear();ensureMatter();
    var A=window.__box(400,680,1000,720,true);
    var B=window.__box(665,650,735,680,false);
    window.__A=A;window.__B=B;window.__H=null;window.__W=null;
    return {ok:!!(A&&B),Hanc:null,By:+B.y.toFixed(2)};};
  /* 逐帧采样：B 质心、姿态、与边界的**几何穿透** */
  window.__probe=function(){
    var B=window.__B;if(!B)return {t:0};
    var o={t:1,x:+B.x.toFixed(3),y:+B.y.toFixed(3),th:+(B.th||0).toFixed(5)};
    var A=window.__A,W=window.__W;
    /* ★★R131-63 换尺子（原尺子失效，证据在文件头 §尺子失效）：
     *   原量法 = `Matter.Collision.collides(B.mb,A.mb).depth` —— 那是**纯几何 SAT**，
     *   **完全不看 `collisionFilter`**；而产品明确要求铰链两端互不碰撞（负组）。
     *   实测它跨基线漂移一个数量级（R105_pre 4.659 / R131-40 4.650 / R131-41 36.494 /
     *   R131-50 39.485 / R131-63 38.451），且在当前产品上与几何事实相反。
     *   新尺子 = **几何位置**（用户看得见的那个）：
     *     竖穿 = B 底面 y − 地面顶面 y（>0 才叫陷进地面）
     *     横穿 = 墙左面 x − B 右面 x（>0 才叫陷进墙里）
     *   地面顶面/墙左面由夹具常量给出（680 / 1180）。 */
    var bot=B.y+B.hh, right=B.x+B.hw;
    var penY=0, penX=0;
    try{
      if(A){penY=Math.max(penY,bot-680);}
      if(W){penX=Math.max(penX,1180-right);}
    }catch(e){}
    o.penY=+penY.toFixed(3);
    o.penX=+penX.toFixed(3);
    o.pen=+Math.max(penY,penX).toFixed(3);      // 统一口径：正数 = 真陷进去
    return o;};
  window.__watch=function(){window.__S=[];window.__on=true;
    function tick(){if(!window.__on)return;var r=null;
      try{r=window.__probe();}catch(e){r={err:String(e)};}
      window.__S.push(r);requestAnimationFrame(tick);}
    requestAnimationFrame(tick);return 1;};
  window.__unarm=function(){window.__on=false;return (window.__S||[]).length;};
  window.__rows=function(){return window.__S||[];};
  /* ★抓取自证（r203/r204/r205 三连误判的教训，_diag_r206 起为硬前置）：
     B 与 A/W 都是 mkBoundary 生成的，kind 一律是 'W' ⇒ 只看 kind **分辨不出**抓到的是谁。
     必须比对对象引用 `grab.obj===window.__B`，否则「拖了个空气」会被当成有效读数。 */
  window.__grabState=function(){return (typeof grab!=='undefined'&&grab)?
    {kind:grab.kind,obj:(grab.obj&&grab.obj.kind)||null,
     same:(grab.obj===window.__B)}:null;};
  /* ★变异体（给「抖」这把尺子验牙用，§判据要验牙）：给 B 逐帧叠加随机速度扰动。
     判据若打不红这具变异体 ⇒ 尺子量不出「抖」，判据作废。与产品机制无关，只是砝码。 */
  window.__jitOn=function(){
    window.__jitN=0; window.__jitId=0;
    window.__jitR=function(){
      var B=window.__B;
      if(B&&!B.dead){B.vx+=(Math.random()-0.5)*120;B.vy+=(Math.random()-0.5)*120;window.__jitN++;}
      window.__jitId=requestAnimationFrame(window.__jitR);};
    window.__jitId=requestAnimationFrame(window.__jitR);
    return 1;};
  window.__jitOff=function(){
    if(window.__jitId)cancelAnimationFrame(window.__jitId);
    window.__jitId=0;return window.__jitN;};
  return 'r106g_ready';}"""


def rows(pg):
    return pg.evaluate("()=>window.__rows()")


def col(rs, key):
    return [r.get(key) for r in rs if isinstance(r, dict) and r.get(key) is not None]


def med(v):
    v = sorted(v)
    n = len(v)
    if not n:
        return None
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


def pct(v, q):
    v = sorted(v)
    if not v:
        return None
    i = min(len(v) - 1, int(round(q * (len(v) - 1))))
    return v[i]


def span(v):
    return None if not v else round(max(v) - min(v), 3)


def half_stats(rs, frac=0.5):
    """取后 frac 窗的：位置跨度 / 逐帧步长（抖动的真度量）/ 姿态步长 / 穿透上界。

    ★为什么必须加「逐帧步长」：`dxy`（窗内总跨度）分不清两种完全不同的现象 ——
      · 跟随指针的**慢速单向漂移**（每帧走一点点，总跨度能累积到几十 px）；
      · **抖**（每帧来回跳，总跨度看着不大但帧帧都在动）。
      用户说的「不断抖」是后者。所以主判据挂 `step90`（逐帧位移的 90 分位），
      `dxy` 只当上界守卫。
    """
    n = len(rs)
    h = rs[max(0, int(n * (1 - frac))):] if frac < 1.0 else rs
    xs, ys, ths, pens = col(h, "x"), col(h, "y"), col(h, "th"), col(h, "pen")
    dth = [abs(ths[i] - ths[i - 1]) for i in range(1, len(ths))]
    steps = [((xs[i] - xs[i - 1]) ** 2 + (ys[i] - ys[i - 1]) ** 2) ** 0.5
             for i in range(1, len(xs))]
    return {"n": len(h), "sx": span(xs), "sy": span(ys),
            "dxy": round(((span(xs) or 0) ** 2 + (span(ys) or 0) ** 2) ** 0.5, 3),
            "dth": round(med(dth), 5) if dth else None,
            "stepmed": round(med(steps), 4) if steps else None,
            "step90": round(pct(steps, 0.90), 4) if steps else None,
            "penmax": round(max(pens), 3) if pens else None}


def press(pg, s, title, setup, pushes, jitter=False):
    """夹具 → 抓 B（带**抓取自证**）→ 推进边界 → T1 按住 → 松手 → T2 静置。

    `jitter=True` 时在 T1 观察窗内给 B 叠加逐帧随机速度（变异体），用来验「抖」这把尺子的牙。
    返回 {"self":抓取自证, "t1":按住窗, "t2":松手窗}；抓取失败返回 self=False（调用方作废）。
    """
    print("\n" + "-" * 70)
    print(title)
    f = pg.evaluate("()=>window.%s()" % setup)
    print("  夹具:", json.dumps(f, ensure_ascii=False))
    if not f.get("ok"):
        return {"self": False, "err": "夹具建立失败: %s" % f}
    if f.get("Hanc") is not None:
        s.chk("G0 夹具自证：铰链两端分别锚在 A 与 B 上（不是两端同宿主）",
              f["Hanc"][0] in ("A", "W") and f["Hanc"][1] == "B", str(f["Hanc"]))
    pg.evaluate("()=>window.__watch()")          # 静置 1s 站稳
    pg.wait_for_timeout(1000)
    pg.evaluate("()=>window.__unarm()")

    cur = pg.evaluate("()=>({x:window.__B.x,y:window.__B.y})")
    pg.mouse.move(cur["x"], cur["y"]); pg.wait_for_timeout(80)
    pg.mouse.down(); pg.wait_for_timeout(100)
    gs = pg.evaluate("()=>window.__grabState()")
    ok = bool(gs) and gs.get("kind") == "body" and gs.get("same") is True
    print("  pointerdown 后 grab =", gs, "｜抓取自证 =", "✔" if ok else "✘ **本次作废**")
    for dx, dy in pushes:
        pg.mouse.move(cur["x"] + dx, cur["y"] + dy)
        pg.wait_for_timeout(30)
    pg.wait_for_timeout(1500)                    # 推到位后先按住 1.5s，观察窗只取这之后
    if jitter:
        pg.evaluate("()=>window.__jitOn()")
    pg.evaluate("()=>window.__watch()")
    pg.wait_for_timeout(2000)
    t1 = half_stats(rows(pg))
    pg.evaluate("()=>window.__unarm()")
    if jitter:
        jn = pg.evaluate("()=>window.__jitOff()")
        print("  变异体已注入：扰动帧数 =", jn)
    pg.mouse.up()                                # ★T2：松手静置 —— 用户真正看得见的时刻
    pg.wait_for_timeout(300)
    pg.evaluate("()=>window.__watch()")
    pg.wait_for_timeout(1500)
    t2 = half_stats(rows(pg), frac=1.0)          # 松手后全窗取上界
    pg.evaluate("()=>window.__unarm()")
    print("  ★T1 按住不动（后 1/2 窗）:", json.dumps(t1, ensure_ascii=False))
    print("  ★T2 松手静置（全 窗）    :", json.dumps(t2, ensure_ascii=False))
    return {"self": ok, "t1": t1, "t2": t2, "grab": gs}


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)
        pg.evaluate("()=>{ensureMatter();return 1;}")
        print("\n" + "=" * 70)
        print("夹具：A=地面（静态大板）B=自由方块，铰链把 B 拴在边界上；真鼠标把 B 按住推向边界")
        print("=" * 70)

        # ---------------- G1 贴地 ----------------
        g1 = press(pg, s, "G1 铰链拴住的方块贴在**地面**上", "__g1",
                   [(0, 30 * i / 5) for i in range(1, 6)])
        if not g1["self"]:
            print("  ⚠ G1 抓取自证失败 ⇒ 本组作废，不参与判据（G1a/G1b/G1c 记 SKIP）")
        else:
            t1 = g1["t1"]
            s.chk("G1a 贴地按住时**不抖**（逐帧位移 90 分位 ≤0.35px；跨度只当上界）",
                  t1["step90"] is not None and t1["step90"] <= 0.35 and t1["dxy"] <= 1.0,
                  "step90=%s stepmed=%s dxy=%s" % (t1["step90"], t1["stepmed"], t1["dxy"]))
            s.chk("G1b 贴地按住时姿态稳定（|Δθ| 中位 ≤0.002rad）",
                  t1["dth"] is not None and t1["dth"] <= 0.002, "dth=%s" % t1["dth"])
            # ★G1c 改挂 T2（松手静置）：用户看得见「有没有陷进去」的时刻是松手之后。
            s.chk("G1c 贴地**松手静置**后无可见穿透（≤0 = 不越界；几何尺子，§尺子失效）",
                  g1["t2"]["penmax"] is not None and g1["t2"]["penmax"] <= 0.5,
                  "T2 penmax=%s（T1=%s）" % (g1["t2"]["penmax"], t1["penmax"]))
        pg.wait_for_timeout(400)

        # ---------------- G2 贴墙角 ----------------
        g2 = press(pg, s, "G2 铰链拴住的方块被推到**墙角**（地面+右墙）", "__g2",
                   [(20 * i / 6, 25 * i / 6) for i in range(1, 7)])
        if not g2["self"]:
            print("  ⚠ G2 抓取自证失败 ⇒ 本组作废，不参与判据（G2a/G2b/G2c 记 SKIP）")
        else:
            t1, t2 = g2["t1"], g2["t2"]
            # ★★R131-63c：G2a 从「判据」降为「观测」。理由 = `_diag_r211.py` 实测该读数
            #   不可重复（同基线 3 次：0.82/0.16/0.15，另一基线 0.06/0.85/1.00，区间完全重叠）。
            #   判据只留在可重复的量上（§「抓不住的判据 = 噪声」）。原话症状的复现见文件头。
            print("  ○ G2a〔观测·不可重复，不设判据〕贴墙角按住期抖动：step90=%s dxy=%s stepMax=%s"
                  % (t1["step90"], t1["dxy"], t1.get("stepMax")))
            s.chk("G2b 贴墙角按住时姿态稳定（|Δθ| 中位 ≤0.002rad）",
                  t1["dth"] is not None and t1["dth"] <= 0.002, "dth=%s" % t1["dth"])
            # ★G2c 主判据：T2 松手静置 + **几何尺子**（见文件头 §失效一/§换尺子后的权威读数）。
            #   三条基线实测 29.29 / 6.10 / 0.00 单调 ⇒ 有判别力。
            s.chk("G2c 贴墙角**松手静置**后无可见穿透（≤0.5px；几何尺子，三条基线 29.29/6.10/0.00）",
                  t2["penmax"] is not None and t2["penmax"] <= 0.5,
                  "T2 penmax=%s（T1=%s）" % (t2["penmax"], t1["penmax"]))
        pg.wait_for_timeout(400)

        # ---------------- 负对照：不建铰链 ----------------
        # ★为什么负对照是**必需**的（_diag_r203~r206 的教训）：
        #   「B 底面越过 680」这个绝对几何量里，混着**指针把 B 按下去多少**的成分 ——
        #   真鼠标按下 25px 的位移会原样传给 B（抓取把 B 拉到指针处），于是负对照自己
        #   也报 +37.7px。不扣掉这个成分，任何绝对值都不能当判据。
        #   因此本组的正确读法是**差值**：pen(有铰链) − pen(无铰链) 才是铰链自己造成的越界。
        pg.evaluate("()=>window.__g1n()")
        pg.wait_for_timeout(1200)
        pg.evaluate("()=>window.__watch()")
        pg.wait_for_timeout(2000)
        ng_t1 = half_stats(rows(pg))
        pg.evaluate("()=>window.__unarm()")
        print("\n" + "-" * 70)
        print("NEG 负对照：同一几何但**不建铰链**（B 只是自由躺在边界上）")
        print("  NEG（静置后半窗）:", json.dumps(ng_t1, ensure_ascii=False))
        s.chk("NEGa 负对照本身不抖（否则「抖」来自边界而非「相连」，结论须重定界）",
              ng_t1["step90"] is not None and ng_t1["step90"] <= 0.35,
              "step90=%s dxy=%s" % (ng_t1["step90"], ng_t1["dxy"]))

        # ---------------- 变异体：给 G2c 的**几何穿透尺子**验牙 ----------------
        # 为什么这条必须有（§「判据要验牙」+「跑绿→变异→登记」）：
        #   G2c 是「≤0.5px」的上界守卫。若把 B **直接硬压进地面**（绕开产品物理，纯改位置），
        #   尺子必须立刻报警；打不红 ⇒ 尺子没牙、或没生效，G2c 的绿毫无意义。
        print("\n" + "-" * 70)
        print("MUT 变异体：把 B 硬压进地面 30px（绕开物理，**同一 evaluate 内原子取数**）")
        pg.evaluate("()=>window.__g2()")
        pg.wait_for_timeout(600)
        # ★原子取数（第一版栽在这）：`setPosition` 之后若跨 evaluate 等 120ms，
        #   `hingeSolve` 的 conPull 已经把它拉回销上（实测压 30px 后读到 654，比原 665 还高）
        #   ⇒ 变异体根本没生效，探针报「尺子没牙」而其实是变异没做到。
        # ★★为什么用「底面位移」而不是「预设 30px」校验（第二版栽在这）：
        #   ① 产品覆写了 `Matter.Body.setPosition`，硬压 30px 后 mb 落位 684.007（位移确实是 30）；
        #   ② 但变异前 B 的底面本来就离地 11px（B 被销吊着）⇒ penY=19 ≠ 30，
        #      若断言写死 `penY>20` 就会因「忘了扣初始间隙」而假红 —— 那是断言错，不是尺子错。
        #   正确口径：尺子必须**忠实等于底面相对地面顶面的越界量**（penY == bot − 680），
        #   且这个量必须随变异真的变化。这才是「尺子有牙」。
        mut = pg.evaluate("""()=>{var B=window.__B;var bot0=B.y+B.hh;
          Matter.Body.setPosition(B.mb,{x:B.mb.position.x,y:B.mb.position.y+30});
          B.y=B.mb.position.y;
          var r=window.__probe();
          r.bot0=+bot0.toFixed(3);
          r.dBot=+((B.y+B.hh)-bot0).toFixed(3);
          r.bot=+(B.y+B.hh).toFixed(3);
          return r;}""")
        print("  变异后 __probe() =", json.dumps(mut, ensure_ascii=False))
        d_ok = (mut.get("dBot") is not None and mut["dBot"] > 20.0)
        pen_ok = (mut.get("penY") is not None and mut.get("bot") is not None and
                  abs(mut["penY"] - (mut["bot"] - 680.0)) < 1e-6)
        s.chk("MUT G2c 的几何尺子必须报警（penY 忠实 = 底面 y − 680）且随变异真的变化"
              "（打不红 = 尺子没牙/没生效）",
              d_ok and pen_ok and mut["penY"] > 0,
              "底面 %.3f→%s（Δ=%s）｜ penY=%s（应 = 底面−680 = %.3f）"
              % (mut.get("bot0"), mut.get("bot"), mut.get("dBot"), mut.get("penY"),
                 (mut.get("bot") or 0) - 680.0))
        pg.wait_for_timeout(200)

        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
    print("\nDIAG_R106G_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
