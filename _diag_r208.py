# -*- coding: utf-8 -*-
"""_diag_r208.py —— 量清两件事，回应 r207 的两次「注入无效」：

 ① **按住期间抖动可被注入吗？** r207 在 T1 注入 amp≤64 完全无效。
    但注入打在 `B.vx` 上会被抓取约束（每帧把 B 拖到指针处）覆写 ⇒ 应该改注 **指针**（真手指微动）。
 ② **松手后 B 到底睡没睡？** r207 的 T2 注入也完全无效 ⇒ 疑似进了 Matter 睡眠。
    若真睡了，则「松手后抖动」这个场景在物理上不可能发生，G2a 的位置必须重新想。

于是本 diag 跑三臂（当前产品，G2 贴墙角夹具）：
  臂 1  按住 + 指针微动 ±1px 正弦（真手指）      → 量 T1 的 step90
  臂 2  按住 + 指针微动 ±4px 正弦                → 定标
  臂 3  松手 + 给 B 直接 setVelocity(80px/s)     → 量 T2 的 step90 + 睡眠标志

用法： /d/python3.12.1/python.exe -u _diag_r208.py
"""
import os, sys, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
  ensureMatter();
  function box(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(K&&fixed){K.fixed=true;Matter.Body.setStatic(K.mb,true);}
    if(K&&K.mb)Matter.Sleeping.set(K.mb,false);
    return K;}
  var A=box(400,680,1180,720,true);
  var W=box(1180,320,1220,680,true);
  var B=box(1145,650,1180,680,false);
  var H=makeHinge(1162.5,680);springTryAnchor(H);
  window.__A=A;window.__B=B;window.__W=W;window.__H=H;
  window.__amp=0;window.__freq=6;window.__ph=0;window.__mode='off';
  (function r(){
    if(window.__mode==='pointer'){
      window.__ph+=window.__freq*0.01;
      var ox=window.__ox+Math.sin(window.__ph)*window.__amp;
      var oy=window.__oy+Math.cos(window.__ph*1.3)*window.__amp;
      if(typeof pointer!=='undefined'){pointer.x=ox;pointer.y=oy;}
      if(typeof grab!=='undefined'&&grab&&grab.ox!=null){grab.ox=ox;grab.oy=oy;}
    }
    requestAnimationFrame(r);})();
  window.__S=[];window.__on=false;
  (function t(){if(window.__on){var b=window.__B;
      window.__S.push([+b.x.toFixed(3),+b.y.toFixed(3)]);}
    requestAnimationFrame(t);})();
  return {ok:!!(A&&B&&W),Hanc:[H.anc[0]?((H.anc[0].B===A)?'A':'B'):null,
                              H.anc[1]?((H.anc[1].B===A)?'A':((H.anc[1].B===B)?'B':'W')):null]};}"""

GRAB = r"""()=>{return (typeof grab!=='undefined'&&grab)?
  {kind:grab.kind,same:(grab.obj===window.__B),ox:grab.ox,oy:grab.oy}:{none:true};}"""
RESET = r"""()=>{window.__S=[];window.__on=true;return 1;}"""
STOP = r"""()=>{window.__on=false;return (window.__S||[]).length;}"""
SLEEP = r"""()=>{var b=window.__B;return b&&b.mb?
  {sleep:!!b.mb.isSleeping,fixed:!!b.mb.isStatic,vx:+(b.vx||0).toFixed(2),vy:+(b.vy||0).toFixed(2),
   mbSpeed:+Math.hypot(b.mb.velocity.x,b.mb.velocity.y).toFixed(2)}:null;}"""
KICK = r"""()=>{var b=window.__B;
  Matter.Sleeping.set(b.mb,false);
  if(MW)Matter.Body.setVelocity(b.mb,{x:80/60,y:0});
  b.vx=80;b.vy=0;return 1;}"""

STAT = r"""()=>{
  var S=window.__S||[],n=S.length;
  if(n<3)return {n:n};
  function sp(k){var mx=-1e9,mn=1e9;for(var i=0;i<n;i++){var v=S[i][k];if(v>mx)mx=v;if(v<mn)mn=v;}
    return mx-mn;}
  var st=[],i;
  for(i=1;i<n;i++)st.push(Math.hypot(S[i][0]-S[i-1][0],S[i][1]-S[i-1][1]));
  st.sort(function(a,b){return a-b;});
  function q(p){return st[Math.min(st.length-1,Math.round(p*(st.length-1)))];}
  return {n:n, sx:+sp(0).toFixed(3), sy:+sp(1).toFixed(3),
          dxy:+Math.hypot(sp(0),sp(1)).toFixed(3),
          stepmed:+q(.5).toFixed(4), step90:+q(.9).toFixed(4), stepMax:+st[st.length-1].toFixed(4)};}"""


def setup(pg):
    pg.goto(pg.context.pages[0].url if False else SURL[0])
    pg.wait_for_timeout(800)
    pg.evaluate(FIX)
    pg.wait_for_timeout(400)
    cur = pg.evaluate("()=>({x:window.__B.x,y:window.__B.y})")
    pg.mouse.move(cur["x"], cur["y"]); pg.wait_for_timeout(100)
    pg.mouse.down(); pg.wait_for_timeout(100)
    g = pg.evaluate(GRAB)
    ok = bool(g.get("kind")) and g.get("same") is True
    for i in range(1, 7):
        pg.mouse.move(cur["x"] + 20 * i / 6, cur["y"] + 25 * i / 6)
        pg.wait_for_timeout(30)
    return ok, cur


SURL = [""]


def main():
    global SURL
    print("=" * 120)
    print("r208 两问：① 按住期抖动可否注入（注指针）② 松手后 B 是否休眠")
    print("=" * 120)
    with Suite(viewport=(1400, 900), html="index.html") as s:
        pg = s.page
        SURL[0] = s.url

        # --- 臂 1/2：按住 + 指针微动
        for amp in [1, 4, 12]:
            ok, cur = setup(pg)
            pg.wait_for_timeout(1500)
            g = pg.evaluate(GRAB)
            mp = pg.evaluate("()=>({x:pointer.x,y:pointer.y})")
            pg.evaluate("()=>{window.__ox=%s;window.__oy=%s;window.__amp=%s;window.__mode='pointer';}"
                        % (mp["x"], mp["y"], amp))
            pg.evaluate(RESET); pg.wait_for_timeout(2000); pg.evaluate(STOP)
            r = pg.evaluate(STAT)
            pg.evaluate("()=>{window.__mode='off';}")
            sl = pg.evaluate(SLEEP)
            pg.mouse.up()
            print("  臂1/2 按住+指针微动 ±%2d px ｜ ✔抓取=%s ｜ T1 %s ｜ 按住期睡眠=%s"
                  % (amp, ok, json.dumps(r, ensure_ascii=False), sl.get("sleep")))
            pg.wait_for_timeout(300)

        # --- 臂 3：松手 + 直接给速度
        ok, cur = setup(pg)
        pg.wait_for_timeout(1500)
        pg.mouse.up()
        pg.wait_for_timeout(1200)
        sl0 = pg.evaluate(SLEEP)
        pg.evaluate(KICK)
        pg.evaluate(RESET); pg.wait_for_timeout(1500); pg.evaluate(STOP)
        r = pg.evaluate(STAT)
        sl1 = pg.evaluate(SLEEP)
        print("  臂3  松手+setVelocity(80px/s) ｜ T2 %s" % json.dumps(r, ensure_ascii=False))
        print("       松手1.2s后睡眠=%s ｜ 注入后=%s" % (sl0, sl1))
    print("\n" + "=" * 120)
    print("DIAG_R208_DONE")


main()
