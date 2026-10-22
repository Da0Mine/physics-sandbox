# -*- coding: utf-8 -*-
"""R88③ 诊断：杠杆「右边重物砸下来、左边 1kg 纹丝不动」——冲量链到底断在哪一环。

用户原话（R84 第 3 条）：
  「还有那个之前我做的杠杆怎么又翘不动了，就是这样右边有500kg从高处释放，左边只有1kg，
    竟然搞不动左边？」

源码读出的**三段串联**的门（缺任何一段，杠杆就完全不动）：
  ① rodResolve 的支撑循环必须把某个对方认成支点 ⇒ 才会置 `pivotLock`（要求：`O2.mb.isStatic`）
  ② rodResolve 末尾 `B._hinge=pivotLock`
  ③ rodImpactFeedback 的护栏④ `if(!rod._hinge)continue;` —— **整条冲击通道的总闸**
⇒ 假设 H-A：用户搭支点用的是**形状工具画出来的三角/方块**（动态 W 体，不加固定），
   于是 ① 不成立 ⇒ ② false ⇒ ③ 直接跳过 ⇒ 重物砸在杆的静态镜像板上被弹开，
   **杆一点反作用都收不到** ⇒ 左边当然纹丝不动。症状与用户的描述逐字吻合。
   而设计者心里的用法是「右键把方块固定住」（代码注释里写的就是这个）。

本诊断把三种支点形态放在**同一支夹具、同一个下落高度**下对比，并直接数三个计数：
  · hingeN      —— 有多少帧 `rod._hinge` 为真（① ② 有没有成立）
  · fbCallN     —— rodImpactFeedback 被调用的帧数（说明「真的撞上了」）
  · fbPassN     —— 真正走到「给杆加速度」那一行的帧数（③ 之后还有 vt 与护栏①/②）
最后给「左边 1kg 的**最大上升量**」—— 这是用户唯一看得见的量。

用法： D:/python3.12.1/python.exe _diag_r88f_lever_pivot.py [index.html]
"""
import sys

from _harness import Suite

