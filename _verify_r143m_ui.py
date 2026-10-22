# -*- coding: utf-8 -*-
"""_verify_r143m_ui.py —— R143-m ②③④ 守卫（三合一：黄光 / 右键退出按钮 / 弧半径虚线）。

用户逐字（2026-10-16 第七批）：
  ② 「增加一个，处于**形状调节模式**的物体，**边缘发黄光**」
  ③ 「处于形状调节模式后，右键它的第一个菜单**最右边**出现一个**退出调节模式**的按钮，
      点击后按钮消失并退出」
  ④ 「增加圆弧在形状调节鼠标拖动调节半径时，用一条**虚线**连接**弧的中点**和**圆心**
      代表半径的长度」

判据：
  B1 黄光三态：`wedit` 关 → 开 → 再关。开态黄像素必须 ≫ 关态（Δ > 200），且两端「关」
     读数几乎一致（|Δ| < 30）。★用**相对基线**而不是绝对 0 —— 页面上的「手柄金」`#C9A86A`
     也落进暖黄窗口（悬停时才出现）。
  B2 ★鼠标**停在物体上**时（= 用户调形状时的真实姿态）必须**仍是黄光** ——
     改前 `B.wedit` 与 `B===hoverW` 是两段**并列**的 if，蓝光（+13/+6）几乎整圈盖住黄光
     （+14/+7）⇒ 目视是蓝的。改后是 `else if` ⇒ 编辑态恒黄。
  C1 非编辑态右键 ⇒ `[data-act="wexit"]` **从不出现**
  C2 编辑态右键 ⇒ 出现、文案正确、且**右缘 == 菜单内所有可见项的最右缘**（真的在最右端）
  C3 点它 ⇒ `wedit` 变假（退出编辑）、`mb.isStatic` 变真；**再右键时按钮已隐藏**
  D1 负对照：**没在拖**的时候，沿「圆心 → 弧中点」这条线段采样 13 点，命中红像素 = 0
  D2 拖动中：同一线段命中 ≥ 10/13，且半径真的变了（否则量的是一个没动的几何）
  Z  全程无 JS 异常

运行：`python _verify_r143m_ui.py [html]`     末行：`R143M_UI_ALL_OK: True`
"""
import math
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
  TIME_SCALE=0;
  var shape=cfg.shape||'rect';
  var r=shapeDefault(shape,700,400);
  var closed=(r.shape!=='arc')&&!r.open;
  var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:closed,ell:r.ell,arcs:r.arcs});
  if(!B)return {err:'no-body'};
  B.__id=shape;
  window.__B=B;
  paramBody=B;
  if(cfg.edit&&typeof wEnterEdit==='function')wEnterEdit(B,true);
  if(typeof renderParamPanel==='function')renderParamPanel();
  return {ok:true,wedit:!!B.wedit,isStatic:!!(B.mb&&B.mb.isStatic),
          center:[+B.x.toFixed(2),+B.y.toFixed(2)],
          ell:B.ell?{lcx:+B.ell.lcx.toFixed(2),lcy:+B.ell.lcy.toFixed(2),
                     rx:+B.ell.rx.toFixed(2),ry:+B.ell.ry.toFixed(2),
                     a0:+B.ell.a0.toFixed(4),a1:+B.ell.a1.toFixed(4)}:null,
          rad:B.rad==null?null:+B.rad.toFixed(2)};
}"""

ST = r"""()=>{var B=window.__B;
  var we=document.querySelector('[data-act="wexit"]');
  var mb=document.getElementById('menu').getBoundingClientRect();
  var box=null,rightEdge=null;
  if(we&&!we.classList.contains('hide')){
    var q=we.getBoundingClientRect();
    box=[+q.left.toFixed(1),+q.top.toFixed(1),+q.right.toFixed(1),+q.bottom.toFixed(1)];
    var items=document.querySelectorAll('#menu .menu-item');
    rightEdge=0;
    for(var i=0;i<items.length;i++){
      if(items[i].classList.contains('hide'))continue;
      var t=items[i].getBoundingClientRect();
      if(t.right>rightEdge)rightEdge=+t.right.toFixed(1);
    }
  }
  return {wedit:!!B.wedit,isStatic:!!(B.mb&&B.mb.isStatic),
          menuOn:document.getElementById('menu').classList.contains('on'),
          wexitVisible:!!(we&&!we.classList.contains('hide')),
          wexitText:we?we.textContent:null,
          wexitBox:box,rightEdge:rightEdge,
          gk:(grab&&grab.kind)?grab.kind:null};}"""

YEL = r"""()=>{
  var c=document.getElementById('cv'),g=c.getContext('2d');
  var W=c.width,H=c.height,d=g.getImageData(0,0,W,H).data,yel=0;
  for(var i=0;i<d.length;i+=4){
    var r=d[i],gg=d[i+1],b=d[i+2],a=d[i+3];
    if(a<200)continue;
    if(r>200&&gg>165&&b<205&&(r-b)>45)yel++;
  }
  return yel;}"""

RED = r"""()=>{
  var c=document.getElementById('cv'),g=c.getContext('2d');
  var W=c.width,H=c.height,d=g.getImageData(0,0,W,H).data,n=0;
  for(var i=0;i<d.length;i+=4){
    var r=d[i],gg=d[i+1],b=d[i+2],a=d[i+3];
    if(a>200&&r>120&&r<230&&gg<110&&b<110&&(r-gg)>60&&(r-b)>60)n++;
  }
  return n;}"""


def seg_red(pg, p0, p1, n=12, rad=2):
    """沿 p0→p1 采样 n+1 个点，返回「邻域内有红像素」的点数。"""
    return pg.evaluate(r"""([p0,p1,n,rad])=>{
      var c=document.getElementById('cv'),g=c.getContext('2d');
      var hits=0;
      for(var k=0;k<=n;k++){
        var x=p0[0]+(p1[0]-p0[0])*k/n, y=p0[1]+(p1[1]-p0[1])*k/n;
        var found=false;
        for(var dy=-rad;dy<=rad&&!found;dy++)for(var dx=-rad;dx<=rad&&!found;dx++){
          var d=g.getImageData(Math.round(x+dx),Math.round(y+dy),1,1).data;
          if(d[3]>200&&d[0]>120&&d[0]<230&&d[1]<110&&d[2]<110&&(d[0]-d[1])>60)found=true;
        }
        if(found)hits++;
      }
      return hits;}""", [p0, p1, n, rad])


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page

        # ══════ ② 边缘黄光 ══════
        print("═══ ② 形状调节模式的边缘黄光 ═══")
        pg.goto(s.url); pg.wait_for_timeout(800)
        st_c = pg.evaluate(SETUP, {"shape": "rect", "edit": False})
        pg.mouse.move(1200, 700); pg.wait_for_timeout(200)
        y_off1 = pg.evaluate(YEL)
        pg.screenshot(path=os.path.join(OUT, "_shot_r143m_edit_off.png"))
        pg.evaluate("()=>{wEnterEdit(window.__B,true);renderParamPanel();}")
        pg.mouse.move(1200, 700); pg.wait_for_timeout(250)
        y_on = pg.evaluate(YEL)
        pg.screenshot(path=os.path.join(OUT, "_shot_r143m_edit_on.png"))
        # B2：鼠标**停在物体上**（用户调形状时的真实姿态）
        pg.mouse.move(st_c["center"][0] + 70, st_c["center"][1])
        pg.wait_for_timeout(250)
        y_hover = pg.evaluate(YEL)
        hv = pg.evaluate("()=>({hw:hoverW?hoverW.__id:null})")
        pg.screenshot(path=os.path.join(OUT, "_shot_r143m_edit_on_hover.png"))
        pg.mouse.move(1200, 700); pg.wait_for_timeout(200)
        pg.evaluate("()=>{wEnterEdit(window.__B,false);renderParamPanel();}")
        pg.mouse.move(1200, 700); pg.wait_for_timeout(250)
        y_off2 = pg.evaluate(YEL)
        print("  黄像素：关=%d ｜ **开=%d** ｜ **开+悬停=%d**（hoverW=%s）｜ 再关=%d"
              % (y_off1, y_on, y_hover, hv["hw"], y_off2))
        s.chk("B1 编辑态亮起黄光（Δ > 200）", y_on - y_off1 > 200, "Δ=%d" % (y_on - y_off1))
        s.chk("B1 关↔关 两端读数接近（|Δ| < 30）", abs(y_off1 - y_off2) < 30,
              "%d vs %d" % (y_off1, y_off2))
        s.chk("B2 ★鼠标停在物体上时**仍是黄光**（不能被蓝光整圈盖掉，Δ > 200）",
              y_hover - y_off1 > 200, "Δ=%d" % (y_hover - y_off1))

        # ══════ ③ 右键「退出调节模式」 ══════
        print("")
        print("═══ ③ 右键菜单最右端「退出调节模式」 ═══")
        pg.goto(s.url); pg.wait_for_timeout(800)
        st = pg.evaluate(SETUP, {"shape": "rect", "edit": False})
        pg.mouse.move(st["center"][0] + 70, st["center"][1]); pg.wait_for_timeout(120)
        pg.mouse.click(st["center"][0] + 70, st["center"][1], button="right")
        pg.wait_for_timeout(250)
        r_off = pg.evaluate(ST)
        print("  非编辑态右键：菜单开=%s  按钮可见=%s" % (r_off["menuOn"], r_off["wexitVisible"]))
        s.chk("C1 非编辑态右键 ⇒ 从不出现该按钮", not r_off["wexitVisible"],
              "visible=%s" % r_off["wexitVisible"])
        pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
        pg.evaluate("()=>{if(typeof closeMenu==='function')closeMenu();}")
        pg.evaluate("()=>{wEnterEdit(window.__B,true);renderParamPanel();}")
        pg.wait_for_timeout(200)
        pg.mouse.move(st["center"][0] + 70, st["center"][1]); pg.wait_for_timeout(120)
        pg.mouse.click(st["center"][0] + 70, st["center"][1], button="right")
        pg.wait_for_timeout(250)
        r_on = pg.evaluate(ST)
        print("  编辑态右键：  菜单开=%s  按钮可见=%s  文案=%r"
              % (r_on["menuOn"], r_on["wexitVisible"], r_on["wexitText"]))
        pg.screenshot(path=os.path.join(OUT, "_shot_r143m_menu_wexit.png"))
        s.chk("C2 编辑态右键 ⇒ 按钮出现且文案正确",
              r_on["wexitVisible"] and "退出调节模式" in (r_on["wexitText"] or ""),
              "text=%r" % r_on["wexitText"])
        right_ok = (r_on["wexitBox"] is not None and r_on["rightEdge"] is not None
                    and abs(r_on["wexitBox"][2] - r_on["rightEdge"]) < 1.5)
        print("                按钮右缘=%s  所有可见项最右缘=%s  ⇒ 在最右端=%s"
              % (r_on["wexitBox"][2] if r_on["wexitBox"] else None, r_on["rightEdge"], right_ok))
        s.chk("C2 ★按钮在菜单条**最右端**", right_ok,
              "右缘 %s vs %s" % (r_on["wexitBox"][2] if r_on["wexitBox"] else None,
                                 r_on["rightEdge"]))
        if r_on["wexitBox"]:
            bx = (r_on["wexitBox"][0] + r_on["wexitBox"][2]) / 2
            by = (r_on["wexitBox"][1] + r_on["wexitBox"][3]) / 2
            pg.mouse.click(bx, by); pg.wait_for_timeout(300)
            r_after = pg.evaluate(ST)
            print("  点它之后：    wedit=%s isStatic=%s 菜单开=%s"
                  % (r_after["wedit"], r_after["isStatic"], r_after["menuOn"]))
            s.chk("C3 点它 ⇒ 退出编辑模式（wedit 假）", not r_after["wedit"])
            pg.mouse.move(st["center"][0] + 70, st["center"][1]); pg.wait_for_timeout(120)
            pg.mouse.click(st["center"][0] + 70, st["center"][1], button="right")
            pg.wait_for_timeout(250)
            r_again = pg.evaluate(ST)
            print("  再右键：      按钮可见=%s" % r_again["wexitVisible"])
            s.chk("C3 ★「点击后按钮消失」", not r_again["wexitVisible"])
            pg.evaluate("()=>{if(typeof closeMenu==='function')closeMenu();}")
        else:
            s.chk("C3 点按钮", False, "按钮没出现，无法点击")

        # ══════ ④ 弧半径虚线 ══════
        print("")
        print("═══ ④ 弧拖半径时的「圆心 → 弧中点」虚线 ═══")
        pg.goto(s.url); pg.wait_for_timeout(800)
        stA = pg.evaluate(SETUP, {"shape": "arc", "edit": True})
        ell = stA["ell"]
        am = (ell["a0"] + ell["a1"]) / 2.0
        c0 = (stA["center"][0] + ell["lcx"], stA["center"][1] + ell["lcy"])
        m0 = (stA["center"][0] + ell["lcx"] + math.cos(am) * ell["rx"],
              stA["center"][1] + ell["lcy"] + math.sin(am) * ell["ry"])
        r0 = math.hypot(m0[0] - c0[0], m0[1] - c0[1])
        print("  弧心=%s 弧中点=%s（半径 %.1fpx）"
              % (tuple(round(v, 1) for v in c0), tuple(round(v, 1) for v in m0), r0))
        n_before = seg_red(pg, c0, m0)
        print("  未拖动（负对照）：线段上命中红像素的采样点 = %d / 13" % n_before)
        s.chk("D1 负对照：没在拖的时候这条线上没有任何红色（0/13）", n_before == 0,
              "命中 %d" % n_before)
        pg.mouse.move(m0[0], m0[1]); pg.wait_for_timeout(150)
        pg.mouse.down(); pg.wait_for_timeout(80)
        ux, uy = m0[0] - c0[0], m0[1] - c0[1]
        L = math.hypot(ux, uy) or 1
        ux, uy = ux / L, uy / L
        for i in range(1, 9):
            pg.mouse.move(m0[0] + ux * 5 * i, m0[1] + uy * 5 * i)
            pg.wait_for_timeout(30)
        pg.wait_for_timeout(120)
        st2 = pg.evaluate(ST)
        red = pg.evaluate(RED)
        e2 = pg.evaluate("()=>{var B=window.__B;return {lcx:B.ell.lcx,lcy:B.ell.lcy,"
                         "rx:B.ell.rx,ry:B.ell.ry,a0:B.ell.a0,a1:B.ell.a1,x:B.x,y:B.y};}")
        am2 = (e2["a0"] + e2["a1"]) / 2.0
        c1 = (e2["x"] + e2["lcx"], e2["y"] + e2["lcy"])
        m1 = (e2["x"] + e2["lcx"] + math.cos(am2) * e2["rx"],
              e2["y"] + e2["lcy"] + math.sin(am2) * e2["ry"])
        n_after = seg_red(pg, c1, m1)
        pg.screenshot(path=os.path.join(OUT, "_shot_r143m_arcdash.png"))
        pg.mouse.up(); pg.wait_for_timeout(80)
        r1 = math.hypot(m1[0] - c1[0], m1[1] - c1[1])
        print("  拖动中：grab=%s  全画布红像素=%d" % (st2["gk"], red))
        print("          沿「新圆心 → 新弧中点」线段命中 = %d / 13 ｜ 新半径 %.1fpx（原 %.1fpx）"
              % (n_after, r1, r0))
        s.chk("D2 拖动中这条线段上确实有虚线（≥ 10/13）", n_after >= 10, "命中 %d" % n_after)
        s.chk("D2 前提：半径真的被拖动改了（|Δ| > 5px）", abs(r1 - r0) > 5,
              "%.1f → %.1f" % (r0, r1))

        print("")
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        if s.failed:
            print("  失败断言：%s" % s.failed)
        print("R143M_UI_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
