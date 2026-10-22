# -*- coding: utf-8 -*-
"""_verify_r138_e3.py —— R138-E③ 守卫：**单端锚定的轻质弹簧不给宿主施加任何力**

## 用户原话（2026-10-08，bug 1791279286977）
「高中模式下，弹簧一端连接一个物体，虽然确实弹簧的方向不变，但是，怎么这个弹簧会给这个物体
施加力？在没有另一端连接物体时，弹簧是轻质弹簧，不应该对物体施加力才对」

## 机制（本机实测 + 代码考古，数据见 docstring 末「标定表」）
轻质（无质量）弹簧两端内力必须相等；自由端**没有物体附着** ⇒ 自由端外力恒为 0 ⇒ **锚端内力
也必须是 0**。旧实现把这条判定寄生在 stepSprings 的「自由端跟随」块里：
    `if(!B.dirLock&&(h0||h1)&&!(h0&&h1)&&!B.hinge){ … freeEndOnly=true; … }`
带 `!B.dirLock` 前提 ⇒ **方向锁定（导轨）的弹簧漏判**。而高中模式下 `makeSpring` 会给弹簧
**自动补 `dirLock`**（「高中没有斜弹簧」），所以**用户点名的场景 100% 命中**这条漏判：
摆位由 springRailFollow 保证 d≡自然长度 ⇒ 弹力项 0，残下的**阻尼项** `springDamp·v_rel`
（SPR_DAMP 默认 0.8，非零）就对宿主变成一根沿轴向的**恒定虚假阻力** —— 画面上正是
「弹簧拖住了物体」，即用户看到的现象。R138 修法：判定**移出**该块、脱掉 `!B.dirLock` 前提，
放在 `if(B.hinge)` 之后独立成立；同时 `springGuideForce` 加同款单端门控（第二条施力通道）。

## 判据（六条；A 组 = 产品级端到端，B 组 = 函数契约级）
  A1 ★主轴（真因那条）：`uni` + 手装导轨 + 单端锚定，GRAV=0、宿主沿轴初速 260px/s
     ⇒ 60 帧后**速率原样保留**（4.3333±0.002 px/帧）且位移 ==260±0.5px。
     载荷通道 = 阻尼项；修前实测 1.5289 / 162.9px（就是「拖住了」）。
  A2 ★用户原话场景：`high` 下**不手装导轨**（由 makeSpring 自动补 dirLock）⇒ 同 A1 阈值。
     ⇒ 证明「修复覆盖的是高中模式自动补锁这条路」，不是只在手装导轨时成立。
  A3 ★反向对照（防「一刀切不施力」）：**双端锚定**、无导轨、GRAV=0、B1 沿轴初速 260
     ⇒ 弹簧**必须照常传力**：B2 在 60 帧内获得 >5px/s 的速率。若 A1/A2 是靠「把弹簧整个
     废掉」通过的，本臂会红 —— 它判的是「单端」而不是「弹簧坏了」。
  A4 回归锚（R71③ 契约）：单端锚定但**无导轨** ⇒ 同 A1 阈值。该臂修前修后**都应绿**
     （旧代码的 `!B.dirLock` 分支本来就管住了它）—— 它守的是「新代码没把对方也弄坏」。
  B1 ★第二施力通道：**单元级**驱动 `springGuideForce(S,dt)` —— 手工把单端锚定的宿主横移
     60px 离开竖直导轨（off=60.83）⇒ 调用后宿主动量**必须为 0**（dv==0）。
     为什么必须单元级：产品里 `springRailFollow` 的单端分支每帧把导轨钉在锚端（`Lk.mx=pA.x`）
     ⇒ off≡0 ⇒ 产品级路径下这条门控**看不见**；唯一会让 off>0 的交互路径（拖弹簧本体时的
     早退分支）上宿主已被 springMoveRig 接管、读数被污染 ⇒ 只能在函数契约上量。
  B2 反向对照：同样 off>0、但**双端锚定** ⇒ `springGuideForce` 必须照常施力（dv>0.1）。
  Z9 全程无 JS 异常。

## 牙（`_mut_r138_e3.py`，红集**不重叠**）
  M-DIRLOCK 把 `freeEndOnly=((h0||h1)&&!(h0&&h1));` 还原成 `(!B.dirLock&&…)`（= 修前行为）
             主红线 {A1,A2}；A3/A4/B1/B2 必须保持绿。
  M-GUIDE   删掉 `springGuideForce` 开头那三行 `_na` 门控（= 修前行为）
             主红线 {B1}；A1~A4/B2 必须保持绿。

## 标定表（本机实测，2026-10-08）
  | 臂                    | 基线(修后) | M-DIRLOCK | M-GUIDE |
  |-----------------------|-----------|-----------|---------|
  | A1 uni 单端+导轨 末速 | 4.333333  | 1.528901  | 4.333333|
  | A1 位移(px)           | 260.000   | 162.923   | 260.000 |
  | A2 high 单端(自动锁)  | 4.333333  | 0.021234  | 4.333333|
  | B1 单元级 dv(off=60.83)| 0         | 0         | 4.224141|

用法：`_verify_r138_e3.py [基线.html]`；末行 `R138E3_ALL_OK: True`（守卫，在册 QUICK）。
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A

OK, FAILED = 0, []

# 沿轴初速：260 px/s ⇒ 每帧 4.3333px；60 帧不衰减则位移恰 260px
V0 = 260.0
V0_FRAME = V0 / 60.0


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


# ---- 夹具：造 n 个方块 + 一根弹簧（n 个锚）/ 导轨 / 初速；返回一帧内证据 ----
SETUP = r"""(arg)=>{
  clearAll(); GRAV=0;
  if(typeof ensureMatter==='function')ensureMatter();
  PHYS_MODE=arg.mode;
  function _blk(cx,cy,hw,hh){
    var o=shapeOutline('rect',cx-hw,cy-hh,cx+hw,cy+hh);
    var b=mkBoundary(o.pts,{shape:'rect',closed:true});
    if(b&&b.mb){
      Matter.Sleeping.set(b.mb,false);
      b.mb.frictionAir=0;b.mb.friction=0;b.mb.restitution=0;
    }
    return b;
  }
  var B=_blk(400,290,30,30);
  if(!B||!B.mb)return {err:'no-block'};
  var B2=null;
  if(arg.anchors===2){ B2=_blk(400,560,30,30); if(!B2||!B2.mb)return {err:'no-block2'}; }
  /* 弹簧沿竖直轴摆在 B 的锚点上 */
  var S = arg.anchors===2 ? makeSpring(400,290,400,560) : makeSpring(400,290,400,460);
  if(arg.anchors===2) S.len=270; else S.len=170;
  if(arg.dirlock){ S.dirLock={mx:S.x,my:S.y,ux:0,uy:1,auto:false}; }
  S.anc[0]={B:B}; springAnchorOffset(S,0);
  if(arg.anchors===2){ S.anc[1]={B:B2}; springAnchorOffset(S,1); } else { S.anc[1]=null; }
  refreshSpringGeom(S);
  var na=0; for(var k=0;k<2;k++){var a=S.anc[k]; if(a&&a.B&&!a.B.dead)na++;}
  window.__B=B; window.__B2=B2; window.__S=S;
  return {ok:true,mode:PHYS_MODE,na:na,dirlock:!!S.dirLock,
          len:+S.len.toFixed(3),cur:+S.cur.toFixed(3)};
}"""

# 跑 60 帧；宿主沿轴（竖直）初速 V0
RUN = r"""(arg)=>{
  var B=window.__B, B2=window.__B2, S=window.__S;
  Matter.Body.setVelocity(B.mb,{x:0,y:arg.v0/60});
  if(B2)Matter.Body.setVelocity(B2.mb,{x:0,y:0});
  var y0=B.mb.position.y, y20=B2?B2.mb.position.y:0;
  /* ★双端锚定时阻尼会把相对速度拉到 0 ⇒ **末速恒小**，不能当判据；要看**过程峰值**。 */
  var maxB=0,maxB2=0;
  for(var s=0;s<60;s++){
    stepPhysics(1/60);stepMatter(1/60);stepSprings(1/60);collideBodies();
    var sB=Math.hypot(B.mb.velocity.x,B.mb.velocity.y)*60; if(sB>maxB)maxB=sB;
    if(B2){var s2=Math.hypot(B2.mb.velocity.x,B2.mb.velocity.y)*60; if(s2>maxB2)maxB2=s2;}
  }
  var vB=Math.hypot(B.mb.velocity.x,B.mb.velocity.y)*60;
  var vB2=B2?Math.hypot(B2.mb.velocity.x,B2.mb.velocity.y)*60:0;
  return {speed_end:+vB.toFixed(4), maxspeed_B:+maxB.toFixed(4),
          d_B:+Math.abs(B.mb.position.y-y0).toFixed(3),
          speed2_end:+vB2.toFixed(4), maxspeed2_B:+maxB2.toFixed(4),
          d_B2:B2?+Math.abs(B2.mb.position.y-y20).toFixed(3):0};
}"""

# ---- B 组：单元级驱动 springGuideForce（单端 / 双端，off>0）----
GUIDE = r"""(arg)=>{
  clearAll(); GRAV=0;
  if(typeof ensureMatter==='function')ensureMatter();
  PHYS_MODE=arg.mode;
  function _blk(cx,cy,hw,hh){
    var o=shapeOutline('rect',cx-hw,cy-hh,cx+hw,cy+hh);
    var b=mkBoundary(o.pts,{shape:'rect',closed:true});
    if(b&&b.mb){
      Matter.Sleeping.set(b.mb,false);
      b.mb.frictionAir=0;b.mb.friction=0;b.mb.restitution=0;
    }
    return b;
  }
  var B=_blk(400,300,30,30);
  if(!B||!B.mb)return {err:'no-block'};
  var B2=null;
  if(arg.anchors===2){ B2=_blk(400,570,30,30); if(!B2||!B2.mb)return {err:'no-block2'}; }
  var S = arg.anchors===2 ? makeSpring(400,300,400,570) : makeSpring(400,300,400,470);
  S.len = arg.anchors===2 ? 270 : 170;
  S.dirLock={mx:400,my:300,ux:0,uy:1,auto:false};          // 竖直导轨 x=400
  S.anc[0]={B:B}; springAnchorOffset(S,0);
  if(arg.anchors===2){ S.anc[1]={B:B2}; springAnchorOffset(S,1); } else { S.anc[1]=null; }
  /* 把宿主横移 60px 离开导轨 ⇒ 造出 off>0 的真实几何（导轨过不过锚点都不影响）
     —— B 臂要量的就是「函数在 off>0 + 单端时是否施力」，所以直接把导轨钉回 x=400。 */
  Matter.Body.setPosition(B.mb,{x:B.mb.position.x+60,y:B.mb.position.y});
  if(B2)Matter.Body.setPosition(B2.mb,{x:B2.mb.position.x+60,y:B2.mb.position.y});
  /* ★W 体的位姿真值在 **JS 侧**（B.x/B.y），只调 Matter.Body.setPosition 不算数 ——
     springAnchoredWorld 读的是 B.x/B.y，不同步就仍算在导轨上（off=0，本臂当场失效）。 */
  B.x=B.mb.position.x; B.y=B.mb.position.y;
  if(B2){ B2.x=B2.mb.position.x; B2.y=B2.mb.position.y; }
  refreshSpringGeom(S);
  S.dirLock.mx=400; S.dirLock.my=300;                       // 导轨保持原位 ⇒ off=~60
  var off=0;
  for(var i=0;i<2;i++){
    var a=S.anc[i]; if(!a||!a.B||a.B.dead)continue;
    var p=springAnchoredWorld(S,i), e=(i===0)?S.e0:S.e1;
    var oo=Math.hypot(p.x-e.x,p.y-e.y); if(oo>off)off=oo;
  }
  var v0={x:B.mb.velocity.x,y:B.mb.velocity.y};
  springGuideForce(S,1/60);
  var v1={x:B.mb.velocity.x,y:B.mb.velocity.y};
  var dv=+Math.hypot(v1.x-v0.x,v1.y-v0.y).toFixed(6);
  var dv2=0;
  if(B2){ dv2=+Math.hypot(B2.mb.velocity.x,B2.mb.velocity.y).toFixed(6); }
  return {off:+off.toFixed(3),dv:dv,dv2:dv2};
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("== R138-E③ 守卫（单端锚定的轻质弹簧不施力） —— 基线 %s =="
          % os.path.basename(html))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(make_url(html))
        pg.wait_for_timeout(900)

        # ---- A1 主轴：uni + 手装导轨 + 单端锚定 ----
        d = pg.evaluate(SETUP, {"mode": "uni", "dirlock": True, "anchors": 1})
        if "ok" not in d:
            chk("A1 单端+导轨（uni）", False, d.get("err", ""))
        else:
            r = pg.evaluate(RUN, {"v0": V0})
            chk("A1 ★主轴：uni 单端锚定 + 导轨，宿主沿轴 260px/s ⇒ 60 帧后速率原样保留、"
                "位移 ==260px（轻质弹簧自由端无载荷 ⇒ 内力恒 0）",
                abs(r["speed_end"] - V0) < 0.01 and abs(r["d_B"] - 260.0) < 0.5,
                "末速=%.4f（期望 %.4f）位移=%.3fpx na=%d dirLock=%s"
                % (r["speed_end"], V0, r["d_B"], d["na"], d["dirlock"]))

        # ---- A2 用户原话场景：high 模式（makeSpring 自动补 dirLock）----
        d = pg.evaluate(SETUP, {"mode": "high", "dirlock": False, "anchors": 1})
        if "ok" not in d:
            chk("A2 高中单端（自动 dirLock）", False, d.get("err", ""))
        else:
            r = pg.evaluate(RUN, {"v0": V0})
            chk("A2 ★用户原话场景：high 不手装导轨（makeSpring 自动补 dirLock）⇒ 同 A1 阈值"
                "（覆盖「高中自动补锁」这条真入口）",
                abs(r["speed_end"] - V0) < 0.01 and abs(r["d_B"] - 260.0) < 0.5,
                "末速=%.4f（期望 %.4f）位移=%.3fpx autoDirLock=%s"
                % (r["speed_end"], V0, r["d_B"], d["dirlock"]))

        # ---- A3 反向对照：双端锚定必须照常传力 ----
        d = pg.evaluate(SETUP, {"mode": "uni", "dirlock": False, "anchors": 2})
        if "ok" not in d:
            chk("A3 双端锚定对照", False, d.get("err", ""))
        else:
            r = pg.evaluate(RUN, {"v0": V0})
            chk("A3 ★反向对照：双端锚定 ⇒ 弹簧照常传力（B2 过程峰值速率 >20px/s、位移 >20px）"
                "（若 A1/A2 靠「把弹簧整个废掉」通过，本臂会红）",
                r["maxspeed2_B"] > 20.0 and r["d_B2"] > 20.0,
                "B2 峰值=%.4f 末速=%.4f 位移=%.3f na=%d len=%.1f cur=%.1f"
                % (r["maxspeed2_B"], r["speed2_end"], r["d_B2"], d["na"], d["len"], d["cur"]))

        # ---- A4 回归锚：单端 + 无导轨 ----
        d = pg.evaluate(SETUP, {"mode": "uni", "dirlock": False, "anchors": 1})
        if "ok" not in d:
            chk("A4 单端无导轨（回归锚）", False, d.get("err", ""))
        else:
            r = pg.evaluate(RUN, {"v0": V0})
            chk("A4 回归锚（R71③ 契约）：单端 + 无导轨 ⇒ 同 A1 阈值（修前修后都应绿）",
                abs(r["speed_end"] - V0) < 0.01 and abs(r["d_B"] - 260.0) < 0.5,
                "末速=%.4f 位移=%.3fpx na=%d" % (r["speed_end"], r["d_B"], d["na"]))

        # ---- B1 第二施力通道：单端 + off>0 ⇒ 不得施力 ----
        g = pg.evaluate(GUIDE, {"mode": "uni", "anchors": 1})
        if "off" not in g:
            chk("B1 springGuideForce 单端", False, g.get("err", ""))
        else:
            chk("B1 ★第二通道：单元级 springGuideForce —— 单端锚定 + off>0 ⇒ 宿主动量恒 0",
                g["dv"] == 0.0 and g["off"] > 10.0,
                "off=%.3f dv=%s（应为 0）" % (g["off"], g["dv"]))

        # ---- B2 反向对照：双端 + off>0 ⇒ 必须施力 ----
        g2 = pg.evaluate(GUIDE, {"mode": "uni", "anchors": 2})
        if "off" not in g2:
            chk("B2 springGuideForce 双端对照", False, g2.get("err", ""))
        else:
            chk("B2 ★反向对照：双端锚定 + off>0 ⇒ springGuideForce 照常施力（dv>0.1）"
                "（证明 B1 判的是「单端」而不是「函数整个坏了」）",
                g2["dv"] > 0.1 and g2["off"] > 10.0,
                "off=%.3f dv=%s dv2=%s" % (g2["off"], g2["dv"], g2["dv2"]))

        chk("Z9 全程无 JS 异常", not errs, "%s" % (errs[:3] if errs else "无"))
        br.close()
    print("================================")
    print("R138E3: pass=%d fail=%d" % (OK, len(FAILED)))
    if FAILED:
        print("失败项：", FAILED)
    print("R138E3_ALL_OK: %s" % (not FAILED))
    return 0 if not FAILED else 1


if __name__ == "__main__":
    sys.exit(main())
