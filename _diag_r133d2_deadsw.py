# -*- coding: utf-8 -*-
"""诊断（只报 DONE，不入册）：R133d-2 —— 扫一遍「哪些实体的轨迹开关是死开关」。

对每类实体量四件事：
  ① 参数面板里**有没有**「运动轨迹」那一行（有 = 产品在邀请你点）
  ② 点开之后 `trailEnabled` 是否 True（= 开关自身生效了）
  ③ 强制让它动（直接写速度）后 `ent.trail` 点数是否增长
  ④ `trailFrozen` 是否为真（= 采样处 `continue`，永远不采）

★判据用「点数是否增长」这个**绝对量**，不看 `enabled` —— 正是这个分歧造成了
 「开关是开的、却没有轨迹」。
"""
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "index.html")
URL = "file:///" + TARGET.replace("\\", "/")
out = []


def say(s):
    print(s)
    out.append(s)


def arm(pg, key, mode):
    pg.evaluate("(a)=>{TOOL.mode=a.m;TOOL.armedKey=a.k;TOOL.cont=false;}", {"m": mode, "k": key})


def drag(pg, x0, y0, x1, y1):
    pg.mouse.move(x0, y0)
    pg.mouse.down()
    pg.mouse.move((x0 + x1) / 2, (y0 + y1) / 2, steps=5)
    pg.mouse.move(x1, y1, steps=5)
    pg.mouse.up()


CASES = [
    ("矩形", "shape:rect", "shape", (300, 120, 400, 200)),
    ("圆轨", "shape:ring", "shape", (560, 120, 700, 260)),
    ("杆", "device:rod", "device", (900, 150, 1060, 190)),
    ("绳", "device:rope", "device", (900, 300, 1040, 340)),
    ("弹簧", "device:spring", "device", (900, 450, 1040, 490)),
    ("传送带", "device:belt", "device", (300, 560, 520, 600)),
    ("地面", "device:ground", "device", (620, 620, 860, 660)),
]


def newbody(pg):
    return pg.evaluate("""()=>{var B=bodies[bodies.length-1];
      if(!B)return null;window.__K=B;
      return {kind:B.kind,wshape:B.wshape,isStatic:!!(B.mb&&B.mb.isStatic),fixed:!!B.fixed,
        frozen:trailFrozen(B),glyphs:(B.glyphs||[]).length};}""")


def trial(pg, label, tag_expr="window.__K", glyph=False):
    """openParams（可选带字母）→ 真点胶囊 → 强制运动 → 量点数增长。"""
    if glyph:
        pg.evaluate("""()=>{var B=window.__K;
          var g=(B.glyphs&&B.glyphs.length)?B.glyphs[0]:((B.mem&&B.mem.length)?B.mem[0]:null);
          if(g){window.__G=g;openParams(B,g);}else{openParams(B);}}""")
    else:
        pg.evaluate("()=>{openParams(window.__K);}")
    pg.wait_for_timeout(220)
    info = pg.evaluate("""()=>{
      var row=document.getElementById('ptrail');
      var T=(typeof trailTarget==='function')?trailTarget():null;
      return {row:!!row, sw:!!(row&&row.querySelector('.tsw')),
        tgIn:!!(T&&T.inBody), tgIsG:!!(T&&window.__G&&T===window.__G),
        tgIsB:!!(T&&T===window.__K)};}""")
    if not info["sw"]:
        say("   %-6s 无轨迹行（row=%s）  ⇒ 不邀请你点" % (label, info["row"]))
        return
    pg.evaluate("()=>{document.querySelector('#ptrail .tsw').click();}")
    pg.wait_for_timeout(150)
    before = pg.evaluate("""()=>{var t=trailTarget();
      return {en:!!trailEnabled(t), on:(typeof t.trailOn!=='undefined')?String(t.trailOn):'undefined',
        pts:t.trail?t.trail.length:0, frozen:trailFrozen(t),
        bEn:!!trailEnabled(window.__K), bOn:(typeof window.__K.trailOn!=='undefined')?String(window.__K.trailOn):'undefined'};}""")
    # 强制运动：给宿主体一个速度，让它持续位移 1.2s
    pg.evaluate("""()=>{var B=window.__K;
      var nudge=function(){try{
        if(B.mb&&B.mb.velocity){B.mb.velocity.x=6;}
        if(B.mb&&B.mb.isStatic===false){B.mb.isSleeping=false;}
      }catch(e){}};
      window.__nudge=setInterval(nudge,16);
      setTimeout(function(){clearInterval(window.__nudge);},1200);}""")
    pg.wait_for_timeout(1400)
    after = pg.evaluate("""()=>{var t=trailTarget();
      return {pts:t.trail?t.trail.length:0, bPts:window.__K.trail?window.__K.trail.length:0,
        tIsB:!!(t===window.__K)};}""")
    grew = after["bPts"] - before["pts"]
    say("   %-6s 作用对象=%-6s trailOn=%s enabled=%s frozen=%s ｜ 点数 %d → %d（体 %d）"
        % (label, ("字母" if info["tgIsG"] else ("体" if info["tgIsB"] else "其它")),
           before["on"], before["en"], before["frozen"], before["pts"], after["pts"], after["bPts"]))
    if before["en"] and after["bPts"] == 0:
        say("        ★★ 死开关：开关是开的（enabled=True）但**一个点都采不到**")
    elif before["on"] == "1" and after["bPts"] == 0:
        say("        ★★ 死开关：写进了这个对象的 trailOn=1，却一个点都没有")
    return grew


try:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1440, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(900)

        say("=== A. 逐类实体：死开关扫描 ===")
        for label, key, mode, box in CASES:
            pg.evaluate("()=>{closeParams();}")
            arm(pg, key, mode)
            if mode == "device":
                pg.evaluate("(k)=>{TOOL.device=k.split(':')[1];}", key)
            n0 = pg.evaluate("()=>bodies.length")
            drag(pg, *box)
            pg.wait_for_timeout(380)
            nb = newbody(pg)
            if not nb or pg.evaluate("()=>bodies.length") == n0:
                say("   %-6s 放置失败，跳过" % label)
                continue
            trial(pg, label)

        # ---------- B. 贴在体上的字母（用带字形的整体物件） ----------
        say("")
        say("=== B. 贴在体上的字母（整体物件 mg，glyphs/mem 非空）===")
        pg.evaluate("()=>{closeParams();}")
        w = pg.evaluate("""()=>{var x=spawnWhole(WHOLE_PRESETS[0],260,120);
          window.__K=x;return {kind:x.kind,glyphs:(x.glyphs||[]).length,mem:(x.mem||[]).length,
            isStatic:!!(x.mb&&x.mb.isStatic),frozen:trailFrozen(x)};}""")
        say("   物件：%s" % w)
        if w["glyphs"] or w["mem"]:
            trial(pg, "mg", glyph=True)
            # 也量一下：面板挂在**体**上时能否出轨迹（同一物件，对照组）
            pg.evaluate("()=>{closeParams();window.__K.trail=null;window.__K.trailLast=null;window.__K.trailOn=undefined;}")
            pg.wait_for_timeout(150)
            trial(pg, "mg体", glyph=False)
        else:
            say("   该物件没有字形，跳过")

        say("")
        say("PAGEERRORS: %s" % (errs if errs else "无"))
        br.close()
except Exception:
    say("!! 诊断异常（已吞掉）：")
    say(traceback.format_exc())

print("")
print("DONE")
