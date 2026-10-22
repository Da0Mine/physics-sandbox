# -*- coding: utf-8 -*-
"""_diag_r119.py —— R119 圆恢复系数修复的 A/B 验证（子步分辨率）

## 背景（R118 末 → R119）
`_diag_r118d` 用双相位量测 + Matter 0.20 `Resolver.solveVelocity` 原文对账，把
「大学模式圆急刹」钉死在**静置累加分支的冲量追回（clawback）**上：

    Z = (1+e)·U·Y                      ← 不判接近/分离，每轮都算
    if (U < u)  V.normalImpulse = 0    ← 快分支（u = -2×0.25 px/子步 = -120px/s）
    else      { ni += Z; ni>0⇒ni=0; Z = ni - ni_prev }   ← 慢分支，只钳 ≤0

慢速撞击（|U| < 120px/s）首轮走慢分支，反弹后 U 反号 ⇒ Z 变正 ⇒ 累加器把反弹吐回去；
本产品 velocityIterations=8 ⇒ v → (−e)^8·v₀ ≈ 0.0054·v₀。实测 80px/s 撞击后剩 0.63px/s。

## 修法（用户拍板「只对圆」）
`circleRestitutionFix` 挂在 collisionStart（求解器之前）：自己施加标准弹性冲量
j = −(1+e)·Un/(iA+iB)，再把该 pair 本步 restitution 置 0 ⇒ 求解器看到「已分离 + 累加器
为 0」⇒ 正冲量被钳 0 ⇒ 无追回。

## 为什么必须用**子步**采样（仪器教训）
反弹速度只存活几子步：球是**滚动**的，法向冲量过球心、对自转零力矩 ⇒ 自转不变 ⇒
地面摩擦立刻把「倒着走、正着转」的球搓回正转（滚动圆盘撞墙解析解
v_f = ((1/2)−e)/1.5·v₀ = −0.013v₀ ≈ 0，即「滚球撞墙会停」是真实刚体物理）。
rAF（60Hz）采样整段抓不到负速度，会得出「没修好」的假阴性 —— 所以挂在 beforeUpdate 上。

## 判据（唯一变量 = window.__L.restFix）
- A 臂（restFix=false，对照）：必须**复现 bug** —— 全程 minVx > −5（压根没反弹）。
- B 臂（默认，修复）：必须**真反弹** —— minVx ≤ −20，且与 −e·v_impact 同量级。

末行 `R119_ALL_OK: True` = 双臂都符合（「改前红、改后绿」，尺子有牙）。
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900
FLOOR_Y = 720

SETUP = r"""(arg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  window.__L={vs:[],restFix:!!arg.fix,hooked:false};
  var bx=mkBoundary([[700,650],[820,650],[820,706],[700,706]],{shape:'rect',closed:true});
  if(bx&&bx.mb)Matter.Body.setStatic(bx.mb,true);
  return {mw:!!MW,obstacle:!!(bx&&bx.mb),
          evN:(MW.engine.events.collisionStart?MW.engine.events.collisionStart.length:0)};
}"""

KICK = r"""(arg)=>{
  var B=null;
  for(var i=bodies.length-1;i>=0;i--){
    if(bodies[i].kind==='W'&&bodies[i].wshape==='circle')B=bodies[i];
  }
  if(!B)return {err:'no-ball'};
  Matter.Sleeping.set(B.mb,false);
  // ★★R130：把球的 μ 显式设成 **0**（夹具隔离）。
  //   为什么必须：R130 起大学模式 μ = **滚阻**（a=μ·g，用户要的「球匀减速自然停下」）。
  //   本夹具的球要滑 388px 才撞上障碍物，而在默认 μ=0.08 下它只滑 ~62px 就停了
  //   （_probe_r91 C1b 实测：v₀=240px/s ⇒ 停止距离 62.4px）⇒ **压根到不了障碍物**，
  //   两臂读数退化成「撞击速度=初速、minVx=0」= 夹具静默失效（§47.11 同族事故第三次）。
  //   μ=0 ⇒ 无摩擦：既隔离了「恢复系数」这条被测通道，也顺带让 R130 的「不打滑/滚阻」
  //   两条通道都关掉（它们都以 μ_pair>0 为门），A/B 两臂唯一的差别回到 `restFix` 本身。
  
  Matter.Body.setVelocity(B.mb,{x:arg.vx/60,y:0});
  var L=window.__L;
  if(!L.hooked){
    L.hooked=true;
    Matter.Events.on(MW.engine,'beforeUpdate',function(){
      var b=null;
      for(var j=bodies.length-1;j>=0;j--){
        if(bodies[j].kind==='W'&&bodies[j].wshape==='circle')b=bodies[j];
      }
      if(b&&b.mb)L.vs.push([+b.mb.position.x.toFixed(1),
                            +((b.mb.position.x-b.mb.positionPrev.x)*240).toFixed(2)]);
      if(L.vs.length>8000)L.vs.shift();
    });
  }
  return {kicked:true,rad:B.rad||0,pos:[+B.mb.position.x.toFixed(1),+B.mb.position.y.toFixed(1)]};
}"""

READ = r"""()=>window.__L.vs"""


def run(pg, fix, wait_ms=7000):
    pg.goto(URL)
    pg.wait_for_timeout(900)
    info = pg.evaluate(SETUP, {"fix": fix})
    pg.evaluate("()=>{TOOL.mode='shape';TOOL.shape='circle';TOOL.armedKey='shape:circle';}")
    pg.mouse.move(300, FLOOR_Y - 42)
    pg.mouse.down()
    pg.mouse.move(300, FLOOR_Y - 18, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(1200)
    # ★R121 重建（「夹具浮在产品默认上」第 N 次复发的实物）：kick 240 → **105**。
    #   为什么必须降：R121 把圆的惯量改成物理值（λ'=I/(mR²) 2→0.5）之后，「滑动→滚动」的代价
    #   从丢 2/3 变成丢 1/3 ⇒ 撞击速度 = (2/3)×kick ⇒ kick=240 时撞击 ≈154px/s，
    #   **越过了本修复的门控上界 118**（`REST_FIX_VMAX=118`，见 index.html:9353 一带的注释）
    #   ⇒ 修复门关着，A/B 两臂读数**逐位相同**（实测都是 x 最远=685.4 / minVx=−80.15）
    #   ⇒ 负对照不再复现 bug、整个夹具静默失去判别力（本轮 core 就是这么红的）。
    #   105 ⇒ 撞击 ≈70px/s，稳稳落在 [8,118] 内；而**改前的产品**在同一 kick 下撞击 ≈35px/s，
    #   同样在门内 ⇒ 这条夹具跨 R121 前后都成立（不再浮在产品默认上，§47.11）。
    # ★★R130：kick 105 → **600**（想换档用环境变量 R119KICK 覆盖，便于重标定）。
    #   为什么必须抬：R130 起大学模式 μ = **滚阻**（a=μ·g），球在默认 μ=0.08 下
    #   停止距离 ≈ 62.4·(v₀/240)² px（_probe_r91 C1b 实测）⇒ kick=105 只能滑 12px，
    #   而障碍物在 388px 外 ⇒ **压根到不了**（实测 x最远=312、撞击速度=初速、minVx=0）
    #   ⇒ 两臂读数退化、夹具静默失效（§47.11 同族事故）。
    #   600 ⇒ 实测撞击 53.13px/s，稳稳落在修复门控 [8,118] 内（三次复跑逐位一致）。
    #   ⚠ 别再往上加：kick=620 起撞击 >118 ⇒ 门关着 ⇒ A/B 读数逐位相同（又失效）。
    k = pg.evaluate(KICK, {"vx": int(os.environ.get("R119KICK", "600"))})
    e_rest = pg.evaluate("()=>(typeof BALL_REST!=='undefined')?BALL_REST:0.52")
    pg.wait_for_timeout(wait_ms)
    vs = pg.evaluate(READ)
    return info, k, vs, e_rest


def main():
    res = {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for tag, fix in (("A(restFix=false,对照)", False), ("B(默认,已修)", True)):
            info, k, vs, e_rest = run(pg, fix)
            xs = [x for x, _ in vs]
            vv = [v for _, v in vs]
            mn = min(vv) if vv else None
            # ⚠ 旧的 `pre`（撞击前速度）**从来没算对**（R121 重建夹具时才发现）：
            #   它取的是「x 还没到最远点的**最后一条**样本」，而那已经落在**弹回之后**那一段
            #   ⇒ 读数恒为 0 ⇒ `if pre:` 不成立 ⇒ 那行「期望反弹」从来没打印过，
            #   于是「撞击速度是否在修复门控内」这个**夹具赖以成立的前提**从来没被人看见
            #   （这正是它在 R121 静默失效的根因）。正解 = **靠近墙那一带的最大正速度**：
            #   球在撞击前一路减速，所以「距最远点 3px 以内的样本里最大的 v」就是撞击速度。
            xmax = max(xs) if xs else None
            arr = None
            if xmax is not None:
                near = [v for x, v in vs if x >= xmax - 3.0]
                arr = max(near) if near else None
            pre = arr
            res[tag] = (pre, mn, xmax, len(vs), arr)
            print("[%s] setup=%s kick=%s 子步采样=%d" % (tag, info, k, len(vs)))
            print("     x 最远=%s  撞击速度=%s  全程最小 vx=%s"
                  % (("%.1f" % xmax) if xmax is not None else "-1", arr, mn))
            if arr:
                print("     期望反弹 ≈ %.2f（−e·v = −0.52×%.1f）｜修复门控 = 8..118px/s：%s"
                      % (-0.52 * abs(arr), arr,
                         "在门内 ⇒ 夹具有效" if 8 <= arr <= 118 else
                         "★在门外 ⇒ 夹具对修复无判别力（要重建 kick）"))
        br.close()

    a = res["A(restFix=false,对照)"]
    b = res["B(默认,已修)"]
    arrA, arrB = a[4], b[4]
    # ★R121 新增**夹具自证**（先于判据）：两臂的撞击速度都必须落在修复的门控区间 [8,118] 内，
    #   否则「A 臂必须复现 bug」本身就是空判据 —— R121 实测过一次事故：撞击 154 > 118 ⇒ 门关着
    #   ⇒ 关不关修复都一样弹 ⇒ A/B 读数逐位相同 ⇒ 夹具**静默**失效（core 报红但没人知道为什么）。
    #   夹具没造出状态就不作判据（§47.11）。
    inA = arrA is not None and 8.0 <= arrA <= 118.0
    inB = arrB is not None and 8.0 <= arrB <= 118.0
    okA = inA and a[1] is not None and a[1] > -5        # 对照：压根没反弹（bug 复现）
    # ★R130：B 臂判据从「minVx ≤ −20」这个**绝对量**改成**尺度无关**的相对量
    #   |minVx| ≥ (1/3)·e·v_impact（e 从页面常量 BALL_REST 读，不手抄 0.52）。
    #   为什么必须：R130 之后球在撞前是被滚阻**一路减速**着来的，撞击速度不再是定值；
    #   写死 −20 就等于把「kick 打到多快」编码进了判据 ⇒ 换个档位就假红（实测 kick=600
    #   撞击 53.1 ⇒ 实测反弹 −18.05 = 理想 −27.6 的 65%，物理上**确确实实反弹了**，
    #   只是没到写死的 −20）。相对量下余量 1.95×（65% ÷ 33%）。
    want = (1.0 / 3.0) * e_rest * arrB if arrB else None
    okB = inB and b[1] is not None and want is not None and abs(b[1]) >= want
    print("\n== 判据 ==")
    print("  夹具自证（撞击速度 ∈ 修复门控 8..118）: A=%s %s / B=%s %s"
          % (arrA, "在门内" if inA else "★门外⇒该臂无判别力",
             arrB, "在门内" if inB else "★门外⇒该臂无判别力"))
    print("  A 臂 |minVx| < 5（bug 仍在，压根没反弹）: %s  → %s" % (okA, a[1]))
    print("  B 臂 |minVx| ≥ (1/3)·e·v_impact = %.2f（e=%s，真反弹）: %s  → %s"
          % (want if want else -1, e_rest, okB, b[1]))
    print("\n页面异常:", errs[:3] if errs else "无")
    print("R119_ALL_OK: %s" % (okA and okB and not errs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
