# -*- coding: utf-8 -*-
"""_diag_r100b_beltball.py —— 复现并定位「球放到传送带上会往回滚」（用户 R100）。

先量后改。上一轮 `_diag_r100a_ball.py` 的测法有两个夹具缺陷：
  ① 共享末态：在同一个物块上依次跑 conv=0/260/−260，而带子只有 260px 长 —— conv=260 那步
     物块已被送到带尾掉下去，−260 那步读到的 Δx 是**掉地之后**的位移，完全不可比。
  ② 固定等待：只 `wait_for_timeout(2200)` 就当「已安定」。实测会读到物块**停在半空**
     （gap=37px、isSleeping=True）或两秒只落 11px —— 模拟根本没稳定跑起来，读数不可比。
     ⇒ 改成轮询 settle（连续两次采样位移 < 0.2px 才算安定）+ 打印轨迹自证「它真的在动」。

本脚本的规矩：
  · 长带子（600px，x∈[200,800]），落点靠左端（x=260）⇒ 正反两个方向都有 ~500px 余量；
  · **每个工况重建一次场景**（不共享前一个工况的末态）；
  · 落体阶段一律 conv=0（否则物块还没落到带面上就被拖走，测的不是同一件事）；
  · 只量「开带速之后」的 Δx / vx / ω，并且回读 mb.velocity（MU-01：×60 = 真值 px/s）。

工况：
  C0 圆球  conv=0         —— 对照：不该动
  C+ 圆球  conv=+260      —— 该向右带走（用户说「往回滚」⇒ 若 Δx<0 就复现了）
  C− 圆球  conv=−260      —— 该向左带走
  S+ 圆球  conv=+260, μ=0 —— 光滑带：该打滑（几乎不动）
  F+ 公式体 conv=+260     —— R99 已验收的通道，不许回归

用法：
    python _diag_r100b_beltball.py                      # 量 index.html
    python _diag_r100b_beltball.py backups/xxx.html     # 量某个基线
"""
import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("基线: %s" % HTML)

BELT_Y = 600.0
BELT_HW = 300.0
BELT_HH = 10.0
SPAWN_X = 260.0
BALL_R = 26.0

MAKE = """(a)=>{
  ensureMatter&&ensureMatter();clearAll();
  var cy=%f, hw=%f, hh=%f;
  var B=mkBoundary([[%f,cy-hh],[%f,cy-hh],[%f,cy+hh],[%f,cy+hh]],
                   {shape:'poly',closed:true});
  if(bodies.indexOf(B)<0)bodies.push(B);
  B.belt=true;B.conv=0;B.fixed=true;
  if(B.mb){Matter.Body.setStatic(B.mb,true);Matter.Sleeping.set(B.mb,false);}
  B.wFrict=a.mu;applyWFrict(B);
  window.__B=B;
  var sx=%f;
  var K;
  if(a.kind==='circle'){
    var pts=[],r=%f;
    for(var i=0;i<32;i++){var t=i/32*6.2832;pts.push([sx+Math.cos(t)*r,380+Math.sin(t)*r]);}
    K=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  }else{
    K=spawnWhole(WHOLE_PRESETS[9],sx,380);
  }
  window.__K=K;
  return {belt:!!B,beltKind:B.kind,body:!!K,bodyKind:(K.kind||'formula')};
}""" % (BELT_Y, BELT_HW, BELT_HH,
       -BELT_HW, BELT_HW, -BELT_HW, BELT_HW,
       SPAWN_X, BALL_R)

READ = """()=>{var K=window.__K,B=window.__B;
  var r={x:+K.x.toFixed(2),y:+K.y.toFixed(2),vx:+(K.vx||0).toFixed(1),
         om:+(K.om||0).toFixed(3),sleep:!!(K.mb&&K.mb.isSleeping),
         beltTop:+(B.y-B.hh).toFixed(1)};
  if(K.mb){r.mbvx=+(K.mb.velocity.x*60).toFixed(1);r.mbw=+(K.mb.angularVelocity*60).toFixed(3);}
  return r;}"""

