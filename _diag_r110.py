# -*- coding: utf-8 -*-
"""_diag_r110.py —— 续 R109 的边界排查：**复制 / 清空 / 新器件当锚定宿主**。

C1 复制地面器件 ⇒ 副本必须带 gnd / len / hh / fixed（否则它是一块普通板，参数面板也不对）
C2 复制轻质杆 ⇒ 副本必须带 _rodL（否则反棘轮的目标长度缺失，又要靠懒初始化兜）
C3 清空（clearAll）⇒ 世界里**一条约束都不能剩**（铰链的真 Constraint 必须跟着走）
C4 清空后重建 ⇒ 约束数正常（不累积）
C5 地面器件能不能当**锚定宿主**（弹簧/杆吸附到它上面）—— 它是普通 W 体，应当可以
C6 地面器件被旋转后，**参数面板读回的角度**要和实际一致（paramV 那条读路径）

用法：D:/python3.12.1/python.exe _diag_r110.py [基线.html]
末行：DIAG_R110_ALL_OK: True
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R110 复制/清空/锚定边界   基线 = %s" % HTML)

TOOLS = r"""()=>{
  window.__errs=[];
  window.addEventListener('error',function(e){window.__errs.push(((e.error&&e.error.stack)||e.message||'?')+'');});
  window.__mkBox=function(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(!K)return null;
    if(fixed){K.fixed=true;if(K.mb)Matter.Body.setStatic(K.mb,true);}
    return K;};
  window.__ncon=function(){try{return Matter.Composite.allConstraints(MW.engine.world).length;}catch(e){return -1;}};
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
    window.__G=null;window.__R=null;window.__H=null;window.__C=null;return bodies.length;};
  window.__mkG=function(){window.__clear();ensureMatter();
    var G=placeDevice('ground',700,600);window.__G=G;return 1;};
  window.__cpG=function(){
    var C=copyBody(window.__G);window.__C=C;
    return C?{gnd:!!C.gnd,len:+(C.len||0).toFixed(2),hh:+(C.hh||0).toFixed(2),
              fixed:!!C.fixed,isStatic:!!(C.mb&&C.mb.isStatic),
              par:paramDef(C),alive:bodies.indexOf(C)>=0}:null;};
  window.__cpR=function(){
    window.__clear();ensureMatter();setRodLen(makeRod(700,600,0,0),120,true);
    var R=makeRod(700,600,0,0);setRodLen(R,120,true);window.__R=R;
    var C=copyBody(R);window.__C=C;
    return C?{kind:C.kind,len:+(C.len||0).toFixed(2),
              rodL:(C._rodL==null?null:+C._rodL.toFixed(2))}:null;};
  window.__hingeThenClear=function(){
    window.__clear();ensureMatter();
    var A=window.__mkBox(560,560,640,640,false);
    var B=window.__mkBox(640,560,720,640,false);
    var H=makeHinge(640,600);springTryAnchor(H);
    window.__H=H;
    return {build:1};};
  window.__count1=function(){return window.__ncon();};
  window.__afterClear=function(){
    clearAll();
    return window.__ncon();};
  window.__rebuild=function(){
    // 清空后重建一次，看会不会累积
    ensureMatter();
    var A2=window.__mkBox(400,400,480,480,false);
    var B2=window.__mkBox(480,400,560,480,false);
    var H2=makeHinge(480,480);springTryAnchor(H2);
    return 1;};
  /* C5 地面器件当锚定宿主：做一个弹簧落在它上表面附近，松手吸附 */
  window.__springOnGround=function(){
    window.__clear();ensureMatter();
    var G=placeDevice('ground',700,600);window.__G=G;
    var S=makeSpring(700,500,700,560);
    springTryAnchor(S);
    var hitG=(S.anc[0]&&S.anc[0].B===window.__G)||(S.anc[1]&&S.anc[1].B===window.__G);
    return {anc:[!!S.anc[0],!!S.anc[1]],onG:!!hitG};};
  window.__gndAng=function(deg){
    var G=window.__G;if(!G)return null;
    setGroundAngle(G,deg*Math.PI/180);
    var read=paramV(G,'gndang');
    return {th:+(G.th||0).toFixed(4),read:+read.toFixed(2)};};
  return 'r110_ready';}"""


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    R = {}
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)
        pg.evaluate("()=>{ensureMatter();return 1;}")

        print("\n" + "=" * 72)
        print("C1 复制地面器件 ⇒ 副本必须带 gnd / len / hh / fixed")
        print("=" * 72)
        pg.evaluate("()=>window.__mkG()")
        pg.wait_for_timeout(500)
        c1 = pg.evaluate("()=>window.__cpG()")
        print("  副本:", json.dumps(c1, ensure_ascii=False))
        R["C1"] = c1
        s.chk("C1 ★副本带全部器件身份（gnd/len/hh/fixed/参数两行）",
              bool(c1) and c1.get("gnd") is True and abs(c1.get("len", 0) - 260) <= 0.5
              and abs(c1.get("hh", 0) - 9) <= 0.5 and c1.get("fixed") is True
              and c1.get("par") == ["gndlen", "gndang"],
              str(c1)[:140])

        print("\n" + "-" * 72)
        print("C2 复制轻质杆 ⇒ 副本必须带 _rodL（反棘轮的目标长度）")
        print("-" * 72)
        c2 = pg.evaluate("()=>window.__cpR()")
        print("  副本:", json.dumps(c2, ensure_ascii=False))
        R["C2"] = c2
        s.chk("C2 ★副本带 _rodL 且等于 120", bool(c2) and c2.get("rodL") is not None
              and abs(c2.get("rodL", -1) - 120) <= 0.5, str(c2))

        print("\n" + "-" * 72)
        print("C3/C4 清空 ⇒ 世界约束必须归零；重建后不累积")
        print("-" * 72)
        pg.evaluate("()=>window.__hingeThenClear()")
        pg.wait_for_timeout(700)                      # ★约束在**每帧**的 hingeSolve 里建，必须等一帧
        c3 = {"n1": pg.evaluate("()=>window.__count1()")}
        c3["n2"] = pg.evaluate("()=>window.__afterClear()")
        pg.evaluate("()=>window.__rebuild()")
        pg.wait_for_timeout(700)
        c3["n3"] = pg.evaluate("()=>window.__count1()")
        print("  建后约束=%d → clearAll 后=%d → 再建一对后=%d" % (c3["n1"], c3["n2"], c3["n3"]))
        R["C3"] = c3
        s.chk("C3 ★★clearAll 后世界约束归零（铰链的真 Constraint 跟着走）",
              c3["n2"] == 0, "n1=%d n2=%d" % (c3["n1"], c3["n2"]))
        s.chk("C4 ★重建后约束数回到 1（不累积）", c3["n3"] == 1, "n3=%d" % c3["n3"])

        print("\n" + "-" * 72)
        print("C5 地面器件能不能当锚定宿主（弹簧吸附到它上面）")
        print("-" * 72)
        c5 = pg.evaluate("()=>window.__springOnGround()")
        print("  结果:", json.dumps(c5, ensure_ascii=False))
        R["C5"] = c5
        s.chk("C5 ★弹簧能锚到地面器件上（它是普通 W 体，不是特殊体）",
              c5["onG"] is True, str(c5))

        print("\n" + "-" * 72)
        print("C6 地面器件旋转后，参数面板**读回的角度**要跟实际一致")
        print("-" * 72)
        pg.evaluate("()=>window.__mkG()")
        pg.wait_for_timeout(400)
        c6 = pg.evaluate("()=>window.__gndAng(45)")
        print("  设 45° ⇒ th=%.4f rad(0.7854)  面板读回 %.2f°" % (c6["th"], c6["read"]))
        R["C6"] = c6
        s.chk("C6 ★面板读回角度与实际一致（45°）",
              abs(c6["read"] - 45) <= 0.5, "read=%.2f" % c6["read"])

        errs = pg.evaluate("()=>window.__errs")
        s.chk("Z9 全程无 JS 异常", not s.pageerrors and not errs,
              str(s.pageerrors[:2]) + " / " + str(sorted(set(errs))[:1]))
    with open("_diag_r110.json", "w", encoding="utf-8") as fh:
        json.dump(R, fh, ensure_ascii=False, indent=1)
    s.skip_report()
    print("\nDIAG_R110_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
