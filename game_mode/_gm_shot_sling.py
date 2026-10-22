# -*- coding: utf-8 -*-
"""弹弓特写：给人工复核用的证据图（裁剪 + 3 倍渲染），并顺便量一次绘制成本。

★为什么要单独一个脚本：探针给的是 1080 宽的全景图，弹弓只有 ~100px 高，
  木纹/皮筋这种细节在里面根本看不清 —— 而"好不好看"只能靠放大看。

产出：
  _gm_sling_a.png  静止态（未装填）
  _gm_sling_b.png  装填 + 拉开态
"""
import pathlib
from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()
# ★★弹弓特写区域必须**运行时算**（2026-10-07 修）：
#   第四批把 play 态机位改成「弹弓居中」⇒ 弹弓的**世界 x=170** 被相机画到
#   **屏幕 `170 − CAM.x`**（1280 宽 ⇒ `camSlingTarget=170−640=−470` ⇒ 屏幕 **640**）。
#   原来这里写死 `x=60`（= 170−110）是**相机还在 0 位的年代**的值 ⇒ 改机位后特写拍到的是空地，
#   而拖动目标同样写死 170 ⇒ 「拖到空地却装填成功」——两个错**同时**发生、恰好抵消，所以旧版全绿。
BOX_Y, BOX_H, BOX_HALF_W = 520, 250, 110
def sling_box(sx):
    return {"x": sx - BOX_HALF_W, "y": BOX_Y, "width": 2 * BOX_HALF_W, "height": BOX_H}

# ★踩过的坑：面板里 'm' 的位置**不能硬编码**。第一版写死 (1176,57)（那是 1400 宽窗口下的
#   实测值），而这个脚本用 1280 宽 + DPR3 ⇒ 面板列数/换行不同，坐标点到了空处 ⇒
#   loaded 恒为 False、两张特写图长得一模一样（都是静止态）。必须像探针那样**运行时量**。
PANEL_M_JS = """()=>{
  const els=[...document.querySelectorAll('#panel .char')];
  const e=els.find(x=>x.textContent==='m')||els[0];
  const r=e.getBoundingClientRect();
  return {x:r.left+r.width/2, y:r.top+r.height/2, ch:e.textContent, y0:r.top};
}"""

# 画一帧 drawSling 的耗时（3 倍 DPR 下更容易看出问题）
COST = """()=>{
  const g=window.__game; if(!g) return null;
  const t0=performance.now(); let n=0;
  for(let i=0;i<200;i++){ if(window.__gameSling) window.__gameSling(); n++; }
  return {hasHook: n>0, ms: +((performance.now()-t0)/1).toFixed(2)};
}"""

# ★★开场视角动画（第三批新增）：镜头先滑到建筑、停 1.15s、再滑回弹弓才进 play。
#   而 `tickLoad` 开头就是 `if(CAM.mode!=='play'){…return;}` —— 动画期间装填被**有意**拒绝。
#   所以特写脚本必须等到 play 再拖，否则 loaded 恒 False、两张特写又都是静止态。
#   （上一版就踩过一次同类坑：面板坐标硬编码 ⇒ 两张图"看起来正常"其实都没装填。）
CAMJS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode,x:Math.round(g.CAM.x)}:null;}"""

# ★★弹弓的**屏幕锚点**（2026-10-07 修）：世界 `sl.rx=170` 会被相机平移 ⇒ 屏幕上它在
#   `sl.rx − CAM.x`。产品与探针的装填判据现在**都在屏幕系比对**，所以拖动必须落到这个 x。
#   ★原来的写法 `(170, 588)` 是"拿世界坐标当鼠标坐标"，属**假绿**（见文件头 BOX 注释）。
SLINGJS = """()=>{const g=window.__game; if(!g) return null;
  const rx=(g.sl&&g.sl.rx!=null)?g.sl.rx:170;
  const ry=(g.sl&&g.sl.ry!=null)?g.sl.ry:588;
  const cx=(g.CAM&&g.CAM.x!=null)?g.CAM.x:0;
  return {rx:rx, ry:ry, cam:Math.round(cx), sx:Math.round(rx-cx), sy:Math.round(ry)};}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=3)
    ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(1500)

    # 面板若被折到屏外（触屏模式）⇒ 真实点一次把手展开（同探针的兜底）
    if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
        tb = pg.evaluate("""()=>{const t=document.getElementById('panelToggle');
            const r=t.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2};}""")
        pg.mouse.click(tb["x"], tb["y"])
        pg.wait_for_timeout(500)

    PM = pg.evaluate(PANEL_M_JS)
    assert PM["y"] > 0, "面板字符仍在屏外（y=%s）" % PM["y"]

    # 等开场视角动画走完（见 CAMJS 注释）—— 到不了 play 就别往下走
    t = 0
    while t < 15000 and (pg.evaluate(CAMJS) or {}).get("m") != "play":
        pg.wait_for_timeout(150)
        t += 150
    assert (pg.evaluate(CAMJS) or {}).get("m") == "play", \
        "开场视角没回到 play（%s），装填判据不成立" % pg.evaluate(CAMJS)

    # ★拖动的目标必须是弹弓的**屏幕位**，不是世界 170（见 SLINGJS 注释）
    S = pg.evaluate(SLINGJS)
    assert S and S.get("sx"), "读不到弹弓屏幕锚点：%s" % S
    SX, SY = S["sx"], S["sy"]
    BOX = sling_box(SX)
    print("弹弓 世界 x=%s → 机位 CAM.x=%s → **屏幕 x=%s**（特写框 x=%d..%d）"
          % (S["rx"], S["cam"], SX, BOX["x"], BOX["x"] + BOX["width"]))

    pg.screenshot(path="_gm_sling_a.png", clip=BOX)

    # 拖一个 m 挂上去，再拉开
    pg.mouse.move(PM["x"], PM["y"])
    pg.mouse.down()
    for i in range(1, 17):
        pg.mouse.move(PM["x"] + (SX - PM["x"]) * i / 16,
                      PM["y"] + (SY - PM["y"]) * i / 16)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(140)
    st0 = pg.evaluate("()=>{const g=window.__game;return {loaded:!!g.sl.load};}")
    for i in range(1, 14):
        pg.mouse.move(SX + (-130) * i / 13, SY + 48 * i / 13)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(160)
    st = pg.evaluate("()=>{const g=window.__game;return {loaded:!!g.sl.load,pull:Math.round(g.sl.pull),"
                     "font:(g.sl.load&&g.sl.load._bigFont)||0};}")
    pg.screenshot(path="_gm_sling_b.png", clip=BOX)
    # ★断言而不是只打印：不装填成功时两张图会"看起来正常"（都是静止态），
    #   人工复核时极易被当成"木纹没问题"放过去。
    assert st["loaded"], "m 没挂上弹弓（panelM=%s, 拖到屏幕 x=%d, loaded=%s）" % (PM, SX, st0)
    assert st["pull"] > 0, "挂上了但没拉开（pull=%s）" % st["pull"]
    print("面板 m @ (%d,%d) → 落点屏幕 x=%d  装填/拉开状态 = %s   errors=%s"
          % (PM["x"], PM["y"], SX, st, errs[:2] if errs else "无"))
    br.close()
