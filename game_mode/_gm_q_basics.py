# -*- coding: utf-8 -*-
"""_gm_q_basics.py —— 游戏基础功能判据（v7i-45）。

## 判据（七条）
- **B1** 暂停：Esc 后 `GAME.paused=true` 且 `TIME_SCALE=0`（真暂停），遮罩显示。
- **B2** 继续：再按 Esc 恢复 `TIME_SCALE` 原值、遮罩隐藏。
- **B3** HUD 暂停按钮可用（点它进暂停）。
- **B4** 设置面板可开、控制方式可切换（`UI_MODE` 跟着变）。
- **B5** 重置进度弹确认框；点「取消」不改存档。
- **B6** 首次引导显示；关掉后写 `gm_guide_seen=1`。
- **B7** 全局错误兜底：抛一个未捕获异常，角落提示浮层出现。

★这些是"任何一款完整游戏都该有"的基础件，不能只靠肉眼看。
"""
import argparse
import pathlib
import sys

from playwright.sync_api import sync_playwright

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="BASICS")
A = ap.parse_args()
URL = (pathlib.Path(__file__).parent / "index.html").resolve().as_uri()
MODE = "()=>{const g=window.__game;return g&&g.CAM?g.CAM.mode:null;}"
S = """()=>{const G=window.__gmGame;
  const on=(id)=>{const e=document.getElementById(id);
    return e?e.classList.contains('gm-on'):'missing';};
  return {screen:G.screen, paused:G.paused,
          ts:(typeof TIME_SCALE==='number'?TIME_SCALE:'n/a'),
          pause:on('gm-pause'), settings:on('gm-settings'), confirm:on('gm-confirm'),
          guide:on('gm-guide'), err:on('gm-err'),
          uimode:(typeof UI_MODE==='string'?UI_MODE:'n/a'),
          saved:localStorage.getItem('gm_save'),
          guideSeen:localStorage.getItem('gm_guide_seen')};}"""

FAILS = []


def check(tag, ok, msg):
    print("  %s %-4s : %s" % ("OK  " if ok else "FAIL", tag, msg))
    if not ok:
        FAILS.append(tag)


def center(pg, sel):
    return pg.evaluate("""(s)=>{const e=document.querySelector(s);
        if(!e)return null;const r=e.getBoundingClientRect();
        return {x:r.left+r.width/2,y:r.top+r.height/2};}""", sel)


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';"
                            "localStorage.removeItem('gm_guide_seen');}catch(e){}")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:150]))
        pg.goto(URL)
        t = 0
        while t < 30000 and (pg.evaluate(MODE) or "") != "play":
            pg.wait_for_timeout(300); t += 300
        if (pg.evaluate(MODE) or "") != "play":
            print("[%s] INCONCLUSIVE：进不了 play" % A.tag); br.close(); return
        pg.wait_for_timeout(1000)

        pg.evaluate("()=>window.__gmStartLevel('L1')")
        pg.wait_for_timeout(900)
        s = pg.evaluate(S)
        check("B6", s["guide"] is True,
              "★首次进入关卡显示操作引导（guide=%s）" % s["guide"])
        pg.evaluate("()=>{const e=document.getElementById('gm-guide-ok');"
                    "if(e)e.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}));}")
        pg.wait_for_timeout(300)
        s = pg.evaluate(S)
        check("B6b", s["guide"] is False and s["guideSeen"] == "1",
              "★引导可关闭且记录 gm_guide_seen（seen=%s）" % s["guideSeen"])

        # ---- B1 暂停 ----
        pg.keyboard.press("Escape"); pg.wait_for_timeout(400)
        s = pg.evaluate(S)
        check("B1", s["paused"] is True and s["ts"] == 0 and s["pause"] is True,
              "★Esc 暂停：paused=%s TIME_SCALE=%s 遮罩=%s"
              % (s["paused"], s["ts"], s["pause"]))

        # ---- B2 继续 ----
        pg.keyboard.press("Escape"); pg.wait_for_timeout(400)
        s = pg.evaluate(S)
        check("B2", s["paused"] is False and s["ts"] == 1 and s["pause"] is False,
              "★Esc 继续：paused=%s TIME_SCALE=%s" % (s["paused"], s["ts"]))

        # ---- B3 HUD 按钮 ----
        b = center(pg, "#gm-hud-pause")
        okB3 = False
        if b:
            pg.mouse.click(b["x"], b["y"]); pg.wait_for_timeout(400)
            s = pg.evaluate(S)
            okB3 = (s["paused"] is True and s["pause"] is True)
        check("B3", okB3, "★HUD 暂停按钮可进暂停")

        # ---- B4 设置 + 控制方式 ----
        b = center(pg, "#gm-pause-settings")
        pg.mouse.click(b["x"], b["y"]); pg.wait_for_timeout(400)
        s = pg.evaluate(S)
        okOpen = (s["settings"] is True)
        b2 = center(pg, "#gm-ctl-touch")
        pg.mouse.click(b2["x"], b2["y"]); pg.wait_for_timeout(400)
        s2 = pg.evaluate(S)
        okTouch = (s2["uimode"] == "touch")
        b3 = center(pg, "#gm-ctl-desktop")
        pg.mouse.click(b3["x"], b3["y"]); pg.wait_for_timeout(350)
        s3 = pg.evaluate(S)
        check("B4", okOpen and okTouch and s3["uimode"] == "desktop",
              "★设置可开、控制方式可切换（touch=%s → desktop=%s）"
              % (okTouch, s3["uimode"]))

        # ---- B5 重置确认 + 取消 ----
        saved_before = s3["saved"]
        b = center(pg, "#gm-set-reset")
        pg.mouse.click(b["x"], b["y"]); pg.wait_for_timeout(400)
        s = pg.evaluate(S)
        okConfirm = (s["confirm"] is True)
        bn = center(pg, "#gm-confirm-no")
        pg.mouse.click(bn["x"], bn["y"]); pg.wait_for_timeout(350)
        s2 = pg.evaluate(S)
        check("B5", okConfirm and s2["confirm"] is False and s2["saved"] == saved_before,
              "★重置弹确认框、取消不改存档")

        # ---- B7 错误兜底 ----
        pg.evaluate("()=>{setTimeout(function(){throw new Error('判据测试异常');},0);}")
        pg.wait_for_timeout(700)
        s = pg.evaluate(S)
        check("B7", s["err"] is True, "★未捕获异常会弹出角落提示")

        print("[%s] 页内错误（含上面那条测试异常）：%d" % (A.tag, len(errs)))
        print("[%s] 未过项：%s" % (A.tag, FAILS if FAILS else "无"))
        print("[%s] VERDICT: %s" % (A.tag, "BASICS_OK" if not FAILS else "BASICS_BAD"))
        br.close()


main()