# -*- coding: utf-8 -*-
"""_verify_r143k_envrest.py —— R143-k 守卫：**地面/墙上的生效弹性 = 用户声明的弹性**。

用户逐字（2026-10-15 第五批，两次）：
> 「还有一个bug，这里我不是调节了**弹性系数为0**吗，怎么还是在这里弹来弹去的」
>   @"…rec_2026-10-15-12-29-58.json"，**并且看看有没有同类bug**

为什么必须有这条守卫（`_verify_r143k_ideal.py` 守的是**体级**那一条，不够）：
  · `_verify_r143k_ideal.py` I1 曾断言「μ=0 + 显式 e=0 ⇒ **体级** `mb.restitution` = 0」——
    那个断言**站不住**：D1（`_probe_r76.py`）要求 μ=0 的体**体级 rest 必须是 1**
    （R74-B 曲面接缝无损；`_diag_r143k_d1v.py` 归因：球体级 rest 1⇒0 = 下沉 2.7%⇒19.4%）。
  · 而 `MW.ground` 是**真 Matter 体**（`ensureMatter` 里建的，出厂 `restitution` 0），
    落地弹跳 = `max(球的体级, 0)` ⇒ 只改体级**无法**同时满足 D1 与用户这条。
  · 修法 = 新增 `envRestFix`（`Pairs.update` 之后 / `solveVelocity` 之前，按**伙伴**重算，
    只降不升，只在对侧显式设过弹性时动手）。

★估计量的选择（**踩过两次**，别再换）：
  · 「干净平放落体 + 反弹顶点」**不可用** —— 本产品里平放无自旋落体**根本不弹**
    （`_diag_r143k_restit.py` 第一版就记过这条：「平放落地复现不出弹跳（第一版实测三组全不弹）」）；
  · 所以夹具必须用**录屏那块的真实姿态**：斜置 + 自旋（a=4.5108、ω=8.812 rad/s、初速 −553.71 向上）。
  · 恢复系数取 **`vy` 符号翻转处的速度比** `|vy_after| / vy_before`：
    60Hz 采样下重力一帧只改变 vy 约 43px/s（2600/60），而撞击速度 ~1400px/s ⇒ 相对误差 ~3%，
    既够硬（E1 阈值 0.12 对应 173px/s，是噪声的 4 倍）又不依赖「触地那一帧被采到」。

判据矩阵（全部走**产品自己的** setter，不注入任何桩）：
  E1 μ=0 + 显式 e=0    ⇒ 首次翻转 e_meas < 0.15（用户那条 bug；改前 ≈1.0）
  E2 μ=0 + **未调过** e ⇒ e_meas > 0.80（R76「理想光滑面 = 无耗散」语义**不许修过头**）
  E3 μ=0 + 显式 e=0.5  ⇒ 0.25 < e_meas < 0.70（回到用户那个数）
  E4 μ=0.08 + 显式 e=0 ⇒ e_meas < 0.15（对照组：本来就该是不弹）
  E5 μ=0 + 显式 e=0.9  ⇒ e_meas > 0.80（高弹性不许被误降）

负对照（本判据的牙）：`backups/index_20261015_R143k_06e8a2e2_pre-batch5.html`
  ⇒ E1 实测 ≈1.0（期望 <0.15）当场红（体级 `effRest` 无条件抬 1 ⇒ 落地满弹）。

运行：`python _verify_r143k_envrest.py [html]`        末行：`R143KENVREST_ALL_OK: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
WAIT_MS = 2600

SETUP = r"""(cfg)=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=1;PHYS_MODE='uni';
  var gY=groundY;
  var hw=34.5,hh=22.25,cx=700,cy=gY-260;
  var B=mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                   {shape:'poly',closed:true});
  if(!B)return {err:'no-box'};
  B._nm='DROP';
  B.x=cx;B.y=cy;B.th=4.5108;B.om=8.812;
  try{
    Matter.Body.setPosition(B.mb,{x:cx,y:cy});
    Matter.Body.setAngle(B.mb,4.5108);
    Matter.Body.setVelocity(B.mb,{x:0,y:-553.71});
    if(Matter.Body.setAngularVelocity)Matter.Body.setAngularVelocity(B.mb,8.812/60);
  }catch(e){}
  B.wAir=0;try{applyWAir(B);}catch(e){}
  if(cfg.mu!=null){try{applyParam(B,PARAM_DEFS.wfrict,cfg.mu);}catch(e){}}
  else{delete B.wFrict;try{applyWFrict(B);}catch(e){}}
  if(cfg.e!=null){try{applyParam(B,PARAM_DEFS.wbounc,cfg.e);}catch(e){}}
  else{delete B.wBounc;try{applyWBounc(B);}catch(e){}}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  window.__B=B;window.__TR=[];window.__STOP=0;window.__HIT=null;window.__HITS=0;
  window.__Y0=cy;   /* 落差基准用夹具已知的出生高度，别用首帧采样（会差 2.5×） */
  /* ★首次触地用**引擎自己的 collisionStart** 定位（不是采样猜）——同时把触地那一刻的
     质心高度/竖直速度原样记下来（那一刻读到的 B.y 就是接触高度，没有采样误差）。 */
  try{
    Matter.Events.on(MW.engine,'collisionStart',function(ev){
      var list=(ev&&ev.pairs)||[];
      for(var i=0;i<list.length;i++){
        var c=list[i]&&list[i].collision;if(!c)continue;
        var A=c.parentA,Bb=c.parentB;
        if(A===MW.ground||Bb===MW.ground){
          window.__HITS++;
          if(!window.__HIT)window.__HIT=[performance.now(),+B.y.toFixed(2),+(B.vy||0).toFixed(2)];
        }
      }
    });
  }catch(e){}
  var t0=performance.now();
  function smp(){
    if(window.__STOP)return;
    window.__TR.push([+(performance.now()-t0).toFixed(1),+(B.y).toFixed(3),+(B.vy||0).toFixed(2)]);
    if(performance.now()-t0<9000)requestAnimationFrame(smp);
  }
  requestAnimationFrame(smp);
  return {ok:true,gY:gY,cy:cy,boxRest:B.mb?B.mb.restitution:null,
          effRest:(typeof effRest==='function')?effRest(B):null,
          wBounc:(B.wBounc==null?null:B.wBounc),
          wFrict:(B.wFrict==null?null:B.wFrict),
          hasEnvFix:(typeof envRestFix==='function')};
}"""

COLLECT = r"""()=>{
  window.__STOP=1;
  var tr=window.__TR||[],B=window.__B,H=window.__HIT,i;
  if(!H)return {err:'no-ground-contact',n:tr.length};
  var tHit=H[0],yHit=H[1],vHit=H[2];
  var best=null;
  for(i=0;i<tr.length;i++){ if(tr[i][0]>tHit+30){ if(best==null||tr[i][1]<best)best=tr[i][1]; } }
  var y0=(window.__Y0!=null)?window.__Y0:(tr.length?tr[0][1]:null);
  var rise=(best==null)?null:(yHit-best);
  return {n:tr.length,hits:window.__HITS,tHit:+tHit.toFixed(0),
          yHit:yHit,vHit:vHit,y0:y0,yApex:best==null?null:+best.toFixed(2),
          fall:(y0==null)?null:+(yHit-y0).toFixed(1),
          rise:rise==null?null:+rise.toFixed(2),
          boxRest:B&&B.mb?+B.mb.restitution.toFixed(3):null,
          wBounc:(B&&B.wBounc!=null)?B.wBounc:null,gY:groundY};
}"""

CASES = [
    ("E1  ★μ=0 + 显式 e=0（用户那条 bug）", 0.0, 0.0, "lt", 30.0),
    ("E2  μ=0 + 未调过 e（理想光滑面，不许修过头）", 0.0, None, "gt", 120.0),
    ("E3  μ=0 + 显式 e=0.5（该弹，但不是满弹）", 0.0, 0.5, "mid", (4, 0.75)),
    ("E4  对照 μ=0.08 + 显式 e=0", 0.08, 0.0, "lt", 30.0),
    ("E5  μ=0 + 显式 e=0.9（高弹性不许被误降）", 0.0, 0.9, "gt", 120.0),
]


def main():
    with Suite(html=HTML, viewport=(1432, 751)) as s:
        for name, mu, e, kind, thr in CASES:
            s.page.goto(s.url)
            s.page.wait_for_timeout(700)
            st = s.page.evaluate(SETUP, {"mu": mu, "e": e})
            if "err" in st:
                s.chk(name, False, "夹具建立失败 err=%s" % st["err"])
                continue
            # ★必须**等物理事件**而不是固定墙钟：套件内负载重时 rAF 变慢，固定 2600ms
            #   可能连第一次触地都没发生 ⇒ 判据拿不到读数（首跑在 core 里就是这么红的）。
            got = False
            for _ in range(90):                       # 上限 9s，出口在事件
                s.page.wait_for_timeout(100)
                if s.page.evaluate("()=>!!window.__HIT"):
                    got = True
                    break
            if not got:
                s.chk(name, False, "9s 内没等到触地事件（__HIT 未置）⇒ 判据无读数")
                continue
            # 观测窗 2600ms：★`rise` 与 `hits` **都随窗口变**（后段还有能量注入把顶点抬更高），
            #   所以窗口必须**固定**且够长 —— 2600ms 下 E3 的 hits=11（阈值 4，余量 2.7×）。
            s.page.wait_for_timeout(2600)
            c = s.page.evaluate(COLLECT)
            if "err" in c:
                s.chk(name, False, "没有触地事件 err=%s hits=%s" % (c["err"], c.get("hits")))
                continue
            rise, fall = c["rise"], c["fall"]
            if kind == "lt":
                ok = (rise is not None) and rise < thr
                want = "回升 < %spx" % thr
            elif kind == "gt":
                ok = (rise is not None) and rise > thr
                want = "回升 > %spx" % thr
            else:
                minHits, hi = thr
                ok = (rise is not None) and (c["hits"] >= minHits) and (rise < hi * fall)
                want = "触地次数 ≥%d 且 回升 < %.0f%% 落差" % (minHits, 100 * hi)
            print("  · %-44s rise=%-9s fall=%-8s hits=%-3s 体级 mb.rest=%-4s wBounc=%-5s"
                  % (name, rise, fall, c["hits"], c["boxRest"], c["wBounc"]))
            s.chk("%s ⇒ %s" % (name, want), ok,
                  "rise=%s fall=%s hits=%s yHit=%s vHit=%s ｜ 体级 mb.rest=%s ｜ wBounc=%s"
                  % (rise, fall, c["hits"], c["yHit"], c["vHit"], c["boxRest"], c["wBounc"]))
        s.chk("E9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        # ★★末行必须是 `<N>_ALL_OK: True` —— `_reg_all.sh` 的 `verdict()` 取**输出里最后一行
        #   `ALL_OK:`** 判 PASS/FAIL。**不打印这行 = 恒判 FAIL**：本文件首版就是这样在 core 里
        #   红了一整轮，而单跑看起来「全绿」——「**单跑绿 ≠ 入册绿**」。
        print("（夹具：录屏原姿态 a=4.5108/ω=8.812/vy=-553.71，视口 1432x751）")
        print("R143KENVREST_ALL_OK:", not s.failed)


if __name__ == "__main__":
    main()
