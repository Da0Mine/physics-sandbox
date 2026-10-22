# -*- coding: utf-8 -*-
"""R132-10v 验牙：`_verify_r132_10v_touchptr.py` 的判据有没有牙。

做法：把产品复制一份，**只删掉**那一行全局捕获刷新，
对「真产品」与「变异体」各跑同一段判据，期望：
    真产品 = 全绿（8/8）
    变异体 = **V1 / V2 红**（`#trash` 与 `body` 这两条当时**没有任何入口**刷新 pointer）
★V3/V4/V5 在变异体上仍应为绿 —— 因为画布与字符那两条入口**改前就有**各自的刷新
  （`cv.pointerdown` / `gdDown`）。若变异体把它们也打红，说明判据绑错了东西。
★全程只读真 index.html，绝不写回。
"""
import io, os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.path.join(HERE, "index.html")
MUT = os.path.join(HERE, "_tmp_mut_touchptr.html")

ANCHOR = ("document.addEventListener('pointerdown',function(e){"
          "pointer.x=e.clientX;pointer.y=e.clientY;},true);")

DISPATCH = """(arg) => {
  var sel = arg.sel, x = arg.x, y = arg.y;
  var el = sel === '#body' ? document.body
         : (sel === '.char' ? document.querySelector('.char') : document.querySelector(sel));
  if (!el) return {err: 'no element ' + sel};
  var pd = new PointerEvent('pointerdown', {clientX:x, clientY:y, bubbles:true,
             cancelable:true, pointerId:2, pointerType:'touch', isPrimary:true});
  el.dispatchEvent(pd);
  return {got: {x: pointer.x, y: pointer.y}};
}"""
PIN = """() => { var pm = new PointerEvent('pointermove', {clientX:100, clientY:100, bubbles:true,
        cancelable:true, pointerId:1, pointerType:'touch', isPrimary:true});
        document.dispatchEvent(pm); return {x: pointer.x, y: pointer.y}; }"""
PTR = "() => ({x: pointer.x, y: pointer.y})"


def make_mutant():
    t = io.open(REAL, encoding="utf-8").read()
    assert ANCHOR in t, "锚点未命中 —— 变异体与产品不同版本基线"
    n = t.count(ANCHOR)
    assert n == 1, "锚点出现 %d 次，无法唯一定位" % n
    t2 = t.replace(ANCHOR, "/*MUT: 删掉全局捕获刷新*/")
    assert t2 != t
    io.open(MUT, "w", encoding="utf-8", newline="\n").write(t2)
    return len(t) - len(t2)


def probe(pg, url):
    o = {}
    pg.goto(url)
    pg.wait_for_function("typeof pointer === 'object'", timeout=30000)
    pg.wait_for_timeout(700)

    def ev(js, arg=None):
        try:
            return pg.evaluate(js, arg) if arg is not None else pg.evaluate(js)
        except Exception as e:
            return {"err": str(e)[:150]}

    def tap(sel, x, y):
        p = ev(PIN)
        r = ev(DISPATCH, {"sel": sel, "x": x, "y": y})
        return p, r.get("got")

    p, g = tap("#trash", 900, 800)
    o["V1"] = (p == {"x": 100, "y": 100} and g == {"x": 900, "y": 800})
    p, g = tap("#body", 311, 222)
    o["V2"] = (g == {"x": 311, "y": 222})
    cdp = pg.context.new_cdp_session(pg)
    try:
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart", "touchPoints": [{"x": 700, "y": 640}]})
        pg.wait_for_timeout(80)
        q = ev(PTR)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    except Exception as e:
        q = {"err": str(e)[:150]}
    o["V3"] = (isinstance(q.get("x"), (int, float)) and abs(q["x"] - 700) <= 2
               and abs(q["y"] - 640) <= 2)
    p, g = tap(".char", 456, 321)
    o["V4"] = (g == {"x": 456, "y": 321})
    p, g = tap("#cv", 512, 377)
    o["V5"] = (g == {"x": 512, "y": 377})
    return o


def main():
    d = make_mutant()
    print("变异体已生成（%d 字符差）：%s" % (d, os.path.basename(MUT)))
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        real = probe(pg, "file:///" + REAL.replace("\\", "/"))
        mut = probe(pg, "file:///" + MUT.replace("\\", "/"))
        b.close()
    print("真产品:", real)
    print("变异体:", mut)
    red = [k for k in ("V1", "V2") if not mut[k]]
    keep = [k for k in ("V3", "V4", "V5") if mut[k]]
    ok = (all(real.values()) and red == ["V1", "V2"] and keep == ["V3", "V4", "V5"])
    try:
        os.remove(MUT)
    except Exception:
        pass
    print("红线命中 %s（期望 ['V1','V2']）；V3/V4/V5 变异体仍绿 = %s" % (red, keep))
    print("判据有牙（真产品全绿 ∧ 变异体 V1/V2 红 ∧ 旧入口不受影响）: %s" % ok)
    print("MUT_R132_10V_TOUCHPTR_ALL_OK: %s" % ok)
    sys.exit(0 if ok else 1)


main()
