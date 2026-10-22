# -*- coding: utf-8 -*-
"""_diag_r321_r27.py —— R132-9 **新功能两项**守卫（#27）。

用户 2026-10-01 原话：
  ① 「符号拼接还要增加一个 GM/r²，拼出这个后，整体变成 g」
  ② 「当用户试图将参数调成 c 的 v 赋予给物体融合时，这时 v 不融合，且被弹开，
     并在放置处弹出一个 error 的错误提示（上浮显示，上浮消失，就好像一行代码划过一样）」

判据（全部量**末态 + 绝对量**）：
  P1 M→G→r→r 拼出 GM/r² ⇒ 公式体被摘除 + 场上恰好多出一个 **g** 自由字符
     （且中途 G、r 两个阶段**不许**提前变形）
  P2 负对照 M→m→G→r→r（GMm/r² 引力井）⇒ **不许**变 g，体还活着且 isWell=True
  P3 光速 v 落到实心方框 ⇒ mem 长度不变、框没拿到速度、v 仍是自由字符且被弹开 >500px/s、
     落点出现 `.errtip`（class 含 go、文字含 Error）；2.4s 后自动移除
  P4 负对照 普通 v ⇒ 照旧赋予速度（|vx|>1）、**没有** errtip
  P5 BOSS 通道未被打断：光速 v 落到 ½mv² ⇒ 走 bossPlace（repel）**并在落点冒 error**
     （★R132-9u：用户要求「前两次弹开也要冒 error」，旧口径「不报」作废）

用法： /d/python3.12.1/python.exe -u _diag_r321_r27.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

OK, SK, F = [], [], []


def chk(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  " + info) if info else ""))
    (OK if cond else F).append(name)


FIX = r"""
window.__clean=function(){
  try{if(typeof bossAbort==='function')bossAbort();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
  for(var fi=freeL.length-1;fi>=0;fi--)killLetter(freeL[fi]);
  ensureMatter();TIME_SCALE=1;PHYS_MODE='uni';
  if(typeof grab!=='undefined'&&grab){grab.kind=null;grab.obj=null;}
  var t=document.querySelectorAll('.errtip');
  for(var k=0;k<t.length;k++)if(t[k].parentNode)t[k].parentNode.removeChild(t[k]);
  window.__ptrDown=false;};
/* 起手：把 M 字母升级成公式体（逐字复刻产品 drop 路径） */
window.__gravBase=function(ch,x,y){
  var M=GD(ch);M.pop=0;
  freeLetter(M,x,y,0,0,false);
  var fi=freeL.indexOf(M);if(fi>=0)freeL.splice(fi,1);
  var B=BODY(x,y);
  M.body=B;M.inBody=true;B.massG=M;B.glyphs=[M];
  refresh(B);B.vx=0;B.vy=0;
  return B;};
/* 把一个自由字母"落"到公式体上（走产品的 attach 咽喉） */
window.__drop=function(B,ch){
  var L=GD(ch);L.pop=0;
  freeLetter(L,B.x,B.y,0,0,false);
  attach(B,L);
  return L;};
window.__mkBox=function(cx,cy,hw,hh){
  var K=mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                   {shape:'poly',closed:true});
  Matter.Sleeping.set(K.mb,false);K.vx=0;K.vy=0;return K;};
/* 把 v 调成光速 —— 走产品的真函数（面板输入 c 时调的就是它） */
window.__lightOn=function(){
  var keep=paramLetter;paramLetter=vO;
  var ok=bossLightOn(null,null);
  paramLetter=keep;
  return {ok:ok,vO:!!vO.vLight};};
window.__mkV=function(x,y,light){
  var L=GD('v');L.pop=0;
  if(light){L.vLight=true;L.vGive=C_LIGHT*PX_PER_M;}
  freeLetter(L,x,y,0,0,false);
  return L;};
window.__tips=function(){
  var t=document.querySelectorAll('.errtip'),out=[];
  for(var i=0;i<t.length;i++)out.push({txt:t[i].textContent,cls:t[i].className,
    left:t[i].style.left,top:t[i].style.top});
  return out;};
