# -*- coding: utf-8 -*-
"""诊断（不入册）：**逐字复刻** `_verify_r143e_sizeedit.py` 的 E5→E6b 场景，找出拖动断点。

已知：
  · 在改前基线（R143-k）上这支是 `ALL_OK: True`，本轮改完 E6b/E14 变红 ⇒ 本轮引入的回归。
  · 但在**我自己的最小夹具**（视口 1400×900、圆 (700,300) r=70）里，手柄拖动**完全正常**
    （rad 70→314，指针穿过面板也不断）。
⇒ 差异只可能来自：**视口高度 1200**、圆的尺寸/位置（`shapeOutline('circle',500,300,700,500)`
   ⇒ 圆心 (600,400)、r=100，E5 再设成 0.6m ⇒ rad=156）、以及**点胶囊 + 输入框**这条路。

本探针把 E5→E6b 原样走一遍，并在拖动过程中**每步**打印：指针 / 面板框 / 手柄框 /
`elementFromPoint` / `grab` / `rad`。

末行：`R143L_E6CLONE_MEASURED: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  clearAll(); GRAV=2600;
  var o=shapeOutline('circle',500,300,700,500);
  var B=mkBoundary(o.pts,{shape:'circle',rad:o.rad});
  if(!B||!B.mb)return {err:'no-body'};
  window.__B=B;
  openParams(B,null);
  return {rad:B.rad,hw:B.hw,x:B.x,y:B.y,groundY:(typeof groundY!=='undefined')?groundY:null,
          vp:[window.innerWidth,window.innerHeight]};
}"""

JS_SET_R = r"""(m)=>{var e=document.querySelector('#psize [data-sizein]');
  if(!e)return {err:'no-input'};
  e.value=String(m);e.dispatchEvent(new Event('input',{bubbles:true}));
  return {ok:true,rad:__B.rad};}"""

STEP = r"""()=>{
  var B=window.__B,el=document.getElementById('wres'),pb=document.getElementById('pbox');
  var er=el.getBoundingClientRect(),pr=pb.getBoundingClientRect();
  var hx=B.x+B.rad, hy=B.y;
  var hit=document.elementFromPoint(pointer.x,pointer.y);
  return {p:[+pointer.x.toFixed(1),+pointer.y.toFixed(1)],
          rad:+B.rad.toFixed(2),bx:+B.x.toFixed(2),by:+B.y.toFixed(2),
          resOn:el.classList.contains('on'),
          resBox:[Math.round(er.left),Math.round(er.top),Math.round(er.right),Math.round(er.bottom)],
          panelBox:[Math.round(pr.left),Math.round(pr.top),Math.round(pr.right),Math.round(pr.bottom)],
          panelStyle:[pb.style.left,pb.style.top],
          hitId:hit?(hit.id||('.'+hit.className)):null,
          hoverW:hoverW?hoverW.__id:null,
          gk:(grab&&grab.kind)?grab.kind:null,ge:(grab&&grab.edge)?grab.edge:null};}"""


def main():
    with Suite(html=HTML, viewport=(1400, 1200)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_function("typeof openParams === 'function'", timeout=30000)
        pg.wait_for_timeout(700)
        st = pg.evaluate(SETUP)
        print("  夹具：圆心=(%.1f,%.1f) rad=%.1f  视口=%s  groundY=%s"
              % (st["x"], st["y"], st["rad"], st["vp"], st["groundY"]))
        pg.wait_for_timeout(300)
        pg.locator("#psize [data-sizesw]").click(timeout=8000)
        pg.wait_for_timeout(350)
        st2 = pg.evaluate("()=>({wedit:!!__B.wedit,isStatic:!!__B.mb.isStatic,"
                          "pos:[__B.x,__B.y],rad:__B.rad})")
        print("  点胶囊后：wedit=%s static=%s pos=%s rad=%.1f"
              % (st2["wedit"], st2["isStatic"], st2["pos"], st2["rad"]))
        pg.evaluate(JS_SET_R, 0.6)
        pg.wait_for_timeout(400)
        on2 = pg.evaluate("()=>({rad:__B.rad,x:__B.x,y:__B.y})")
        print("  设 0.6m 后：rad=%.1f 圆心=(%.1f,%.1f)" % (on2["rad"], on2["x"], on2["y"]))

        px, py = on2["x"] + on2["rad"], on2["y"]
        print("  E6 的指针点 = (%.1f, %.1f)" % (px, py))
        pg.mouse.move(px, py)
        pg.wait_for_timeout(120)
        hov = pg.evaluate(STEP)
        print("  → 手柄 on=%s 框=%s ｜ 面板框=%s style=%s ｜ elementFromPoint=?"
              % (hov["resOn"], hov["resBox"], hov["panelBox"], hov["panelStyle"]))
        eh = pg.evaluate("(p)=>{var e=document.elementFromPoint(p[0],p[1]);"
                         "return e?(e.id||('.'+e.className)):null;}", [px, py])
        print("     elementFromPoint 在 E6 的指针点上 = %s" % eh)
        pg.mouse.down()
        pg.wait_for_timeout(80)
        tgt = 400.0
        for i in range(0, 9):
            if i:
                pg.mouse.move(px + (tgt - on2["rad"]) * i / 8.0, py)
                pg.wait_for_timeout(30)
            r = pg.evaluate(STEP)
            print("    步%d 指针=%s  rad=%6.2f  grab=%-5s/%s  hoverW=%s  手柄on=%s"
                  % (i, r["p"], r["rad"], r["gk"], r["ge"], r["hoverW"], r["resOn"]))
        pg.mouse.up()
        pg.wait_for_timeout(250)
        end = pg.evaluate("()=>({rad:__B.rad,gk:grab.kind})")
        print("  ⇒ 终态 rad=%.2f（期望 400）  grab=%s" % (end["rad"], end["gk"]))
        print("页内异常：", s.pageerrors[:3])
        print("R143L_E6CLONE_MEASURED: True")


if __name__ == "__main__":
    main()
