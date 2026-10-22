# -*- coding: utf-8 -*-
"""R132-10v 验收：**触屏「按下即读 pointer」这条缺口**（采纳上游 PR#1 的修法）。

病：触屏没有 hover ⇒ pointerdown 之前不会有任何 pointermove ⇒ 任何在 pointerdown 里
    读全局 `pointer` 的处理都拿到**上一次**的坐标。此前只有 `gdDown` 与 `cv.pointerdown`
    两条入口各自补了刷新，`handle` / `rszHandle` 等仍是「按下即读」。
药：`document` 捕获阶段的 pointerdown 统一刷新（只写坐标）。

判据（全为末态 + 绝对量；**不动实现、只绑不变式**）：
  不变式：**任何 pointerdown 之后，全局 `pointer` 必须等于该次事件的坐标** ——
          对每一个「可按下表面」各量一次（面板字符 / 画布 / 回收站 / body）。
  V0 前提门：`pointer` 是对象、`#trash` 存在、`.char` 至少 1 个、`#cv` 存在
            （缺一个 ⇒ 那一项记 SKIP，不假绿）
  V1 ★核心：pointer 钉到 (100,100) → 往 `#trash` 派发 (900,800) 的 pointerdown
            ⇒ pointer 必须变成 (900,800)
  V2 往 `document.body` 派发 (311,222) ⇒ pointer 变成 (311,222)
  V3 ★真实触摸（CDP `Input.dispatchTouchEvent`，不是合成 PointerEvent）按下 ⇒ pointer 跟到触点
  V4 面板字符 `.char`（原 `gdDown` 入口）派发 (456,321) ⇒ pointer 跟到 (456,321)
  V5 画布 `#cv`（原 `cv.pointerdown` 入口）派发 (512,377) ⇒ pointer 跟到 (512,377)
  V6 pointer.x / pointer.y 仍是数值（防把对象写坏）
  V7 全程无 pageerror

★探针不许抛异常；每条判据都量末态 + 绝对量。
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

R = []


def chk(name, ok, detail=""):
    R.append((name, bool(ok), detail))
    print("%-6s %s   %s" % ("PASS" if ok else "FAIL", name, detail))


# ② 往指定元素（选择器：`#trash` / `#cv` / `#body` / `.char`）派发 pointerdown，
#    读回 pointer。全程**同一个 evaluate 内取完**，避免中途被产品帧循环改写。
DISPATCH = """(arg) => {
  var sel = arg.sel, x = arg.x, y = arg.y;
  var el = sel === '#body' ? document.body
         : (sel === '.char' ? document.querySelector('.char') : document.querySelector(sel));
  if (!el) return {err: 'no element ' + sel};
  var pd = new PointerEvent('pointerdown', {clientX:x, clientY:y, bubbles:true,
             cancelable:true, pointerId:2, pointerType:'touch', isPrimary:true});
  el.dispatchEvent(pd);
  return {sel: sel, want: {x:x, y:y}, got: {x: pointer.x, y: pointer.y}};
}"""

# 先用 pointermove 把 pointer 钉到 (100,100)（模拟「上一次手指的位置」）
PIN = """(arg) => {
  var pm = new PointerEvent('pointermove', {clientX:100, clientY:100, bubbles:true,
             cancelable:true, pointerId:1, pointerType:'touch', isPrimary:true});
  document.dispatchEvent(pm);
  return {x: pointer.x, y: pointer.y};
}"""

PTR = "() => ({x: pointer.x, y: pointer.y, tx: typeof pointer.x, ty: typeof pointer.y})"


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        ERR = []
        pg.on("pageerror", lambda e: ERR.append(str(e)))
        pg.goto(URL)
        pg.wait_for_function("typeof pointer === 'object'", timeout=30000)
        pg.wait_for_timeout(700)

        def ev(js, arg=None):
            """绝不让探针抛异常。"""
            try:
                return pg.evaluate(js, arg) if arg is not None else pg.evaluate(js)
            except Exception as e:
                return {"err": str(e)[:200]}

        def tap(sel, x, y):
            """先把 pointer 钉到 (100,100)（= 上一次手指位置），再按下 ⇒ 读回。"""
            p = ev(PIN)
            r = ev(DISPATCH, {"sel": sel, "x": x, "y": y})
            return p, r

        # ---------- V0 前提门 ----------
        pre = ev("() => ({p: typeof pointer, tr: !!document.getElementById('trash'),"
                 " cv: !!document.getElementById('cv'), bd: !!document.body,"
                 " ch: document.querySelectorAll('.char').length})")
        ok_pre = (pre.get("p") == "object" and pre.get("tr") and pre.get("cv")
                  and pre.get("bd") and (pre.get("ch") or 0) > 0)
        chk("V0 前提门：pointer 是对象 ∧ #trash/#cv/body/.char 都在", ok_pre, str(pre))

        # ---------- V1 ★核心：往 #trash 派发 ----------
        p1, r1 = tap("#trash", 900, 800)
        ok1 = (p1 == {"x": 100, "y": 100} and r1.get("got") == {"x": 900, "y": 800})
        chk("V1 往 #trash 派发 (900,800) 的 pointerdown ⇒ pointer 跟到 (900,800)", ok1,
            "钉位=%s 结果=%s" % (p1, r1))

        # ---------- V2 往 body 派发（另一组坐标） ----------
        p2, r2 = tap("#body", 311, 222)
        ok2 = (r2.get("got") == {"x": 311, "y": 222})
        chk("V2 往 body 派发 (311,222) ⇒ pointer 跟到 (311,222)", ok2, str(r2))

        # ---------- V3 ★真实触摸（CDP） ----------
        cdp = pg.context.new_cdp_session(pg)
        TX, TY = 700, 640
        try:
            cdp.send("Input.dispatchTouchEvent",
                     {"type": "touchStart", "touchPoints": [{"x": TX, "y": TY}]})
            pg.wait_for_timeout(80)
            p3 = ev(PTR)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            pg.wait_for_timeout(80)
        except Exception as e:
            p3 = {"err": str(e)[:200]}
        ok3 = (isinstance(p3.get("x"), (int, float)) and abs(p3["x"] - TX) <= 2
               and abs(p3["y"] - TY) <= 2)
        chk("V3 ★真实触摸按到 (%d,%d) ⇒ pointer 跟到触点" % (TX, TY), ok3, str(p3))

        # ---------- V4 面板字符 .char（原 gdDown 入口） ----------
        p4, r4 = tap(".char", 456, 321)
        ok4 = (r4.get("got") == {"x": 456, "y": 321})
        chk("V4 面板字符 .char 派发 (456,321) ⇒ pointer 跟到 (456,321)", ok4, str(r4))

        # ---------- V5 画布 #cv（原 cv.pointerdown 入口） ----------
        p5, r5 = tap("#cv", 512, 377)
        ok5 = (r5.get("got") == {"x": 512, "y": 377})
        chk("V5 画布 #cv 派发 (512,377) ⇒ pointer 跟到 (512,377)", ok5, str(r5))

        # ---------- V6 类型完好 ----------
        p6 = ev(PTR)
        chk("V6 pointer.x/y 仍为 number", p6.get("tx") == "number" and p6.get("ty") == "number",
            str(p6))

        # ---------- V7 无 pageerror ----------
        chk("V7 全程无 pageerror", not ERR, str(ERR[:3]))
        b.close()

    print("\n=== 汇总 ===")
    nf = [x for x in R if not x[1]]
    for n, ok, d in R:
        print("  %-6s %s" % ("PASS" if ok else "FAIL", n))
    print("\npass=%d fail=%d" % (len(R) - len(nf), len(nf)))
    print("R132_10V_TOUCHPTR_ALL_OK: %s" % (len(nf) == 0))


main()
