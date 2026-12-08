# -*- coding: utf-8 -*-
"""第七批诊断：**视角运动期间拖动字符 ⇒ 定位偏移很远**（用户原话）。

根因（`index.html` 的 `pointer.x` 劫持 + 字符拖动链路的口径错配）：

```
Object.defineProperty(pointer,'x',{ get:()=>_pxRaw+CAM.x, set:v=>{_pxRaw=v;} });  // ★世界系
...
grab={kind:'letter',obj:d, gx:pointer.x-d.wx, ...}      // 抓取：世界 − 屏幕   ✗
L.wx = pointer.x - grab.gx;                             // 拖动：世界 − (世界−屏幕)
```

`d.wx` / `placeLetter()` / DOM 的 `left` 全是**屏幕系**（§十四）。两处都读 `pointer.x`
⇒ 相机静止时 `CAM.x` 是常量、相减**互相抵消**，结果恰好对（这就是历轮没发现它的原因）；
相机一动，`CAM.x` 每帧变化 Δ ⇒ `L.wx` 里就**多出一份 Δ** ⇒ 字符离开指针。

复现设计（★关键：**鼠标停住不动**）：
  ① 等 play（相机静止）；
  ② 从面板拖一个字符到画布固定点，**按住不放**；
  ③ 切产品自带的「建筑视图」（`CAM.mode='towerhold'`）⇒ 相机开始缓动（`CAM.x` 变 ~1500）；
  ④ 相机运动期间鼠标**一直不移动**，rAF 逐帧读字符的 `wx` 与 **DOM 中心**。

判据（**用户眼里的那个数**）：
  · 跟手 ⇒ 鼠标没动 ⇒ 字符 DOM 中心应当**恒 = 鼠标屏幕 x**（漂移 ≈ 0px）；
  · 修前 ⇒ 漂移 ≈ |ΔCAM.x|（相机走多远、字符就偏多远）。

用法：D:/python3.12.1/python.exe _gm_q_dragcam.py [--tag X --ch k --frames 120]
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
ap.add_argument("--tag", default="DRAGCAM")
ap.add_argument("--url", default=None, help="默认同目录 index.html；可指向备份做对照")
ap.add_argument("--ch", default="k", help="拖哪个字符（默认 k，避开 m/M 的弹弓路径）")
ap.add_argument("--hold-x", type=float, default=700.0, help="鼠标停住的屏幕 x")
ap.add_argument("--hold-y", type=float, default=380.0, help="鼠标停住的屏幕 y")
ap.add_argument("--frames", type=int, default=120, help="rAF 采样帧数（120 ≈ 2s）")
A = ap.parse_args()
if A.url:
    URL = A.url

CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode,x:Math.round(g.CAM.x)}:null;}"""

