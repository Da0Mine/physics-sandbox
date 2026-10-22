# -*- coding: utf-8 -*-
"""_shot_r133f.py —— R133f 五条需求的**截图自测**（只出图，绝不改产品）。

纪律：UI 改动必须截图自测。本脚本只读产品 + 出 PNG，不改任何文件、不入册。

出图清单（对应五条需求）：
  01 电脑版也有面板把手          ← 需求(1)「手机电脑版都一样，都有那个」
  02 电脑版整页（上下文）
  03 参数面板里的展开块 `.tpane` ← 需求(4)「原来参数面板打开次级菜单」
  04 面板整块（展开态上下文）
  05 轨迹丝滑渐隐                ← 需求(2)「我要的是丝滑的…而不是一段一段的消失」
  06 撞碎后 0.4s 残影还在        ← 需求(3)「为什么用力撞到墙壁后，轨迹会自动关闭？」
  07 撞碎后 2.0s 残影已淡到快没
  08 窄屏 390 也把手（两版一致）

★取景框一律由 `getBoundingClientRect()` **运行时反推**，不写死坐标（面板几何规则不在
  前段样表里，写死必错）。★每个动作独立 try：任何一步失败只打印，**不抛异常**。
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")
OUT = lambda n: os.path.join(HERE, n)

FAILS = []


def shot(pg, path, clip=None, sel=None):
    """出图；失败只登记，不抛。"""
    try:
        if sel:
            pg.locator(sel).screenshot(path=OUT(path), timeout=8000)
        else:
            pg.screenshot(path=OUT(path), clip=clip)
        print("  ✓ %s" % path)
        return True
    except Exception as e:
        FAILS.append("%s: %s" % (path, str(e)[:110]))
        print("  ✗ %s <- %s" % (path, str(e)[:110]))
        return False


try:
    with sync_playwright() as pw:
        b = pw.chromium.launch()

        # ================= 桌面 1440x900 =================
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
        pg.wait_for_timeout(800)

        # ★★必须显式切电脑版：`isTouchDevice()` 在无头 Chromium 里恒真（有 ontouchstart）
        #   ⇒ 默认 auto 会被判成触屏、面板初始就是收起的。`applyUIModeClasses` 也要手调
        #   （`setUIMode` 自己不调它）。见 L068 / `_verify_r133_trail_ui.py` U19。
        pg.evaluate("""()=>{ if(typeof setUIMode==='function')setUIMode('desktop');
          if(typeof applyUIModeClasses==='function')applyUIModeClasses(); return true;}""")
        pg.wait_for_timeout(500)

        # ---- 需求(1)：把手几何 ----
        g = pg.evaluate("""()=>{
          var tg=document.getElementById('panelToggle'),pan=document.getElementById('panel'),
              box=document.getElementById('pbox'),cv=document.getElementById('cv');
          var R=function(e){if(!e)return null;var r=e.getBoundingClientRect();
            return {l:Math.round(r.left),t:Math.round(r.top),r:Math.round(r.right),
                    b:Math.round(r.bottom),w:Math.round(r.width),h:Math.round(r.height)};};
          var t=R(tg),p=R(pan);
          return {tg:t,pan:p,cv:R(cv),
            tgDisplay:tg?getComputedStyle(tg).display:null,
            tgVis:(t&&t.w>0&&t.h>0),
            isTouchUI:document.body.classList.contains('touch-ui'),
            folded:document.body.classList.contains('touch-panel-folded'),
            tgOpenCls:tg?tg.classList.contains('open'):null,
            innerW:window.innerWidth}}""")
        print("① 把手(电脑版): 可见=%s display=%s 尺寸=%dx%d 位置=(%s,%s) 反白=%s"
              % (g["tgVis"], g["tgDisplay"], g["tg"]["w"], g["tg"]["h"],
                 g["tg"]["l"], g["tg"]["t"], g["tgOpenCls"]))
        print("   面板 rect=%s ｜ 画布 rect=%s" % (g["pan"], g["cv"]))
        print("   touch-ui=%s 折叠=%s（电脑版都应为 False）"
              % (g["isTouchUI"], g["folded"]))

        t = g["tg"]
        cw = g["innerW"]
        clip_top = {"x": max(0, t["l"] - 380), "y": 0,
                    "width": min(420, cw - max(0, t["l"] - 380)),
                    "height": min(190, 900)}
        shot(pg, "_shot_r133f_01_handle_desktop.png", clip=clip_top)
        shot(pg, "_shot_r133f_02_page_desktop.png")

        # ---- 需求(4)：面板里的展开块 `.tpane` ----
        #   夹具用 `mkBoundary`（U1~U9 同款：一直在 bodies 里、没有 mb ⇒ 不算 frozen ⇒ 出这行）
        pg.evaluate("""()=>{
          if(typeof clearAll==='function')clearAll();
          var o=shapeOutline('rect',430,240,150,150);
          var A=mkBoundary(o.pts,{shape:o.shape});
          window.__A=A; openParams(A); return true;}""")
        pg.wait_for_timeout(1400)
        row0 = pg.evaluate("""()=>{var w=document.getElementById('ptrail');
          var pane=w?w.querySelector('.tpane'):null;
          return {row:!!w, pane:pane?pane.className:null,
                  btn:(w&&w.querySelector('[data-trailappear]'))?
                      w.querySelector('[data-trailappear]').textContent:null};}""")
        print("③ 展开前: 行在=%s 展开块 class=%r 按钮=%r" % (row0["row"], row0["pane"], row0["btn"]))
        try:
            pg.locator("#ptrail [data-trailappear]").click(timeout=8000)
        except Exception as e:
            FAILS.append("点外观: %s" % str(e)[:100])
        pg.wait_for_timeout(400)
        u3 = pg.evaluate("""()=>{
          var w=document.getElementById('ptrail'),pane=w?w.querySelector('.tpane'):null;
          var btn=w?w.querySelector('[data-trailappear]'):null;
          var pb=document.getElementById('pbox');
          var out={on:pane?pane.classList.contains('on'):null, btn:btn?btn.textContent:null,
                   tgtIsA:(typeof TRAIL_TGT!=='undefined')&&TRAIL_TGT===window.__A,
                   nctl:pane?pane.querySelectorAll('button,input').length:null};
          if(pane&&pb){var pr=pane.getBoundingClientRect(),br=pb.getBoundingClientRect();
            out.insidePane=(pr.left>=br.left-2&&pr.right<=br.right+2&&
                            pr.top>=br.top-2&&pr.bottom<=br.bottom+2);
            out.pr={l:Math.round(pr.left),t:Math.round(pr.top),w:Math.round(pr.width),
                    h:Math.round(pr.height)};}
          var pan=document.getElementById('panel');
          if(pan){var r=pan.getBoundingClientRect();
            out.panRect={l:Math.round(r.left),t:Math.round(r.top),w:Math.round(r.width),
                         h:Math.round(r.height)};}
          return out;}""")
        print("   展开后: on=%s 按钮=%r 作用对象==面板物体:%s 控件数=%s ｜ 在面板框内=%s"
              % (u3["on"], u3["btn"], u3["tgtIsA"], u3["nctl"], u3.get("insidePane")))
        print("   pbox 内展开块 rect=%s ｜ panel rect=%s" % (u3.get("pr"), u3.get("panRect")))
        shot(pg, "_shot_r133f_03_tpane_open.png", sel="#panel")
        if u3.get("pr"):
            pr = u3["pr"]
            # 展开块 + 上面一行（label=运动轨迹）一起入镜
            clip_pane = {"x": max(0, pr["l"] - 30), "y": max(0, pr["t"] - 40),
                         "width": min(pr["w"] + 60, cw - max(0, pr["l"] - 30)),
                         "height": min(pr["h"] + 60, 900 - max(0, pr["t"] - 40))}
            shot(pg, "_shot_r133f_04_pane_zoom.png", clip=clip_pane)

        # ---- 需求(2)：轨迹丝滑（逐帧位移 ⇒ 每帧落 1 点，走满透明度量程）----
        #   ★为什么必须逐帧推：`trailPush` 是「每帧最多 1 点 + 两轴位移都<2px 丢弃」，
        #     「瞬移式」夹具只能产出十几个点 ⇒ 相邻色带跳变天然很大，判据会退化成量夹具。
        #   ★放在画布**下半部**（y≈650）取景：右上角是符号面板，避免被 UI 压住。
        pg.evaluate("""()=>{
          if(typeof closeParams==='function')closeParams();
          if(typeof clearAll==='function')clearAll();
          GRAV=0;
          var S=spawnWhole(WHOLE_PRESETS[0],330,650);
          window.__S=S; S.trailOn=1;
          /* 长寿命 ⇒ 一条扫过整屏的连续渐隐带（老点接近全透明、新点不透明） */
          S.trailCfg={color:'#111111',dash:false,life:6,fade:true};
          window.__MX=330; window.__MOVE=1;
          (function loop(){
            if(!window.__MOVE)return;
            var B=window.__S;
            if(B){
              window.__MX+=3.0;
              if(window.__MX>1180)window.__MX=1180;
              /* 正弦起伏：让轨迹是曲线而不是直线，渐变更直观 */
              B.x=window.__MX;
              B.y=650-55*Math.sin((window.__MX-330)/120);
              B.vx=0;B.vy=0;
            }
            requestAnimationFrame(loop);
          })();
          return true;}""")
        pg.wait_for_timeout(3200)
        pg.evaluate("()=>{window.__MOVE=0;return true;}")
        pg.wait_for_timeout(150)
        tr = pg.evaluate("""()=>{var B=window.__S,L=(B&&B.trail)||[];
          var xs=L.map(function(p){return p.x;}),ys=L.map(function(p){return p.y;});
          return {n:L.length, x0:(L.length?Math.round(Math.min.apply(null,xs)):0),
                  x1:(L.length?Math.round(Math.max.apply(null,xs)):0),
                  y0:(L.length?Math.round(Math.min.apply(null,ys)):0),
                  y1:(L.length?Math.round(Math.max.apply(null,ys)):0),
                  en:!!trailEnabled(B)};}""")
        print("⑤ 丝滑轨迹: 点数=%d（应 ~250）跨度 x[%d,%d] y[%d,%d] enabled=%s"
              % (tr["n"], tr["x0"], tr["x1"], tr["y0"], tr["y1"], tr["en"]))
        clip_tr = {"x": max(0, tr["x0"] - 30), "y": max(0, tr["y0"] - 40),
                   "width": min(tr["x1"] - tr["x0"] + 60, cw - max(0, tr["x0"] - 30)),
                   "height": min(tr["y1"] - tr["y0"] + 80, 900 - max(0, tr["y0"] - 40))}
        shot(pg, "_shot_r133f_05_trail_smooth.png", clip=clip_tr)
        shot(pg, "_shot_r133f_05b_trail_full.png")

        # ---- 需求(3)：撞碎后残影继续淡出 ----
        pg.evaluate("""()=>{ window.__S.trailCfg={color:'#111111',dash:false,life:2.5,fade:true};
          return true;}""")
        pg.wait_for_timeout(120)
        before = pg.evaluate("""()=>({pts:(window.__S.trail?window.__S.trail.length:0),
          inBodies:bodies.indexOf(window.__S)})""")
        pg.evaluate("()=>{try{shatter(window.__S,'split');}catch(e){return 'ERR:'+e;} return true;}")
        pg.wait_for_timeout(400)
        s1 = pg.evaluate("""()=>({inBodies:bodies.indexOf(window.__S),
          pts:(window.__S.trail===null?-1:(window.__S.trail?window.__S.trail.length:-2)),
          retired:(typeof retiredTrails!=='undefined')?retiredTrails.length:-1})""")
        print("⑥ 撞碎: 撞前点=%d 在bodies=%d → 撞后 在bodies=%s 体上点=%s 退役表=%d 条"
              % (before["pts"], before["inBodies"], s1["inBodies"], s1["pts"], s1["retired"]))
        shot(pg, "_shot_r133f_06_shatter_0p4s.png", clip=clip_tr)
        pg.wait_for_timeout(1600)
        s2 = pg.evaluate("""()=>({retired:(typeof retiredTrails!=='undefined')?retiredTrails.length:-1,
          pts:(window.__S.trail===null?-1:(window.__S.trail?window.__S.trail.length:-2))})""")
        print("   撞后 2.0s（> 寿命 2.5 的一半）: 退役表=%d 条 体上点=%s"
              % (s2["retired"], s2["pts"]))
        shot(pg, "_shot_r133f_07_shatter_2s.png", clip=clip_tr)
        pg.wait_for_timeout(1400)
        s3 = pg.evaluate("""()=>({retired:(typeof retiredTrails!=='undefined')?retiredTrails.length:-1})""")
        print("   撞后 3.4s（> 寿命 2.5）: 退役表=%d 条（应 0=已过期清理）" % s3["retired"])
        shot(pg, "_shot_r133f_07b_shatter_gone.png", clip=clip_tr)

        print("  PAGEERRORS:", errs if errs else "无")
        pg.close()

        # ================= 窄屏 390x844（需求(1) 两版一致）=================
        pg2 = b.new_page(viewport={"width": 390, "height": 844})
        e2 = []
        pg2.on("pageerror", lambda e: e2.append(str(e)))
        pg2.goto(URL)
        pg2.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
        pg2.wait_for_timeout(900)
        g2 = pg2.evaluate("""()=>{
          var tg=document.getElementById('panelToggle'),pan=document.getElementById('panel');
          var t=tg?tg.getBoundingClientRect():null, p=pan?pan.getBoundingClientRect():null;
          return {vis:!!(t&&t.width>0&&t.height>0), w:t?Math.round(t.width):0,
                  h:t?Math.round(t.height):0, l:t?Math.round(t.left):0, t:t?Math.round(t.top):0,
                  display:tg?getComputedStyle(tg).display:null,
                  isTouchUI:document.body.classList.contains('touch-ui'),
                  folded:document.body.classList.contains('touch-panel-folded'),
                  panTop:p?Math.round(p.top):null,
                  openCls:tg?tg.classList.contains('open'):null}}""")
        print("⑧ 窄屏 390: 把手可见=%s display=%s 尺寸=%dx%d 位置=(%s,%s)"
              % (g2["vis"], g2["display"], g2["w"], g2["h"], g2["l"], g2["t"]))
        print("   touch-ui=%s（窄屏 auto 判触屏=正常）折叠=%s 面板 top=%s 把手反白=%s"
              % (g2["isTouchUI"], g2["folded"], g2["panTop"], g2["openCls"]))
        shot(pg2, "_shot_r133f_08_handle_390.png")
        print("  PAGEERRORS(390):", e2 if e2 else "无")
        pg2.close()
        b.close()

    print()
    print("SHOT_FAILS:", FAILS if FAILS else "无")
    print("SHOT_R133F_DONE")
except Exception as ex:      # ★截图脚本也不许把异常甩给调用方
    print("SHOT_R133F_ERROR:", type(ex).__name__, ex)
