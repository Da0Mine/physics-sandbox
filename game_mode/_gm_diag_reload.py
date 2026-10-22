# -*- coding: utf-8 -*-
"""诊断（只量不改）：面板拖出的 m 落地成**游离态**后，再拖到弹弓为什么挂不上。

用户原话：「m 放到面板后，变成游离态后，再拖到弹弓处怎么拉不了，无法被识别，
而且也没有变成那样大小」。

复现路径：面板 m → 拖到画布空白处松手 → 等它落地 → 在它的**实际屏幕位置**再按下去
→ 拖到弹弓叉口 → 读 grab.kind / obj / isMass / sl.load。

用法：D:/python3.12.1/python.exe _gm_diag_reload.py
产物：_gm_diag_reload.png（最后一帧）
"""
import json
from playwright.sync_api import sync_playwright

URL = ("file:///D:/Workbuddy%20%E5%B7%A5%E4%BD%9C%E6%96%87%E4%BB%B6/"
       "2026-09-03-15-20-58/game_mode/index.html")
VW, VH = 1400, 900

STATE = """()=>{
  const g=window.__game; if(!g) return {noGame:true};
  const all=(typeof ALL!=='undefined')?ALL:[];
  const ms=all.filter(d=>!d.dead&&(d.ch==='m'||d.ch==='M')).map(d=>{
    const r=(d.el&&d.el.getBoundingClientRect)?d.el.getBoundingClientRect()
                                              :{left:0,top:0,width:0,height:0};
    return {ch:d.ch, type:d.type, state:d.state, hasBody:!!d.body,
            bodyKind:(d.body&&d.body.kind)||null, cat:d.cat,
            wx:Math.round(d.wx), wy:Math.round(d.wy),
            cx:Math.round(r.left+r.width/2), cy:Math.round(r.top+r.height/2),
            w:Math.round(d.w), h:Math.round(d.h),
            font:(d.el&&d.el.style.fontSize)||'',
            inFree:(typeof freeL!=='undefined')&&freeL.indexOf(d)>=0};
  });
  return {
    slX:Math.round(g.sl.x), restY:Math.round(g.sl.restY), groundY:Math.round(groundY),
    grab:{kind:(typeof grab!=='undefined'&&grab)?grab.kind:null,
          obj:(grab&&grab.obj)?(grab.obj.type||grab.obj.ch||grab.obj.kind||'?'):null,
          isMass:(grab&&grab.obj&&typeof isMass==='function')?isMass(grab.obj):null,
          objInGlyphs:(grab&&grab.obj&&grab.obj.body&&grab.obj.body.glyphs)
                        ?grab.obj.body.glyphs.indexOf(grab.obj):-9,
          objGlyphN:(grab&&grab.obj&&grab.obj.body&&grab.obj.body.glyphs)
                        ?grab.obj.body.glyphs.length:-1},
    slLoaded:!!g.sl.load, slPull:Math.round(g.sl.pull),
    nBody:bodies.length, nFree:(typeof freeL!=='undefined')?freeL.length:0,
    ms:ms
  };
}"""


def st(pg):
    return pg.evaluate(STATE)


def show(tag, s):
    if s.get("noGame"):
        print("[%s] __game 不存在" % tag)
        return
    print("[%s] grab=%s/%s isMass=%s objInGlyphs=%s objGlyphN=%s | slLoaded=%s pull=%s "
          "| nBody=%d nFree=%d | m 有 %d 个"
          % (tag, s["grab"]["kind"], s["grab"]["obj"], s["grab"]["isMass"],
             s["grab"]["objInGlyphs"], s["grab"]["objGlyphN"],
             s["slLoaded"], s["slPull"], s["nBody"], s["nFree"], len(s["ms"])))
    for i, m in enumerate(s["ms"]):
        print("        m[%d] type=%s state=%s hasBody=%s bodyKind=%s inFree=%s "
              "w=%s h=%s font=%s 屏幕=(%s,%s) wxwy=(%s,%s)"
              % (i, m["type"], m["state"], m["hasBody"], m["bodyKind"], m["inFree"],
                 m["w"], m["h"], m["font"], m["cx"], m["cy"], m["wx"], m["wy"]))


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": VW, "height": VH})
    ctx.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop');}catch(e){}")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(1300)

    a = st(pg)
    show("0 初始", a)

    if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
        tb = pg.evaluate("""()=>{const t=document.getElementById('panelToggle');
            const r=t.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2};}""")
        pg.mouse.click(tb["x"], tb["y"])
        pg.wait_for_timeout(500)

    # ---- 1) 面板 m 拖到画布空白处（不是弹弓），松手 ⇒ 变游离态 ----
    box = pg.evaluate("""()=>{
      const els=[...document.querySelectorAll('#panel .char')];
      const e=els.find(x=>x.textContent==='m')||els[0];
      const r=e.getBoundingClientRect();
      return {ch:e.textContent,x:r.left+r.width/2,y:r.top+r.height/2};}""")
    print("[1] 面板 m 屏幕位置 = (%.0f, %.0f)" % (box["x"], box["y"]))
    dst = (430.0, 300.0)
    pg.mouse.move(box["x"], box["y"])
    pg.mouse.down()
    for i in range(1, 15):
        pg.mouse.move(box["x"] + (dst[0] - box["x"]) * i / 14,
                      box["y"] + (dst[1] - box["y"]) * i / 14)
        pg.wait_for_timeout(16)
    pg.mouse.up()
    pg.wait_for_timeout(900)
    b = st(pg)
    show("1 松手后", b)
    pg.screenshot(path="_gm_diag_reload_1.png")

    # ---- 2) 在它的**实际屏幕位置**再按下去，拖到弹弓叉口 ----
    # ★必须排掉面板里的（state==='dock'）—— 否则会点到面板那一个，测的就不是这条路径了。
    live = [x for x in b.get("ms", []) if x.get("state") != "dock"]
    if live:
        m = live[0]
        sx, sy = float(m["cx"]), float(m["cy"])
    else:
        sx, sy = dst
    slx, sry = float(a["slX"]), float(a["restY"])
    print("[2] 第二次按下 = (%.0f, %.0f) → 弹弓叉口 (%.0f, %.0f)" % (sx, sy, slx, sry))
    pg.mouse.move(sx, sy)
    pg.mouse.down()
    pg.wait_for_timeout(60)
    show("2a 刚按下", st(pg))
    for i in range(1, 21):
        pg.mouse.move(sx + (slx - sx) * i / 20, sy + (sry - sy) * i / 20)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(250)
    c = st(pg)
    show("2b 拖到弹弓后", c)
    pg.screenshot(path="_gm_diag_reload_2.png")
    pg.mouse.up()
    pg.wait_for_timeout(400)
    show("3 松手后", st(pg))

    print("errors = %s" % (errs[:3] if errs else "无"))
    print("DIAG_DONE")
    br.close()