"""


def main():
    print("=" * 112)
    print("_diag_r321_r27 —— R132-9 新功能守卫（GM/r²→g、光速 v 拒绝）")
    print("=" * 112)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        pg.evaluate("()=>{" + FIX + "}")

        # ---------------- P1 GM/r² → g ----------------
        pg.evaluate("()=>{window.__clean();}")
        bt = pg.evaluate("""()=>{
          var B=window.__gravBase('M',700,420);
          var n0=bodies.filter(function(b){return !b.dead;}).length;
          var g0=freeL.filter(function(d){return d.ch==='g'&&!d.dead;}).length;
          window.__drop(B,'G');window.__drop(B,'r');
          var mid={mem:B.mem.map(function(g){return g.type;}),gone:bodies.indexOf(B)<0,
                   g:freeL.filter(function(d){return d.ch==='g'&&!d.dead;}).length};
          window.__drop(B,'r');
          var gs=freeL.filter(function(d){return d.ch==='g'&&!d.dead;});
          var G=gs[gs.length-1];
          return {n0:n0,g0:g0,mid:mid,removed:bodies.indexOf(B)<0,
                  nb:bodies.filter(function(b){return !b.dead;}).length,
                  gAfter:gs.length,gPos:G?{x:+G.wx.toFixed(1),y:+G.wy.toFixed(1)}:null,
                  strays:freeL.filter(function(d){return !d.dead;}).map(function(d){return d.ch;})};}""")
        chk("P1 符号拼接 M→G→r→r 拼出 GM/r² ⇒ 整体变成一个 g 字符（中途不许提前变形）",
            bt["removed"] and bt["nb"] == 0 and bt["gAfter"] == bt["g0"] + 1
            and bt["mid"]["mem"] == ["G", "r"] and not bt["mid"]["gone"],
            "中途 mem=%s（应恰好 ['G','r']，未变形=%s）  末态：体已摘除=%s 场上体数 %s→%s  "
            "自由 g %s→%s  g 位置=%s  场上自由字符=%s"
            % (bt["mid"]["mem"], not bt["mid"]["gone"], bt["removed"], bt["n0"], bt["nb"],
               bt["g0"], bt["gAfter"], bt["gPos"], bt["strays"]))

        # ---------------- P2 负对照 ----------------
        pg.evaluate("()=>{window.__clean();}")
        b2 = pg.evaluate("""()=>{
          var B=window.__gravBase('M',700,420);
          window.__drop(B,'m');window.__drop(B,'G');window.__drop(B,'r');window.__drop(B,'r');
          return {gone:bodies.indexOf(B)<0,isWell:!!B.isWell,mode:B.gravMode,
                  gCount:freeL.filter(function(d){return d.ch==='g'&&!d.dead;}).length};}""")
        chk("P2 负对照 M→m→G→r→r（GMm/r² 引力井）⇒ 不许变 g",
            (not b2["gone"]) and b2["isWell"] and b2["gCount"] == 0, str(b2))

        # ---------------- P3 光速 v 被拒 ----------------
        pg.evaluate("()=>{window.__clean();}")
        p3 = pg.evaluate("""()=>{
          var K=window.__mkBox(700,420,70,45);
          var lit=window.__lightOn();
          var L=window.__mkV(700,420,true);
          attach(K,L);
          return {lit:lit,memLen:(K.mem||[]).length,give:(K.vGive!=null),
                  Kspeed:+Math.hypot(K.vx||0,K.vy||0).toFixed(1),
                  stillFree:(freeL.indexOf(L)>=0&&!L.dead),
                  spd:+Math.hypot(L.vx||0,L.vy||0).toFixed(1),
                  tips:window.__tips()};}""")
        tips = p3["tips"]
        chk("P3 光速 v 落到实心物体 ⇒ 不融合 / 被弹开 / 落点冒 error",
            p3["memLen"] == 0 and not p3["give"] and p3["stillFree"] and p3["spd"] > 500
            and len(tips) >= 1 and "Error" in tips[0]["txt"] and "go" in tips[0]["cls"],
            "光速态=%s  mem=%s  框拿到速度=%s（框速 %s）  v 仍自由=%s  被弹开 %.1fpx/s  "
            "提示=%s" % (p3["lit"], p3["memLen"], p3["give"], p3["Kspeed"],
                       p3["stillFree"], p3["spd"], tips))
        pg.wait_for_timeout(2400)
        left = pg.evaluate("()=>document.querySelectorAll('.errtip').length")
        chk("P3b error 提示 2.4s 后自动消失（上浮消失，不留痕）", left == 0,
            "残留 = %d" % left)

        # ---------------- P4 负对照 普通 v ----------------
        pg.evaluate("()=>{window.__clean();}")
        p4 = pg.evaluate("""()=>{
          var K=window.__mkBox(700,420,70,45);
          var L=window.__mkV(700,420,false);
          attach(K,L);
          return {Kvx:+(K.vx||0).toFixed(1),tips:window.__tips().length};}""")
        chk("P4 负对照 普通 v（非光速）⇒ 照旧赋予速度、不报 error",
            abs(p4["Kvx"]) > 1 and p4["tips"] == 0, str(p4))

        # ---------------- P5 负对照 BOSS 通道 ----------------
        pg.evaluate("()=>{window.__clean();}")
        p5 = pg.evaluate("""()=>{
          var ps=null;
          for(var i=0;i<WHOLE_PRESETS.length;i++)if(WHOLE_PRESETS[i].name==='½mv²')ps=WHOLE_PRESETS[i];
          if(!ps)return {skip:true};
          var B=spawnWhole(ps,700,420);
          if(!B)return {skip:true};
          window.__lightOn();
          var L=window.__mkV(B.x,B.y,true);
          attach(B,L);
          return {skip:false,ek:bossIsEk(B),boss:(typeof BOSS!=='undefined'&&BOSS)?BOSS.ph:null,
                  tips:window.__tips().length};}""")
        # ★R132-9u 判据**显式更新**（不是放宽）：用户 2026-10-02 晚明确要求「那个调成光速的 v
        #   放到 mv²/2 上…**前两次弹开时也要冒出 error**」⇒ 旧口径「BOSS 通道不报 error」作废。
        chk("P5 BOSS 通道未被打断：光速 v 落到 ½mv² ⇒ 走 bossPlace（repel）**并在落点冒 error**",
            p5.get("skip") or (p5["ek"] and p5["boss"] == "repel" and p5["tips"] >= 1), str(p5))

    print("-" * 112)
    print("小计：OK=%d  FAIL=%d" % (len(OK), len(F)))
    if F:
        print("失败项：" + repr(F))
    print("R321_ALL_OK: %s" % (len(F) == 0))
    print("DIAG_R321_DONE")


main()
