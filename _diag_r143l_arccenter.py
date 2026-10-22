# -*- coding: utf-8 -*-
"""诊断（不入册）：⑤ 拖弧身「调半径」手柄时 —— ① 有没有显示圆心 ② 圆心会不会漂。

用户逐字（2026-10-16，第六批）：「增加需求，弧身「拖半径」手柄拖动时，**显示其圆心位置**，
并且拖动过程中**保持圆心位置不变**」。

现状（R143-k 已实现的部分）：`wSetArcRadiusAt(B,x,y)` 的语义就是「**绕弧心**缩放」——
按指针方向的椭圆半径归一算出 k，只改 `ell.rx/ry`，`lc/a0/a1` 一个不动，然后 `arcResample(B)`。
但 `arcResample` 末尾会 `rebuildWBody` ⇒ `buildMatterBody` 的**原点重定位**那一段会改写
`B.x/B.y`，而世界弧心 = `B.x + R(th)·lc` ⇒ **圆心可能跟着动**。这正是用户后半句要的判据。

本探针**真鼠标**拖弧身手柄（径向向外多步），每步读：
  · `arcWorldCenter(B)` 的世界坐标  ⇒ 算相对起点的漂移（max）
  · `ell.rx/ry`、`B.x/B.y`、`B.hw/hh`（形状真的变大了吗）
  · 画布上「项目红」像素数（圆心标记的可见性代理 —— 改前应恒为 0）
并留一张拖动中的截图供**目视**（纪律：改 UI 必须自己先看画面）。

末行：`R143L_ARCCENTER_MEASURED: True`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))
VW, VH = 1400, 900

SETUP = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;
  var r=shapeDefault('arc',620,420);          /* 圆心 (620,420)、半径 70、0°→90°（右下象限） */
  var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:false,ell:r.ell,arcs:r.arcs});
  if(!B)return {err:'no-arc'};
  B.__id='arc';
  B.fixed=true;try{if(B.mb)Matter.Body.setStatic(B.mb,true);}catch(e){}
  paramBody=B;
  if(typeof wEnterEdit==='function')wEnterEdit(B,true);
  if(typeof renderParamPanel==='function')renderParamPanel();
  window.__A=B;
  var wc=arcWorldCenter(B);
  var e=B.ell;
  /* 弧身点 = 扫过角中点（离两端点最远 ⇒ 不会被端点禁区吃掉） */
  var am=(e.a0+e.a1)/2;
  var lx=e.lcx+Math.cos(am)*e.rx, ly=e.lcy+Math.sin(am)*e.ry;
  var w=wWorldOf(B,lx,ly);
  /* 径向朝外单位向量（世界系）：圆心 -> 弧身点 */
  var ux=w.x-wc.x, uy=w.y-wc.y, ul=Math.hypot(ux,uy)||1;
  window.__G={cx:wc.x,cy:wc.y,ux:ux/ul,uy:uy/ul,pt:[w.x,w.y]};
  return {ok:true,wcent:[+wc.x.toFixed(3),+wc.y.toFixed(3)],
          a0:+e.a0.toFixed(4),a1:+e.a1.toFixed(4),
          rx:+e.rx.toFixed(3),ry:+e.ry.toFixed(3),
          hw:+B.hw.toFixed(2),hh:+B.hh.toFixed(2),
          arcPt:[+w.x.toFixed(1),+w.y.toFixed(1)],
          wedit:!!B.wedit,paramOk:(paramBody===B)};
}"""

READ = r"""()=>{var B=window.__A,w=arcWorldCenter(B),e=B.ell;
  return {wx:+w.x.toFixed(3),wy:+w.y.toFixed(3),
          rx:+e.rx.toFixed(3),ry:+e.ry.toFixed(3),a0:+e.a0.toFixed(4),a1:+e.a1.toFixed(4),
          bx:+B.x.toFixed(3),by:+B.y.toFixed(3),
          hw:+B.hw.toFixed(2),hh:+B.hh.toFixed(2),
          gk:(grab&&grab.kind)?grab.kind:null,ge:(grab&&grab.edge)?grab.edge:null,
          resOn:wresHandle?wresHandle.classList.contains('on'):null,
          resEdge:wresHandle?wresHandle.getAttribute('data-edge'):null};}"""