BUILD = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  if(window.__fbOrig){rodImpactFeedback=window.__fbOrig;window.__fbOrig=null;}
  var gY=groundY;
  function blk(x,y,h,mass){
    var B=mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],{shape:'poly',closed:true});
    if(!B)return null;
    if(mass!=null){if(typeof applyParam==='function'&&PARAM_DEFS.wmass)applyParam(B,PARAM_DEFS.wmass,mass);B.mass=mass;}
    return B;
  }
  var fh=20,fx=700,fy=gY-fh;
  var ful=blk(fx,fy,fh,null);
  if(!ful)return {err:'no-fulcrum'};
  if(cfg.fixedFul){ful.fixed=true;Matter.Body.setStatic(ful.mb,true);}
  var ry=fy-fh-2;
  var rod=makeRod(fx,ry,0,0);
  if(!rod)return {err:'no-rod'};
  var bw=15,arm=cfg.arm;
  var rodTop=ry-(typeof BND_INK!=='undefined'?BND_INK:2.325);
  var L=blk(fx-arm,rodTop-bw-1,bw,cfg.lm);
  if(!L)return {err:'no-left'};
  // 右端重物：从 rodTop 上方 cfg.dropH 处自由释放，正对杆的右端
  var R=blk(fx+arm,rodTop-cfg.dropH,cfg.rb,cfg.rm);
  if(!R)return {err:'no-right'};
  // ⚠ 夹具自证的必要条件：新造出来的重物必须**真的会下落**。初版漏了这一步，
  //   结果「右重物从 y=456 落到 456」—— 它一直睡着/没醒，整支夹具等于在量「静止重物的静压」，
  //   而两个对照臂却给出了 22.8px vs 0.0px 的差 —— 差点把夹具故障读成产品结论。
  Matter.Sleeping.set(R.mb,false);
  Matter.Body.setVelocity(R.mb,{x:0,y:0});
  Matter.Sleeping.set(L.mb,false);
  // 仅观测：数 rodImpactFeedback 的调用与「真正施加」的次数
  if(!window.__fbOrig){
    window.__fbOrig=rodImpactFeedback;
    rodImpactFeedback=function(pre){
      var out=window.__fbOrig.call(this,pre);
      var rec=window.__rec;if(rec){rec.fbCallN++;
        var g=window.__g;
        if(g&&g.rod&&g.rod._hinge)rec.hingeAtCall++;
        var v=Math.abs(g.rod.om||0);if(v>rec.omAtCallMax)rec.omAtCallMax=v;}
      return out;
    };
  }
  window.__g={ful:ful,rod:rod,L:L,R:R,fx:fx,fy:fy,ry:ry,arm:arm,gY:gY,bw:bw};
  var rec={on:true,n:0,fixedFul:!!cfg.fixedFul,dropH:cfg.dropH,rm:cfg.rm,lm:cfg.lm,
           ry0:ry,Ly0:L.y,Ry0:R.y,rodTh0:rod.th,
           LyMin:1e9,LyMax:-1e9,LxMin:1e9,LxMax:-1e9,
           omMax:0,thMin:1e9,thMax:-1e9,rodYMax:-1e9,rodXDrift:0,
           hingeN:0,fbCallN:0,hingeAtCall:0,omAtCallMax:0,
           // ⚠ y 轴向下增长 ⇒ 「落到最低」是 **max** 不是 min。初版写成 RYmin，
           //   于是「下落 0.0px」把一支好夹具读成了坏的（差点又去改一个不存在的问题）。
           RYmax:-1e9,RcontactY:null};
  window.__rec=rec;
  (function loop(){
    var Q=window.__rec;if(!Q||!Q.on)return;
    var g=window.__g;
    if(g.L.y<Q.LyMin)Q.LyMin=g.L.y;
    if(g.L.y>Q.LyMax)Q.LyMax=g.L.y;
    if(g.L.x<Q.LxMin)Q.LxMin=g.L.x;
    if(g.L.x>Q.LxMax)Q.LxMax=g.L.x;
    if(g.R.y>Q.RYmax)Q.RYmax=g.R.y;
    if(g.rod.th<Q.thMin)Q.thMin=g.rod.th;
    if(g.rod.th>Q.thMax)Q.thMax=g.rod.th;
    var o=Math.abs(g.rod.om||0);if(o>Q.omMax)Q.omMax=o;
    if(g.rod.y>Q.rodYMax)Q.rodYMax=g.rod.y;
    var dx=Math.abs(g.rod.x-g.fx);if(dx>Q.rodXDrift)Q.rodXDrift=dx;
    if(g.rod._hinge)Q.hingeN++;
    Q.n++;
    if(Q.n<420)requestAnimationFrame(loop);else Q.on=false;
  })();
  return {fx:fx,fy:fy,ry:ry,rodLen:rod.len,rodMass:rodMassOf(rod),
          Lmass:(L.mass!=null?L.mass:null),Rmass:(R.mass!=null?R.mass:null),
          lm:cfg.lm,rm:cfg.rm,
          RmbMass:R.mb.mass,gY:gY,rodTop:rodTop,dropH:cfg.dropH};}"""

READ = r"""()=>{
  var Q=window.__rec,g=window.__g;
  return {fixedFul:Q.fixedFul,dropH:Q.dropH,rm:Q.rm,lm:Q.lm,
          左侧上升px:(Q.Ly0-Q.LyMin),左侧横向漂px:(Q.LxMax-Q.LxMin),
          杆th_deg:(Q.thMax-Q.thMin)*180/Math.PI,杆om峰值:Q.omMax,
          杆y下沉px:(Q.rodYMax-Q.ry0), 杆横向漂px:Q.rodXDrift,
          hingeN:Q.hingeN,fbCallN:Q.fbCallN,hingeAtCall:Q.hingeAtCall,omAtCallMax:Q.omAtCallMax,
          frames:Q.n,右重物下落px:(Q.RYmax-Q.Ry0),右重物最低y:Q.RYmax,右重物出发y:Q.Ry0};}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 108)
        print("R88③ 杠杆冲量链诊断（支点是不是静态，决定整条链通不通）  基线 = %s" % html)
        print("=" * 108)
        cases = [
            ("支点**已固定**（设计者心里的用法）", True, 220),
            ("支点**未固定**（形状工具画出来的三角/方块 = 动态）", False, 220),
            ("支点未固定 + 砸得更狠（下落 400px）", False, 400),
        ]
        rows = []
        for label, fixedful, dropH in cases:
            pg.goto(s.url); pg.wait_for_timeout(600)
            st = pg.evaluate(BUILD, {"fixedFul": fixedful, "dropH": dropH,
                                     "arm": 90, "lm": 1, "rm": 500, "rb": 20})
            if "err" in st:
                print("  %s → 夹具失败: %s" % (label, st)); continue
            pg.wait_for_timeout(7000)
            q = pg.evaluate(READ)
            q["杆y下沉px"] = q["杆y下沉px"] if abs(q["杆y下沉px"]) < 1e6 else float("nan")
            rows.append((label, st, q))
            print("\n  【%s】" % label)
            print("    夹具自证：杆长 %.0f 杆质量 %.2fkg  左块 %.1fkg  右重物 %.0fkg(Matter %.2f)"
                  % (st["rodLen"], st["rodMass"], st["lm"] or -1, st["rm"], st["RmbMass"]))
            print("    冲量链计数：rod._hinge 为真的帧数 %d/420   rodImpactFeedback 调用 %d 帧"
                  "   调用时杆已铰接 %d 次" % (q["hingeN"], q["fbCallN"], q["hingeAtCall"]))
            print("    结果：左边 1kg **最大上升 %.1fpx**   杆转角 %.1f°   杆 |ω| 峰值 %.2f rad/s"
                  % (q["左侧上升px"], q["杆th_deg"], q["杆om峰值"]))
            print("    其它：左块横向漂 %.1fpx   右重物从 y=%.0f 落到 %.0f（下落 %.1fpx）"
                  % (q["左侧横向漂px"], q["右重物出发y"], q["右重物最低y"], q["右重物下落px"]))
            sys.stdout.flush()

        print("\n【判据】")
        for label, st, q in rows:
            s.chk("L0 夹具自证：%s —— 右重物确实下落 > 150px" % label[:12],
                  q["右重物下落px"] > 150, "下落 %.1fpx" % q["右重物下落px"])
        if len(rows) >= 2:
            fix_q = rows[0][2]
            dyn_q = rows[1][2]
            s.chk("L1 已固定的支点：铰接必须成立（hinge 帧数 > 0）",
                  fix_q["hingeN"] > 0, "hingeN=%d" % fix_q["hingeN"])
            s.chk("L2 已固定的支点：重物砸下后杆必须收到冲量（fbCall 帧数 > 0）",
                  fix_q["fbCallN"] > 0, "fbCallN=%d" % fix_q["fbCallN"])
            print("    —— 对照：未固定的支点 hingeN=%d、fbCallN=%d" % (dyn_q["hingeN"], dyn_q["fbCallN"]))
            s.chk("L3 改码后：**画出来的动态支点**也能成立铰接（hingeN > 0）",
                  dyn_q["hingeN"] > 0, "hingeN=%d（改码前恒 0）" % dyn_q["hingeN"])
            s.chk("L4 改码后：动态支点下左边 1kg 真的被抬起来了（上升 > 5px）",
                  dyn_q["左侧上升px"] > 5.0,
                  "上升 %.1fpx（改码前 0.0px）" % dyn_q["左侧上升px"])
        s.chk("Z1 全程无 pageerror", not s.pageerrors, str(s.pageerrors[:2]))

    print("R88F_ALL_OK:", not s.failed)


if __name__ == "__main__":
    main()
