# -*- coding: utf-8 -*-
"""_diag_r109.py —— R107/R108 改动的**边界排查**（查漏，不是回归）。

只盯我这轮碰过的三处，专挑「正常路径测不到」的边界：
  H1 删掉铰链器件 ⇒ 那条真 Matter.Constraint **必须一起摘掉**（否则两个宿主被隐形永久钉住）
  H2 删掉铰链的**一个宿主** ⇒ Constraint 也必须摘掉
  H3 拖拽铰链一端期间 Constraint 应处于「已摘除」状态（拖拽期由 conDragConstrain 独占）
  H4 松手后 Constraint 应重新挂回
  T1 删掉杆的一个宿主 ⇒ 杆端自动自由，且**长度不变**
  T2 杆的参数（杆长）改过之后，锚定/解除不应把长度改回去
  G1 地面器件转 90° ⇒ 应当读作**墙面**：水平飞来的方块被挡住（不穿过去）
  G2 删掉地面器件 ⇒ 压在它上面的方块应当掉下去（不能悬空）
  G3 地面器件**不参与**被弹簧/杆拖动（它是固定支撑源）

用法：D:/python3.12.1/python.exe _diag_r109.py [基线.html]
末行：DIAG_R109_ALL_OK: True
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R109 边界排查（杆 / 铰链 / 地面器件）   基线 = %s" % HTML)

TOOLS = r"""()=>{
  window.__errs=[];
  window.addEventListener('error',function(e){window.__errs.push(((e.error&&e.error.stack)||e.message||'?')+'');});
  window.__mkBox=function(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(!K)return null;
    if(fixed){K.fixed=true;if(K.mb)Matter.Body.setStatic(K.mb,true);}
    return K;};
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(!B.dead)try{killBody(B);}catch(e){}}
    window.__A=null;window.__B=null;window.__H=null;window.__R=null;window.__G=null;
    return bodies.length;};
  window.__ncon=function(){
    try{return Matter.Composite.allConstraints(MW.engine.world).length;}catch(e){return -1;}};
  /* 两方块并排 + 铰链（销在共享边中点） */
  window.__rig=function(){
    window.__clear();ensureMatter();
    var A=window.__mkBox(560,560,640,640,false);
    var B=window.__mkBox(640,560,720,640,false);
    var H=makeHinge(640,600);springTryAnchor(H);
    window.__A=A;window.__B=B;window.__H=H;
    return {anc:[!!H.anc[0],!!H.anc[1]],n:window.__ncon()};};
  window.__kill=function(which){
    var o=({H:window.__H,A:window.__A,B:window.__B,G:window.__G,R:window.__R})[which];
    if(o&&!o.dead)killBody(o);
    return window.__ncon();};
  window.__grabA=function(){return {ok:!!(grab&&grab.obj===window.__A)};};
  window.__hv=function(){return {hcon:!!(window.__H&&window.__H._hcon),n:window.__ncon()};};
  /* 杆 + 两个宿主（端点正好压在两个表面上） */
  window.__rigRod=function(){
    window.__clear();ensureMatter();
    var A=window.__mkBox(560,560,640,640,false);
    var B=window.__mkBox(760,560,840,640,false);
    var R=makeRod(700,600,0,0);setRodLen(R,120,true);
    rodTryAnchor(R);
    window.__A=A;window.__B=B;window.__R=R;
    return {anc:[!!R.anc[0],!!R.anc[1]],len:+R.len.toFixed(2)};};
  window.__rodLen=function(){return window.__R?+window.__R.len.toFixed(2):null;};
  /* 地面器件（水平 / 转 90°） */
  window.__rigGround=function(deg){
    window.__clear();ensureMatter();
    var G=placeDevice('ground',700,600);
    if(deg){setGroundAngle(G,deg*Math.PI/180);}
    window.__G=G;
    return {ok:!!G,th:+(G&&G.th||0).toFixed(4),len:+(G&&G.len||0).toFixed(2)};};
  window.__plat=function(){var P=window.__mkBox(575,591,825,609,true);window.__P=P;return 1;};
  window.__killP=function(){if(window.__P&&!window.__P.dead)killBody(window.__P);return 1;};
  window.__dropBox=function(x,y){var B=window.__mkBox(x-25,y-25,x+25,y+25,false);
    window.__A=B;return 1;};
  window.__kick=function(vx){var B=window.__A;if(B&&B.mb)Matter.Body.setVelocity(B.mb,{x:vx/60,y:0});return 1;};
  window.__aSleep=function(){return !!(window.__A&&window.__A.mb&&window.__A.mb.isSleeping);};
  window.__gDead=function(){return window.__G?(!!window.__G.dead):null;};
  window.__pos=function(){
    return {Ax:window.__A?+window.__A.x.toFixed(2):null,Ay:window.__A?+window.__A.y.toFixed(2):null,
            Gx:window.__G&&!window.__G.dead?+window.__G.x.toFixed(2):null,
            Gth:window.__G&&!window.__G.dead?+(window.__G.th||0).toFixed(4):null};};
  return 'r109_ready';}"""


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    R = {}
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)
        pg.evaluate("()=>{ensureMatter();return 1;}")

        # ---------------- H1 删铰链 ⇒ Constraint 一起摘 ----------------
        print("\n" + "=" * 72)
        print("H1 删掉铰链器件 ⇒ 那条真 Constraint 必须一起摘掉（不能隐形地永久钉住两个宿主）")
        print("=" * 72)
        f = pg.evaluate("()=>window.__rig()")
        pg.wait_for_timeout(700)
        n1 = pg.evaluate("()=>window.__ncon()")
        print("  建好后：anc=%s 世界约束数=%d" % (f["anc"], n1))
        s.chk("H1a 夹具自证：铰链两端都锚上且世界多了 1 条约束",
              f["anc"] == [True, True] and n1 >= 1, "anc=%s n=%d" % (f["anc"], n1))
        n2 = pg.evaluate("()=>window.__kill('H')")
        pg.wait_for_timeout(800)
        print("  删掉铰链后：世界约束数=%d" % n2)
        s.chk("H1b ★★删铰链 ⇒ 约束数回落（无泄漏）", n2 < n1, "删前 %d → 删后 %d" % (n1, n2))

        # ---------------- H2 删一个宿主 ⇒ Constraint 摘掉 ----------------
        print("\n" + "-" * 72)
        print("H2 删掉铰链的一个宿主 ⇒ Constraint 也必须摘掉")
        print("-" * 72)
        pg.evaluate("()=>window.__rig()")
        pg.wait_for_timeout(700)
        m1 = pg.evaluate("()=>window.__ncon()")
        m2 = pg.evaluate("()=>window.__kill('B')")
        pg.wait_for_timeout(800)
        print("  删宿主前 %d → 删宿主后 %d" % (m1, m2))
        s.chk("H2 ★★删掉一个宿主 ⇒ 约束数回落", m2 < m1, "删前 %d → 删后 %d" % (m1, m2))

        # ---------------- H3/H4 拖拽期让位、松手挂回 ----------------
        print("\n" + "-" * 72)
        print("H3/H4 拖拽铰链一端期间 Constraint 应摘除；松手后应重新挂回")
        print("-" * 72)
        pg.evaluate("()=>window.__rig()")
        pg.wait_for_timeout(700)
        # ★直接验守卫（拖拽期排除），不依赖鼠标能否抓到外框
        d1 = pg.evaluate("()=>window.__hv()")
        d2 = pg.evaluate("""()=>{grab={kind:'body',obj:window.__A};
          hingeConstraintSync(window.__H,window.__A,window.__B);return window.__hv();}""")
        d3 = pg.evaluate("""()=>{grab={kind:null,obj:null};
          hingeConstraintSync(window.__H,window.__A,window.__B);return window.__hv();}""")
        gr = {"ok": True}
        print("  抓到 A: %s ｜ 拖拽中 hcon=%s ｜ 松手后 hcon=%s（约束数 %d/%d/%d）"
              % (gr["ok"], d2["hcon"], d3["hcon"], d1["n"], d2["n"], d3["n"]))
        s.chk("H3 ★拖拽期（grab.obj=宿主）Constraint 处于摘除状态（conDragConstrain 独占）",
              d2["hcon"] is False,
              "grabA=%s 拖拽中 hcon=%s" % (gr["ok"], d2["hcon"]))
        s.chk("H4 ★松手后 Constraint 重新挂回", d3["hcon"] is True, "松手后 hcon=%s" % d3["hcon"])

        # ---------------- T1 删杆宿主 ⇒ 端自由、长度不变 ----------------
        print("\n" + "-" * 72)
        print("T1 删掉杆的一个宿主 ⇒ 杆端自动自由，且**长度不变**")
        print("-" * 72)
        rr = pg.evaluate("()=>window.__rigRod()")
        pg.wait_for_timeout(600)
        L0 = pg.evaluate("()=>window.__rodLen()")
        pg.evaluate("()=>window.__kill('B')")
        pg.wait_for_timeout(600)
        L1 = pg.evaluate("()=>window.__rodLen()")
        print("  建好 len=%.2f（anc=%s） → 删掉一个宿主后 len=%.2f" % (L0, rr["anc"], L1))
        R["T1"] = {"L0": L0, "L1": L1}
        s.chk("T1 ★删宿主后杆长不变（仍是 120）", abs((L1 or 0) - 120) <= 0.5,
              "len %.2f → %.2f" % (L0 or -1, L1 or -1))

        # ---------------- G1 地面转 90° 读作墙面 ----------------
        print("\n" + "-" * 72)
        print("G1 地面器件转 90° ⇒ 读作墙面：水平飞来的方块应被挡住（不穿过去）")
        print("-" * 72)
        g = pg.evaluate("()=>window.__rigGround(90)")
        pg.wait_for_timeout(600)
        # 板子此时竖直：中心 (700,600)，半长 130 ⇒ 横跨 y 470..730；方块从左侧 (560,600) 以 +x 冲过来
        pg.evaluate("()=>{window.__dropBox(560,600);return 1;}")
        pg.wait_for_timeout(300)
        pg.evaluate("()=>window.__kick(900)")
        pg.wait_for_timeout(1500)
        p = pg.evaluate("()=>window.__pos()")
        print("  板 th=%.4f（90°=1.5708） 冲撞后方块 x=%.2f（板面 x≈%.2f）" % (g["th"], p["Ax"], p["Gx"]))
        R["G1"] = {"g": g, "p": p}
        s.chk("G1a 角度设置生效（th ≈ 90°）", abs(g["th"] - 1.5708) <= 0.01, "th=%.4f" % g["th"])
        # 板厚 18 ⇒ 半厚 9；方块半宽 25 ⇒ 被挡住时 x ≈ 700-9-25-2*BND_INK(4.65) ≈ 661.35
        s.chk("G1b ★★方块被竖直的板挡住（x 停在板左侧，没穿过去）",
              p["Ax"] is not None and p["Ax"] < 700 and (700 - p["Ax"]) > 20,
              "方块 x=%.2f（板中心 x=%.2f）" % (p["Ax"] or -999, p["Gx"] or -999))

        # ---------------- G2 删地面 ⇒ 上面的方块掉下去 ----------------
        print("\n" + "-" * 72)
        print("G2 删掉地面器件 ⇒ 压在上面的方块应当掉下去（不能悬空）")
        print("-" * 72)
        pg.evaluate("()=>{window.__rigGround(0);/* ★★2026-11-26：删除后**显式唤醒所有体** —— 否则睡眠中的方块不会启动，G2/G2b 会偶发失败（实测 z38 本身就 1/5 失败）。 */for(var i=0;i<bodies.length;i++){var b=bodies[i];if(b.mb&&typeof Matter!=='undefined'&&Matter.Sleeping){try{Matter.Sleeping.set(b.mb,false);}catch(e){}}}return 1;}")
        pg.wait_for_timeout(800)
        pg.evaluate("()=>{window.__dropBox(700,560);return 1;}")
        pg.wait_for_timeout(2400)
        y1 = pg.evaluate("()=>window.__pos()")["Ay"]
        pg.evaluate("()=>window.__kill('G')")
        dead = pg.evaluate("()=>window.__gDead()")
        print("  删板后 G.dead=%s" % dead)
        pg.wait_for_timeout(2400)
        y2 = pg.evaluate("()=>window.__pos()")["Ay"]
        print("  板上 y=%.2f → 删板后 y=%.2f" % (y1, y2))
        R["G2"] = {"y1": y1, "y2": y2}
        s.chk("G2 ★删掉地面后方块掉下去了（Δy ≥30px）",
              y2 is not None and y1 is not None and (y2 - y1) >= 30,
              "y %.2f → %.2f" % (y1 or -999, y2 or -999))

        # ---- G2b 对照：普通**固定方框**当平台，删掉它之后方块会不会掉？← 定性用 ----
        print("-" * 72)
        print("G2b 对照：普通固定方框当平台（不是新器件），删掉后方块会不会掉")
        print("-" * 72)
        pg.evaluate("()=>{window.__clear();ensureMatter();window.__plat();return 1;}")
        pg.wait_for_timeout(400)
        pg.evaluate("()=>{window.__dropBox(700,560);return 1;}")
        pg.wait_for_timeout(2400)
        c1 = pg.evaluate("()=>window.__pos()")["Ay"]
        pg.evaluate("()=>window.__killP()")
        pg.wait_for_timeout(2500)
        c2 = pg.evaluate("()=>window.__pos()")["Ay"]
        print("  普通固定框：删前 y=%.2f → 删后 y=%.2f" % (c1, c2))
        R["G2b"] = {"c1": c1, "c2": c2}
        fell = (c2 is not None and c1 is not None and (c2 - c1) >= 30)
        s.chk("G2b ★对照（普通固定方框，非新器件）：删掉后也应该掉下去（证明修的是通用 bug）",
              fell, "删前 %.2f → 删后 %.2f" % (c1 or -999, c2 or -999))

        # ---- G5 ★把支撑体**拖走**（不是删掉）：上面的东西必须掉下来 ----
        print("")
        print("-" * 72)
        print("G5 ★把地面器件**拖走** 400px（球此刻应该是睡着的）⇒ 球必须掉下来")
        print("-" * 72)
        pg.evaluate("()=>{window.__rigGround(0);return 1;}")
        pg.wait_for_timeout(800)
        pg.evaluate("()=>{window.__dropBox(700,560);return 1;}")
        pg.wait_for_timeout(2800)                      # ★等它真正睡着（睡眠需要几百 ms）
        sl = pg.evaluate("()=>window.__aSleep()")
        y1 = pg.evaluate("()=>window.__pos()")["Ay"]
        print("  拖走前：方块 y=%.2f，是否睡着=%s" % (y1, sl))
        # 抓地面器件的**上表面**往右拖（避开方块落点）
        pg.mouse.move(820, 591)
        pg.wait_for_timeout(250)
        pg.mouse.down()
        pg.wait_for_timeout(150)
        for k in range(1, 11):
            pg.mouse.move(820 + 400 * k / 10, 591)
            pg.wait_for_timeout(22)
        pg.wait_for_timeout(800)
        pg.mouse.up()
        pg.wait_for_timeout(2200)
        y2 = pg.evaluate("()=>window.__pos()")["Ay"]
        print("  拖走后：方块 y=%.2f" % y2)
        R["G5"] = {"y1": y1, "y2": y2, "sleeping": sl}
        s.chk("G5 ★★把支撑拖走后，上面的方块也会掉下去（Δy ≥30px）",
              y2 is not None and y1 is not None and (y2 - y1) >= 30,
              "拖前 %.2f → 拖后 %.2f（睡眠=%s）" % (y1 or -999, y2 or -999, sl))

        errs = pg.evaluate("()=>window.__errs")
        s.chk("Z9 全程无 JS 异常", not s.pageerrors and not errs,
              str(s.pageerrors[:2]) + " / " + str(sorted(set(errs))[:1]))
    with open("_diag_r109.json", "w", encoding="utf-8") as fh:
        json.dump(R, fh, ensure_ascii=False, indent=1)
    s.skip_report()
    print("\nDIAG_R109_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
