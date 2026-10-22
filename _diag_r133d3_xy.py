# -*- coding: utf-8 -*-
"""诊断（只报 DONE，不入册）：R133d-3 —— 拖拽放置的「形状」到底有没有在动、点数为什么停在 1。

要区分两种可能（不区分就会把夹具问题报成产品缺陷）：
  H1 夹具没真的推动它（`B.mb.velocity` 被物理步覆盖 / 体在睡）⇒ 点数停在 1 是**正常的**。
  H2 `B.x/B.y` 对「拖拽放置的形状」不随物理同步（只有 `B.mb.position` 在动）⇒
     `trailPush(B,B.x,B.y)` 每帧都因位移 < 2px 被拒 ⇒ **真是产品缺陷**。
判据：同时打印 `B.x/B.y` 与 `B.mb.position.x/y`，看两者是否一起变。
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


def sample(pg):
    return pg.evaluate("""()=>{var B=window.__B;
      return {nb:bodies.length, kind:B.kind, hasMb:!!B.mb,
        sleep:B.mb?!!B.mb.isSleeping:null,
        v:B.mb?[+(B.mb.velocity.x).toFixed(2),+(B.mb.velocity.y).toFixed(2)]:null,
        isStatic:B.mb?!!B.mb.isStatic:null,
        xy:[Math.round(B.x),Math.round(B.y)],
        mbxy:B.mb?[Math.round(B.mb.position.x),Math.round(B.mb.position.y)]:null,
        pts:B.trail?B.trail.length:0, on:String(B.trailOn)};}""")


try:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1440, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(900)

        pg.evaluate("()=>{TOOL.mode='shape';TOOL.armedKey='shape:rect';TOOL.cont=false;}")
        pg.mouse.move(300, 100)
        pg.mouse.down()
        pg.mouse.move(360, 160, steps=4)
        pg.mouse.move(420, 220, steps=4)
        pg.mouse.up()
        pg.wait_for_timeout(60)

        # 立刻开开关（趁它还在下落），避免"落地静止"这个混杂因子
        first = pg.evaluate("""()=>{window.__B=bodies[bodies.length-1];
          openParams(window.__B);
          var sw=document.querySelector('#ptrail .tsw');
          if(sw)sw.click();
          return {tgt:(trailTarget()===window.__B)?'体':'其它', on:String(window.__B.trailOn),
            sw:!!sw};}""")
        say("开开关：%s" % first)
        say("")
        say(" t(s)  B.x,B.y        mb.x,mb.y      v            sleep  pts")
        for i in range(11):
            s = sample(pg)
            say("  %4.2f  %-13s %-13s %-12s %-5s  %d" %
                (i * 0.15, s["xy"], s["mbxy"], s["v"], s["sleep"], s["pts"]))
            pg.wait_for_timeout(150)

        # 显式推一把（用 Matter 自己的 API，避免"我以为推了"）
        say("")
        push = pg.evaluate("""()=>{var B=window.__B;
          try{Matter.Body.setVelocity(B.mb,{x:8,y:-4});}catch(e){return 'ERR:'+e.message;}
          return {v:[B.mb.velocity.x,B.mb.velocity.y],sleep:!!B.mb.isSleeping};}""")
        say("显式 setVelocity：%s" % push)
        for i in range(6):
            pg.wait_for_timeout(150)
            s = sample(pg)
            say("  push%4.2f  %-13s %-13s %-12s %-5s  %d" %
                ((i + 1) * 0.15, s["xy"], s["mbxy"], s["v"], s["sleep"], s["pts"]))

        say("")
        say("PAGEERRORS: %s" % (errs if errs else "无"))
        br.close()
except Exception:
    say("!! 诊断异常（已吞掉）：")
    say(traceback.format_exc())

print("")
print("DONE")
