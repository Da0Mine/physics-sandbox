# -*- coding: utf-8 -*-
"""_diag_r115b_a4.py —— 定位 `_probe_r77.py` A4 的 FLAKY（谁把球的自转清零了）

## 为什么要写这个（仪器先行，§0.1-2）
R115 收尾跑 CORE 时 `_probe_r77.py` 报 FLAKY，失败断言是 A4：
    Δθ=1.620 rad  |ω| 初=0.0800 末=0.0000 峰=0.0800
**没有直接归因给 R115** —— 先把「量法」当变量：两个基线各跑 8 次（`_r77_a4_ab.log`）：
    POST(R115) 1/8 失败，PRE(R115 前) 1/8 失败，**签名逐位相同**（1.620 / 0.0000）
⇒ **既有 FLAKY，与本轮删除无关**。但按 `_reg_all.sh` 自己的规则「FLAKY 不许静默吞掉，
那个脚本仍然值得一个真修」，它仍值得一次根因定位。

## 定位过程（每步都有数据）
1. **第一版诊断 12/12 未复现** ⇒ 发现夹具**不等价**：我跳过了真实探针里的
   `A_READ`（180 帧扫描）与 `A_TRANS(60,-40)`。★「先问夹具抓到了吗」（§0.1-2）又一次应验。
2. 补上两步后 **40 trial 复现 6~7 次**（失败率 ~15%），签名 Δθ=1.731 / ω末=0.0000。
3. 逐帧轨迹（`_diag_r115b_post.log`）显示**骤降发生在落地帧**：
   球从 y=560 自由落体，第 21 帧落到 y=735.69（= groundY−R）时 ω 由 −0.08 → −0.00347，
   随后单调衰减到 0；同帧 vy 由 15.167 → 0。
   ⇒ 嫌疑锁定「落地瞬间被某通道改写」，**不是** R77 的锚点修复。

## 决定性实验（本脚本的主输出）
`highPureRoll`（R91②，高中纯滚动**运动学约束**）的公式是 `ω := sgn(vx)·|v|/R`：
球落地后 v→0 ⇒ 它会把 ω 拉向 0。而**大学模式第一行就 return，没有这条约束**。
⇒ 用**模式**当自变量跑同一个 A4 夹具：若 high 失败、uni 不失败 ⇒ 通道 = `highPureRoll`。
（自查法：模式改变的是**物理通道**，不是渲染路径 —— 「改渲染能不能让这个量动」的正面版。）

## 判据
这是**定位**用诊断，不是守卫 —— 末行 `R115B_ALL_OK: True` 只表示诊断跑完、
拿到了可判读的数据（不许拿它当产品判据）。
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900                       # 与 _probe_r77.py 一致（别自己改视口！）
K = 30                                   # 每模式 trial 数

# ---- 复用 _probe_r77.py 的夹具（项目惯例：别再造第二套夹具）-------------------
P77 = open(os.path.join(HERE, "_probe_r77.py"), encoding="utf-8").read()


def grab(name):
    return P77.split(name + ' = r"""', 1)[1].split('"""', 1)[0]


A_SETUP = grab("A_SETUP")
A_TRANS = grab("A_TRANS")

# ---- 本诊断自己的「带轨迹」滚动夹具：与 A_ROLL 逐行同构，只多记每帧状态 -------
# 列：t_ms, angle, ω, x, y, vx, vy, sleeping, μ, 物理时钟ms, static
TRACE_ROLL = r"""()=>{
  var st=window.__a77,ball=st.ball;
  Matter.Body.setStatic(ball.mb,false); ball.fixed=false;
  GRAV=2600; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=2.6;
  Matter.Body.setPosition(ball.mb,{x:400,y:560});
  Matter.Body.setAngle(ball.mb,0); ball.th=0;
  Matter.Body.setAngularVelocity(ball.mb,-0.08);
  Matter.Sleeping.set(ball.mb,false);
  var w0=Math.abs(ball.mb.angularVelocity);
  var tr=[],t0=performance.now();
  window.__tr=tr; window.__trdone=false; window.__trw0=w0;
  function phys(){ return (typeof MW!=='undefined'&&MW)?MW.engine.timing.timestamp:-1; }
  function s(){
    var m=ball.mb,v=m.velocity;
    tr.push([+(performance.now()-t0).toFixed(1),
             +m.angle.toFixed(4),
             +m.angularVelocity.toFixed(5),
             +m.position.x.toFixed(2),
             +m.position.y.toFixed(2),
             +v.x.toFixed(4),
             +v.y.toFixed(3),
             m.isSleeping?1:0,
             +(m.friction===undefined?-1:m.friction).toFixed(4),
             +phys().toFixed(1),
             (m.isStatic?1:0)]);
    if(performance.now()-t0<1200)requestAnimationFrame(s);
    else window.__trdone=true;
  }
  requestAnimationFrame(s);
  return true;
}"""

TRACE_READ = r"""()=>{var tr=window.__tr||[];
  return {done:!!window.__trdone,w0:window.__trw0,n:tr.length,tr:tr};}"""


def run_trials(pg, mode, k):
    """跑 k 个 trial，返回 (ok数, fails=[(idx, read, phys)])。判据与 A4 逐字相同。"""
    ok = 0
    fails = []
    for i in range(k):
        # ★与真实探针**同序**：A_SETUP → 等 180 帧扫描 done → A_TRANS → TRACE_ROLL
        pg.evaluate(A_SETUP, mode)
        for _ in range(40):
            pg.wait_for_timeout(100)
            if pg.evaluate("()=>!!(window.__a77&&window.__a77.done)"):
                break
        pg.evaluate(A_TRANS, [60.0, -40.0])
        pg.evaluate(TRACE_ROLL)
        for _ in range(40):
            pg.wait_for_timeout(100)
            if pg.evaluate("()=>!!window.__trdone"):
                break
        r = pg.evaluate(TRACE_READ)
        tr = r["tr"]
        dth = abs(tr[-1][1] - tr[0][1]) if tr else 0.0
        wEnd = abs(tr[-1][2]) if tr else 0.0
        w0 = r["w0"] or 0.08
        bad = not (dth > 1.5 and wEnd > 0.5 * w0)
        phys = tr[-1][9] - tr[0][9] if tr and tr[0][9] >= 0 else -1
        print("  %-4s trial %2d %s  Δθ=%.3f  末ω=%.5f  帧数=%d  物理时钟=%.0fms"
              % (mode, i + 1, "FAIL" if bad else "ok  ", dth, wEnd, r["n"], phys))
        if bad:
            fails.append((i + 1, r, phys))
        else:
            ok += 1
    return ok, fails


def dump_trace(idx, r, phys):
    tr = r["tr"]
    print("\n★ 失败 trial %d 轨迹（t_ms, angle, ω, x, y, vx, vy, sleeping, μ, 物理时钟ms, static）" % idx)
    print("  物理时钟总推进 = %.0fms（墙钟窗口 1200ms）" % phys)
    for j, row in enumerate(tr):
        mark = ""
        if j > 0:
            pw = tr[j - 1][2]
            if abs(pw) > 0.01 and abs(row[2]) < 0.5 * abs(pw):
                mark = "   <<< ω 骤降"
            if row[7] == 1 and tr[j - 1][7] == 0:
                mark += "   <<< 进入睡眠"
            if row[10] == 1 and tr[j - 1][10] == 0:
                mark += "   <<< 被置为 static"
        print("   " + "  ".join("%s" % x for x in row) + mark)


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(900)

        results = {}
        for mode in ("high", "uni"):
            print("\n=== 模式 %s：A4 夹具复跑 K=%d（顺序与真实探针逐位相同）===" % (mode, K))
            ok, fails = run_trials(pg, mode, K)
            results[mode] = (ok, fails)
            print("--- %s 汇总：ok=%d  FAIL=%d ---" % (mode, ok, len(fails)))
            if fails:
                dump_trace(*fails[0])

        print("\n================ 模式 A/B 结论 ================")
        for mode in ("high", "uni"):
            ok, fails = results[mode]
            print("  %-4s : ok=%2d  FAIL=%d" % (mode, ok, len(fails)))
        h = len(results["high"][1])
        u = len(results["uni"][1])
        if h > 0 and u == 0:
            print("  ⇒ high 失败 / uni 不失败 ⇒ 通道 = `highPureRoll`（高中纯滚动运动学约束）")
        elif h == 0 and u == 0:
            print("  ⇒ 两模式都未复现（样本不足，需加大 K）")
        elif u > 0:
            print("  ⇒ uni 也失败 ⇒ 通道**不是** highPureRoll（另有共因，需继续查）")

        print("\nPAGEERRORS: %s" % (errs[:3] if errs else []))
        print("R115B_ALL_OK: True")
        br.close()


if __name__ == "__main__":
    main()
