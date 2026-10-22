# -*- coding: utf-8 -*-
"""诊断（不入册）：圆弧的**第三个尺寸出口** —— 鼠标放到弧身上要出现「拖动调半径」的手柄。

用户逐字（2026-10-15 第五批）：
> 「还有就是在调节圆弧的时候，调节尺寸的时候，鼠标放到弧上要能显示**拖动调节半径的按钮**
>   （**除了端点处**，哪里是调节角度的）」

本诊断全部用**真鼠标 / 真键盘**（不是照抄 init 的代理动作），量五件事：

  A 悬停**弧身中点**      ⇒ `#wres` 应亮 且 `data-edge == 'arcrad'`，落点在弧的墨迹上
  B 悬停**端点**          ⇒ `#wres` 必须**不亮**（那是 `.arknob` 调角度的地盘）
  C 悬停**切线过渡带**（离端点 30px 的弧上点）⇒ 应亮（禁区只有 `W_ARC_KNOB_R`=16）
  D 悬停**弧心/缺口一侧**  ⇒ 必须**不亮**（那儿离弧 70px，不是「弧上」）
  E 从弧身中点**径向外拖 40px** ⇒ 半径 70→110、**扫过角恒 90°**、弧心不动、
                              物理体包围盒同步长大（名实一致）、拖动期间手柄一直亮
  F 椭圆弧（凹槽拉伸来的那种）⇒ 手柄照样出、拖动**同时**缩放 rx/ry（长宽比不变）
  G 松手后指针移开 ⇒ 手柄熄灭（回到常规显隐）

末行：`R143K_ARC_MEASURED: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

JS_SETUP = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=1;PHYS_MODE='uni';
  function mkArc(cx,cy,rx,ry,a0,a1,nm){
    var r=shapeArcPts(cx,cy,rx,ry,a0,a1);
    var B=mkBoundary(r.pts,{shape:'arc',closed:false,ell:r.ell});
    if(!B)return null;
    B._nm=nm;
    if(typeof wEnterEdit==='function')wEnterEdit(B,true);
    return B;
  }
  window.__A=mkArc(600,300,70,70,0,Math.PI/2,'ARC0');
  window.__E=mkArc(900,300,120,50,0,Math.PI/2,'ARCE');   // 椭圆弧（凹槽拉伸来的那种）
  // 弧上参数角 a 的世界点（与 arcWorldCenter / arcResample 的定义同源）
  function ptW(B,a){
    var e=B.ell,wc=arcWorldCenter(B);
    var ex=e.lcx+Math.cos(a)*e.rx, ey=e.lcy+Math.sin(a)*e.ry;
    return [B.x+ex*wc.c-ey*wc.s, B.y+ex*wc.s+ey*wc.c];
  }
  function boxPts(B){
    var c=Math.cos(B.th||0),s=Math.sin(B.th||0);
    var mnx=1e18,mny=1e18,mxx=-1e18,mxy=-1e18,i,p,x,y;
    for(i=0;i<B.pts.length;i++){
      p=B.pts[i];x=B.x+p[0]*c-p[1]*s;y=B.y+p[0]*s+p[1]*c;
      if(x<mnx)mnx=x;if(x>mxx)mxx=x;if(y<mny)mny=y;if(y>mxy)mxy=y;
    }
    return {x0:mnx,y0:mny,x1:mxx,y1:mxy};
  }
  function boxMb(B){
    var v=(B.mb&&B.mb.vertices)||[],mnx=1e18,mny=1e18,mxx=-1e18,mxy=-1e18,i;
    for(i=0;i<v.length;i++){
      if(v[i].x<mnx)mnx=v[i].x;if(v[i].x>mxx)mxx=v[i].x;
      if(v[i].y<mny)mny=v[i].y;if(v[i].y>mxy)mxy=v[i].y;
    }
    return {x0:mnx,y0:mny,x1:mxx,y1:mxy};
  }
  function P(B){
    if(!B)return null;
    var st=(typeof wArcState==='function')?wArcState(B):null;
    var e=B.ell, wc=arcWorldCenter(B), bp=boxPts(B), bm=boxMb(B);
    var mid=ptW(B,(e.a0+e.a1)/2);
    return {r:st?+st.r.toFixed(3):null, deg:st?+st.deg.toFixed(3):null,
            e0:ptW(B,e.a0).map(function(v){return +v.toFixed(2);}),
            e1:ptW(B,e.a1).map(function(v){return +v.toFixed(2);}),
            mid:[+mid[0].toFixed(2),+mid[1].toFixed(2)],
            ctr:[+wc.x.toFixed(3),+wc.y.toFixed(3)],
            rx:+e.rx.toFixed(3), ry:+e.ry.toFixed(3),
            a0:+e.a0.toFixed(5), a1:+e.a1.toFixed(5),
            pbox:[+bp.x0.toFixed(2),+bp.y0.toFixed(2),+bp.x1.toFixed(2),+bp.y1.toFixed(2)],
            mbox:[+bm.x0.toFixed(2),+bm.y0.toFixed(2),+bm.x1.toFixed(2),+bm.y1.toFixed(2)],
            lock:!!B.editLock, isStatic:!!(B.mb&&B.mb.isStatic),
            npts:B.pts.length, nmb:(B.mb&&B.mb.vertices)?B.mb.vertices.length:0};
  }
  window.__P=P;
  return {ok:true,A:P(window.__A),E:P(window.__E),
          knobR:(typeof W_ARC_KNOB_R!=='undefined')?W_ARC_KNOB_R:null,
          tol:(typeof W_ARC_RAD_TOL!=='undefined')?W_ARC_RAD_TOL:null};
}"""

