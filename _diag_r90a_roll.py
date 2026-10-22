"""
_diag_r90a_roll.py —— 只打印数据。用户⑦：「不管高中还是大学，圆的滚动先很快、突然减速、
然后匀速运动不停止；其他物体也是」。

判「是不是最近改出来的回归」的唯一可靠办法 = **同一场景跨基线 A/B**：
  current（R89_post） vs backups/index_20260917_R88_post.html（= R89 改前）
  vs backups/index_20260917_R84_post.html（更早基线）。
三条曲线若逐位同形 ⇒ 不是回归，是「出厂 air=0（R73-C 用户要求）+ Matter 无滚动阻力」
的设计后果；若不同形 ⇒ 找出分叉点。

场景（全部真鼠标造体）：
  S1 落地：空中画圆（自由落体）→ 采样 y/vy：观察「先快 → 触地突然减速（弹跳吸能）」
  S2 滚动：落地静止后给 vx=240px/s（Body.setVelocity 传 px/s 必须 /60，R-MEM 单位纪律）
           → 采样 vx 6s：恒定？衰减？睡死？
  S3 滑动：矩形同样给 vx → 采样 vx（μ=0.08 滑动应有摩擦减速）
  S4 高中模式重复 S2/S3（高中默认 μ=0 → 理论上永不减速，验证读数同源）
每场景末尾打印 mb.frictionAir / pair / isSleeping 上下文。

用法： D:/python3.12.1/python.exe _diag_r90a_roll.py [index.html]
"""
import sys

from _harness import Suite

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  return {mode:PHYS_MODE,groundY:groundY};
}"""

ARM = r"""(sh)=>{TOOL.mode='shape';TOOL.shape=sh;return TOOL.shape;}"""

# 找到目标体并启动 rAF 采样（N 帧），结果存 window.__roll
START = r"""(arg)=>{
  var B=null,i;
  for(i=bodies.length-1;i>=0;i--){
    if(bodies[i].kind!=='W')continue;
    if(arg.shape==='circle'?(bodies[i].wshape==='circle'):(bodies[i].wshape!=='circle'))B=bodies[i];
  }
  if(!B)return {err:'no-'+arg.shape};
  window.__rollB=B;
  window.__roll=[];
  var n=arg.frames||360;
  (function tick(){
    if(window.__roll.length>=n)return;
    var mb=B.mb;
    window.__roll.push({t:performance.now(),
      vx:+(mb.velocity.x*240).toFixed(2), vy:+(mb.velocity.y*240).toFixed(2),
      y:+mb.position.y.toFixed(1), sl:!!mb.isSleeping});
    requestAnimationFrame(tick);
  })();
  return {ok:true,y0:B.y};
}"""

# 落地后给水平速度（240 px/s）并唤醒
KICK = r"""()=>{
  var B=window.__rollB;
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setVelocity(B.mb,{x:240/60,y:0});   // px/s → /60（单位纪律）
  return {vx:B.mb.velocity.x*240};
}"""

FETCH = r"""()=>{
  var B=window.__rollB;
  var pr=null;
  if(MW&&B.mb){
    var L=MW.engine.pairs.list;
    for(var k=0;k<L.length;k++){
      var a=L[k].bodyA.parent||L[k].bodyA,b=L[k].bodyB.parent||L[k].bodyB;
      if(a===B.mb||b===B.mb){pr={f:L[k].friction,fs:L[k].frictionStatic,r:L[k].restitution};break;}
    }
  }
  return {roll:window.__roll,
          ctx:{air:B.mb.frictionAir,f:B.mb.friction,fs:B.mb.frictionStatic,
               r:B.mb.restitution,pair:pr,sl:B.mb.isSleeping,
               wFrict:B.wFrict,wBounc:B.wBounc,mode:PHYS_MODE}};
}"""

CLICKMODE = r"""(m)=>{
  var b=document.querySelector('#smenu .sbtn[data-mode="'+m+'"]');
  if(!b)return {err:'no-btn'};
  b.click(); return {phys:PHYS_MODE};
}"""


def profile(roll, tag, picks=(0, 30, 60, 120, 180, 240, 300, 359)):
    cells = []
    for i in picks:
        if i < len(roll):
            cells.append("f%d vx=%-7.2f sl=%d" % (i, roll[i]["vx"], 1 if roll[i]["sl"] else 0))
    print("    %s" % tag)
    print("      " + " | ".join(cells))
    # 弹跳特征：落地（y 首次接近地面）前后的 vy 突变
    ys = [r["y"] for r in roll]
    if ys:
        print("      y 首=%.0f 末=%.0f（groundY 见下）" % (ys[0], ys[-1]))


def run_scenario(pg, s, shape, mode, drop_ms, kick):
    pg.evaluate(SETUP)
    if mode:
        pg.evaluate(CLICKMODE, mode); pg.wait_for_timeout(300)
    pg.evaluate(ARM, shape)
    if shape == "circle":
        pg.mouse.move(400, 150); pg.mouse.down()
        pg.mouse.move(400, 320)
        pg.mouse.up()
    else:
        pg.mouse.move(600, 150); pg.mouse.down()
        pg.mouse.move(760, 300)
        pg.mouse.up()
    pg.wait_for_timeout(drop_ms)             # 等落地/静止
    pg.evaluate(START, {"shape": shape, "frames": 360})
    if kick:
        print("    kick → %s" % pg.evaluate(KICK))
    pg.wait_for_timeout(6300)                # 360 帧 @60fps ≈ 6s
    q = pg.evaluate(FETCH)
    return q


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 110)
        print("_diag_r90a_roll  基线 = %s" % html)
        print("=" * 110)
        pg.goto(s.url); pg.wait_for_timeout(700)

        print("\n【S1】大学·圆·自由落体（无 kick）—— 看「先快→触地突然减速」")
        q = run_scenario(pg, s, "circle", None, 1800, kick=False)
        profile(q["roll"], "S1 vx/vy 曲线（每 30 帧）", picks=(0, 15, 30, 45, 60, 90, 120))
        print("    vy 曲线: " + " ".join("f%d:%.0f" % (i, q["roll"][i]["vy"])
              for i in (0, 15, 30, 45, 60, 90, 120) if i < len(q["roll"])))
        print("    ctx=%s" % q["ctx"])

        print("\n【S2】大学·圆·落地后 kick vx=240px/s —— 看「匀速不停止」")
        q = run_scenario(pg, s, "circle", None, 2600, kick=True)
        profile(q["roll"], "S2 vx 曲线")
        print("    ctx=%s" % q["ctx"])

        print("\n【S3】大学·矩形·落地后 kick vx=240px/s —— 看滑动是否减速到停")
        q = run_scenario(pg, s, "rect", None, 2600, kick=True)
        profile(q["roll"], "S3 vx 曲线")
        print("    ctx=%s" % q["ctx"])

        print("\n【S4】高中·圆·kick —— 高中默认 μ=0（预期恒速，读数同源验证）")
        q = run_scenario(pg, s, "circle", "high", 2600, kick=True)
        profile(q["roll"], "S4 vx 曲线")
        print("    ctx=%s" % q["ctx"])

        print("\n【S5】高中·矩形·kick")
        q = run_scenario(pg, s, "rect", "high", 2600, kick=True)
        profile(q["roll"], "S5 vx 曲线")
        print("    ctx=%s" % q["ctx"])

        print("\n页面异常：%s" % (str(s.pageerrors[:3]) if s.pageerrors else "无"))


if __name__ == "__main__":
    main()