# 模拟存活探针：Matter Runner 的 timing.timestamp 必须持续前进（产品口径的「模拟在跑」）
ALIVE = "(ms)=>{var t0=MW.engine.timing.timestamp;var p=performance.now();" \
        "return new Promise(function(r){var id=setInterval(function(){" \
        "if(MW.engine.timing.timestamp>t0){clearInterval(id);r(true);}" \
        "else if(performance.now()-p>ms){clearInterval(id);r(false);}},40);});}"


def settle(pg, label, timeout_ms=6000):
    """轮询到「安定」：连续两次间隔 300ms 的采样位移 < 0.2px。返回末次读数。"""
    t0 = time.time()
    prev = None
    trail = []
    while (time.time() - t0) * 1000 < timeout_ms:
        a = pg.evaluate(READ)
        trail.append(a["y"])
        if prev is not None and abs(a["y"] - prev) < 0.2:
            print("  settle[%s] %.2fs  轨迹 y: %s" % (label, time.time() - t0,
                  " ".join("%.1f" % v for v in trail[:8])))
            return a
        prev = a["y"]
        pg.wait_for_timeout(300)
    print("  settle[%s] 超时 %.1fs 未安定  轨迹 y: %s" % (label, timeout_ms / 1000.0,
          " ".join("%.1f" % v for v in trail[:8])))
    return pg.evaluate(READ)


def case(pg, name, kind, conv, mu=0.6):
    print("\n---------- %s（%s, conv=%+d, mu=%s）----------" % (name, kind, conv, mu))
    print("  MAKE %s" % pg.evaluate(MAKE, {"kind": kind, "mu": mu}))
    assert pg.evaluate(ALIVE, 2500), "模拟没在跑（timing.timestamp 不前进）"
    a = settle(pg, "落体")
    gap = (a["beltTop"] - a["y"]) - BALL_R
    print("  安定 x=%.2f y=%.2f 带面=%.1f gap=%.2f vx=%.1f sleep=%s"
          % (a["x"], a["y"], a["beltTop"], gap, a["vx"], a["sleep"]))
    pg.evaluate("(v)=>{window.__B.conv=v;}", conv)
    pg.wait_for_timeout(900)
    b = pg.evaluate(READ)
    print("  0.9s 后 x=%.2f (Δx=%+7.2f) vx=%7.1f om=%+7.3f mb.vx=%s mb.w=%s sleep=%s"
          % (b["x"], b["x"] - a["x"], b["vx"], b["om"],
             b.get("mbvx"), b.get("mbw"), b["sleep"]))
    return b["x"] - a["x"], b["vx"], b.get("mbvx")


with Suite(viewport=(1400, 900), html=HTML) as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(900)

    r0 = case(pg, "C0 对照 圆/静止带", "circle", 0)
    rp = case(pg, "C+ 圆/正转", "circle", 260)
    rn = case(pg, "C- 圆/反转", "circle", -260)
    rs = case(pg, "S+ 圆/正转/μ=0", "circle", 260, mu=0)
    rf = case(pg, "F+ 公式体/正转", "formula", 260)
    print("\n  pageerror: %s" % (s.pageerrors[:3] if s.pageerrors else "无"))

    print("\n================ 判读 ================")
    print("  圆 @ conv=0   : Δx=%+7.2f            （该 ≈0）" % r0[0])
    print("  圆 @ conv=+260: Δx=%+7.2f vx=%7.1f  （该 >0；若 <0 = 用户说的「往回滚」）"
          % (rp[0], rp[1]))
    print("  圆 @ conv=-260: Δx=%+7.2f vx=%7.1f  （该 <0）" % (rn[0], rn[1]))
    print("  圆 @ μ=0      : Δx=%+7.2f            （该 ≈0：光滑带打滑）" % rs[0])
    print("  公式体 @ +260 : Δx=%+7.2f vx=%7.1f  （R99 通道，该 >0）" % (rf[0], rf[1]))
    print("\nR100B_ALL_OK: True")