JS_UI = r"""()=>{
  var w=document.getElementById('wres');
  return {on:w.classList.contains('on'), edge:w.getAttribute('data-edge'),
          left:+parseFloat(w.style.left||'NaN'), top:+parseFloat(w.style.top||'NaN'),
          cursor:w.style.cursor,
          ark:[document.getElementById('ark0').classList.contains('on'),
               document.getElementById('ark1').classList.contains('on')]};
}"""

JS_HP = r"""()=>{
  var B=window.__A, p=wArcNearPt(B,pointer.x,pointer.y);
  return p?{d:+p.d.toFixed(3),dk:+p.dk.toFixed(3),
            x:+p.x.toFixed(2),y:+p.y.toFixed(2)}:null;
}"""


def ui(pg):
    return pg.evaluate(JS_UI)


def hover(pg, x, y, js_hp=False):
    pg.mouse.move(round(x), round(y))
    pg.wait_for_timeout(140)
    u = ui(pg)
    hp = pg.evaluate(JS_HP) if js_hp else None
    return u, hp


def main():
    tgt = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("target = %s" % tgt)
    with Suite(html=tgt, viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        st = pg.evaluate(JS_SETUP)
        if not st.get("ok"):
            print("建弧失败: %s" % st)
            print("R143K_ARC_MEASURED:", False)
            return
        A, E = st["A"], st["E"]
        print("弧A（正圆 r=70, 90°）：中点=%s 端点0=%s 端点1=%s 弧心=%s npts=%s nmb=%s lock=%s static=%s"
              % (A["mid"], A["e0"], A["e1"], A["ctr"], A["npts"], A["nmb"], A["lock"], A["isStatic"]))
        print("      物理体包围盒=%s  墨迹包围盒=%s（差应≈BND_INK=2.325）" % (A["mbox"], A["pbox"]))
        print("弧E（椭圆 rx=120 ry=50）：中点=%s rx/ry=%.3f/%.3f" % (E["mid"], E["rx"], E["ry"]))
        print("常量：W_ARC_KNOB_R=%s  W_ARC_RAD_TOL=%s" % (st["knobR"], st["tol"]))
        print("-" * 104)

        # ---------- A 悬停弧身中点 ----------
        u, hp = hover(pg, A["mid"][0], A["mid"][1], js_hp=True)
        print("A 悬停弧身中点 %s ⇒ 手柄 on=%s edge=%s 落点=(%.1f,%.1f) 最近点 d=%s dk=%s"
              % (A["mid"], u["on"], u["edge"], u["left"] + 9, u["top"] + 9,
                 hp["d"] if hp else None, hp["dk"] if hp else None))
        okA = u["on"] and u["edge"] == "arcrad"
        s.chk("A 弧身中点出 arcrad 手柄", okA, "edge=%s" % u["edge"])

        # ---------- B 悬停端点（禁区） ----------
        uB, hpB = hover(pg, A["e0"][0], A["e0"][1], js_hp=True)
        print("B 悬停端点0 %s ⇒ 手柄 on=%s edge=%s  端点手柄 ark=%s  d=%s dk=%s"
              % (A["e0"], uB["on"], uB["edge"], uB["ark"],
                 hpB["d"] if hpB else None, hpB["dk"] if hpB else None))
        s.chk("B 端点上不出 arcrad 手柄", (not uB["on"]) or uB["edge"] != "arcrad",
              "on=%s edge=%s" % (uB["on"], uB["edge"]))

        # ---------- C 切线过渡带（离端点 30px 的弧上点） ----------
        import math
        aC = 30.0 / A["r"]
        cx, cy = A["ctr"]
        pC = (cx + A["r"] * math.cos(aC), cy + A["r"] * math.sin(aC))
        uC, hpC = hover(pg, pC[0], pC[1], js_hp=True)
        print("C 弧上距端点 30px 处 %s ⇒ 手柄 on=%s edge=%s  d=%s dk=%s"
              % ((round(pC[0], 1), round(pC[1], 1)), uC["on"], uC["edge"],
                 hpC["d"] if hpC else None, hpC["dk"] if hpC else None))
        s.chk("C 过渡带（>16px）出 arcrad 手柄", uC["on"] and uC["edge"] == "arcrad",
              "edge=%s" % uC["edge"])

        # ---------- D 弧心 / 缺口一侧 ----------
        uD, hpD = hover(pg, A["ctr"][0], A["ctr"][1], js_hp=True)
        print("D 悬停弧心（缺口一侧）%s ⇒ 手柄 on=%s d=%s dk=%s"
              % (A["ctr"], uD["on"], hpD["d"] if hpD else None, hpD["dk"] if hpD else None))
        s.chk("D 弧心处不出手柄", not uD["on"], "on=%s" % uD["on"])

        # ---------- E 径向外拖 40px ----------
        print("-" * 104)
        cx, cy = A["ctr"]
        mx, my = A["mid"]
        ux, uy = (mx - cx) / A["r"], (my - cy) / A["r"]        # 单位径向
        # 先悬停出柄 → 按下 → 逐步外拖
        hover(pg, mx, my)
        pg.mouse.down()
        pg.wait_for_timeout(50)
        rows = []
        for i in range(1, 11):
            d = 4.0 * i
            pg.mouse.move(round(mx + ux * d), round(my + uy * d))
            pg.wait_for_timeout(45)
            rows.append((d, pg.evaluate(JS_UI), pg.evaluate("()=>window.__P(window.__A)")))
        pg.mouse.up()
        pg.wait_for_timeout(200)
        fin = pg.evaluate("()=>window.__P(window.__A)")
        print("步 拖出(px)  手柄on edge     半径r    扫过角°   弧心x,y              墨迹盒宽×高    物理盒宽×高")
        for d, u, p in rows:
            print(" %2d %8.1f  %-5s %-8s %8.3f %9.3f   (%.2f,%.2f)   %6.2f×%6.2f  %6.2f×%6.2f"
                  % (int(d / 4), d, u["on"], u["edge"], p["r"], p["deg"], p["ctr"][0], p["ctr"][1],
                     p["pbox"][2] - p["pbox"][0], p["pbox"][3] - p["pbox"][1],
                     p["mbox"][2] - p["mbox"][0], p["mbox"][3] - p["mbox"][1]))
        print("松手后：r=%.3f 扫过角=%.3f 弧心=(%.3f,%.3f) 物理盒=%s" %
              (fin["r"], fin["deg"], fin["ctr"][0], fin["ctr"][1], fin["mbox"]))
        r_before, r_after = A["r"], fin["r"]
        s.chk("E1 半径跟着指针长（+40px 径向外拖）", abs((r_after - r_before) - 40.0) <= 3.0,
              "%.3f -> %.3f（Δ=%.3f，期望≈40）" % (r_before, r_after, r_after - r_before))
        s.chk("E2 扫过角全程不变（端点手柄才是调角度的）", abs(fin["deg"] - A["deg"]) < 1e-6,
              "%.3f -> %.3f" % (A["deg"], fin["deg"]))
        s.chk("E3 弧心不动", abs(fin["ctr"][0] - A["ctr"][0]) < 0.5
              and abs(fin["ctr"][1] - A["ctr"][1]) < 0.5,
              "%s -> %s" % (A["ctr"], fin["ctr"]))
        # 物理体必须跟着重建：物理盒比墨迹盒大 ~2×BND_INK，且随半径同步长大
        growP = (fin["pbox"][2] - fin["pbox"][0]) - (A["pbox"][2] - A["pbox"][0])
        growM = (fin["mbox"][2] - fin["mbox"][0]) - (A["mbox"][2] - A["mbox"][0])
        s.chk("E4 物理体同步重建（物理盒增量≈墨迹盒增量）", abs(growP - growM) <= 2.0,
              "墨迹盒Δ宽=%.2f 物理盒Δ宽=%.2f" % (growP, growM))
        s.chk("E5 拖动期间手柄一直亮", all(u["on"] for _, u, _ in rows),
              "亮=%d/%d" % (sum(1 for _, u, _ in rows if u["on"]), len(rows)))
        s.chk("E6 拖动期间 edge 恒为 arcrad", all(u["edge"] == "arcrad" for _, u, _ in rows),
              "edges=%s" % sorted({u["edge"] for _, u, _ in rows}))

        # ---------- F 椭圆弧：同时缩放 rx/ry ----------
        print("-" * 104)
        exc, eyc = E["ctr"]
        emx, emy = E["mid"]
        ratio0 = E["rx"] / E["ry"]
        hover(pg, emx, emy)
        uF = ui(pg)
        print("F 悬停椭圆弧中点 %s ⇒ 手柄 on=%s edge=%s" % (E["mid"], uF["on"], uF["edge"]))
        # 椭圆上「指针到弧心距离 / 该方向椭圆半径」= k ⇒ 新半径 = k × 旧半径
        kd = 1.0 + 30.0 / math.hypot(emx - exc, emy - eyc)
        pg.mouse.down()
        pg.wait_for_timeout(50)
        pg.mouse.move(round(exc + (emx - exc) * kd), round(eyc + (emy - eyc) * kd))
        pg.wait_for_timeout(60)
        uF2 = ui(pg)
        pF = pg.evaluate("()=>window.__P(window.__E)")
        pg.mouse.up()
        pg.wait_for_timeout(200)
        print("   拖出 %.2f 倍 ⇒ rx=%.3f ry=%.3f（原 %.3f/%.3f） rx/ry=%.4f（原 %.4f）"
              % (kd, pF["rx"], pF["ry"], E["rx"], E["ry"], pF["rx"] / pF["ry"], ratio0))
        s.chk("F1 椭圆弧也出 arcrad 手柄", uF["on"] and uF["edge"] == "arcrad", "edge=%s" % uF["edge"])
        s.chk("F2 椭圆长宽比不变（rx/ry 同时缩放）", abs(pF["rx"] / pF["ry"] - ratio0) < 0.02,
              "%.4f -> %.4f" % (ratio0, pF["rx"] / pF["ry"]))
        s.chk("F3 椭圆弧扫过角不变", abs(pF["deg"] - E["deg"]) < 1e-6, "%.3f -> %.3f" % (E["deg"], pF["deg"]))
        s.chk("F4 椭圆弧拖动中手柄仍亮", uF2["on"], "on=%s" % uF2["on"])

        # ---------- G 松手后移开 ⇒ 熄灭 ----------
        print("-" * 104)
        uG, _ = hover(pg, 120, 80, js_hp=True)
        print("G 指针移到空白处 (120,80) ⇒ 手柄 on=%s" % uG["on"])
        s.chk("G 指针离开弧 ⇒ 手柄熄灭", not uG["on"], "on=%s" % uG["on"])
        s.chk("9a 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        print("R143K_ARC_MEASURED:", True)


if __name__ == "__main__":
    main()
