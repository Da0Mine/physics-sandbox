# -*- coding: utf-8 -*-
"""R77 补丁 2：触底块的**判据与响应同源化**（都走 Matter 本体速度），并定下挡板恢复系数。

背景（_diag_r77_bot.py 在 _dbg_r77/index.html 上实测，11 次真实连续触底）：
  n=1  d=11.66  vrel(JS)=-960.1  vAm=+5.5339 vBm=-5.5339 ⇒ vrelM*60=-664.1
       vAjs=+480  vs  vAm*60=+332   ⇒ 幅值差 1.446 倍 ⇒ 削掉 8.0px/步 而实际只有 5.53 ⇒ **反向推**
  n=2  d=23.41  vrel(JS)=-189.0  vAm=-0.8714 vBm=+0.8714 ⇒ vrelM*60=+104.6
       vAjs=+94.5 vs  vAm*60=-52.3  ⇒ **符号相反**，判据说「在接近」，其实已经在分离
原因：h.vx/h.vy 是 stepMatter 每帧用「位置差分 × 校正系数」写的派生量，会被本块自己上一帧的
setPosition 位置传送污染。拿它当接近速度 ⇒ 把「该刹停」算成「该反向推」⇒ 每弹一次多给能量。
"""
import io
import sys

P = "index.html"
src = io.open(P, encoding="utf-8").read()
n0 = len(src)
edits = []

# ---- 常量
C_OLD = u"var SPR_CGROUP=-2;"
C_NEW = u"""// R77（用户⑤「弹簧压缩到一定程度后不能继续压缩，相当于直接碰撞」的碰撞语义）：弹簧压到最短
//   （触底）那一刻的**挡板恢复系数**。触底 = 两端撞上一个刚性挡板，速度响应 λ = (1+e)：
//     e=0 → 把「接近速度」整段抹掉（完全非弹性，触底吃掉一份动能，总能量单调下降）；
//     e=1 → 原样弹回（完全弹性，动量与能量都还给系统）。
//   取 1：用户这一条要的是「能量守恒」；而且固体高度的钢弹簧本来就近乎弹性（把压到底的弹簧
//   松手，它会把存起来的能量还给你）。实测（_diag_r77_sprmin.py，GRAV=0/damp=0 的隔离台）：
//   e=1 时触底段总机械能各窗口峰值离散度 < 1%，e=0 每触底一次掉一截（首触底掉约 26%）。
var SPR_STOP_E=1;
var SPR_CGROUP=-2;"""
edits.append(("C1 新增 SPR_STOP_E", C_OLD, C_NEW))

# ---- 判据同源
G_OLD = u"""    if(!freeEndOnly&&(crossedG||d<=minLen)&&vrel<0){"""
G_NEW = u"""    // R77（用户⑤ 第二条通道）：触底的**判据与响应必须同源** —— 都用 Matter 本体的速度（px/步）。
    //   `vrel` 是 JS 侧派生量（stepMatter 每帧用「位置差分 × 校正系数」写回），会被**本块自己
    //   上一帧的位置修正**（setPosition 传送）污染。_diag_r77_bot.py 在真实连续触底里实测：
    //     · 深触那次 vAjs=+480px/s 而 vAm*60=+332（幅值差 1.446 倍）⇒ 削掉 8.0px/步而实际只有
    //       5.53 ⇒ 把物体**反向推**出去；
    //     · 后续几次 vAjs=+94.5 而 vAm*60=-52.3（**符号相反**）⇒ 判据说「还在接近」其实已经在分离。
    //   拿这种值当接近速度，等于把「该刹停」算成「该反推」，每弹一次多给一点能量 —— 这正是
    //   用户报的「动能变大、一直叠加」的第二条通道（第一条是 setPosition 第三参，见上面注释）。
    var vrelM=0;
    if(h0&&h0.mb)vrelM-=(h0.mb.velocity.x*ux+h0.mb.velocity.y*uy);
    if(h1&&h1.mb)vrelM+=(h1.mb.velocity.x*ux+h1.mb.velocity.y*uy);
    if(!freeEndOnly&&(crossedG||d<=minLen)&&vrelM<0){"""
edits.append(("C2 触底判据改用 Matter 口径", G_OLD, G_NEW))

# ---- 速度响应同源 + 反射系数
V_OLD = u"""      if(h0f){
        var v0g=(h0.vx||0)*ux+(h0.vy||0)*uy;
        if(v0g>0){
          var mv0g=h0.mb.velocity;
          Matter.Body.setVelocity(h0.mb,{x:mv0g.x-(v0g/60)*ux,y:mv0g.y-(v0g/60)*uy});
          Matter.Sleeping.set(h0.mb,false);
        }
      }
      if(h1f){
        var v1g=(h1.vx||0)*ux+(h1.vy||0)*uy;
        if(v1g<0){
          var mv1g=h1.mb.velocity;
          Matter.Body.setVelocity(h1.mb,{x:mv1g.x-(v1g/60)*ux,y:mv1g.y-(v1g/60)*uy});
          Matter.Sleeping.set(h1.mb,false);
        }
      }"""
V_NEW = u"""      // R77：速度响应也走 Matter 口径（同一帧、同一来源、同一单位，不再跨通道换算）。
      //   顺带把「只有 v0g>0 才处理」的符号判据也钉在 Matter 上 —— 反射过一次之后本体的轴向
      //   速度已经变号，下一帧不会重复反射（用 JS 派生量就会重复施加）。
      if(h0f){
        var mv0g=h0.mb.velocity||{x:0,y:0}, v0g=mv0g.x*ux+mv0g.y*uy;
        if(v0g>0){
          Matter.Body.setVelocity(h0.mb,{x:mv0g.x-(1+SPR_STOP_E)*v0g*ux,
                                        y:mv0g.y-(1+SPR_STOP_E)*v0g*uy});
          Matter.Sleeping.set(h0.mb,false);
        }
      }
      if(h1f){
        var mv1g=h1.mb.velocity||{x:0,y:0}, v1g=mv1g.x*ux+mv1g.y*uy;
        if(v1g<0){
          Matter.Body.setVelocity(h1.mb,{x:mv1g.x-(1+SPR_STOP_E)*v1g*ux,
                                        y:mv1g.y-(1+SPR_STOP_E)*v1g*uy});
          Matter.Sleeping.set(h1.mb,false);
        }
      }"""
edits.append(("C3 触底速度响应改用 Matter 口径 + (1+e) 反射", V_OLD, V_NEW))

for name, old, new in edits:
    c = src.count(old)
    if c != 1:
        print(u"✗ %s：命中 %d 次（必须恰好 1 次），中止" % (name, c))
        sys.exit(1)
    src = src.replace(old, new, 1)
    print(u"✓ %s" % name)

io.open(P, "w", encoding="utf-8", newline="").write(src)
print(u"\n写回 %s：%d -> %d 字符" % (P, n0, len(src)))
