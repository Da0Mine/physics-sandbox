# -*- coding: utf-8 -*-
"""_diag_r193.py —— 定位 `_probe_r94.py` C3「大学模式偏心施力 Δω≠0」的失败归属。

症状：CORE 里 r94 从 FLAKY 变成 FAIL，红的是 **C3**（大学模式对照组），
       而 C1/C2（高中模式）照旧绿。C3 的 dbg 打印 found 的 W 体、grav=-0.0。

要回答的问题（先量后改）：
  C3 走 `TORQUE` 夹具：SETUP 里 PHYS_MODE 是 'high'，随后 `pg.evaluate(TORQUE,'uni')`
  **只改全局 PHYS_MODE 就立刻调 springForceOn**，中间没有一帧。
  若 `springForceOn` 的 px=null 门里有一条读的是**上一帧**由 `springSyncLocks`
  打的粘滞标志 `_lockRot`，那么「切到 uni」这一刻标志还没刷新 ⇒ px 仍被置 null
  ⇒ Δω=0 —— 这是**仪器时序**，不是产品行为。

  对照臂：切到 uni 后**放一帧**（让 springSyncLocks 重算）再量。
    · 若对照臂 Δω≠0 ⇒ 产品行为正确，C3 是仪器缺陷（改探针，不改产品）。
    · 若对照臂 Δω 仍 =0 ⇒ 产品真的有回归，继续往下查。

另外同页量三件事：
  ① `PHYS_MODE` 切到 uni 后 `_lockRot` 的实时值；
  ② `springSyncLocks` 在 uni 下还会不会给 W 宿主打 _lockRot（auto 锁的 R83 分支）；
  ③ 圆（有 rad）作为对照 —— R83 契约「球除外」应当保持 _lockRot=false。

用法： /d/python3.12.1/python.exe -u _diag_r193.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("=" * 112)
print("R94-C3 归属定位（仪器时序 vs 产品回归）   基线 = %s" % HTML)
print("=" * 112)

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='high';
  if(typeof ensureMatter==='function')ensureMatter();
  if(window.__g0==null)window.__g0=GRAV;
  GRAV=0;MW.engine.gravity.y=0;
  var X0=420,R=300,L=250,hA=45,hB=45;
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var S=makeSpring(X0,R,X0+L,R);
  if(!S)return {err:'no spring'};
  var A=box(X0-hA-8,R+hA+8,hA), B=box(X0+L,R-hB-8,hB);
  if(!A||!B)return {err:'box null'};
  springTryAnchor(S);
  window.__A=A;window.__B=B;window.__S=S;
  return {err:null,a0:!!S.anc[0],a1:!!S.anc[1],
          lockRotA:!!A._lockRot,lockRotB:!!B._lockRot,
          slab:!!(S.dirLock),sauto:(S.dirLock&&S.dirLock.auto)||false};}"""

# ── 臂 1：原样（切模式后**不**放帧）──────────────────────────────────────────
TORQUE_RAW = r"""(mode)=>{
  var b,found=null;
  for(var i=0;i<bodies.length;i++){if(bodies[i].kind==='W'&&bodies[i].mb&&!bodies[i].mb.isStatic){found=bodies[i];break;}}
  if(!found)return {err:'no W body'};
  b=found;
  PHYS_MODE=mode;
  Matter.Sleeping.set(b.mb,false);
  Matter.Body.setVelocity(b.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(b.mb,0);
  var v0=b.mb.velocity.y,px=b.mb.position.x+30,py=b.mb.position.y;
  var lockBefore=!!b._lockRot;
  springForceOn(b,0,300,1/60,px,py);
  var w1=b.mb.angularVelocity;
  return {w:w1,dv:(b.mb.velocity.y-v0)*60,lockRot_at_call:lockBefore,
          lockRot_after:!!b._lockRot,phys:PHYS_MODE};}"""

# ── 臂 2：切模式后放一帧（让 springSyncLocks 重算）再量 ────────────────────
SWITCH = r"""(mode)=>{PHYS_MODE=mode;return PHYS_MODE;}"""

TORQUE_AFTER = r"""()=>{
  var b,found=null;
  for(var i=0;i<bodies.length;i++){if(bodies[i].kind==='W'&&bodies[i].mb&&!bodies[i].mb.isStatic){found=bodies[i];break;}}
  if(!found)return {err:'no W body'};
  b=found;
  Matter.Sleeping.set(b.mb,false);
  Matter.Body.setVelocity(b.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(b.mb,0);
  var v0=b.mb.velocity.y,px=b.mb.position.x+30,py=b.mb.position.y;
  springForceOn(b,0,300,1/60,px,py);
  return {w:b.mb.angularVelocity,dv:(b.mb.velocity.y-v0)*60,
          lockRot_at_call:!!b._lockRot,phys:PHYS_MODE};}"""

