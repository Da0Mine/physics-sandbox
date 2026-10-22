# -*- coding: utf-8 -*-
"""R85-B 诊断：杠杆「右边落重物、左边 1kg 却翘不动」（先量，不改码）。

用户原话（R84 第 3 条）：
  「还有那个之前我做的杠杆怎么又翘不动了，就是这样右边有500kg从高处释放，左边只有1kg，
    竟然搞不动左边？」

⚠ 用户给的截图不在工作目录里 ⇒ 只能按源码语义**重建**场景。重建依据（R73-G 的注释里
  已经记录过一次同类实测）：
    「实测（_diag_r73_lever2.py）：压在支点上的杆被 2000kg 一砸就沉下去，重物穿过去落到
      地面线，另一端的 1kg 纹丝不动。」
  也就是说 **R73-G 修过同一个症状** ⇒ 本轮可能是回归（regression）。
  ⚠ 而 `_probe_r73.py` 在丢失名单里（见 `_reg_all.sh` 的 MISSING_HISTORICAL）——
    杠杆这条通道**当前零回归覆盖**，坏了没人知道。

场景（按源码语义）：
  · 支点 = 一块**静态** W 方块。rodResolve 的支撑循环 `if(!O2.mb.isStatic)continue;`
    只认静态对方 —— 动态方块在 Matter 里本来就会与杆的静态镜像碰撞，不需要手写通道。
  · 杆 = `makeRod`（kind 'T'，len=170，`hasG=true` ⇒ 吃重力，默认质量 rodMassOf=len/170=1）。
    杆心与支点中心线对齐 ⇒ 接触点 sAlong≈0 ⇒ 落在 ROD_PIVOT_BAND(0.5)·hl 带内 ⇒ **铰接**。
  · 左端 1kg 方块静置在杆左端；右端重物自高处落下。

═══ 夹具自伤史（两版都被自己的夹具咬过，别再犯） ═══════════════════════════════════
  第一版：左块中心放在 ry-2-bw ⇒ 底面 y=ry-2，而杆上表面在 ry-BND_INK=ry-2.325 ⇒
    **一开始就嵌进墨带 0.325px**，Matter 当场把它弹起 27px。于是「左端上抬 27px」是夹具
    自己造的假象，而且它还在重物到达前先砸了杆端一下（杆提前转了 −15°）。
  第二版（本文件）：改成留 1.5px 空气间隙 ⇒ 嵌进问题没了（自证 gap=+1.50px），但**又暴露出
    第二层自伤**：1.5px 自由落体应当只反弹 ~1.6px，实测左块在**重物到达之前**就被弹起
    **25.2px**（三个质量档位逐位相同 ⇒ 与本轮的落体质量无关，是夹具自身的落-弹动态）。
    而且这 25px 的落弹把杆在重物到达前就转动了 —— 时序又一次不可用。
  ⇒ 第三版（本文件当前版）：**两相夹具**。
      相 1（静置）：只建 支点 + 杆 + 左块，等 1.2s 让它把落-弹churn完；
      相 2（落体）：相 1 静止后**才**生成右侧重物，并把「抬起量」的基准重置为相 1 末态。
     相 1 的落弹幅度本身仍然打印（它是夹具可信度的自证），但**不参与**任何判据。

量什么（全部只打印）：
  A 夹具自证：几何、铰接是否成立（`rod._hinge`）、左块初始离杆间隙、相 1 的落弹幅度、
    相 1 结束时杆是否已静止（`rodTh` 极差 / |om|）。
  B 相 2 逐帧（页内 rAF）：左端块 y（**翘起来的唯一判据**）、左端块 x（滑走 = 另一种失效）、
    重物 y、杆 th / om / 心 x·y、`_hinge` 是否成立、杆心是否沉到支点心以下。
  C 计数三个失效通道：铰接帧数、下沉帧数、左块上抬极值。
  对照臂：右端质量 5 / 50 / 500 / 2000 —— 找出「多重大才撬得动」。

用法： D:/python3.12.1/python.exe _diag_r85b_lever.py [index.html]
"""
import sys

from _harness import Suite

MASSES = [5, 50, 500, 2000]

