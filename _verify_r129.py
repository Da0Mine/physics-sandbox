# -*- coding: utf-8 -*-
"""_verify_r129.py —— R129 守卫：高中模式 auto 轴锁宿主冻结自转（球除外）

## 用户原话（2026-09-24）
「弹簧从大学模式下切回高中模式，还是会出现物块的连接点变动旋转的问题，好像是切换过去后，
物体的旋转分量虽然被清除，但是旋转的约束也没了，这时如果该物体和其他物体发生了碰撞或者
怎么的，就又会出现那样的情况了（但是此时我是将弹簧一端固定在物体，一端固定在墙面，按理
说高中模式下，物体不应该发生侧向位移，因为墙面无法移动）」

## 机制（_diag_r129e 实证 + 代码考古）
· springSyncLocks（stepSprings 每帧跑）对 dirLock.auto 的弹簧**跳过宿主冻结**——R83 为
  「球连了弹簧还能滚」设计的豁免；R118 只在切换那一刻清一次 ω ⇒ 碰撞注入的新 ω 没有任何
  衰减通道（高中无力矩/无空气阻力/auto 锁不冻结）⇒ 物块永远匀速转（实测 3rad/s 四秒
  不衰减、θ 累计 +600°），锚点字形跟着转 = 「连接点变动旋转」。
· 修法：高中模式 auto 锁也冻结宿主自转，但**球除外**（R83 契约保住）。手动锁（无 auto）
  行为一字不改。大学模式 auto 锁依旧不冻（大学自由自转）。

## 判据
  A1 高中：auto 锁 + 非球宿主，注入 ω=3rad/s ⇒ 下一帧 ω==0 且 1s 内 θ 总增量 < 5°
  A2 ★R130 语义换代：高中 + 球宿主，注入 ω=5rad/s ⇒ 1s 后 θ 增量 < 5°、ω≈0
      （用户原话「高中一般不考虑球的滚动…**高中也不考虑圆的滚动**」⇒ 高中圆 = 质点）。
      ⚠ 旧判据「球可滚（θ增长>100°、ω>3）」守的是 R83 契约，被本轮用户原话**显式覆盖**，
        已按新语义重写；球豁免（`dirLock.auto` 那条）代码**未动**。
  A2b 对照（判模式门）：大学 + 球宿主，同样注入 ω=5rad/s ⇒ 1s 后 ω>3 且 θ增长>100°
      （大学圆是刚体、照滚）⇒ A2 判的是「模式门」而不是「球被一刀切冻掉」。
  A3 大学：非球宿主注入 ω=3rad/s ⇒ 一帧后 ω 仍 >1.0（没被清零；大学走力矩通道自由演化，
      θ 不判——力矩/碰撞会合法改变它）。注：大学模式下切换处理器会把 auto 锁摘掉
      （dirLock=null），故「大学 auto 豁免」分支是防御性死代码，A3 只守「大学不被冻」语义。

## 牙（_mk_mut_r129.py，红集不重叠）
  M-A `if(B.dirLock.auto&&PHYS_MODE!=='high')continue;` 摘掉模式条件 ⇒ 回到无条件豁免 ⇒ A1 红
  M-B 摘球豁免行 ⇒ 球也被冻 ⇒ A2 红
  （原 M-C「删 continue」= 行为等价变异体：大学路径 dirLock 恒 null，打不红任何判据，
    §0.1-8 第 2 种可能 ⇒ 不生成。）
  ★R130 后 M-B 对 A2 **退化为行为等价变异体**：高中球的 ω 现在被 `circleRollStep` 的高中分支
    清零，摘不摘球豁免都是 ω=0 ⇒ A2 有牙与否不取决于它。A2 现在的牙是 **M-C（新）**：
    删掉 `circleRollStep` 里 `if(PHYS_MODE==='high'){…ω≡0…}` 那条分支 ⇒ 高中球无人清零
    ⇒ θ 甩到 100° 以上 ⇒ A2 红、A2b 不受影响（大学路径本来就走不到那条分支）。

用法：`_verify_r129.py [基线.html]`；末行 `R129_ALL_OK: True`（守卫，在册 QUICK）。
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A

OK, FAILED = 0, []


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


# 造「墙+宿主体+竖直弹簧」并经真实 DOM 按钮切到 arg.mode，最后注入 ω
SETUP = r"""(arg)=>{
  clearAll(); GRAV=2600;
  if(typeof ensureMatter==='function')ensureMatter();
  var an=shapeOutline('rect',360,120,440,150);
  var AN=mkBoundary(an.pts,{shape:'rect',closed:true});
  Matter.Body.setStatic(AN.mb,true);
  var B;
  if(arg.ball){
    var R=45,pts=[],n=24,aa;
    for(var i=0;i<n;i++){aa=i/n*6.283185307179586;pts.push([400+Math.cos(aa)*R,270+Math.sin(aa)*R]);}
    B=mkBoundary(pts,{shape:'circle',rad:R,closed:true});
    if(!B||!B.mb)return {err:'no-ball'};
  }else{
    var o=shapeOutline('rect',370,260,430,320);
    B=mkBoundary(o.pts,{shape:'rect',closed:true});
    if(!B||!B.mb)return {err:'no-block'};
  }
  Matter.Sleeping.set(B.mb,false);
  var S=makeSpring(400,150,400,270);
  S.anc[0]={B:AN}; springAnchorOffset(S,0);
  S.anc[1]={B:B}; springAnchorOffset(S,1);
  /* ★★R138-E④（用户 2026-10-08）：「物理模式」那颗 `.sbtn` 已随「删除高中模式」一起删掉，
     大学成为**唯一**模式 ⇒ 本夹具改为**直接赋 `PHYS_MODE`**，并**复刻原切换委托里本组
     判据依赖的那两步**（重算锚点偏移 + 给已有弹簧补 `dirLock.auto`）—— 那是委托的副作用、
     不是 `makeSpring` 自带的；不复刻则 A1/A2 的「auto 轴锁」前提根本构造不出来。
     ★为什么不删掉这两个用例：见 index.html `var PHYS_MODE='uni';` 下方的 R138-E④ 说明 ——
     `high` 分支**刻意保留**为死路径（值恒 'uni'，产品行为与删之前逐位一致），套件用
     「直接赋值」继续覆盖它们：UI 入口没了，但**代码覆盖不损失**。 */
  PHYS_MODE=arg.mode;
  for(var _js=0;_js<bodies.length;_js++){
    var _S=bodies[_js];
    if(_S.kind!=='S'||_S.dead)continue;
    for(var _je=0;_je<2;_je++){if(_S.anc[_je]&&_S.anc[_je].B)springAnchorOffset(_S,_je);}
    if(PHYS_MODE==='high'){
      if(!_S.dirLock){
        var _sdx=_S.e1.x-_S.e0.x,_sdy=_S.e1.y-_S.e0.y,_sd=Math.hypot(_sdx,_sdy)||1e-6;
        _S.dirLock={mx:_S.x,my:_S.y,ux:_sdx/_sd,uy:_sdy/_sd,auto:true};
        refreshSpringGeom(_S);
      }
    }else if(_S.dirLock&&_S.dirLock.auto){
      _S.dirLock=null;refreshSpringGeom(_S);
    }
  }
  Matter.Body.setAngularVelocity(B.mb,arg.w/60); // 模拟「与其他物体碰撞」注入的自旋
  window.__B=B; window.__S=S;
  var om1=null;                                  // 一帧后的 ω（冻结判据用）
  stepPhysics(1/60);stepMatter(1/60);stepSprings(1/60);collideBodies();
  om1=+(B.mb.angularVelocity*60).toFixed(3);
  return {ok:true,mode:PHYS_MODE,auto:S.dirLock?S.dirLock.auto:null,
          ball:!!arg.ball,wIn:arg.w,om1:om1,th0:+((B.th||0)*180/Math.PI).toFixed(2)};
}"""

RUN = r"""(arg)=>{
  var B=window.__B;
  for(var s=0;s<60;s++){
    stepPhysics(1/60);stepMatter(1/60);stepSprings(1/60);collideBodies();
  }
  return {th:+((B.th||0)*180/Math.PI).toFixed(1),
          w:+(B.mb.angularVelocity*60).toFixed(3)};
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("== R129 守卫（高中 auto 轴锁冻结非球宿主自转） —— 基线 %s =="
          % os.path.basename(html))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(make_url(html))
        pg.wait_for_timeout(900)

        # ---- A1 高中 + 方块：ω 一帧清零、θ 恒 ----
        d = pg.evaluate(SETUP, {"mode": "high", "ball": False, "w": 3})
        if "ok" not in d:
            chk("A1 高中 auto 锁冻结物块", False, d.get("err", ""))
        else:
            r = pg.evaluate(RUN, {})
            chk("A1 高中 auto 锁 + 物块：注入 3rad/s ⇒ 一帧 ω==0 且 1s θ增量<5°",
                abs(d["om1"]) < 0.01 and abs(r["th"] - d["th0"]) < 5.0,
                "om1=%s θ=%.1f→%.1f（Δ=%.1f）auto=%s"
                % (d["om1"], d["th0"], r["th"], abs(r["th"] - d["th0"]), d["auto"]))

        # ---- A2 高中 + 球：R130 新语义 = 质点，不自转 ----
        d = pg.evaluate(SETUP, {"mode": "high", "ball": True, "w": 5})
        if "ok" not in d:
            chk("A2 高中 auto 锁球（质点）", False, d.get("err", ""))
        else:
            r = pg.evaluate(RUN, {})
            chk("A2 ★R130 新语义：高中圆是**质点** —— 注入 5rad/s ⇒ 1s 后 θ 增量<5°、末 ω<0.05"
                "（用户：「高中不考虑圆的滚动」；旧 R83「球可滚」契约被本轮原话覆盖）",
                abs(r["th"] - d["th0"]) < 5.0 and abs(r["w"]) < 0.05,
                "θ=%.1f→%.1f ω末=%s auto=%s" % (d["th0"], r["th"], r["w"], d["auto"]))

        # ---- A2b 大学 + 球：对照臂（判的是模式门，不是「球被一刀切冻掉」）----
        d2 = pg.evaluate(SETUP, {"mode": "uni", "ball": True, "w": 5})
        if "ok" not in d2:
            chk("A2b 大学球照滚", False, d2.get("err", ""))
        else:
            r2 = pg.evaluate(RUN, {})
            chk("A2b 对照：大学 + 球同样注入 5rad/s ⇒ 1s 后 ω>3 且 θ增长>100°"
                "（大学圆是刚体、照滚 ⇒ A2 判的是模式门）",
                r2["w"] > 3.0 and abs(r2["th"] - d2["th0"]) > 100.0,
                "θ=%.1f→%.1f ω末=%s auto=%s"
                % (d2["th0"], r2["th"], r2["w"], d2["auto"]))

        # ---- A3 大学 + 方块：注入的自旋不被清零（大学力矩通道自由演化） ----
        d = pg.evaluate(SETUP, {"mode": "uni", "ball": False, "w": 3})
        if "ok" not in d:
            chk("A3 大学不冻", False, d.get("err", ""))
        else:
            chk("A3 大学 + 物块：注入 3rad/s ⇒ 一帧后 ω 仍 >1.0（不被 springSyncLocks 清零）",
                d["om1"] > 1.0,
                "om1=%s（冻结时应为 0）auto=%s（大学下处理器摘锁 ⇒ null 属预期）"
                % (d["om1"], d["auto"]))

        chk("Z9 全程无 JS 异常", not errs, "%s" % (errs[:3] if errs else "无"))
        br.close()
    print("================================")
    print("R129: pass=%d fail=%d" % (OK, len(FAILED)))
    if FAILED:
        print("失败项：", FAILED)
    print("R129_ALL_OK: %s" % (not FAILED))
    return 0 if not FAILED else 1


if __name__ == "__main__":
    sys.exit(main())
