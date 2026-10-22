# -*- coding: utf-8 -*-
"""A/B：旋转手柄的基准角 a0 —— 「夹具合成按下」vs「真实鼠标按下」× 改前/改后。

要回答的唯一问题：R132-10v 那句全局捕获刷新 pointer，**对真实用户**是否改变了
旋转手柄的 a0（= 真回归），还是只打中了 `_diag_r108.py` 那条「鼠标不动、
直接往 #handle 合成派发 pointerdown」的夹具路径（= 夹具伪影）。

只读，不改产品。真值口径：grab.a0 / grab.lx,ly / pointer.x,y / 末态 th。
"""
import io, json, math, os, sys, traceback
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = [
    ("改前(10v-pre-touchptr)", os.path.join(HERE, "backups", "index_20261006_R132-10v-pre-touchptr.html")),
    ("改后(当前 index.html)", os.path.join(HERE, "index.html")),
]

JS_SETUP = """()=>{
  window.__errs=[];
  window.addEventListener('error',function(e){window.__errs.push(((e.error&&e.error.stack)||e.message||'?')+'');});
  window.__clear=function(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
    if(!B.dead)try{killBody(B);}catch(e){}}window.__G=null;return bodies.length;};
  window.__place=function(cx,cy){window.__clear();ensureMatter();
    var G=placeDevice('ground',cx,cy);window.__G=G;return G;};
  return 'ok';}"""


def one(pg, url, mode):
    """mode='fixture' 复刻 _diag_r108 的合成派发；mode='real' 走真实鼠标按下。"""
    pg.goto(url)
    pg.wait_for_timeout(800)
    pg.evaluate(JS_SETUP)
    pg.evaluate("()=>{window.__place(700,600);return 1;}")
    pg.wait_for_timeout(550)
    # 悬浮到板子右端中点 ⇒ 手柄出现（a0 的期望基准点）
    pg.mouse.move(830, 600)
    pg.wait_for_timeout(380)
    hover = pg.evaluate("""()=>{var h=document.getElementById('handle');
      var r=h.getBoundingClientRect();
      return {hoverSame:(!!hoverB),on:h.classList.contains('on'),
              rect:{l:+r.left.toFixed(1),t:+r.top.toFixed(1),
                    cx:+(r.left+r.width/2).toFixed(1),cy:+(r.top+r.height/2).toFixed(1)},
              ptrBeforePress:{x:pointer.x,y:pointer.y}};}""")
    if mode == "real":
        pg.mouse.move(hover["rect"]["cx"], hover["rect"]["cy"])
        pg.wait_for_timeout(220)
        pg.mouse.down()
        pg.wait_for_timeout(140)
    else:
        pg.evaluate("""()=>{var h=document.getElementById('handle');
          var r=h.getBoundingClientRect();
          h.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,
            clientX:r.left+8,clientY:r.top+8,pointerId:1,isPrimary:true}));return 1;}""")
        pg.wait_for_timeout(140)
    g = pg.evaluate("""()=>grab?{kind:grab.kind,a0:+grab.a0.toFixed(4),
      lx:+grab.lx.toFixed(1),ly:+grab.ly.toFixed(1),
      ptr:{x:+pointer.x.toFixed(1),y:+pointer.y.toFixed(1)}}:null""")
    # 绕质心 (700,600) 摆到 40°
    rr = 140.0
    tx = 700 + rr * math.cos(math.radians(40))
    ty = 600 + rr * math.sin(math.radians(40))
    pg.mouse.move(tx, ty)
    pg.wait_for_timeout(130)
    pg.mouse.move(tx + 1, ty)
    pg.wait_for_timeout(260)
    th = pg.evaluate("()=>grab?(grab.obj?+(grab.obj.th||0).toFixed(4):null):null")
    pg.mouse.up()
    pg.wait_for_timeout(220)
    return {"hover": hover, "grab": g, "th": th}


def main():
    out = []
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            pg = b.new_page(viewport={"width": 1400, "height": 900})
            for tag, path in CASES:
                for mode in ("fixture", "real"):
                    try:
                        r = one(pg, "file:///" + path.replace("\\", "/"), mode)
                    except Exception as e:
                        r = {"ERR": repr(e)}
                    rec = {"case": tag, "mode": mode}
                    rec.update(r)
                    out.append(rec)
                    print(json.dumps(rec, ensure_ascii=False))
            b.close()
    except Exception:
        traceback.print_exc()
    io.open("_tmp_rot_ab.json", "w", encoding="utf-8").write(
        json.dumps(out, ensure_ascii=False, indent=1))
    print("\n=== 摘要 ===")
    for r in out:
        g = r.get("grab") or {}
        print("%-24s %-8s a0=%s  ptr=%s  末态th=%s" % (
            r["case"], r["mode"], g.get("a0"), g.get("ptr"), r.get("th")))


main()