def redpix(pg):
    return pg.evaluate(r"""()=>{
      var c=document.getElementById('cv'),g=c.getContext('2d');
      var W=c.width,H=c.height,d=g.getImageData(0,0,W,H).data,n=0;
      for(var i=0;i<d.length;i+=4){
        var r=d[i],gg=d[i+1],b=d[i+2],a=d[i+3];
        if(a>200&&r>120&&r<230&&gg<110&&b<110&&(r-gg)>60&&(r-b)>60)n++;
      }
      return n;
    }""")


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        st = pg.evaluate(SETUP)
        if st.get("err"):
            print("  ERR", st["err"]); return
        print("  弧初始：圆心=%s  a0/a1=%s/%s  rx/ry=%s/%s  hw/hh=%s/%s  弧身点=%s"
              % (st["wcent"], st["a0"], st["a1"], st["rx"], st["ry"],
                 st["hw"], st["hh"], st["arcPt"]))
        print("  wedit=%s  paramBody同源=%s" % (st["wedit"], st["paramOk"]))
        pt = st["arcPt"]
        print("  静止时红色像素 =", redpix(pg))

        pg.mouse.move(pt[0], pt[1])
        pg.wait_for_timeout(90)
        pg.mouse.move(pt[0] + 0.6, pt[1])
        pg.wait_for_timeout(90)
        hv = pg.evaluate(READ)
        print("  指针压在弧身上：wres.on=%s  data-edge=%s" % (hv["resOn"], hv["resEdge"]))

        pg.mouse.down()
        pg.wait_for_timeout(80)
        wc0 = pg.evaluate(READ)
        print("  按下后：grab=%s/%s" % (wc0["gk"], wc0["ge"]))
        g = pg.evaluate("()=>window.__G")
        traj = []
        drift = 0.0
        for k in range(1, 13):
            x = pt[0] + g["ux"] * (5 * k)
            y = pt[1] + g["uy"] * (5 * k)
            pg.mouse.move(x, y)
            pg.wait_for_timeout(28)
            r = pg.evaluate(READ)
            d = math.hypot(r["wx"] - st["wcent"][0], r["wy"] - st["wcent"][1])
            drift = max(drift, d)
            traj.append(r)
        pg.screenshot(path=os.path.join(OUT, "_shot_r143l_arccenter_drag.png"))
        nred = redpix(pg)
        pg.mouse.up()
        pg.wait_for_timeout(120)
        r_end = pg.evaluate(READ)
        print("")
        print("  拖动轨迹（每步 5px 径向向外）：")
        for i, r in enumerate(traj):
            print("    %2d  指针外移 %3dpx  圆心=(%.3f, %.3f)  rx=%.2f ry=%.2f  "
                  "a0/a1=%.4f/%.4f  hw/hh=%.1f/%.1f"
                  % (i + 1, 5 * (i + 1), r["wx"], r["wy"], r["rx"], r["ry"],
                     r["a0"], r["a1"], r["hw"], r["hh"]))
        print("")
        print("  ★圆心世界漂移 max = %.3f px   （用户要求：拖动过程中圆心位置**不变**）" % drift)
        print("  ★半径 rx：%.2f → %.2f   （扫过角 a0/a1 应保持 %s/%s 不变）"
              % (st["rx"], r_end["rx"], st["a0"], st["a1"]))
        print("  ★拖动中「项目红」像素 = %d  （圆心标记可见性；改前应为 0）" % nred)
        print("  截图 → _shot_r143l_arccenter_drag.png")
        print("页内异常：", s.pageerrors[:3])
        print("R143L_ARCCENTER_MEASURED: True")


if __name__ == "__main__":
    main()
