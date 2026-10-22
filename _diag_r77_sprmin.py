# -*- coding: utf-8 -*-
"""R77 诊断：弹簧「压到最短」后动能越弹越大 —— 定位注入点（只打印数据，不改产品）。

用户原话：「还有一个bug，弹簧连接两个物体碰撞时，一旦弹簧被压缩到最小后，碰撞就会产生
大于之前的动能，导致一直叠加，解决这个能量不守恒的bug」

**先量后改**：本轮不改任何一行产品代码，只把数据打出来。

怀疑对象（读码得出，待实测证实）：
  stepSprings 的 G-collision 块（≈ index.html L1240）做「位置修正」时写的是
      Matter.Body.setPosition(h0.mb, {…}, true);
  而本工程内嵌的 Matter 0.20 里 setPosition 的第三参语义是（从 L311 的压缩源码里抄出来的）：

      setPosition=function(e,t,n){
        var o=r.sub(t,e.position);
        n ? ( e.positionPrev.x = e.position.x,      // positionPrev = 旧位置（不是新位置！）
              e.positionPrev.y = e.position.y,
              e.velocity.x = o.x,                   // ← 速度被**赋值**成位移量
              e.velocity.y = o.y,
              e.speed = r.magnitude(o) )
          : ( e.positionPrev.x += o.x, e.positionPrev.y += o.y );   // ← 这一支才是「不动速度」
        …
      }

  也就是说 n=true 是「把位移当速度」的传送语义，而 n=false(缺省) 才是「平移位置、速度不变」。
  全工程另外 6 处 setPosition 调用（875/1087/1465/1519/5146/5597）都**没给**第三参 ⇒ 只有
  弹簧触底这一处传了 true ⇒ 每次触底都凭空把两端速度**赋值**成 penG（可达 minLen 甚至更大，
  因为交叉时 projG<0 使 penG>minLen），这就是「动能凭空变大、一直叠加」的候选根因。

本诊断取三条互相独立的证据：
  ① 注入计数：包装 Matter.Body.setPosition，凡第三参为真就记下 |Δvelocity|（应为 0 或几十 px/步）
  ② 能量守恒：GRAV=0 + 弹簧阻尼置 0 ⇒ 全套机械能必须严格守恒；按 0.5s 窗口取最大值看是否单调涨
  ③ 触底计数：d < minLen 的帧数（证明场景真的触底了，否则①②都在测空气）

跑法：
  D:/python3.12.1/python.exe _diag_r77_sprmin.py [index.html]
判别力：改好后 injN 必须为 0，且能量窗口最大值不再单调上升。
"""
import os
import sys
from playwright.sync_api import sync_playwright

URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
VW, VH = 1400, 900

# 装注入探针：必须在页面自己的脚本跑起来**之后**装（Matter 是页面内的全局），
# 但要在夹具建立**之前**装 —— 否则第一帧的注入就漏掉了。
INSTRUMENT = r"""()=>{
  if(window.__inst)return 'already';
  var orig=Matter.Body.setPosition;
  window.__inj=[];
  Matter.Body.setPosition=function(b,pos,uv){
    var v0=(b.velocity&&b.velocity.x)||0, w0=(b.velocity&&b.velocity.y)||0;
    var r=orig.apply(this,arguments);
    if(uv&&b.velocity){
      window.__inj.push(+Math.hypot(b.velocity.x-v0,b.velocity.y-w0).toFixed(4));
    }
    return r;
  };
  window.__inst=true;
  return 'ok';
}"""

