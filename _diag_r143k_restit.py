# -*- coding: utf-8 -*-
"""诊断（不入册）：**「弹性系数 = 0 却还在弹」** —— 落体反弹实测。

用户逐字（2026-10-15 第五批）：
> 「还有一个bug，这里我不是调节了弹性系数为0吗，怎么还是在这里弹来弹去的」
> （录屏 `rec_2026-10-15-12-29-58.json`）

录屏里的账（只读数据）：
  · 运动体 = `bs[2]`（一块 69×44.5 的 W 矩形），`mu: 0`（**显式** μ=0，因为它带 `muf` 字段）、`e: 0`。
  · 从 t=415ms 到 t=482ms，`vy` 由 **+529.6**（下落）翻成 **−511.6**（上弹）⇒ 有效弹性 ≈ **0.97**，
    而 `e` 记的是 0。之后 3 秒里弹跳幅度**不衰减**（顶 y 一直在 484~503）。

源码侧的机制（`effRest` / `wMuIdeal` / `refreshAllPairs ⑥`）：
  `μ=0` 的体被当作「理想光滑面」⇒ **生效弹性被无条件抬到 1**，而且**连用户显式设过的 `wBounc` 也覆盖**。
  ⇒ 本探针把三种组合各跑一次「同一高度自由落体」，量**首次触地后的回弹速度比**。

末行：`R143K_RESTIT_MEASURED: True`

★★**2026-10-15 晚更正（本文件的两处结论已作废，别再照抄）**：
  ① 本文件量出的「B 组 0.918 → 0.031」当时是**体级 `mb.restitution` 被无条件写成 0** 的结果，
     **不是**「地面是解析通道、配对级够不着」的证据 —— `MW.ground` 其实是**真 Matter 体**
     （`ensureMatter` 建、`restitution` 出厂 0），落地弹跳 = `max(体级, 0)`。
  ② 现在**体级必须留 1**（R74-B 曲面接缝无损，D1 守住），用户的弹性声明改由 `envRestFix`
     （地面/墙豁免，`Pairs.update` 之后按伙伴重算）兑现。⇒ 请用**新判据**
     `_verify_r143k_envrest.py`（E1~E5，量的是「首次触地后质心回升高度」，低噪且有牙）。
  ③ 本文件的估计量（`vmaxUp/vmaxDown` 窗比）**噪声大**：同一设置两次跑出 1.016 / 0.516 ⇒ 只当参考。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

# 落体 + 采样（只读：不改产品；但会改 B.wBounc/wFrict 来构造三种组合）
SETUP = r"""(cfg)=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=1;PHYS_MODE='uni';
  var gY=(typeof groundY==='function')?groundY():(Math.round(H*0.8));
  var hw=40,hh=22;
  var B=mkBoundary([[700-hw,gY-220-hh],[700+hw,gY-220-hh],[700+hw,gY-220+hh],[700-hw,gY-220+hh]],
                   {shape:'poly',closed:true});
  if(!B)return {err:'no-box'};
  B._nm='DROP';
  /* ★录屏那块的落地姿态是**斜的 + 带自旋**（a=4.5108、ω=8.812 rad/s）——
     平放落地根本复现不出弹跳（见第一版实测：平放三组全不弹）⇒ 这两个必须能配。 */
  if(cfg.a!=null){
    B.x=cfg.cx||700;B.y=cfg.cy||(gY-220);
    try{Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});Matter.Body.setAngle(B.mb,cfg.a);}catch(e){}
    B.th=cfg.a;
  }
  /* 关掉一切会混淆的通道：不给初速、不给角速度、不开空气阻力 */
  B.vx=0;B.vy=(cfg.vy||0);B.om=0;
  B.wAir=0;try{applyWAir(B);}catch(e){}
  /* ★被测的两个旋钮：cfg.mu / cfg.e ；`null` = **不设**（保持未调过） */
  if(cfg.mu!=null){try{applyParam(B,PARAM_DEFS.wfrict,cfg.mu);}catch(e){}}
  else{delete B.wFrict;}
  if(cfg.e!=null){try{applyParam(B,PARAM_DEFS.wbounc,cfg.e);}catch(e){}}
  else{delete B.wBounc;try{applyWBounc(B);}catch(e){}}
  if(cfg.w!=null){try{if(Matter.Body.setAngularVelocity)Matter.Body.setAngularVelocity(B.mb,cfg.w/60);
                    B.om=cfg.w;}catch(e){}}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  window.__B=B;
  window.__SMP=[];
  var t0=performance.now();
  function smp(){
    var t=performance.now()-t0;
    window.__SMP.push([+t.toFixed(1),+B.y.toFixed(3),+(B.vy||0).toFixed(2),+(B.om||0).toFixed(4)]);
    if(t<2200)requestAnimationFrame(smp);
  }
  requestAnimationFrame(smp);
  /* 地面配对的实际 restitution（用户看不到、但决定行为的那一个数） */
  var prRest=null,prFric=null;
  try{
    var list=MW.engine.pairs.list;
    for(var k=0;k<list.length;k++){
      var p=list[k];
      var A=p.bodyA,Bb=p.bodyB;
      var mine=function(x){return x===B.mb||(x&&x.parent===B.mb)||(B.mb.parts&&B.mb.parts.indexOf(x)>=0);};
      if(mine(A)||mine(Bb)){
        prRest=p.restitution;prFric=p.friction;break;
      }
    }
  }catch(e){}
  return {ok:true,groundY:gY,boxY:+B.y.toFixed(2),boxA:+(B.th||0).toFixed(4),boxW:+(B.om||0).toFixed(3),
          groundB:(MW&&MW.ground)?[+MW.ground.bounds.min.x.toFixed(0),+MW.ground.bounds.min.y.toFixed(0),
                                   +MW.ground.bounds.max.x.toFixed(0),+MW.ground.bounds.max.y.toFixed(0)]:null,
          wFrict:(B.wFrict==null?null:B.wFrict),wBounc:(B.wBounc==null?null:B.wBounc),
          effRest:(typeof effRest==='function')?effRest(B):null,
          wEffE:wEffE(B),muIdeal:wMuIdeal(B),
          mbRest:B.mb?B.mb.restitution:null,
          prRest:prRest,prFric:prFric,
          groundRest:MW.ground?MW.ground.restitution:null,
          hasGround:!!MW.ground};
}"""

COLLECT = r"""()=>{
  var s=window.__SMP||[],B=window.__B;
  var gY=(typeof groundY==='function')?groundY():(Math.round(H*0.8));
  /* 触地判据：y 达到最大（最低点）之后 vy 由正转负的那一帧 */
  var vmaxDown=0,vmaxUp=0,impactT=null,peakUp=null,restY=null;
  for(var i=0;i<s.length;i++){
    var t=s[i][0],y=s[i][1],vy=s[i][2];
    if(impactT===null){
      if(vy>vmaxDown)vmaxDown=vy;
    }
    if(impactT===null&&vmaxDown>50&&vy<-5){impactT=t;}
    if(impactT!==null){
      if(vy<vmaxUp)vmaxUp=vy;
      if(peakUp===null||y<peakUp)peakUp=y;
    }
  }
  var last=s.length?s[s.length-1]:null;
  return {n:s.length,impactT:impactT,
          vDown:+vmaxDown.toFixed(2),vUp:+vmaxUp.toFixed(2),
          eMeasured:(vmaxDown>50)?+(Math.abs(vmaxUp)/vmaxDown).toFixed(3):null,
          peakUpY:(peakUp==null?null:+peakUp.toFixed(2)),
          reboundPx:(peakUp==null?null:+(gY-22-peakUp).toFixed(1)),
          lastY:last?+last[1].toFixed(2):null,groundY:gY,
          mbRest:B&&B.mb?B.mb.restitution:null,
          restNow:(typeof effRest==='function'&&B)?effRest(B):null,
          wBounc:(B&&B.wBounc!=null)?B.wBounc:null};
}"""


def run_case(pg, name, cfg, wait=2400):
    st = pg.evaluate(SETUP, cfg)
    pg.wait_for_timeout(wait)
    c = pg.evaluate(COLLECT)
    print("· %s   —   wFrict=%s  wBounc=%s" % (name, st.get("wFrict"), st.get("wBounc")))
    print("    生效弹性 effRest=%s（wEffE=%s、μ=0 极值=%s）｜ mb.restitution=%s ｜ 地面配对 restitution=%s"
          % (st.get("effRest"), st.get("wEffE"), st.get("muIdeal"),
             st.get("mbRest"), st.get("prRest")))
    print("    落体：触地前 vy=%s、触地后 vy=%s ⇒ **实测弹性 = %s**；回弹高度 %spx（地面 y=%s）"
          % (c.get("vDown"), c.get("vUp"), c.get("eMeasured"),
             c.get("reboundPx"), c.get("groundY")))
    return st, c


def main():
    print("target = index.html")
    with Suite(html="index.html", viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        pg.evaluate("()=>{try{if(typeof ensureMatter==='function')ensureMatter();}catch(e){}"
                    "try{if(typeof refreshAllPairs==='function')refreshAllPairs();}catch(e){}}")
        pg.wait_for_timeout(120)
        base = pg.evaluate("()=>({hasMW:!!MW,hasGround:!!(MW&&MW.ground),"
                           "groundY:(typeof groundY==='function')?groundY():null,"
                           "groundRest:(MW&&MW.ground)?MW.ground.restitution:null})")
        print("地面：%s" % base)
        print("-" * 100)
        # ★平放落地复现不出弹跳（第一版实测三组全不弹）⇒ 一律用**录屏那块的真实姿态**：
        #   斜 a=4.5108、自旋 ω=8.812 rad/s（角先着地 ⇒ 才是用户看到的那个弹法）。
        TILT = {"a": 4.5108, "w": 8.812, "vy": -553.71, "cx": 700, "cy": 601 - 260}
        def with_tilt(d):
            m = dict(TILT); m.update(d); return m
        run_case(pg, "A 摩擦=0（显式）、弹性=默认（未调过）", with_tilt({"mu": 0.0, "e": None}))
        print("-" * 100)
        run_case(pg, "B ★摩擦=0（显式）、弹性**显式设成 0**（= 用户说的那个设置）", with_tilt({"mu": 0.0, "e": 0.0}))
        print("-" * 100)
        run_case(pg, "C 摩擦=0.08（默认）、弹性=0", with_tilt({"mu": 0.08, "e": 0.0}))
        print("-" * 100)
        run_case(pg, "D 摩擦=0（显式）、弹性=0.5", with_tilt({"mu": 0.0, "e": 0.5}))
        print("-" * 100)
        print("结论（只报数）：B 组（用户显式把弹性设成 0）的实测弹性若仍 ≈1，就是本轮要修的那个 bug。")
        print("R143K_RESTIT_MEASURED:", True)


if __name__ == "__main__":
    main()