# ----------------------------------------------------------------------------------
# 相 1：只建 支点 + 杆 + 左块（静置）
# ----------------------------------------------------------------------------------
BUILD = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  var gY=groundY;
  function blk(x,y,h,mass){
    var B=mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],{shape:'poly',closed:true});
    if(!B)return null;
    if(mass!=null&&typeof applyParam==='function'){
      applyParam(B,PARAM_DEFS.wmass?PARAM_DEFS.wmass:PARAM_DEFS.mass,mass);
    }
    if(mass!=null)B.mass=mass;      // 手写冲量通道读的是 B.mass（见 collideBodies 4020）
    return B;
  }
  window.__blk=blk;
  var fh=20,fx=cfg.fx,fy=gY-fh;
  var ful=blk(fx,fy,fh,0);
  if(!ful)return {err:'no-fulcrum'};
  ful.fixed=true;Matter.Body.setStatic(ful.mb,true);
  var ry=fy-fh-2;                   // 杆心 y（架在支点顶面上）
  var rod=makeRod(fx,ry,0,0);
  if(!rod)return {err:'no-rod'};
  var bw=15,arm=cfg.arm,gap=cfg.gap;
  var rodTop=ry-(typeof BND_INK!=='undefined'?BND_INK:2.325);
  var L=blk(fx-arm,rodTop-gap-bw,bw,cfg.lm);   // 半边长必须用 bw，不是质量（h=1 ⇒ 周长 4 < BND_MIN_LEN=50 ⇒ null）
  if(!L)return {err:'no-left'};
  window.__g={ful:ful,rod:rod,L:L,R:null,fx:fx,fy:fy,ry:ry,arm:arm,gY:gY,
              rodTop:rodTop,bw:bw,gap:gap};
  var rec={on:true,n:0,dropped:false,dropFrame:null,
           Ly0:L.y,Lx0:L.x,
           preLyMin:1e9,preLyMax:-1e9,preThMin:1e9,preThMax:-1e9,preOmMax:0,
           LyDrop0:null,rodThDrop0:null,rodYDrop0:null,rodXDrop0:null,
           LyMin:1e9,LyMax:-1e9,LxMin:1e9,LxMax:-1e9,
           rodThMin:1e9,rodThMax:-1e9,omMax:0,
           rodYMin:1e9,rodYMax:-1e9,rodXMin:1e9,rodXMax:-1e9,
           touchN:null,LyBeforeTouchMin:1e9,
           hingeN:0,sinkN:0,rows:[]};
  window.__rec=rec;
  (function loop(){
    var Q=window.__rec;if(!Q||!Q.on)return;
    var g=window.__g;
    if(!Q.dropped){
      if(g.L.y<Q.preLyMin)Q.preLyMin=g.L.y;
      if(g.L.y>Q.preLyMax)Q.preLyMax=g.L.y;
      if(g.rod.th<Q.preThMin)Q.preThMin=g.rod.th;
      if(g.rod.th>Q.preThMax)Q.preThMax=g.rod.th;
      if(Math.abs(g.rod.om||0)>Q.preOmMax)Q.preOmMax=Math.abs(g.rod.om||0);
    }else{
      if(g.L.y<Q.LyMin)Q.LyMin=g.L.y;
      if(g.L.y>Q.LyMax)Q.LyMax=g.L.y;
      if(g.L.x<Q.LxMin)Q.LxMin=g.L.x;
      if(g.L.x>Q.LxMax)Q.LxMax=g.L.x;
      if(g.rod.th<Q.rodThMin)Q.rodThMin=g.rod.th;
      if(g.rod.th>Q.rodThMax)Q.rodThMax=g.rod.th;
      if(Math.abs(g.rod.om||0)>Q.omMax)Q.omMax=Math.abs(g.rod.om||0);
      if(g.rod.y>Q.rodYMax)Q.rodYMax=g.rod.y;
      if(g.rod.y<Q.rodYMin)Q.rodYMin=g.rod.y;
      if(g.rod.x<Q.rodXMin)Q.rodXMin=g.rod.x;
      if(g.rod.x>Q.rodXMax)Q.rodXMax=g.rod.x;
      if(g.rod._hinge)Q.hingeN++;
      if(g.rod.y>g.fy)Q.sinkN++;
      if(g.R&&Q.touchN===null&&(g.R.y+g.bw)>=g.rodTop-1){Q.touchN=Q.n;Q.LyBeforeTouchMin=g.L.y;}
      if(g.R&&Q.touchN===null&&g.L.y<Q.LyBeforeTouchMin)Q.LyBeforeTouchMin=g.L.y;
    }
    if(Q.rows.length<900)Q.rows.push([Q.n,Q.dropped?1:0,
      Math.round(g.L.y*10)/10,Math.round(g.L.x*10)/10,
      g.R?Math.round(g.R.y*10)/10:-1,
      Math.round(g.rod.th*18000/Math.PI)/100,Math.round(g.rod.y*10)/10,Math.round(g.rod.x*10)/10,
      g.rod._hinge?1:0,Math.round((g.rod.om||0)*1000)/1000]);
    Q.n++;requestAnimationFrame(loop);
  })();
  return {fx:fx,fy:fy,ry:ry,rodTop:rodTop,gY:gY,arm:arm,gap:gap,bw:bw,
          rodLen:rod.len,rodMass:rodMassOf(rod),rodTh:rod.th*180/Math.PI,
          rodX:rod.x,rodY:rod.y,Lm:L.mass,Lxy:[L.x,L.y],Lx:L.x,
          fulStatic:!!ful.mb.isStatic,rodHasG:!!rod.hasG,
          gapActual:(rodTop-(L.y+bw))};
}"""

# ----------------------------------------------------------------------------------
# 相 2：静置完成后才生成右侧重物，并把抬起基准重置为相 1 末态
# ----------------------------------------------------------------------------------
DROP = r"""(cfg)=>{
  var g=window.__g,Q=window.__rec;
  if(!g||!Q)return {err:'no-fixture'};
  if(Q.dropped)return {err:'already-dropped'};
  var R=window.__blk(g.fx+g.arm,cfg.dropY,g.bw,cfg.rm);
  if(!R)return {err:'no-right'};
  Matter.Body.setVelocity(R.mb,{x:0,y:0});
  g.R=R;
  Q.dropped=true;Q.dropFrame=Q.n;
  Q.LyDrop0=g.L.y;Q.rodThDrop0=g.rod.th;Q.rodYDrop0=g.rod.y;Q.rodXDrop0=g.rod.x;
  return {dropFrame:Q.n,LyDrop0:g.L.y,rodThDrop0:g.rod.th*180/Math.PI,
          rodYDrop0:g.rod.y,rodY_ref:g.ry,Rm:R.mass,Rxy:[R.x,R.y],
          rodTop:g.rodTop,dropDist:(g.rodTop-cfg.dropY)};
}"""

READ = r"""()=>{var Q=window.__rec,g=window.__g;Q.on=false;
  return {n:Q.n,dropped:Q.dropped,dropFrame:Q.dropFrame,
          Ly0:Q.Ly0,Lx0:Q.Lx0,
          preLyMin:Q.preLyMin,preLyMax:Q.preLyMax,
          preThMin:Q.preThMin*180/Math.PI,preThMax:Q.preThMax*180/Math.PI,preOmMax:Q.preOmMax,
          LyDrop0:Q.LyDrop0,rodThDrop0:Q.rodThDrop0===null?null:Q.rodThDrop0*180/Math.PI,
          rodYDrop0:Q.rodYDrop0,rodXDrop0:Q.rodXDrop0,
          LyMin:Q.LyMin,LyMax:Q.LyMax,LxMin:Q.LxMin,LxMax:Q.LxMax,
          liftUp:(Q.LyDrop0===null?null:Q.LyDrop0-Q.LyMin),
          sink:(Q.LyDrop0===null?null:Q.LyMax-Q.LyDrop0),
          rodThMin:Q.rodThMin*180/Math.PI,rodThMax:Q.rodThMax*180/Math.PI,
          rodThNow:g.rod.th*180/Math.PI,omMax:Q.omMax,
          rodYMin:Q.rodYMin,rodYMax:Q.rodYMax,rodXMin:Q.rodXMin,rodXMax:Q.rodXMax,
          touchN:Q.touchN,LyBeforeTouchMin:Q.LyBeforeTouchMin,
          hingeN:Q.hingeN,sinkN:Q.sinkN,
          LyNow:g.L.y,RyNow:g.R?g.R.y:null,LxNow:g.L.x,fy:g.fy,ry:g.ry,
          rowN:Q.rows.length,rows:Q.rows.filter(function(r,i){return i<6||i%10===0;}).slice(0,42)};}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 112)
        print("R85-B 杠杆诊断（两相夹具）  基线 = %s" % html)
        print("=" * 112)
        for rm in MASSES:
            pg.goto(s.url)
            pg.wait_for_timeout(600)
            st = pg.evaluate(BUILD, {"lm": 1, "fx": 700, "arm": 55, "gap": 1.5})
            if "err" in st:
                print("\n右端 %-5s kg 建夹具失败: %s" % (rm, st))
                continue
            print("\n--- 右端 %s kg（左端 1 kg，力臂 ±%spx，间隙 %.1fpx）" % (rm, st["arm"], st["gap"]))
            print("    相1 夹具：地面 y=%.0f 支心(%.0f,%.0f) 静态=%s | 杆 len=%.0f 质量=%s 初始th=%.2f° "
                  "心(%.0f,%.0f) hasG=%s | 左块 m=%s @(%.0f,%.0f)"
                  % (st["gY"], st["fx"], st["fy"], st["fulStatic"], st["rodLen"], st["rodMass"],
                     st["rodTh"], st["rodX"], st["rodY"], st["rodHasG"],
                     st["Lm"], st["Lxy"][0], st["Lxy"][1]))
            print("    自证：左块底面距杆上表面 %.2fpx（目标 %.1f；负 = 嵌进墨带 ⇒ 夹具自伤）"
                  % (st["gapActual"], st["gap"]))
            pg.wait_for_timeout(1200)                 # ← 静置：把落-弹 churn 走完
            dp = pg.evaluate(DROP, {"rm": rm, "dropY": 300.0})
            if "err" in dp:
                print("    相2 生成重物失败: %s" % dp)
                continue
            print("    相2 起点：帧 %d，左块基准 y=%.1f，杆 th=%.2f°，重物 m=%s 从 y=%.0f 落到杆面 y=%.1f"
                  "（落差 %.0fpx）"
                  % (dp["dropFrame"], dp["LyDrop0"], dp["rodThDrop0"], dp["Rm"],
                     dp["Rxy"][1], dp["rodTop"], dp["dropDist"]))
            pg.wait_for_timeout(4500)
            q = pg.evaluate(READ)
            print("    自证·相1 落-弹：左块 y 在 %.1f~%.1f 之间摆动（幅度 %.1fpx，与本轮落体质量无关，"
                  "不参与判据）" % (q["preLyMin"], q["preLyMax"], q["preLyMax"]-q["preLyMin"]))
            print("    自证·相1 末态杆：th 极差 %.2f°，|om|峰值 %.2f rad/s（≈0 才说明重物落下来之前杆是静的）"
                  % (q["preThMax"]-q["preThMin"], q["preOmMax"]))
            print("    重物到达杆面的帧 = %s（落体用 %s 帧）"
                  % (q["touchN"], (q["touchN"]-q["dropFrame"]) if q["touchN"] else None))
            print("    到达前左块漂移 = %.2fpx" % (abs(q["LyBeforeTouchMin"]-q["LyDrop0"])
                  if q["touchN"] else -1))
            print("    ★左端块 y：落体基准 %.1f → 最高 %.1f（**上抬 %.1fpx**）/ 最低 %.1f（下压 %.1fpx）"
                  % (q["LyDrop0"], q["LyMin"], q["liftUp"], q["LyMax"], q["sink"]))
            print("      左端块 x：[%.1f,%.1f]（基准 %.1f，滑移最大 %.1fpx）"
                  % (q["LxMin"], q["LxMax"], q["Lx0"],
                     max(abs(q["LxMax"]-q["Lx0"]), abs(q["Lx0"]-q["LxMin"]))))
            print("    杆：th %.2f°~%.2f°（末 %.2f°） |om|峰值 %.2f rad/s  心 y %.1f→[%.1f,%.1f] 心 x[%.1f,%.1f]"
                  % (q["rodThMin"], q["rodThMax"], q["rodThNow"], q["omMax"],
                     q["rodYDrop0"], q["rodYMin"], q["rodYMax"], q["rodXMin"], q["rodXMax"]))
            print("    铰接帧数 %d/%d；杆心沉到支点心以下的帧数 %d；左块末态 y=%.1f（在地面 y≈%.0f 上方？）"
                  % (q["hingeN"], q["n"]-q["dropFrame"], q["sinkN"], q["LyNow"], q["fy"]))
            print("    逐帧(相1头6帧 + 相2每10帧) [n, 相, 左y, 左x, 重物y, 杆th°, 杆心y, 杆心x, hinge, om]:")
            for r in q["rows"]:
                print("      ", r)
            sys.stdout.flush()
        print("\nPAGEERRORS:", s.pageerrors[:3])
        print("R85B_DIAG_DONE: True")


if __name__ == "__main__":
    main()