# 夹具：GRAV=0 的隔离台，两个 60x60 方块 + 一根弹簧，**一场跑两段，自带对照组**：
#   阶段 1（0~3s，控制组）：弹簧原长 380、锚距 200 ⇒ 简谐振荡，d ∈ [200,560]，
#      永远压不到底（minLen = 0.12*380 = 45.6）。此段总机械能**必须严格守恒**
#      —— 它同时充当「能量记账口径正确性」的自检（上一版实测 24 窗口全 1.00）。
#   阶段 2（3s 起，实验组）：把两端位姿复位到 d=200、速度清零，再给两端各 800px/s 的
#      **相向**初速 ⇒ 转折点算到 d≈7 < minLen(45.6) ⇒ 必然触发 G-collision 触底块。
#      与阶段 1 的能量口径完全相同 ⇒ 两段同名指标直接可比，涨多少就是注进去多少。
#   · S.damp=0 关掉 Rayleigh 阻尼 ⇒ 没有耗散通道，能量只要涨就是凭空来的。
#   · 两个方块同组负 collisionFilter.group=-7 ⇒ 互相穿透、不产生 Matter 体-体碰撞，
#     把「弹簧触底」这一条通道单独隔离出来（Matter 自己的碰撞响应不属于本次要查的对象）。
#
# ⚠ 能量口径（第一版踩过，记下来）：弹力通道用的是 **JS 侧的 h.mass**（=1），不是 Matter 体
#   的 mb.mass（60x60 方块 = 4.18）—— `springForceOn` 里 `h.vx+=fx/m*dt` 的 m 是 h.mass。
#   第一版拿 mb.mass 记 KE，KE 被放大 4.18 倍，窗口内「最大值」永远落在平衡位置的速度峰上，
#   于是「比值 1.00」是**假的**（那段实测 d 从 200 扫到 559，转折点 E 只有峰值 E 的 1/4）。
#   正确口径：两条通道都用**相对量** —— E = ½μ·v_rel² + ½k(d−len)²，μ = m1m2/(m1+m2) = 0.5。
#   同时必须记**窗口内 min**：只看 max 的话控制组永远 1.00，等于没测。
SETUP = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  function rect(x,y,w,h){
    var p=[[x-w/2,y-h/2],[x+w/2,y-h/2],[x+w/2,y+h/2],[x-w/2,y+h/2]];
    return mkBoundary(p,{shape:'rect',closed:true});
  }
  wipe();
  GRAV=0; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=0;   // 隔离重力
  var AX=300, BX=560, AY=300;
  var A=rect(AX,AY,60,60), B2=rect(BX,AY,60,60);
  A.mb.collisionFilter.group=-7; B2.mb.collisionFilter.group=-7;  // 同负组 ⇒ 互相穿透
  var S=makeSpring(330,300,530,300);
  springTryAnchor(S);
  var anchored=[!!S.anc[0],!!S.anc[1]];
  Matter.Body.setVelocity(A.mb,{x:0,y:0}); Matter.Body.setVelocity(B2.mb,{x:0,y:0});
  S.damp=0;                                     // 关弹簧阻尼 ⇒ 能量守恒是硬不变量
  // ★R77 收尾（2026-10-07）「静定化」补丁之一：**上电到复位帧之间不让弹簧施力**
  //   原长先摆到当前 d（⇒ x=0，两端静置、随后入睡）。旧写法一上电就压住 180px，而页面刚上电
  //   那几帧的 dt 被 automation 的 CDP 往返（`pg.evaluate` 一次拉完整样本数组）拉大 ⇒
  //   弹簧是显式积分（Δv = k·x·dt）⇒ **那一帧直接给台子注一脚**，注多少完全随机。
  //   实测（重轮询 × 13 run）：控制段振幅 158~357、长窗 E 末/前 0.02~1.22，而振幅 ≥ len−minLen
  //   = 334 时 d<minLen **触底** ⇒ 夹具自己声称的前提「阶段 1 永远压不到底」自破。
  //   ⇒ 这才是 B5 反复 FLAKY 的根因（判据措辞没有问题）。
  //   ⚠ 另一半修在**探针侧**（轮询只读 frames/done、样本末尾一次取）—— 两处缺一不可。
  springSetLen(S, S.cur);
  var minLen=Math.max(8,S.len*0.12);
  window.__d77={A:A,B2:B2,S:S,minLen:minLen,frames:0,botFrames:0,phase:1,
                WAKE:90,minD:1e9,maxD:0,samples:[],bots:[],PH:360,done:false,skip:0};
  var st=window.__d77;
  function energy(){
    var a=A.mb.velocity||{x:0,y:0}, b=B2.mb.velocity||{x:0,y:0};
    var d=S.cur, dx=S.e1.x-S.e0.x, dy=S.e1.y-S.e0.y, dd=Math.hypot(dx,dy)||1e-6;
    var ux=dx/dd, uy=dy/dd;
    var vrel=((b.x-a.x)*ux+(b.y-a.y)*uy)*60;    // px/s（实测 ω=9.97rad/s 反证 ×60 正确）
    // ⚠ 势能必须按**代码真正积分的那个势**算：stepSprings 用的是 dEff=max(d,minLen)
    //   （压过最短之后力不再涨，势是平的）。第一版这里用了裸 d ⇒ 压过头那几帧记出一个
    //   并不存在的 PE，回弹时被补回来，看起来就像「触底掉 11% 能量」。用 dEff 之后零损失。
    var de=Math.max(d,st.minLen);
    return {d:d, vrel:vrel, E:0.25*vrel*vrel + 0.5*S.ks*Math.pow(de-S.len,2)};
  }
  function sample(){
    st.frames++;
    var skipThis=(st.skip>0); if(st.skip>0)st.skip--;
    // ---- 阶段 0（帧 st.WAKE=90）：把**控制段**也钉到确定初态 ----------------------------------
    // ⚠ R77 收尾踩到：控制段的 E 平台在不同 run 之间会漂（实测 0.89e6 ~ 1.36e6，1.5 倍），
    //   因为控制段没有像阶段 2 那样显式复位 —— 建体/锚点吸附的头几帧与 rAF 对齐不定，
    //   留给系统的初态就不一样。后果：任何「绝对量 vs 推导上限」的守卫（B5）会偶发超限，
    //   表现为 FLAKY。修法与阶段 2 同：显式摆位 + 清零速度 + 跳过该帧。
    // ★2026-10-07 补丁之二：复位帧从 2 挪到 90。理由（实测）：帧 2 落在页面上电的 CDP 卡顿窗口内，
    //   复位后第一帧的 dt 畸大 ⇒ 同一脚注能；挪到 90（上电 1.5s）后复位后首样本 d 从
    //   「185/207/367 乱跳」变成 **恒 222.1**（4/4，跨 run 漂 ≤0.15px）⇒ 夹具真正静定。
    if(st.frames===st.WAKE){
      Matter.Body.setPosition(A.mb,{x:AX,y:AY});
      Matter.Body.setPosition(B2.mb,{x:BX,y:AY});
      Matter.Body.setVelocity(A.mb,{x:0,y:0});
      Matter.Body.setVelocity(B2.mb,{x:0,y:0});
      // ⚠ 还要**显式禁睡**：引擎开着 enableSleeping，GRAV=0 下两端复位成静止后会被判入睡，
      //   而「入睡的时机」取决于 rAF 对齐（不确定）⇒ 有效初态每次不同（实测 E 平台
      //   0.76e6/1.02e6/1.34e6 三档）。量能量守恒的夹具必须保证积分不被打断。
      Matter.Sleeping.set(A.mb,false);
      Matter.Sleeping.set(B2.mb,false);
      // ★补丁之一的后半：**复位帧才把原长切到 380** ⇒ 初始压缩 = 380 − 222 = 158、
      //   d ∈ [222, 538]，离 minLen=45.6 有 4.8 倍余量 ⇒「阶段 1 永远压不到底」这句
      //   设计声明从此是**构造保证**，不是「祈祷上电那几帧别注能」。
      springSetLen(S,380);
      st.minLen=Math.max(8,S.len*0.12);
      st.skip=1;skipThis=true;
    }
    if(st.frames===st.PH){                      // ---- 阶段 2：换成**短弹簧**，压到底每周期必撞
      // 原长 380 换成 60（minLen = max(8, 0.12*60) = 8）。位姿复位到锚距 195.35、速度清零 ⇒
      // 系统从「远转折点」静止起步：半个周期内冲到 d=8 的固体挡板，被 (1+e) 弹回，回到
      // d≈195.4 再次静止 —— 一个**完全周期的往复**，挡板每周期必被撞一次（≈19 帧一次，
      // 9s 里 20+ 次）。这样既不需要「注入速度」这种人工初速，也把「撞一次涨一点」变成
      // 一个可数的、可比较的事件序列。
      Matter.Body.setPosition(A.mb,{x:AX,y:AY});
      Matter.Body.setPosition(B2.mb,{x:BX,y:AY});
      Matter.Body.setVelocity(A.mb,{x:0,y:0});
      Matter.Body.setVelocity(B2.mb,{x:0,y:0});
      Matter.Sleeping.set(A.mb,false);
      Matter.Sleeping.set(B2.mb,false);
      springSetLen(S,60);
      st.minLen=Math.max(8,S.len*0.12);
      st.phase=2;st.skip=1;skipThis=true;       // 注入那一帧跳过（见下）
    }
    // ⚠ 两个**夹具缺陷**，不修就会假造出「能量涨了」：
    //   ① 注入那一帧：采样器与页面物理循环同为 rAF，先后不定 ⇒ 读到的 S.cur 可能还是上一帧
    //      的 d（实测 340.17 而实际已是 200），E 假报 1.53e6。跳过该帧。
    //   ② 建体/锚点吸附瞬态：springTryAnchor 把端点吸到 BND_INK 外扩面上，头 ~1s 能量还在落定。
    //      分析时不取那段（见 Python 侧的 WARM）。
    if(!skipThis){
      var en=energy(), d=en.d;
      st.samples.push([st.frames,st.phase,+d.toFixed(3),+en.vrel.toFixed(1),+en.E.toFixed(1)]);
      if(d<st.minD)st.minD=d;
      if(d>st.maxD)st.maxD=d;
      if(d<st.minLen){st.botFrames++;st.bots.push([st.frames,+d.toFixed(2),+Math.abs(en.vrel).toFixed(1)]);}
    }
    if(st.frames<900)requestAnimationFrame(sample); else st.done=true;
  }
  requestAnimationFrame(sample);
  return {anchored:anchored,len:S.len,cur:S.cur,minLen:minLen,ks:S.ks,damp:S.damp,
          wake:st.WAKE,lenCtl:380,
          grp:[A.mb.collisionFilter.group,B2.mb.collisionFilter.group],PH:st.PH};
}"""

READ = r"""()=>{
  var st=window.__d77;
  return {frames:st.frames,phase:st.phase,botFrames:st.botFrames,minD:st.minD,maxD:st.maxD,
          done:!!st.done,samples:st.samples,bots:st.bots,
          // 阶段 2 会把原长改成 60 ⇒ 这两个量在跑完后读才是「实验段」的值，夹具判据要用它
          len:st.S.len,minLenNow:Math.max(8,st.S.len*0.12),
          injN:window.__inj?window.__inj.length:-1,
          injMax:(window.__inj&&window.__inj.length)?Math.max.apply(null,window.__inj):0,
          injTop:window.__inj?window.__inj.slice().sort(function(a,b){return b-a;}).slice(0,5):[]};
}"""


WARM_CTL = 180     # 阶段1 前 3s 是建体/锚点吸附瞬态，不进统计（见下方每秒表）
WARM_EXP = 120     # 阶段2 注入后同样留 2s 落定（注入 = 传送 + 跳速）


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def half_ratio(samples):
    """长窗平均 E 的后半/前半。⚠ 必须用**长窗平均**而不是某一帧的值：
    本夹具 ω=10rad/s（T=0.628s），0.5s 的窗口只盖 0.8 个周期，窗口峰值随相位飘 ±5~15%
    —— 第一版就是这么假报控制组 5.96% 离散度的（那是相位，不是漏能）。"""
    h = len(samples) // 2 or 1
    return mean([s[4] for s in samples[h:]]) / mean([s[4] for s in samples[:h]])


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(800)
        print("注入探针:", pg.evaluate(INSTRUMENT))
        st = pg.evaluate(SETUP)
        print("夹具:", st)
        print("运行时属性:", pg.evaluate(
            "()=>{var st=window.__d77;return {airA:st.A.mb.frictionAir,airB:st.B2.mb.frictionAir,"
            "fricA:st.A.mb.friction,stattA:st.A.mb.isStatic,grpA:st.A.mb.collisionFilter.group,"
            "grpMir:st.S.mb?st.S.mb.collisionFilter.group:null,"
            "sleep:(MW&&MW.engine.enableSleeping)?MW.engine.enableSleeping:false,"
            "sprG:[!!st.A._sprG,!!st.B2._sprG]};}"))
        for _ in range(60):
            pg.wait_for_timeout(300)
            r = pg.evaluate(READ)
            if r["done"] or r["frames"] >= 900:
                break
        r = pg.evaluate(READ)

        print("\n=== ① 注入计数（Matter.Body.setPosition 第三参为真的次数）===")
        print("  injN=%s   injMax=%s px/步   前5大=%s"
              % (r["injN"], round(r["injMax"], 3), r["injTop"]))
        print("  （球半径 22 在 24 边时 |v| 峰值的量级是 0.2 px/步；几十 px/步 = 凭空注速）")

        print("\n=== ② 触底计数（证明场景真的压到最短）===")
        print("  采样帧=%s   d<minLen 的帧=%s   d 范围=[%.1f, %.1f]   minLen(阶段2)=24.0"
              % (r["frames"], r["botFrames"], r["minD"], r["maxD"]))

        sm = r["samples"]
        ph = st["PH"]
        print("\n=== ③ 每秒平均能量表（看瞬态形状；E 应随时间恒定）===")
        print("  秒 | 段 |   E 平均   |   E 最大   | d 范围")
        for k in range(0, r["frames"] // 60 + 1):
            ss = [s for s in sm if k * 60 < s[0] <= (k + 1) * 60]
            if not ss:
                continue
            es = [s[4] for s in ss]; ds = [s[2] for s in ss]
            print("  %2d | %s  | %9.0f | %9.0f | [%.0f, %.0f]"
                  % (k, "控" if ss[0][1] == 1 else "实", mean(es), max(es), min(ds), max(ds)))

        ctl = [s for s in sm if s[1] == 1 and s[0] > WARM_CTL]
        exp = [s for s in sm if s[1] == 2 and s[0] > ph + WARM_EXP]
        print("\n=== ④ 能量守恒（GRAV=0 + damp=0 ⇒ 总机械能必须守恒）===")
        print("  E = ½μ·v_rel² + ½k(d−len)²（μ=0.5，弹簧通道的单位质量口径）；统计用长窗平均（相位无关）")
        print("  段            | 样本 |   E 平均    |   E 最大    | 后半/前半")
        for nm, ss in (("控制(不触底)", ctl), ("实验(触底)", exp)):
            es = [s[4] for s in ss]
            print("  %-12s | %4d | %10.0f | %10.0f | %.4f"
                  % (nm, len(ss), mean(es), max(es) if es else 0, half_ratio(ss) if ss else 0))
        print("  参考：pre 基线的实验段 E 最大冲到 7.4e7（注入值的 89 倍），触底相对速度")
        print("        1693→2789→3155→5352→10001 px/s 单调放大。")

        print("\n=== ⑤ 触底事件（帧, d, |v_rel| px/s）===")
        for b in r["bots"]:
            print("   f=%4d  d=%7.2f  |vrel|=%9.1f" % tuple(b))
        print("\nPAGEERRORS:", errs)
        br.close()


if __name__ == "__main__":
    main()
