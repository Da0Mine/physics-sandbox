# -*- coding: utf-8 -*-
"""R132-10n 验收：触摸版点选放置。真实触摸（CDP）。
判据（末态+绝对量，不看中间态）：
  A1 点面板 m(205,57) → 点画布 A(120,400) ⇒ m 的末态 wx/wy ≈ A（±6px）
  A2 再点画布 B(330,700) ⇒ m 不动（放置已完成，不跟手乱跑）
  A3 高亮 touch-pick 已清除、TOUCH_LETTER 归 null
  A4 面板里 m 的原位仍然有槽位（符号未从面板消失）
"""
import io, json, math
from playwright.sync_api import sync_playwright

P = "file:///D:/Workbuddy 工作文件/2026-09-03-15-20-58/index.html"
OUT = []
FAILS = []


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    OUT.append(s)


def chk(name, cond, detail=""):
    log(("  [PASS] " if cond else "  [FAIL] ") + name + "  " + detail)
    if not cond:
        FAILS.append(name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 412, "height": 915},
                        has_touch=True, is_mobile=True, device_scale_factor=2)
    pg = ctx.new_page()
    pg.goto(P)
    pg.wait_for_timeout(1200)
    pg.evaluate("()=>{try{localStorage.setItem('sandbox_ui_mode','touch')}catch(e){} }")
    pg.reload()
    pg.wait_for_timeout(1500)

    tg = pg.evaluate("""()=>{var t=document.getElementById('panelToggle');
        var r=t.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2};}""")
    cdp = ctx.new_cdp_session(pg)

    def tap(x, y):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
        pg.wait_for_timeout(60)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.wait_for_timeout(260)

    tap(tg["x"], tg["y"])
    pg.wait_for_timeout(700)

    docks = pg.evaluate("""()=>{
      var arr=[].slice.call(panel.querySelectorAll('.char'));
      return arr.map(function(e){var r=e.getBoundingClientRect();
        return {ch:e.textContent, x:Math.round(r.left+r.width/2), y:Math.round(r.top+r.height/2)};});
    }""")
    D = docks[0]
    log("DOCK", D["ch"], D["x"], D["y"])

    A = (120, 400)
    B = (330, 700)

    # ① 点面板符号 → ② 点画布 A
    tap(D["x"], D["y"])
    tap(*A)
    s = pg.evaluate("""(ch)=>{
      var o=null;
      for(var i=0;i<ALL.length;i++){var d=ALL[i];
        if(d.ch===ch&&d.state!=='dock'){o={state:d.state,wx:Math.round(d.wx),wy:Math.round(d.wy)};break;}}
      return {o:o, TL:(typeof TOUCH_LETTER!=='undefined'&&TOUCH_LETTER)?TOUCH_LETTER.ch:null,
              pick:(panel.querySelectorAll('.char.touch-pick').length),
              dockStill:(function(){var n=0,a=panel.querySelectorAll('.char');
                 for(var j=0;j<a.length;j++)if(a[j].textContent===ch)n++;return n;})()};
    }""", D["ch"])
    log("AFTER_PLACE", json.dumps(s, ensure_ascii=False))
    o = s["o"] or {}
    d1 = math.hypot((o.get("wx", -999)) - A[0], (o.get("wy", -999)) - A[1])
    chk("A1 落到点击处", o and d1 < 6, f"d={d1:.1f}px pos=({o.get('wx')},{o.get('wy')}) vs A{A}")
    chk("A3 选中态清干净", s["TL"] is None and s["pick"] == 0,
        f"TL={s['TL']} pick={s['pick']}")
    chk("A4 面板槽位仍在", s["dockStill"] >= 1, f"n={s['dockStill']}")

    # ② 再点 B：已放置完，不应再动
    tap(*B)
    s2 = pg.evaluate("""(ch)=>{for(var i=0;i<ALL.length;i++){var d=ALL[i];
        if(d.ch===ch&&d.state!=='dock')return {state:d.state,wx:Math.round(d.wx),wy:Math.round(d.wy)};}return null;}""",
        D["ch"])
    log("AFTER_TAP_B", json.dumps(s2, ensure_ascii=False))
    d2 = math.hypot(s2["wx"] - A[0], s2["wy"] - A[1]) if s2 else 999
    chk("A2 再点别处不跟手", s2 and d2 < 8, f"d={d2:.1f}px pos=({s2['wx']},{s2['wy']})")

    # A5 第二个符号也能正确放到另一处（独立复现）
    D2 = docks[1]
    tap(D2["x"], D2["y"])
    tap(200, 600)
    s3 = pg.evaluate("""(ch)=>{for(var i=0;i<ALL.length;i++){var d=ALL[i];
        if(d.ch===ch&&d.state!=='dock')return {state:d.state,wx:Math.round(d.wx),wy:Math.round(d.wy)};}return null;}""",
        D2["ch"])
    log("SECOND_SYM", D2["ch"], json.dumps(s3, ensure_ascii=False))
    d3 = math.hypot(s3["wx"] - 200, s3["wy"] - 600) if s3 else 999
    chk("A5 第二个符号落点正确", s3 and d3 < 6, f"d={d3:.1f}px pos=({s3['wx']},{s3['wy']})")

    pg.screenshot(path="_diag_r412_shot.png")
    b.close()

log("")
log("RESULT: %d PASS / %d FAIL" % (5 - len(FAILS), len(FAILS)))
log("ALL_OK:", len(FAILS) == 0)
io.open("_diag_r412_out.txt", "w", encoding="utf-8").write("\n".join(OUT))
