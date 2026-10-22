# -*- coding: utf-8 -*-
"""_diag_r108.py —— R108 新器件「地面 / 墙面」验收（用户清单第 3 项）

用户规格逐条对应：
  S1 器件栏里有「地面」；落地即为**固定**（性质同地面/边界）
  S2 外观：一面横线 + 另一面一排斜杠；**碰撞箱 = 刚好罩住斜杠的矩形**
  S3 可以拖动（位置）
  S4 悬浮可旋转 + **45° 吸附**
  S5 拖动两端可改长度
  S6 参数里可调长度、角度

测量口径（§0.2）：
  · 判据取**末态 + 绝对量**；
  · 「碰撞箱罩住斜杠」用**物理量**验：把一个小方块放到板子上表面，它必须停在
    上表面（y = 板上表面 − 半高），而不是穿过去或悬空 —— 这同时证明了「矩形碰撞体的上表面
    就是画出来的那条实线」；
  · 长度手柄 / 参数改长度后，**碰撞几何**必须跟着变：量 `bndHullWorld` 的宽度（不是只量 B.len）。
  · ★★旋转类判据一律走**真实鼠标按下**（`pg.mouse.move(手柄中心)` + `mouse.down()`）：
    合成派发 `pointerdown` 时事件的 clientX/Y 与真实鼠标位置脱钩，而 R132-10v 起产品的
    `pointer` 由**捕获阶段**的真事件坐标刷新 ⇒ 夹具会自欺（详见 S4 函数注释）。基准角 a0
    也不由夹具自推，改为读产品报出的 `grab.a0` 反推目标点。
    ★牙：`D:/python3.12.1/python.exe _tmp_teeth_r108_s4.py`（摘掉 `snapAngleDeg(raw,45)`）
      ⇒ S4b 红（th=0.7036）而 S4a/S4c 不受影响 —— 换了夹具**没**把牙换掉。

用法：D:/python3.12.1/python.exe _diag_r108.py [基线.html]
末行：DIAG_R108_ALL_OK: True
"""
import os
import sys
import json
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R108 地面/墙面器件验收   基线 = %s" % HTML)