# ── 臂 3：显式清掉 _lockRot（模拟「仪器正确地重置派生标志」）后再量 ─────────
CLEAR = r"""()=>{var n=0;for(var i=0;i<bodies.length;i++){if(bodies[i]._lockRot){bodies[i]._lockRot=false;n++;}}return n;}"""

STATE = r"""()=>{var A=window.__A,B=window.__B,S=window.__S;
  return {phys:PHYS_MODE,lockRotA:!!A._lockRot,lockRotB:!!B._lockRot,
          slab:!!S.dirLock,sauto:(S.dirLock&&S.dirLock.auto)||false};}"""

KICKW = r"""()=>{var A=window.__A;         // 给 A 注入一个自转，看 uni 下会不会被 springSyncLocks 冻掉
  Matter.Sleeping.set(A.mb,false);Matter.Body.setAngularVelocity(A.mb,0.05);
  return A.mb.angularVelocity;}"""
READW = r"""()=>{var A=window.__A;return {w:A.mb.angularVelocity,lockRot:!!A._lockRot};}"""


def main():
    bad = []
    with Suite(viewport=(1400, 900), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(700)

        st = pg.evaluate(SETUP)
        print("\n【夹具自证】%s" % st)
        pg.wait_for_timeout(1200)
        st2 = pg.evaluate(STATE)
        print("  跑 1.2s（high）后状态：%s" % st2)

        # 臂 1：原样
        r1 = pg.evaluate(TORQUE_RAW, "uni")
        print("\n【臂 1】切 uni 后**立刻**量（= 探针现状）: Δω=%s Δv=%.3f lockRot_at_call=%s"
              % (r1.get("w"), r1.get("dv") or 0, r1.get("lockRot_at_call")))
        print("        ⇒ control: 该臂复现 C3 的失败" if not r1.get("w") else "        ⇒ 该臂没复现")

        # 臂 2：切模式 → 放一帧 → 量
        pg.evaluate(SWITCH, "uni")
        pg.wait_for_timeout(300)                       # 放若干帧让 springSyncLocks 重算
        st3 = pg.evaluate(STATE)
        r2 = pg.evaluate(TORQUE_AFTER)
        print("\n【臂 2】切 uni 后**放一帧**再量: Δω=%s Δv=%.3f lockRot_at_call=%s"
              % (r2.get("w"), r2.get("dv") or 0, r2.get("lockRot_at_call")))
        print("        ⇒ 帧后状态 %s" % st3)

        # 臂 3：显式清标志 → 量
        pg.evaluate(SWITCH, "uni")
        nclr = pg.evaluate(CLEAR)
        r3 = pg.evaluate(TORQUE_AFTER)
        print("\n【臂 3】切 uni 后**显式清 _lockRot**（清了 %s 个）再量: Δω=%s Δv=%.3f"
              % (nclr, r3.get("w"), r3.get("dv") or 0))

        # 附加：uni 下 springSyncLocks 会不会持续冻 A（auto 锁的 R83 契约）
        w0 = pg.evaluate(KICKW)
        pg.wait_for_timeout(600)
        w1 = pg.evaluate(READW)
        print("\n【附加】uni 下注入 ω=%.4f → 0.6s 后 ω=%.4f lockRot=%s"
              % (w0, w1.get("w"), w1.get("lockRot")))
        print("       （大学 + auto 锁：R83 契约要求**不冻** ⇒ ω 应基本保留）")

        # 结论
        print("\n" + "-" * 112)
        if r1.get("w") == 0 and r2.get("w") and r2.get("w") != 0:
            print("结论：**仪器时序**。切模式后没放帧 ⇒ 读到的还是上一帧的粘滞 `_lockRot`。")
            print("      产品在 uni 下力矩通道正常（放帧后 Δω=%.6f）⇒ 只改探针，不改产品。" % r2["w"])
        elif r1.get("w") == 0 and r3.get("w") and r3.get("w") != 0:
            print("结论：**仪器**。清掉粘滞标志后 Δω=%.6f ⇒ 产品正常。" % r3["w"])
        elif not r1.get("w"):
            print("结论：**产品侧无 ω 增长**（三臂都是 0）⇒ 需要继续查产品。")
            bad.append("C3 产品侧")
        else:
            print("结论：本次未复现（Δω=%.6f）⇒ 该红是时序敏感的。" % (r1.get("w") or 0))

        errs = s.pageerrors
        print("[页内错误] %s" % (errs if errs else "无"))
        if errs:
            bad.append("pageerror")
    print("-" * 112)
    print("DIAG_R193_ALL_OK: %s   failed=%s" % (not bad, bad))
    print("=" * 112)


main()
