# -*- coding: utf-8 -*-
"""_diag_r209.py —— 按用户原话重建 r106g 的夹具：**两物体相连**卡边界（不是「一物+静态地」）。

发现（r208）：r106g 原夹具把 B 铰接在**静态地面**上，B 与「地面+右墙」构成三重约束 ⇒
自由度被完全锁死 ⇒ 注入 80px/s 速度后 91 帧位移恒 0.000（mbSpeed 恒 0.05）。
**这个夹具在物理上不可能抖**，所以 r106g 的 G2a「不抖」是 vacuous pass，不是判别力。

用户原话是「**两物体相连**卡边界还不断抖」——两个**自由**物体。本 diag 照此重建：
  地面（静态）+ 右墙（静态）+ B1、B2 **两个自由方块**用铰链互连，
  把 B1 按进墙角，让 B2 被挤在 B1 与内侧 —— 这才是会互相打架、会 chatter 的构型。

四臂（当前产品）：
  臂 1 两自由体 + 铰链（用户场景）
  臂 2 两自由体 **不连**（负对照）
  臂 3 两自由体 + 铰链，但**不按墙**（自由下落落在地上，看铰链本身抖不抖）
  臂 4 = 臂 1 + 指针 ±8px 微动（变异体验牙）

用法： /d/python3.12.1/python.exe -u _diag_r209.py
"""
import os, sys, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
  ensureMatter();
  function box(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(K&&fixed){K.fixed=true;Matter.Body.setStatic(K.mb,true);}
    if(K&&K.mb)Matter.Sleeping.set(K.mb,false);
    return K;}
  var A=box(400,680,1180,720,true);                 // 地面（顶面 680）
  var W=box(1180,300,1220,680,true);                // 右墙（左面 1180）
  var B1=box(1145,650,1180,680,false);              // 贴墙的那个（被抓）
  var B2=box(1110,650,1145,680,false);              // 被挤在左边的那个
  var H=null;
  if(cfg.hinge){H=makeHinge(1145,665);springTryAnchor(H);}
  window.__AB=A;window.__W=W;window.__B1=B1;window.__B2=B2;window.__H=H;window.__B=B1;
  window.__amp=0;window.__ph=0;window.__mode='off';
  (function r(){
    if(window.__mode==='pointer'){
      window.__ph+=0.06;
      if(typeof pointer!=='undefined'){pointer.x=window.__ox+Math.sin(window.__ph)*window.__amp;
                                       pointer.y=window.__oy+Math.cos(window.__ph*1.3)*window.__amp;}
      if(typeof grab!=='undefined'&&grab&&grab.ox!=null){
        grab.ox=window.__ox+Math.sin(window.__ph)*window.__amp;
        grab.oy=window.__oy+Math.cos(window.__ph*1.3)*window.__amp;}
    }
    requestAnimationFrame(r);})();
  window.__S=[];window.__on=false;
  (function t(){if(window.__on){
      var b=window.__B2,a=window.__B1;
      window.__S.push([+b.x.toFixed(3),+b.y.toFixed(3),
                       +(((b.y+b.hh)-680)>0?((b.y+b.hh)-680):0).toFixed(3),
                       +(((1180-(a.x+a.hw))>0)?(1180-(a.x+a.hw)):0).toFixed(3),
                       +((b.th||0)).toFixed(5)]);}
    requestAnimationFrame(t);})();
  return {ok:!!(A&&W&&B1&&B2),hinge:!!H,
          Hanc:H?[H.anc[0]?((H.anc[0].B===A)?'A':((H.anc[0].B===B1)?'B1':((H.anc[0].B===B2)?'B2':'W'))):null,
                  H.anc[1]?((H.anc[1].B===A)?'A':((H.anc[1].B===B1)?'B1':((H.anc[1].B===B2)?'B2':'W'))):null]:null,
          gap:+(1145-(B2.x+B2.hw)).toFixed(2)};}"""

GRAB = r"""()=>{return (typeof grab!=='undefined'&&grab)?
  {kind:grab.kind,same:(grab.obj===window.__B1)}:{none:true};}"""
RESET = r"""()=>{window.__S=[];window.__on=true;return 1;}"""
STOP = r"""()=>{window.__on=false;return (window.__S||[]).length;}"""

STAT = r"""()=>{
  var S=window.__S||[],n=S.length;
  if(n<3)return {n:n};
  function sp(k){var mx=-1e9,mn=1e9;for(var i=0;i<n;i++){var v=S[i][k];if(v>mx)mx=v;if(v<mn)mn=v;}
    return mx-mn;}
  var st=[],i;
  for(i=1;i<n;i++)st.push(Math.hypot(S[i][0]-S[i-1][0],S[i][1]-S[i-1][1]));
  st.sort(function(a,b){return a-b;});
  function q(p){return st[Math.min(st.length-1,Math.round(p*(st.length-1)))];}
  var pen=0;for(i=0;i<n;i++){if(S[i][3]>pen)pen=S[i][3];if(S[i][2]>pen)pen=S[i][2];}
  return {n:n, dxy:+Math.hypot(sp(0),sp(1)).toFixed(3), sy:+sp(1).toFixed(3),
          stepmed:+q(.5).toFixed(4), step90:+q(.9).toFixed(4), stepMax:+st[st.length-1].toFixed(4),
          dth:+sp(4).toFixed(5), pen:+pen.toFixed(3)};}"""


def arm(pg, url, cfg, pushes, wait_ms, jiggle=0, label=""):
    pg.goto(url); pg.wait_for_timeout(800)
    st = pg.evaluate(FIX, cfg)
    if not st.get("ok"):
        print("  夹具失败", st); return None
    if cfg.get("hinge"):
        print("    Hanc =", st["Hanc"], "｜ B2 与 B1 初始间隙 =", st["gap"])
    pg.wait_for_timeout(300)
    cur = pg.evaluate("()=>({x:window.__B1.x,y:window.__B1.y})")
    pg.mouse.move(cur["x"], cur["y"]); pg.wait_for_timeout(100)
    pg.mouse.down(); pg.wait_for_timeout(100)
    g = pg.evaluate(GRAB)
    ok = bool(g.get("kind")) and g.get("same") is True
    for dx, dy in pushes:
        pg.mouse.move(cur["x"] + dx, cur["y"] + dy); pg.wait_for_timeout(30)
    pg.wait_for_timeout(wait_ms)
    if jiggle:
        mp = pg.evaluate("()=>({x:pointer.x,y:pointer.y})")
        pg.evaluate("()=>{window.__ox=%s;window.__oy=%s;window.__amp=%s;window.__mode='pointer';}"
                    % (mp["x"], mp["y"], jiggle))
    pg.evaluate(RESET); pg.wait_for_timeout(2000); pg.evaluate(STOP)
    r = pg.evaluate(STAT)
    pg.evaluate("()=>{window.__mode='off';}")
    pg.mouse.up()
    print("  %-34s ✔抓取=%-5s ｜ %s" % (label, ok, json.dumps(r, ensure_ascii=False)))
    pg.wait_for_timeout(400)
    return r


def main():
    print("=" * 132)
    print("r209 按用户原话重建：**两自由物体**相连卡边界（r106g 原夹具是「一物+静态地」＝真空 pass）")
    print("  量的是 B2（被挤的那个）：「穿」= B2 底面越过 680 或被抓的 B1 右面越过 1180")
    print("=" * 132)
    with Suite(viewport=(1400, 900), html="index.html") as s:
        pg = s.page
        u = s.url
        print("\n臂 1 两自由体 + 铰链（用户场景）：把 B1 按进墙角")
        arm(pg, u, {"hinge": True}, [(20 * i / 6, 25 * i / 6) for i in range(1, 7)], 1500, 0, "臂1 有铰链")
        print("\n臂 2 负对照：两自由体**不连**，同样把 B1 按进墙角")
        arm(pg, u, {"hinge": False}, [(20 * i / 6, 25 * i / 6) for i in range(1, 7)], 1500, 0, "臂2 不连（对照）")
        print("\n臂 3 有铰链但**不按墙**（只按住不动，看铰链自己在重力下的行为）")
        arm(pg, u, {"hinge": True}, [(0, 0)], 1500, 0, "臂3 不推（对照）")
        print("\n臂 4 = 臂 1 + 指针 ±8px 微动（变异体验牙）")
        arm(pg, u, {"hinge": True}, [(20 * i / 6, 25 * i / 6) for i in range(1, 7)], 1500, 8, "臂4 有铰链+微动")
    print("\n" + "=" * 132)
    print("DIAG_R209_DONE")


main()
