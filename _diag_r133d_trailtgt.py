# -*- coding: utf-8 -*-
"""诊断（只报 DONE，不入册）：R133d —— 「开了轨迹开关却没轨迹」到底卡在哪。

用户原话：「为什么我打开了轨迹开关，但是那个的运动还是没有轨迹呢？」

三条候选（都要量，不许推断）：
  C1 面板作用对象是**贴在体上的字母**（`inBody&&body`）—— 采样显式跳过它，
     而体的 `trailOn` 仍是 undefined ⇒ 两边都不出轨迹。
  C2 作用对象是**冻结体**（`fixed` / `mb.isStatic`，如传送带、圆轨默认固定）——
     `trailFrozen` 直接 continue ⇒ 连点都不采。
  C3 只是**物体静止**（位移 < TRAIL_MIN_SEG）⇒ 采了但没新点、旧点 1.6s 后淡光 ⇒ 看着像没有。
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
    pg.mouse.move((x0 + x1) / 2, (y0 + y1) / 2, steps=6)
    pg.mouse.move(x1, y1, steps=6)
    pg.mouse.up()


def last_body(pg):
    return pg.evaluate("""()=>{var B=bodies[bodies.length-1];
      return B?{n:bodies.length,kind:B.kind,wshape:B.wshape,isStatic:!!(B.mb&&B.mb.isStatic),
        fixed:!!B.fixed,glyphs:(B.glyphs||[]).length,mem:(B.mem||[]).length,
        hasRing:!!B.rad,x:Math.round(B.x),y:Math.round(B.y)}:null;}""")


def probe_target(pg):
    """读「面板里那一行是否存在」「作用对象是谁」「开之后谁被点亮」。"""
    return pg.evaluate("""()=>{
      var row=document.getElementById('ptrail');
      var t=(typeof trailTarget==='function')?trailTarget():null;
      return {row:!!row,
        sw:!!(row&&row.querySelector('.tsw')),
        swOn:!!(row&&row.querySelector('.tsw')&&row.querySelector('.tsw').classList.contains('on')),
        tgtTag:t?((t.kind||'?')+':'+(t.ch||t.txt||t.glyph||'')):null,
        tgtIn:!!(t&&t.inBody), tgtBody:(t&&t.body)?'y':'n',
        tgtOn:(t&&typeof t.trailOn!=='undefined')?String(t.trailOn):'undefined'};}""")


def state(pg, body_expr="window.__B", tgt_expr="null"):
    return pg.evaluate("""(a)=>{
      var B=window.__B, T=window.__T;
      return {bOn:(typeof B.trailOn!=='undefined')?String(B.trailOn):'undefined',
        tOn:T?((typeof T.trailOn!=='undefined')?String(T.trailOn):'undefined'):'-',
        bEn:!!trailEnabled(B), tEn:T?!!trailEnabled(T):false,
        bPts:B.trail?B.trail.length:0,
        frozen:trailFrozen(B)};}""", {"b": 0, "t": 0})


try:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1440, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(900)

        say("== 基线：产品 md5 自述 ==")
        say("   TRAIL_CFG = %s" % pg.evaluate("()=>JSON.stringify(TRAIL_CFG)"))

        # ---------- 放一个矩形（真实拖拽，走用户真路径） ----------
        arm(pg, "shape:rect", "shape")
        drag(pg, 520, 140, 660, 280)
        pg.wait_for_timeout(400)
        b = last_body(pg)
        say("")
        say("== 放置结果 ==")
        say("   %s" % b)

        # ---------- C1a：面板挂在**体**上 ----------
        pg.evaluate("()=>{window.__B=bodies[bodies.length-1];openParams(window.__B);}")
        pg.wait_for_timeout(400)
        p0 = probe_target(pg)
        say("")
        say("== C1a 体面板 ==")
        say("   行存在=%s 胶囊=%s 初始开态=%s ｜ 作用对象=%s" %
            (p0["row"], p0["sw"], p0["swOn"], p0["tgtTag"]))
        if p0["sw"]:
            pg.locator("#ptrail .tsw").click()
            pg.wait_for_timeout(300)
            s = state(pg)
            say("   点胶囊后：体 trailOn=%s 体 enabled=%s ｜ 体点数=%d frozen=%s" %
                (s["bOn"], s["bEn"], s["bPts"], s["frozen"]))

        # 让体动起来（自由落体已经在下落）；等它出门点数
        pg.wait_for_timeout(1200)
        s2 = state(pg)
        say("   落体 1.2s 后：体点数=%d enabled=%s" % (s2["bPts"], s2["bEn"]))

        # ---------- C1b：面板挂在**贴在体上的名字字母**上 ----------
        g = pg.evaluate("""()=>{var B=window.__B;
          var cand=(B.glyphs&&B.glyphs.length)?B.glyphs[0]:((B.mem&&B.mem.length)?B.mem[0]:null);
          if(!cand)return null;window.__G=cand;
          openParams(B,cand);return {inBody:!!cand.inBody,hasBody:!!cand.body,
            tag:(cand.kind||'?')+':'+(cand.ch||cand.txt||cand.glyph||'')};}""")
        pg.wait_for_timeout(400)
        say("")
        say("== C1b 贴在体上的字母面板 ==")
        if not g:
            say("   （这个体没有字母，跳过）")
        else:
            say("   挑中的字母：%s inBody=%s hasBody=%s" % (g["tag"], g["inBody"], g["hasBody"]))
            p1 = probe_target(pg)
            say("   行存在=%s 胶囊=%s ｜ 作用对象=%s（tgtInBody=%s tgtHasBody=%s）" %
                (p1["row"], p1["sw"], p1["tgtTag"], p1["tgtIn"], p1["tgtBody"]))
            if p1["sw"]:
                pg.locator("#ptrail .tsw").click()
                pg.wait_for_timeout(300)
                p2 = probe_target(pg)
                s3 = state(pg)
                say("   ★点胶囊后：**字母** trailOn=%s ｜ **体** trailOn=%s（体 enabled=%s）" %
                    (p2["tgtOn"], s3["bOn"], s3["bEn"]))
                say("   ★字母能不能被采样：inBody=%s ⇒ 采样处 `if(d.inBody||d.body)continue`" % p2["tgtIn"])
                pg.wait_for_timeout(1200)
                s4 = state(pg)
                say("   ★再等 1.2s：体点数=%d ｜ 字母 trail 点数=%s" %
                    (s4["bPts"], pg.evaluate("()=>window.__G.trail?window.__G.trail.length:0")))

        # ---------- C2：冻结体（传送带） ----------
        pg.wait_for_timeout(200)
        arm(pg, "device:belt", "device")
        pg.evaluate("()=>{TOOL.device='belt';}")
        drag(pg, 400, 560, 620, 600)
        pg.wait_for_timeout(500)
        belt = pg.evaluate("""()=>{var B=bodies[bodies.length-1];
          if(!B)return null;window.__K=B;openParams(B);
          return {kind:B.kind,isStatic:!!(B.mb&&B.mb.isStatic),fixed:!!B.fixed,
            frozen:trailFrozen(B)};}""")
        pg.wait_for_timeout(400)
        say("")
        say("== C2 冻结体面板（传送带） ==")
        if not belt:
            say("   （没放上，跳过）")
        else:
            say("   体：%s" % belt)
            p3 = probe_target(pg)
            say("   行存在=%s 胶囊=%s ｜ 作用对象=%s" % (p3["row"], p3["sw"], p3["tgtTag"]))
            if p3["sw"]:
                pg.locator("#ptrail .tsw").click()
                pg.wait_for_timeout(300)
                s5 = pg.evaluate("""()=>{var B=window.__K;
                  return {on:(typeof B.trailOn!=='undefined')?String(B.trailOn):'undefined',
                    en:!!trailEnabled(B),frozen:trailFrozen(B),pts:B.trail?B.trail.length:0};}""")
                say("   ★点胶囊后：trailOn=%s enabled=%s frozen=%s 点数=%d" %
                    (s5["on"], s5["en"], s5["frozen"], s5["pts"]))
                pg.wait_for_timeout(1200)
                s6 = pg.evaluate("()=>{var B=window.__K;return B.trail?B.trail.length:0;}")
                say("   ★再等 1.2s：点数=%d（frozen=true ⇒ 恒 0）" % s6)

        say("")
        say("PAGEERRORS: %s" % (errs if errs else "无"))
        br.close()
except Exception:
    say("!! 诊断异常（已吞掉）：")
    say(traceback.format_exc())

print("")
print("DONE")