TOOLS = r"""()=>{
  window.__errs=[];
  window.addEventListener('error',function(e){window.__errs.push(((e.error&&e.error.stack)||e.message||'?')+'');});
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(!B.dead)try{killBody(B);}catch(e){}}
    window.__G=null;window.__A=null;return bodies.length;};
  window.__mkBox=function(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(!K)return null;
    if(fixed){K.fixed=true;if(K.mb)Matter.Body.setStatic(K.mb,true);}
    return K;};
  /* 器件面板走**产品入口**（placeDevice），保证「拖出来的」与「点出来的」一致 */
  window.__place=function(cx,cy){window.__clear();ensureMatter();
    var G=placeDevice('ground',cx,cy);window.__G=G;return G;};
  window.__info=function(){
    var G=window.__G;if(!G)return {t:0};
    return {t:1,gnd:!!G.gnd,kind:G.kind,dead:!!G.dead,
            fixed:!!G.fixed,isStatic:!!(G.mb&&G.mb.isStatic),
            len:+(G.len||0).toFixed(2),
            hw:+(G.hw||0).toFixed(2),hh:+(G.hh||0).toFixed(2),
            th:+(G.th||0).toFixed(4),
            x:+G.x.toFixed(2),y:+G.y.toFixed(2),
            par:paramDef(G)};};
  /* 碰撞几何（世界）宽度：走产品自己的凸包通道，验「几何被替换 ⇒ B.hull 作废」这条 */
  window.__hullW=function(){
    var G=window.__G;if(!G)return 0;
    var H=(typeof bndHullWorld==='function')?bndHullWorld(G):null;
    if(!H||!H.length)return 0;
    var mx=-1e9,mn=1e9;
    for(var i=0;i<H.length;i++){var p=H[i];var x=(p.x!=null?p.x:p[0]);
      if(x>mx)mx=x;if(x<mn)mn=x;}
    return +(mx-mn).toFixed(2);};
  window.__setParam=function(k,v){applyParam(window.__G,PARAM_DEFS[k],v);return 1;};
  window.__bndInk=function(){return BND_INK;};
  window.__box=function(x,y){var B=window.__mkBox(x-30,y-30,x+30,y+30,false);
    window.__A=B;return 1;};
  window.__st=function(){
    var G=window.__G,A=window.__A;
    return {Gy:+((G&&G.y)||0).toFixed(2),Gx:+((G&&G.x)||0).toFixed(2),
            Gth:+((G&&G.th)||0).toFixed(4),
            Ay:A?+A.y.toFixed(2):null,Ath:A?+(A.th||0).toFixed(4):null,
            top:G?+(G.y-(G.hh||0)).toFixed(2):null};};
  window.__groundY=function(){return groundY;};
  window.__expect=function(){var G=window.__G;return G.y-(G.hh||0)-30-2*BND_INK;};
  return 'r108_ready';}"""


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    R = {}
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)
        pg.evaluate("()=>{ensureMatter();return 1;}")

        # ---------- S1 建体 + 默认固定 ----------
        print("\n" + "=" * 72)
        print("S1 placeDevice('ground') ⇒ 存在 / 默认固定 / 参数行 = 长度+角度")
        print("=" * 72)
        f = pg.evaluate("()=>{window.__place(700,600);return window.__info();}")
        print("  器件:", json.dumps(f, ensure_ascii=False))
        R["S1"] = f
        s.chk("S1a 器件存在且带 gnd 身份", f.get("t") == 1 and f.get("gnd") is True, str(f)[:120])
        s.chk("S1b ★默认就是固定（fixed + Matter static）",
              f.get("fixed") is True and f.get("isStatic") is True,
              "fixed=%s isStatic=%s" % (f.get("fixed"), f.get("isStatic")))
        s.chk("S1c 几何 = 长度 260 / 厚 18（碰撞箱就是它）",
              abs(f.get("len", 0) - 260) <= 0.5 and abs(f.get("hh", 0) - 9) <= 0.5,
              "len=%.2f hh=%.2f" % (f.get("len", 0), f.get("hh", 0)))
        s.chk("S1d ★参数面板只发两行：长度 + 角度",
              f.get("par") == ["gndlen", "gndang"], "par=%s" % (f.get("par"),))

        # ---------- S1e 固定：重力下不下落 ----------
        pg.wait_for_timeout(1500)
        g1 = pg.evaluate("()=>window.__st()")
        print("  静置 1.5s 后:", json.dumps(g1, ensure_ascii=False))
        R["S1e"] = g1
        s.chk("S1e ★固定的板在重力下不下落（Δy ≤0.5px）",
              abs(g1["Gy"] - 600) <= 0.5, "y=%.2f（落点 600）" % g1["Gy"])

        # ---------- S2 碰撞箱 = 上表面就是那条实线 ----------
        print("\n" + "-" * 72)
        print("S2 ★碰撞箱验签：把 60×60 的方块放在板子上表面 (700, 560) ⇒ 它必须停在 y = 600−9−30 = 561")
        print("-" * 72)
        pg.evaluate("()=>{window.__place(700,600);window.__box(700,560);return 1;}")
        pg.wait_for_timeout(2200)
        st2 = pg.evaluate("()=>window.__st()")
        print("  末态:", json.dumps(st2, ensure_ascii=False))
        R["S2"] = st2
        exp = pg.evaluate("()=>window.__expect()")
        bnk = pg.evaluate("()=>window.__bndInk()")
        print("  期望（墨线相切口径）= %.2f  （上表面 %.2f − 半高 30 − 2*BND_INK %.3f）" % (exp, st2["top"], bnk))
        s.chk("S2 ★方块稳稳压在上表面（墨线相切 = 上表面 − 半高 − 2·BND_INK，±1.5px）",
              st2["Ay"] is not None and abs(st2["Ay"] - exp) <= 1.5,
              "方块 y=%.2f（期望 %.2f）" % (st2["Ay"] or -999, exp))

        # ---------- S6 参数改长度 / 角度（含碰撞几何同步） ----------
        print("\n" + "-" * 72)
        print("S6 ★参数：长度 260→420，角度 0→30°；碰撞几何（凸包世界宽度）必须跟着变")
        print("-" * 72)
        pg.evaluate("()=>{window.__place(700,600);return 1;}")
        pg.wait_for_timeout(600)
        h0 = pg.evaluate("()=>window.__hullW()")
        pg.evaluate("()=>{window.__setParam('gndlen',420);return 1;}")
        pg.wait_for_timeout(600)
        i1 = pg.evaluate("()=>window.__info()")
        h1 = pg.evaluate("()=>window.__hullW()")
        pg.evaluate("()=>{window.__setParam('gndang',30);return 1;}")
        pg.wait_for_timeout(400)
        i2 = pg.evaluate("()=>window.__info()")
        print("  初始 hullW=%.2f → 改长后 len=%.2f hullW=%.2f → 改角后 th=%.4f rad(30°=0.5236)"
              % (h0, i1["len"], h1, i2["th"]))
        R["S6"] = {"h0": h0, "after_len": i1, "h1": h1, "after_ang": i2}
        s.chk("S6a ★参数改长度生效（len 260→420）", abs(i1["len"] - 420) <= 0.5,
              "len=%.2f" % i1["len"])
        s.chk("S6b ★★碰撞几何跟着变（hullW 从 ~260 涨到 ~420，容差 4px）",
              h0 > 200 and abs(h1 - 420) <= 4,
              "hullW %.2f → %.2f（若 hull 没作废会停在 260 附近）" % (h0, h1))
        s.chk("S6c ★参数改角度生效（th ≈ 30°）", abs(i2["th"] - 0.5236) <= 0.01,
              "th=%.4f" % i2["th"])

        # ---------- S5 拖长度手柄（真手势） ----------
        print("\n" + "-" * 72)
        print("S5 ★真手势：把指针移到板子**右端**，出现长度手柄后拖出去 120px")
        print("-" * 72)
        pg.evaluate("()=>{window.__place(700,600);return 1;}")
        pg.wait_for_timeout(700)
        # 右端世界坐标 = (x + len/2, y)（th=0）
        pin = pg.evaluate("()=>({x:window.__G.x+window.__G.len/2,y:window.__G.y})")
        pg.mouse.move(pin["x"], pin["y"])
        pg.wait_for_timeout(300)
        hov = pg.evaluate("()=>!!rodHov&&rodHov===window.__G")
        print("  悬浮后 rodHov 是否指向地面器件:", hov)
        s.chk("S5a ★悬浮板子时出现长度手柄（rodHov === 该器件）", hov is True, "rodHov=%s" % hov)
        pg.mouse.down()
        pg.wait_for_timeout(120)
        gs = pg.evaluate("()=>grab?{kind:grab.kind,ok:(grab.obj===window.__G)}:null")
        print("  按下后 grab =", json.dumps(gs, ensure_ascii=False))
        s.chk("S5b ★按下抓到的是长度手柄（grab.kind==='rodlen'）",
              bool(gs and gs.get("kind") == "rodlen" and gs.get("ok")), str(gs))
        for i in range(1, 13):
            pg.mouse.move(pin["x"] + 120 * i / 12, pin["y"])
            pg.wait_for_timeout(25)
        pg.wait_for_timeout(400)
        i3 = pg.evaluate("()=>window.__info()")
        h3 = pg.evaluate("()=>window.__hullW()")
        pg.mouse.up()
        print("  拖动末态: len=%.2f hullW=%.2f" % (i3["len"], h3))
        R["S5"] = {"info": i3, "hullW": h3}
        s.chk("S5c ★拖端把板子拉长了（len 260 → ≈380）", 340 <= i3["len"] <= 400,
              "len=%.2f（期望 ≈380）" % i3["len"])
        s.chk("S5d ★★拉长后碰撞几何同步（hullW ≈ len，容差 4px）",
              abs(h3 - i3["len"]) <= 4, "hullW=%.2f len=%.2f" % (h3, i3["len"]))

        # ---------- S3 拖动位置 ----------
        print("\n" + "-" * 72)
        print("S3 ★真手势：抓板子**上表面**中段，整体拖走 200px")
        print("-" * 72)
        pg.evaluate("()=>{window.__place(700,600);return 1;}")
        pg.wait_for_timeout(700)
        pg.mouse.move(700, 591)
        pg.wait_for_timeout(250)
        pg.mouse.down()
        pg.wait_for_timeout(120)
        gs2 = pg.evaluate("()=>grab?{kind:grab.kind,isG:(grab.obj===window.__G)}:null")
        print("  按下后 grab =", json.dumps(gs2, ensure_ascii=False))
        for i in range(1, 11):
            pg.mouse.move(700 + 200 * i / 10, 591)
            pg.wait_for_timeout(20)
        pg.wait_for_timeout(250)
        st3 = pg.evaluate("()=>window.__st()")
        pg.mouse.up()
        print("  末态:", json.dumps(st3, ensure_ascii=False))
        R["S3"] = {"grab": gs2, "st": st3}
        s.chk("S3 ★板子被拖走了（x 从 700 → ≈900，Δ≥150px）",
              st3["Gx"] >= 850, "x=%.2f" % st3["Gx"])

        # ---------- S4 悬浮旋转 + 45° 吸附 ----------
        print("-" * 72)
        print("S4 ★悬浮旋转：按住旋转手柄绕质心转到 ~40°（应吸到 45°），再转到 ~25°（带外，应自由）")
        print("-" * 72)

        def rotate_to(deg):
            """绕质心把板子摆到 deg（= 相对**按下基准角 a0** 的增量，目标 raw = deg）。

            ★★R132-10v 起本夹具改走**真实鼠标按下**，不再往 #handle 合成派发 pointerdown。
              原因：产品在 R132-10v 加了「捕获阶段按本次事件坐标刷新 `pointer`」的全局兜底
              （`index.html` 那句 `document.addEventListener('pointerdown',...,true)`）。
              合成派发的 clientX/clientY 与真实鼠标停的位置不一致 ⇒ 产品读到的是**合成坐标**，
              而本夹具的期望值是按「鼠标停在哪」推的 ⇒ **假红**（连红 2 次，非偶发）。
              实测（`_tmp_rot_ab.py`）：真实鼠标路径改前/改后**逐位一致**（a0=-1.5708、th=2.3562），
              红只出在合成派发那条路径上 ⇒ 是夹具自欺，不是产品回归。
              ① 改成真实按下；② 基准角取**产品报出的 `grab.a0`** 反推目标点，不再由夹具自己推。"""
            pg.evaluate("()=>{window.__place(700,600);return 1;}")
            pg.wait_for_timeout(500)
            # 悬浮到板子**右端中点** ⇒ 手柄出现（手柄随后靠 handleBody 顶住 hover，见 refreshHover）
            pg.mouse.move(830, 600)
            pg.wait_for_timeout(380)
            hv = pg.evaluate("()=>!!hoverB && hoverB===window.__G")
            # 真实鼠标挪到**手柄中心**（rect 由产品自己定位，夹具只读）再按下
            hx, hy = pg.evaluate("""()=>{var r=document.getElementById('handle').getBoundingClientRect();
              return [r.left+r.width/2, r.top+r.height/2];}""")
            pg.mouse.move(hx, hy)
            pg.wait_for_timeout(220)
            pg.mouse.down()
            pg.wait_for_timeout(140)
            gs = pg.evaluate("""()=>grab?{kind:grab.kind,isG:(grab.obj===window.__G),a0:grab.a0,
              lx:+grab.lx.toFixed(1),ly:+grab.ly.toFixed(1),
              px:+pointer.x.toFixed(1),py:+pointer.y.toFixed(1)}:null""")
            # ★想得到 raw=deg，就摆到 a1 = a0 + deg（a0 由产品在按下那一刻算出并报出）
            cx, cy = 700.0, 600.0
            a0 = (gs or {}).get("a0")
            a1 = (a0 if a0 is not None else 0.0) + math.radians(deg)
            rr = 140.0
            tx = cx + rr * math.cos(a1)
            ty = cy + rr * math.sin(a1)
            pg.mouse.move(tx, ty)
            pg.wait_for_timeout(120)
            pg.mouse.move(tx + 1, ty)
            pg.wait_for_timeout(250)
            th = pg.evaluate("()=>window.__info()")["th"]
            pg.mouse.up()
            pg.wait_for_timeout(200)
            return hv, gs, th

        hv, gs, th40 = rotate_to(40)
        print("  悬浮命中=%s grab=%s → 40° 后 th=%.4f rad (45°=0.7854)" % (hv, gs, th40))
        s.chk("S4a ★悬浮固定板时出现旋转手柄并抓到（grab.kind==='rot'），且**按下点==产品读到的 pointer**"
              "（R132-10v 起这条是夹具自检：合成派发会与真实鼠标位置脱钩 ⇒ 假红）",
              hv is True and bool(gs and gs.get("kind") == "rot" and gs.get("isG"))
              and abs(gs["lx"] - gs["px"]) <= 1.0 and abs(gs["ly"] - gs["py"]) <= 1.0,
              "hover=%s grab=%s（按下点 (lx,ly)=(%s,%s) / pointer=(%s,%s)）"
              % (hv, gs, (gs or {}).get("lx"), (gs or {}).get("ly"),
                 (gs or {}).get("px"), (gs or {}).get("py")))
        s.chk("S4b ★★45° 吸附：拖到 40° ⇒ 吸到 45°",
              abs(th40 - 0.7854) <= 0.01, "th=%.4f（期望 0.7854）" % th40)

        hv2, gs2, th25 = rotate_to(25)
        print("  25° 后 th=%.4f rad（带外应自由 ≈25°=0.4363）" % th25)
        s.chk("S4c ★吸附带外保持自由角：拖到 25° ⇒ 停在 ≈25°（不是被吸到 0/45）",
              abs(th25 - 0.4363) <= 0.03, "th=%.4f（期望 ≈0.4363）" % th25)

        errs = pg.evaluate("()=>window.__errs")
        s.chk("Z9 全程无 JS 异常", not s.pageerrors and not errs,
              str(s.pageerrors[:2]) + " / " + str(sorted(set(errs))[:1]))
    with open("_diag_r108.json", "w", encoding="utf-8") as fh:
        json.dump(R, fh, ensure_ascii=False, indent=1)
    s.skip_report()
    print("\nDIAG_R108_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
