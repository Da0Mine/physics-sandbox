# -*- coding: utf-8 -*-
"""_verify_r142_pmdrag.py —— R142 新功能「参数面板空白处可拖动」的守卫（真鼠标，**已入册 CORE**）。

被测：`index.html` 的 `#pbox`（参数面板）——**空白处**按住可拖动整块面板。

口径（与产品同一真源，别造第二套）：
  · 位置真源 = `pbox.style.left/top`（`openParams()` 写的、`clampParamPanel()` 夹的）。
  · 「空白」判据 = `pointerdown` 落点**不在** `input/button/select/textarea/svg/.pcontacts` 里。
  · 面板用产品自己的入口打开（`GD + placeLetter + promoteFreeLetter + openParams`），
    **不合成 pointer 事件**给产品监听器 —— 拖动一律走 Playwright 真鼠标。

判据：
  P1 从**标题**（空白）按下拖 (dx,dy) ⇒ 面板位移 == 鼠标位移（±3px）
  P2 松手后**隔几帧位置不回弹**（与 `clampParamPanel()` 每帧复收不打架）
  P6 这次空白拖动**不改任何参数值**（拖面板 ≠ 调参）
  P7 拖完面板**仍开着**（document 那条「点面板外才关」的早退仍生效）
  P9 ★拖动**中途**重画 `#prows`（模拟 `renderParamPanel`/`updateParamContacts` 的 innerHTML 重建）
     ⇒ 仍**跟手**。这条专钉「指针捕获必须挂在 `pbox` 自己身上」这个决定：
     挂在被重建的子节点上 ⇒ 一重建就断流，后面全部 pointermove 收不到。
  P3 ★从**滑杆**上按下拖动 ⇒ 面板**纹丝不动** ∧ 滑杆值**确实变了**（控件通道没被抢）
  P5 往视口外拖 ⇒ 面板被**夹在窗口内**（不跑丢）
  P4 `✕` 仍能关掉面板（空白拖动没把关闭入口弄坏）

用法：
    /d/python3.12.1/python.exe -u _verify_r142_pmdrag.py                 # 测 index.html（CORE 用这条）
    /d/python3.12.1/python.exe -u _verify_r142_pmdrag.py <其它.html>      # ★负对照臂（改前备份）
末行：`R142PMDRAG_ALL_OK: True/False`
★★**双版本标定（L071）已实测**：正臂 12/12 绿；改前备份 `backups/index_20261013_R142_pre_pmdrag.html`
   ⇒ **P1 / P9 红**（面板纹丝不动 `0.0,0.0`）⇒ 尺子有判别力。
★**牙** = `_mut_r142_pmdrag.py`（把排除表里的 `input` 拿掉 ⇒ 拖滑杆也会拖面板 ⇒ P3 必红）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

JS_OPEN = r"""
()=>{
  var d=GD('m');
  d.cat=1;d.pop=0;d.state='free';d.wx=520;d.wy=300;d.vx=0;d.vy=0;
  if(freeL.indexOf(d)<0)freeL.push(d);
  placeLetter(d);
  var B=promoteFreeLetter(d);
  if(!B)return {err:'promote-null'};
  window.__D=d;window.__B=B;
  openParams(B,d);
  return {ids:paramDefForLetter(B,d), on:pbox.classList.contains('on')};
}
"""

JS_RECT = r"""
()=>{
  var r=pbox.getBoundingClientRect();
  function mid(sel){var e=pbox.querySelector(sel);if(!e)return null;
    var q=e.getBoundingClientRect();return [q.left+q.width/2,q.top+q.height/2];}
  var rg=pbox.querySelector('#prows input[type=range]');
  var rgr=rg?rg.getBoundingClientRect():null;
  return {on:pbox.classList.contains('on'),
          l:r.left,t:r.top,w:r.width,h:r.height,r:r.right,b:r.bottom,
          styleL:pbox.style.left,styleT:pbox.style.top,
          titleMid:mid('.ptitle'),valMid:mid('.pval'),
          range:rgr?{x:rgr.left,y:rgr.top,w:rgr.width,h:rgr.height}:null,
          rangeVal:rg?rg.value:null,
          vw:window.innerWidth,vh:window.innerHeight};
}
"""

JS_REBUILD = r"""
()=>{ renderParamPanel(); return {n:document.querySelectorAll('#prows input').length}; }
"""

with Suite(viewport=(1280, 860), html=HTML) as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_function("typeof openParams === 'function'", timeout=30000)
    pg.wait_for_timeout(700)

    o = pg.evaluate(JS_OPEN)
    pg.wait_for_timeout(250)
    st = pg.evaluate(JS_RECT)
    s.chk("前提：参数面板已打开且落在视口内",
          o.get("on") is True and st["on"] and st["l"] > 0 and st["t"] > 0
          and st["r"] <= st["vw"] and st["b"] <= st["vh"],
          "open=%s rect=[%.0f,%.0f,%.0f,%.0f] 视口=%dx%d"
          % (o.get("on"), st["l"], st["t"], st["w"], st["h"], st["vw"], st["vh"]))
    s.chk("前提：面板里有滑杆（P3 要用）", st["range"] is not None, str(st["range"]))

    # ---------- P1 / P2 / P6 / P7：空白（标题）处拖动 ----------
    gx, gy = st["titleMid"]
    DX, DY = 120, 90
    val0 = st["rangeVal"]
    pg.mouse.move(gx, gy)
    pg.wait_for_timeout(60)
    pg.mouse.down()
    pg.wait_for_timeout(40)
    for i in range(1, 9):
        pg.mouse.move(gx + DX * i / 8.0, gy + DY * i / 8.0)
        pg.wait_for_timeout(20)
    pg.wait_for_timeout(60)
    pg.mouse.up()
    pg.wait_for_timeout(120)
    a = pg.evaluate(JS_RECT)
    mdl, mdt = a["l"] - st["l"], a["t"] - st["t"]
    s.chk("P1 空白（标题）处拖动 ⇒ 面板位移 == 鼠标位移",
          abs(mdl - DX) <= 3 and abs(mdt - DY) <= 3,
          "鼠标 (%d,%d) vs 面板 (%.1f,%.1f)" % (DX, DY, mdl, mdt))

    pg.wait_for_timeout(450)          # 隔几帧（clampParamPanel 每帧复收）
    b = pg.evaluate(JS_RECT)
    s.chk("P2 松手后位置不回弹（与 clampParamPanel 每帧复收不打架）",
          abs(b["l"] - a["l"]) <= 0.6 and abs(b["t"] - a["t"]) <= 0.6,
          "%.1f,%.1f -> %.1f,%.1f" % (a["l"], a["t"], b["l"], b["t"]))
    s.chk("P6 空白拖动不改参数值（拖面板 ≠ 调参）",
          b["rangeVal"] == val0,
          "滑杆值 %s -> %s" % (val0, b["rangeVal"]))
    s.chk("P7 拖完面板仍开着（点面板外才关的那条早退仍生效）", b["on"] is True, str(b["on"]))

    # ---------- P9：拖动**中途**重画 #prows ----------
    gx2, gy2 = b["titleMid"]
    pg.mouse.move(gx2, gy2)
    pg.wait_for_timeout(50)
    pg.mouse.down()
    pg.wait_for_timeout(40)
    pg.mouse.move(gx2 + 30, gy2 + 10)
    pg.wait_for_timeout(40)
    mid1 = pg.evaluate(JS_RECT)
    rb = pg.evaluate(JS_REBUILD)                # ← 模拟 renderParamPanel 的 innerHTML 重建
    pg.wait_for_timeout(40)
    pg.mouse.move(gx2 + 80, gy2 + 40)
    pg.wait_for_timeout(40)
    mid2 = pg.evaluate(JS_RECT)
    pg.mouse.up()
    pg.wait_for_timeout(80)
    moved_after_rebuild = mid2["l"] - mid1["l"]
    s.chk("P9 拖动中途重画 #prows 后仍跟手（指针捕获挂在 pbox 自己身上）",
          abs(moved_after_rebuild - 50) <= 4 and abs((mid2["t"] - mid1["t"]) - 30) <= 4,
          "重建后这一段位移 = (%.1f,%.1f)，期望 (50,30)；#prows 控件 %d 个"
          % (moved_after_rebuild, mid2["t"] - mid1["t"], rb.get("n", -1)))

    # ---------- P3：滑杆拖动 ⇒ 面板不动、值变 ----------
    c = pg.evaluate(JS_RECT)
    rg = c["range"]
    sx, sy = rg["x"] + rg["w"] / 2, rg["y"] + rg["h"] / 2
    l0, t0 = c["l"], c["t"]
    pg.mouse.move(sx, sy)
    pg.wait_for_timeout(50)
    pg.mouse.down()
    pg.wait_for_timeout(60)
    v0 = pg.evaluate(JS_RECT)["rangeVal"]
    for i in range(1, 7):
        pg.mouse.move(sx + 45 * i / 6.0, sy)
        pg.wait_for_timeout(20)
    pg.mouse.up()
    pg.wait_for_timeout(150)
    d = pg.evaluate(JS_RECT)
    s.chk("P3 从滑杆拖动 ⇒ 面板纹丝不动", abs(d["l"] - l0) <= 0.6 and abs(d["t"] - t0) <= 0.6,
          "面板 %.1f,%.1f -> %.1f,%.1f" % (l0, t0, d["l"], d["t"]))
    s.chk("P3b 滑杆本身仍可用（值确实变了）", d["rangeVal"] != v0,
          "值 %s -> %s" % (v0, d["rangeVal"]))

    # ---------- P5：往视口外拖 ⇒ 夹在窗口内 ----------
    e = pg.evaluate(JS_RECT)
    gx3, gy3 = e["titleMid"]
    pg.mouse.move(gx3, gy3)
    pg.wait_for_timeout(50)
    pg.mouse.down()
    pg.wait_for_timeout(40)
    pg.mouse.move(e["vw"] - 2, e["vh"] - 2)     # 一路拖到右下角外
    pg.wait_for_timeout(80)
    pg.mouse.up()
    pg.wait_for_timeout(200)
    f = pg.evaluate(JS_RECT)
    s.chk("P5 拖到视口外 ⇒ 面板被夹在窗口内（不跑丢）",
          f["l"] >= 0 and f["t"] >= 0 and f["r"] <= f["vw"] and f["b"] <= f["vh"],
          "rect=[%.0f,%.0f,%.0f,%.0f] 视口=%dx%d" % (f["l"], f["t"], f["r"], f["b"],
                                                      f["vw"], f["vh"]))

    # ---------- P4：✕ 仍能关 ----------
    cb = pg.evaluate("()=>{var q=document.getElementById('pclose').getBoundingClientRect();"
                     "return [q.left+q.width/2,q.top+q.height/2];}")
    pg.mouse.move(cb[0], cb[1])
    pg.wait_for_timeout(50)
    pg.mouse.down()
    pg.wait_for_timeout(40)
    pg.mouse.up()
    pg.wait_for_timeout(200)
    s.chk("P4 ✕ 仍能关掉面板（且按下时不触发拖动）",
          pg.evaluate("()=>pbox.classList.contains('on')") is False,
          "on=%s" % pg.evaluate("()=>pbox.classList.contains('on')"))

    s.chk("全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))

print("R142PMDRAG_ALL_OK:", not s.failed)
