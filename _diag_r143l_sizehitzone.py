# -*- coding: utf-8 -*-
"""诊断（不入册）：形状尺寸手柄 `.wres` 为什么**显示了却拖不动**（E6b/E14 回归定性）。

现象（_reg_all.sh fast 基线，本轮 ①②③④⑦⑨ 改完）：
  E6b  圆：拖手柄 ⇒ rad 停在 156.00（期望 400）——156 = E5 设的初值 ⇒ **拖动完全没生效**
  E14  矩形：拖右边 ⇒ 宽 260→260（期望 440）——同上
  ★但 E6a/E14a（「手柄出现」）**都是绿的** ⇒ 手柄显示了，只是**按不到**。

头号嫌疑：② 把参数面板改成「贴着物体外侧 12px」。面板 `z-index` 比手柄高，
若面板与手柄（18px 圆点、圆心落在物体墨迹上）**重叠**，`mouse.down` 就落在面板上，
`.wres` 的 `pointerdown` 收不到 ⇒ grab 建不起来 ⇒ 拖不动。这正是「显示 ≠ 能按」。

本探针一次把判定链全打出来：面板矩形 / 手柄矩形 / `elementFromPoint(指针)` 是谁 /
`hoverW` / `grab`，然后真按一次看 `grab.kind`。

末行：`R143L_SIZEHIT_MEASURED: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))
VW, VH = 1400, 900

SETUP = r"""(cfg)=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  GRAV=2600;
  var cx=cfg.cx,cy=cfg.cy,sh=cfg.shape;
  var r=shapeDefault(sh,cx,cy);
  var closed=(r.shape!=='arc')&&!r.open;
  var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:closed,arcs:r.arcs,ell:r.ell});
  if(!B)return {err:'no-body'};
  B.__id=sh;
  window.__B=B;
  B.x=cx;B.y=cy;
  Matter.Body.setPosition(B.mb,{x:cx,y:cy});
  B.th=0;B.vx=0;B.vy=0;
  if(typeof openParams==='function')openParams(B,null);
  /* ★直接进编辑态（同 `_diag_r143l_trisnap.py` 的口径）—— 它会 setStatic 把物体钉住；
     否则夹具一边量一边下落，指针位置算在旧坐标上（第一版就栽在这里：hoverW=None）。 */
  paramBody=B;
  if(typeof wEnterEdit==='function')wEnterEdit(B,true);
  if(typeof renderParamPanel==='function')renderParamPanel();
  return {ok:true,hw:B.hw,hh:B.hh,rad:B.rad==null?null:B.rad,wedit:!!B.wedit,
          fixed:!!B.fixed,isStatic:!!(B.mb&&B.mb.isStatic),
          pos:[+B.x.toFixed(1),+B.y.toFixed(1)]};
}"""

POS = r"""()=>{var B=window.__B;
  return {x:+B.x.toFixed(2),y:+B.y.toFixed(2),rad:B.rad==null?null:+B.rad.toFixed(2),
          hw:+B.hw.toFixed(2),hh:+B.hh.toFixed(2)};}"""

STEP = r"""()=>{var B=window.__B,pb=document.getElementById('pbox');
  var pr=pb.getBoundingClientRect();
  return {p:+pointer.x.toFixed(1),py:+pointer.y.toFixed(1),
          pb:[Math.round(pr.left),Math.round(pr.right)],
          gk:(grab&&grab.kind)?grab.kind:null,
          rad:B.rad==null?null:+B.rad.toFixed(2),
          hw:+B.hw.toFixed(2),
          hoverW:hoverW?hoverW.__id:null,
          resOn:document.getElementById('wres').classList.contains('on')};}"""

READ = r"""()=>{
  var B=window.__B,el=document.getElementById('wres'),pb=document.getElementById('pbox');
  var er=el.getBoundingClientRect(),pr=pb.getBoundingClientRect();
  var px=B.x+((B.rad!=null)?B.rad:B.hw), py=B.y;
  var hit=document.elementFromPoint(px,py);
  var hit2=document.elementFromPoint(px,py-1);
  function box(r){return [Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)];}
  return {rad:B.rad==null?null:+B.rad.toFixed(2),x:+B.x.toFixed(1),y:+B.y.toFixed(1),
          hw:+B.hw.toFixed(2),hh:+B.hh.toFixed(2),
          resOn:el.classList.contains('on'),resEdge:el.getAttribute('data-edge'),
          resBox:box(er),panelBox:box(pr),
          panelOn:pb.classList.contains('on'),
          panelStyle:[pb.style.left,pb.style.top],
          hitId:hit?(hit.id||('.'+hit.className)):null,
          hitId2:hit2?(hit2.id||('.'+hit2.className)):null,
          hitPt:[+px.toFixed(1),+py.toFixed(1)],
          hoverW:hoverW?hoverW.__id:null,
          gk:(grab&&grab.kind)?grab.kind:null,ge:(grab&&grab.edge)?grab.edge:null};}"""


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        for sh, cx, cy in [("circle", 700, 300), ("rect", 700, 300)]:
            pg.goto(s.url)
            pg.wait_for_timeout(800)
            st = pg.evaluate(SETUP, {"shape": sh, "cx": cx, "cy": cy})
            if st.get("err"):
                print("  %s ERR %s" % (sh, st["err"])); continue
            pg.wait_for_timeout(250)
            print("════════ %s ════════" % sh)
            print("  夹具：wedit=%s fixed=%s isStatic=%s 位置=%s hw/hh=%.1f/%.1f rad=%s"
                  % (st["wedit"], st["fixed"], st["isStatic"], st["pos"],
                     st["hw"], st["hh"], st["rad"]))
            if False:      # 已由 SETUP 的 wEnterEdit 进编辑态；再点胶囊会把它 toggle 掉（第一版踩过）
                try:
                    pg.locator("#psize [data-sizesw]").click(timeout=4000)
                    pg.wait_for_timeout(300)
                except Exception as ex:
                    print("     胶囊点击: %s" % ex)
            pos = pg.evaluate(POS)
            hx = pos["x"] + (pos["rad"] if sh == "circle" else pos["hw"])
            hy = pos["y"]
            pg.mouse.move(hx, hy)
            pg.wait_for_timeout(160)
            r1 = pg.evaluate(READ)
            print("  指针移到位：手柄 on=%s edge=%s  手柄框=%s"
                  % (r1["resOn"], r1["resEdge"], r1["resBox"]))
            print("             面板 on=%s 框=%s style=%s"
                  % (r1["panelOn"], r1["panelBox"], r1["panelStyle"]))
            print("             hoverW=%s   elementFromPoint%s = %s"
                  % (r1["hoverW"], r1["hitPt"], r1["hitId"]))
            # 手柄矩形与面板矩形是否相交
            a, b = r1["resBox"], r1["panelBox"]
            inter = not (a[2] < b[0] or a[0] > b[2] or a[3] < b[1] or a[1] > b[3])
            print("             ★手柄框 ∩ 面板框 = %s" % inter)
            pg.mouse.down()
            pg.wait_for_timeout(90)
            r2 = pg.evaluate(READ)
            print("             按下后 grab.kind=%s edge=%s  ⇒ %s"
                  % (r2["gk"], r2["ge"],
                     "OK（手柄收到了按下）" if r2["gk"] == "wres" else "✗ 没收到（被别的东西吃掉了）"))
            for i in range(1, 13):
                pg.mouse.move(hx + 244 * i / 12.0, cy)
                pg.wait_for_timeout(30)
                rr = pg.evaluate(STEP)
                print("               步%2d 指针x=%7.1f  面板[%s,%s]  grab=%-5s  %s=%.2f"
                      % (i, rr["p"], rr["pb"][0], rr["pb"][1], rr["gk"],
                         ("rad" if sh == "circle" else "hw"),
                         (rr["rad"] if sh == "circle" else rr["hw"])))
            pg.mouse.up()
            pg.wait_for_timeout(200)
            r3 = pg.evaluate(READ)
            print("             拖 60px 后：%s = %.2f（初值 %s）"
                  % (("rad" if sh == "circle" else "hw"),
                     (r3["rad"] if sh == "circle" else r3["hw"]),
                     (r1["rad"] if sh == "circle" else r1["hw"])))
            print("")
        print("页内异常：", s.pageerrors[:3])
        print("R143L_SIZEHIT_MEASURED: True")


if __name__ == "__main__":
    main()