# ★`window.__lastDownLetter.d` 是产品**自带的**按下记录（gdDown 里写的），
#   用它拿到"正在被拖的那个字符"——不需要往产品里塞任何东西。
SAMPLE_JS = """(f)=>new Promise(res=>{
  const g=window.__game;
  const L=(window.__lastDownLetter&&window.__lastDownLetter.d)||null;
  const out=[];let n=0;
  const tick=()=>{
    const r=(L&&L.el&&L.el.getBoundingClientRect)?L.el.getBoundingClientRect():null;
    out.push({cam:+(g.CAM?g.CAM.x:0).toFixed(2),
              wx:(L&&L.wx!=null)?+L.wx.toFixed(2):null,
              dom:r?+(r.left+r.width/2).toFixed(2):null,
              grabbed:!!(L&&L.state==='grab')});
    if(++n<f)requestAnimationFrame(tick); else res(out);
  };
  tick();
})"""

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

    t = 0
    while t < 15000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
        pg.wait_for_timeout(150)
        t += 150
    assert (pg.evaluate(CAM_JS) or {}).get("m") == "play", "开场视角没回到 play"
    c0 = pg.evaluate(CAM_JS)
    print("[%s] play 就位：CAM.x=%s" % (A.tag, c0.get("x")))

    # ① 先**放一个**字符到画布（面板 dock 分支不写 `__lastDownLetter`，也不便于复现
    #    "拖画布上的字符"），松手后再**抓它**——用户原话正是「拖动**上面的**字符」。
    PM = pg.evaluate("""(ch)=>{const els=[...document.querySelectorAll('#panel .char')];
        const e=els.find(x=>x.textContent===ch)||els[0];
        const r=e.getBoundingClientRect();
        return {x:r.left+r.width/2,y:r.top+r.height/2,ch:e.textContent};}""", A.ch)
    print("[%s] 面板字符 '%s' 在 (%g,%g)" % (A.tag, PM["ch"], PM["x"], PM["y"]))
    pg.mouse.move(PM["x"], PM["y"])
    pg.mouse.down()
    for i in range(1, 21):
        pg.mouse.move(PM["x"] + (A.hold_x - PM["x"]) * i / 20,
                      PM["y"] + (A.hold_y - PM["y"]) * i / 20)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(150)
    pg.mouse.up()                      # ★松手：字符落在画布固定点
    pg.wait_for_timeout(250)
    # 诊断：看看刚拖出来的那个字符到底落在哪（拖着 `k` 的元素挂在 body 下）
    dump = pg.evaluate("""(a)=>{
      const out=[];
      for(const e of document.body.children){
        const r=e.getBoundingClientRect();
        if(r.width<=0||r.height<=0)continue;
        if(e.tagName==='CANVAS')continue;
        const t=(e.id||'')+'|'+((typeof e.className==='string')?e.className:'');
        if(/panel|hud|btn|menu|box|tip|bar/i.test(t))continue;
        if(r.width>240||r.height>240)continue;
        out.push({t:t.slice(0,26),ch:(e.textContent||'').trim().slice(0,3),
                  x:Math.round(r.left+r.width/2),y:Math.round(r.top+r.height/2),
                  w:Math.round(r.width),h:Math.round(r.height)});
      }
      return out;}""")
    print("[%s] 画布上的小元素 %d 个；刚放下的 '%s' ⇒ %s"
          % (A.tag, len(dump), A.ch,
             [d for d in dump if d["ch"] == A.ch][:2]))
    # ② 再抓它（走 freedom-letter 分支 ⇒ 会写 window.__lastDownLetter）
    #    ★抓取点用**实测落点**（松手点与落点不一定重合：`place()` 的锚点口径与 DOM 中心
    #      本来就可能差一截）——夹具绝不假设，一律读回来。
    #    ★★第十二批 追加（这**是探针 flake、不是产品问题**，见 FORK §25.8 记账）：
    #      同一份 `d12cd58c` 上，这支尺子 **reg3 绿、reg4 红**（红的那次抛
    #      `AssertionError: 没抓住字符`）。审量尺 ⇒ 这是**坐标时效**：
    #      松手之后那个字符还在**自由落体**，"读一次落点 → 再点下去"这两件事之间
    #      它已经又掉了一截 ⇒ 偶尔点空。**不改产品一个字节**，只把夹具做稳：
    #        ① **先等它停住**（DOM 中心 120ms 内位移 ≤1px，最多等 ~2.4s）；
    #        ② 点空就**重读落点重试**（抬起来再来一次，最多 4 次）—— 真人也是这么做的。
    #      ★不许用"点空了就跳过这条判据"来消除 flake：那会把真红（字符压根抓不住）一起吞掉。
    DUMP_JS = """(ch)=>{
      const out=[];
      for(const e of document.body.children){
        const r=e.getBoundingClientRect();
        if(r.width<=0||r.height<=0)continue;
        if(e.tagName==='CANVAS')continue;
        const t=(e.id||'')+'|'+((typeof e.className==='string')?e.className:'');
        if(/panel|hud|btn|menu|box|tip|bar/i.test(t))continue;
        if(r.width>240||r.height>240)continue;
        out.push({ch:(e.textContent||'').trim().slice(0,3),
                  x:Math.round(r.left+r.width/2),y:Math.round(r.top+r.height/2)});
      }
      return out.filter(d=>d.ch===ch);}"""
    GRAB_JS = ("()=>({g:!!(grab&&grab.kind==='letter'),k:grab?grab.kind:null,"
               "d:(window.__lastDownLetter&&window.__lastDownLetter.d)?"
               "window.__lastDownLetter.d.ch:null,"
               "state:(window.__lastDownLetter&&window.__lastDownLetter.d)?"
               "window.__lastDownLetter.d.state:null})")

    def char_center():
        c = pg.evaluate(DUMP_JS, A.ch)
        return (float(c[0]["x"]), float(c[0]["y"])) if c else None

    g1 = None
    for attempt in range(1, 5):
        prev = None
        for _ in range(20):                       # ① 等它停住
            cur = char_center()
            if cur is None:
                raise AssertionError("画布上没找到字符 '%s'" % A.ch)
            if prev and abs(cur[0] - prev[0]) <= 1 and abs(cur[1] - prev[1]) <= 1:
                break
            prev = cur
            pg.wait_for_timeout(120)
        A.hold_x, A.hold_y = char_center()
        pg.mouse.move(A.hold_x, A.hold_y)         # ② 点它
        pg.mouse.down()
        pg.wait_for_timeout(150)
        g1 = pg.evaluate(GRAB_JS)
        print("[%s] 第二次抓取（第 %d 次尝试）点 (%g,%g)：kind=%s ch=%s state=%s"
              % (A.tag, attempt, A.hold_x, A.hold_y, g1.get("k"), g1.get("d"), g1.get("state")))
        if g1.get("g"):
            break
        pg.mouse.up()
        pg.wait_for_timeout(120)
    assert g1.get("g"), "没抓住字符（共尝试 4 次）"

    # ③ 相机开始运动（产品自带的建筑视图缓动），**边运动边移动鼠标**。
    #    ★为什么必须动鼠标：字符拖动那段代码只在 `pointermove` 里跑；鼠标不动 ⇒
    #      根本没有指针事件 ⇒ 字符自然"不动"（看着像跟手，其实是没被更新）。
    #      真正要测的是**偏差 `字符DOM中心 − 鼠标屏幕x` 是否随 CAM.x 变化**。
    pg.evaluate("()=>{const g=window.__game;g.CAM.mode='towerhold';}")
    READ_JS = """()=>{const L=(window.__lastDownLetter&&window.__lastDownLetter.d)||null;
      const r=(L&&L.el&&L.el.getBoundingClientRect)?L.el.getBoundingClientRect():null;
      return {cam:+(window.__game.CAM?window.__game.CAM.x:0).toFixed(2),
              dom:r?+(r.left+r.width/2).toFixed(2):null,
              wx:(L&&L.wx!=null)?+L.wx.toFixed(2):null,
              gk:(typeof grab!=='undefined'&&grab)?grab.kind:null};}"""
    rows = []
    N, STEP = 20, 12.0
    for i in range(N + 1):
        mx = A.hold_x + STEP * i
        pg.mouse.move(mx, A.hold_y)
        pg.wait_for_timeout(45)
        r = pg.evaluate(READ_JS)
        r["mx"] = mx
        rows.append(r)
    pg.mouse.up()
    pg.wait_for_timeout(200)

    print("[%s] 采样 %d 步（鼠标 %g → %g，相机 CAM.x %g → %g）"
          % (A.tag, len(rows), rows[0]["mx"], rows[-1]["mx"], rows[0]["cam"], rows[-1]["cam"]))
    print("[%s] 抓取状态 kind：%s" % (A.tag, sorted({str(r["gk"]) for r in rows})))
    doms = [r["dom"] for r in rows if r["dom"] is not None]
    if not doms:
        print("[%s] ★没读到字符 DOM" % A.tag)
        print("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        br.close()
        raise SystemExit(0)
    # ★偏差 = 字符 DOM 中心 − 鼠标屏幕 x。跟手 ⇒ 恒定（只差一个"锚点/DOM 中心"的固有量）；
    #   不跟手 ⇒ 该偏差**跟着 CAM.x 线性漂**（漂多少 = 相机走了多少）。
    errs_ = [r["dom"] - r["mx"] for r in rows if r["dom"] is not None]
    print("[%s] 偏差 (字符DOM − 鼠标x)：首 %.1f  末 %.1f  **极差 %.1f px**"
          % (A.tag, errs_[0], errs_[-1], max(errs_) - min(errs_)))
    print("[%s] 同期 CAM.x 变化 = %.1f px" % (A.tag, rows[-1]["cam"] - rows[0]["cam"]))
    print("[%s] 逐点 (鼠标x, 相机x, 偏差)：%s"
          % (A.tag, " ".join("(%.0f,%.0f,%.0f)" % (r["mx"], r["cam"], r["dom"] - r["mx"])
                             for r in rows if r["dom"] is not None)))
    drift = max(errs_) - min(errs_)
    print("[%s] ⇒ 跟手偏差漂移 = %.1f px（期望 ≈0；修前应 ≈|ΔCAM.x|）" % (A.tag, drift))
    print("[%s] ⇒ 判定：%s" % (A.tag, "跟手 OK" if drift < 10 else "★偏移（未跟手）"))
    print("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
    br.close()
