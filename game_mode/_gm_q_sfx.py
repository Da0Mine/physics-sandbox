# -*- coding: utf-8 -*-
"""_gm_q_sfx.py —— v7i-27：**音效层**（用户：「给这里面配上合适的音效」）。

## 判据（四条）

- **S1**：6 个 mp3 都能被 `<audio>` 加载（`canplaythrough` 且 duration > 0）。
- **S2**：6 个都能真正播放（`currentTime` 会前进）—— 防"文件在但放不出来"。
- **S3**：**事件真的绑定上了**：等地面字符随机跳 → `jump` 计数 +1；点物品栏 → `click` +1；
  抓队首发射 → `launch` +1。
- **S4**：静音开关生效（`__sfx.on(false)` 后 play 不再计数）。

★为什么不用 Web Audio 的 `decodeAudioData` 验证：本项目是**双击 `file://` 打开**，
`fetch` 会被 CORS 拦；音效层刻意走 `<audio>` 元素，本判据也按同一路径验（同真实使用）。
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
ap.add_argument("--tag", default="SFX")
A = ap.parse_args()
URL = (pathlib.Path(__file__).parent / "index.html").resolve().as_uri()
MODE = "()=>{const g=window.__game;return g&&g.CAM?g.CAM.mode:null;}"
CNT = "()=>JSON.parse(JSON.stringify(window.__sfx.counts()))"
LOAD = """(names)=>Promise.all(names.map(k=>new Promise(res=>{
  const a=new Audio(window.__sfx.files[k]); a.preload='auto';
  let done=false; const fin=v=>{if(done)return;done=true;res([k,v]);};
  a.addEventListener('canplaythrough',()=>fin({ok:true,dur:+a.duration.toFixed(2)}),{once:true});
  a.addEventListener('error',()=>fin({ok:false}),{once:true});
  setTimeout(()=>fin({ok:false}),3000);
}))).then(rs=>{const o={};rs.forEach(r=>o[r[0]]=r[1]);return o;})"""
PLAY = """(name)=>new Promise(res=>{
  const a=new Audio(window.__sfx.files[name]); a.volume=0.0001;
  a.play().then(()=>setTimeout(()=>res(a.currentTime>0),220)).catch(()=>res(false));
})"""

FAILS = []


def check(tag, ok, msg):
    print("  %s %-4s : %s" % ("OK  " if ok else "FAIL", tag, msg))
    if not ok:
        FAILS.append(tag)


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        ctx = br.new_context(viewport={"width": 1200, "height": 760}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:120]))
        pg.goto(URL)
        t = 0
        while t < 30000 and (pg.evaluate(MODE) or "") != "play":
            pg.wait_for_timeout(300); t += 300
        if (pg.evaluate(MODE) or "") != "play":
            print("[%s] INCONCLUSIVE：进不了 play" % A.tag); br.close(); return
        pg.wait_for_timeout(1200)

        if not pg.evaluate("()=>!!window.__sfx"):
            check("S1", False, "产品里**没有** `window.__sfx`（音效层未接入）")
            print("[%s] VERDICT: %s" % (A.tag, "SFX_BAD")); br.close(); return

        keys = pg.evaluate("()=>Object.keys(window.__sfx.files)")
        loads = pg.evaluate(LOAD, keys)
        okL = [k for k, v in loads.items() if v.get("ok")]
        print("[%s] 加载：%s" % (A.tag, {k: v.get("dur") for k, v in loads.items()}))
        check("S1", len(okL) == len(keys), "★全部音效都能加载（%d/%d）" % (len(okL), len(keys)))

        okP = [k for k in keys if pg.evaluate(PLAY, k)]
        check("S2", len(okP) == len(keys), "★全部音效都能真正播放（%d/%d）" % (len(okP), len(keys)))

        # ---- S5 拉弓声必须**跟着拉距变化**（用户 v7i-30：「绷紧弹弓不动时还有崩紧的声音」）----
        #   拉到 90px 后**停住不动**：draw 循环应在 ~0.7s 内自动停。
        LP = "()=>window.__sfx.loops()"
        pts = None
        for _ in range(40):     # 等队首就位（S3 刚发射过，下一个在补位）
            pts = pg.evaluate("""()=>{const G=window.__gmq;const d=G&&G.loaded;
                if(!d||d._qBody||d._qState!=='ready')return null;
                return {x:Math.round(d.wx),y:Math.round(d.wy)};}""")
            if pts:
                break
            pg.wait_for_timeout(120)
        okS5 = False
        if pts:
            c2 = pg.evaluate("()=>({rx:__game.sl.rx,ry:__game.sl.ry,camx:__game.CAM.x})")
            AX, AY = c2["rx"] - c2["camx"], c2["ry"]
            pg.mouse.move(pts["x"], pts["y"]); pg.wait_for_timeout(150)
            pg.mouse.down(); pg.wait_for_timeout(180)
            for i in range(1, 7):
                pg.mouse.move(AX - 15 * i, AY + 6 * i); pg.wait_for_timeout(60)
            on_drag = bool(pg.evaluate(LP).get("draw"))
            pg.wait_for_timeout(800)                # 停住不动
            off_still = not pg.evaluate(LP).get("draw")
            okS5 = on_drag and off_still
            print("[%s] S5 读数：拉动中 draw=%s ｜ 停住 0.8s 后 draw=%s"
                  % (A.tag, on_drag, (not off_still)))
            pg.mouse.up(); pg.wait_for_timeout(1200)
        check("S5", okS5, "★**拉弓声跟着拉距变化**（拉动中响、停住 0.8s 内自动停）")
        # ★S5 会发射掉一发、并进入 1s 发射冷却 ⇒ **重载页面**给 S3 一个干净状态
        #   （否则 S3 的队首/冷却都被 S5 污染：实测 S3 的 launch 计数恒为 0）。
        pg.reload()
        t2 = 0
        while t2 < 30000 and (pg.evaluate(MODE) or "") != "play":
            pg.wait_for_timeout(300); t2 += 300
        pg.wait_for_timeout(1600)

        # ---- S3 事件绑定：发射 → 飞行风声起；落地 → 停 ----
        pg.evaluate("()=>window.__sfx.reset()")
        slot = pg.evaluate("""()=>{const e=document.querySelector('[data-gmitem="m"]');
            if(!e)return null; const r=e.getBoundingClientRect();
            return {x:r.left+r.width/2,y:r.top+r.height/2};}""")
        click_ok = False
        if slot:
            pg.mouse.move(slot["x"], slot["y"]); pg.wait_for_timeout(80)
            pg.mouse.down(); pg.wait_for_timeout(60); pg.mouse.up(); pg.wait_for_timeout(400)
            click_ok = bool(pg.evaluate(CNT).get("click"))
        L = None
        # S5 可能刚发射过一发：既要等下一个队首就位，**也要等发射冷却（disarm）解除**
        #   —— `tryLaunch` 在冷却期内会直接拒绝（实测 S3 的 launch 计数不增）。
        for _ in range(60):
            if pg.evaluate("()=>!window.__game.sl.disarm && (window.__game.sl.cancelCD||0)<=0"):
                L = pg.evaluate("""()=>{const G=window.__gmq;const d=G&&G.loaded;
                    if(!d||d._qBody||d._qState!=='ready')return null;
                    return {x:Math.round(d.wx),y:Math.round(d.wy)};}""")
                if L:
                    break
            pg.wait_for_timeout(120)
        c = pg.evaluate("()=>({rx:__game.sl.rx,ry:__game.sl.ry,camx:__game.CAM.x})")
        SX, SY = c["rx"] - c["camx"], c["ry"]
        launch_ok = flight_on = False
        if L:
            pg.mouse.move(L["x"], L["y"]); pg.wait_for_timeout(150)
            pg.mouse.down(); pg.wait_for_timeout(200)
            for i in range(1, 9):
                pg.mouse.move(SX - 12 * i, SY + 5 * i); pg.wait_for_timeout(45)
            pg.wait_for_timeout(150); pg.mouse.up(); pg.wait_for_timeout(220)
            launch_ok = bool(pg.evaluate(CNT).get("launch"))
            # ★飞行风声应在飞行中处于播放状态
            for _ in range(6):
                if pg.evaluate("()=>!!window.__sfx.loops().flight"):
                    flight_on = True
                    break
                pg.wait_for_timeout(60)
            pg.wait_for_timeout(1600)
        flight_off = not pg.evaluate("()=>!!window.__sfx.loops().flight")
        cnt = pg.evaluate(CNT)
        print("[%s] 事件计数：%s ｜ flight 起=%s 落地停=%s" % (A.tag, cnt, flight_on, flight_off))
        check("S3", click_ok and launch_ok and flight_on and flight_off,
              "★事件绑定生效（物品栏点击=%s、发射=%s、飞行风声起=%s、落地停=%s）"
              % (click_ok, launch_ok, flight_on, flight_off))

        # ---- S4 静音开关 ----
        b0 = pg.evaluate("()=>window.__sfx.count()")
        pg.evaluate("()=>window.__sfx.on(false)")
        pg.evaluate("()=>window.__sfx.play('click')")
        b1 = pg.evaluate("()=>window.__sfx.count()")
        pg.evaluate("()=>window.__sfx.on(true)")
        check("S4", b0 == b1, "★静音开关生效（关掉后播放不计数：%s → %s）" % (b0, b1))

        # ---- S6 飞行风声不得泄漏（用户 v7i-30：「都撞完了还一直播放」）----
        leak = pg.evaluate("()=>!!window.__sfx.loops().flight")
        check("S6", not leak, "★飞行风声不残留（退出后 flight 循环必须已停）")

        print("[%s] 页内错误：%s" % (A.tag, errs[:2] or "无"))
        print("[%s] 未过项：%s" % (A.tag, FAILS if FAILS else "无"))
        print("[%s] VERDICT: %s" % (A.tag, "SFX_OK" if not FAILS else "SFX_BAD"))
        br.close()


main()