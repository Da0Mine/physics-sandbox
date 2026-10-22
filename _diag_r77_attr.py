# -*- coding: utf-8 -*-
"""R77 诊断（决定性版）：把每帧的能量变化按**函数内 / 函数外**拆开（只打印数据，不改产品）。

背景链条：
  · `_diag_r77_ev.py`  ：触底块内部 E_前 == E_后（比值 1.0000）⇒ 触底块自己不丢能量
  · `_diag_r77_sprmin.py`：实验段（短弹簧、每周期必触底）E 从 5.3e5 单调掉到 6.7e4
  · `_diag_r77_trace.py` ：按 rAF 采样把损失归给「事件之间的飞行段」——但那是**在 rAF 粒度上
    猜事件帧**（用 vA 符号翻转），归因不可靠。

本诊断不再猜。`stepSprings` 是顶层 function 声明（网页的 <script> 非 module）⇒ 它同时是
window 的属性，而且主循环里那句 `stepSprings(dt)` 是**裸标识符**，在非 strict 顶层会解析成
全局对象属性 ⇒ 给 window.stepSprings 换一个包装函数，主循环就会走包装。

于是每帧可以精确拿到两个数（同一套能量口径）：
  · ΔE_内 = E(stepSprings 返回时) − E(进入前)   —— 弹力通道 + 触底块（位置修正/反射）
  · ΔE_外 = E(下一帧进入前) − E(本帧返回时)     —— 全在 stepMatter 里：Matter 积分 + 碰撞
一帧的总能量变化 = ΔE_内 + ΔE_外。两者各自求和，谁在漏就一目了然。

另有三个判据用来排除「口径错」这种假象：
  · m0/m1（JS 侧质量，弹力通道用的就是这个）→ 校验 μ = m0·m1/(m0+m1) 用对了没
  · fpre = ks·(dEff−len) + damp·vrel → 超过 ±24000 就是被限幅，限幅让「½k(dEff−len)²」
    这个记账势不再等于真实势 ⇒ 记账会出现**假的**漂移
  · 横向速度（垂直于弹簧轴）→ 非零则 ½μ·v_rel² 漏掉了那部分动能

跑法：D:/python3.12.1/python.exe _diag_r77_attr.py [index.html]
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
VW, VH = 1400, 900

D = open(os.path.join(HERE, "_diag_r77_sprmin.py"), encoding="utf-8").read()
SETUP = D.split('SETUP = r"""', 1)[1].split('"""', 1)[0]

# 包装 stepSprings：进入前 / 返回时各取一次快照，同时把「触底块本次是否生效」也记下来。
WRAP = r"""()=>{
  if(window.__wrapped)return 'already';
  function snap(S){
    var a=S.anc[0]?S.anc[0].B:null, b=S.anc[1]?S.anc[1].B:null;
    var dx=S.e1.x-S.e0.x, dy=S.e1.y-S.e0.y, d=Math.hypot(dx,dy)||1e-6;
    var ux=dx/d, uy=dy/d;
    var av=(a&&a.mb&&a.mb.velocity)||{x:0,y:0}, bv=(b&&b.mb&&b.mb.velocity)||{x:0,y:0};
    var vaM=av.x*ux+av.y*uy, vbM=bv.x*ux+bv.y*uy;      // Matter 口径（未 ×60）
    var m0=(a&&a.mass>0)?a.mass:1, m1=(b&&b.mass>0)?b.mass:1;
    var mu=m0*m1/(m0+m1);
    var minLen=Math.max(8,S.len*0.12);
    var crossed=(S._ax!=null)&&((dx*S._ax+dy*S._ay)<0);
    var dEff=crossed?minLen:Math.max(d,minLen);
    var dm=(typeof springDamp==='function')?springDamp(S):0;
    var vrel=(vbM-vaM)*60;
    // 横向速度（垂直于轴）—— 记账口径自检用
    var vaP=(-av.x*uy+av.y*ux)*60, vbP=(-bv.x*uy+bv.y*ux)*60;
    return {d:d, E:0.5*mu*vrel*vrel+0.5*S.ks*(dEff-S.len)*(dEff-S.len),
            vrel:vrel, vrelM:vbM-vaM,
            fpre:S.ks*(dEff-S.len)+dm*vrel, pen:minLen-d, cross:crossed?1:0,
            vperp:Math.abs(vbP-vaP), m0:m0, m1:m1, mu:mu, len:S.len};
  }
  var orig=window.stepSprings;
  window.__at={rows:[],n:0};
  window.stepSprings=function(dt){
    var st=window.__d77;
    if(!st||!st.S)return orig.call(this,dt);
    var S=st.S, b0=snap(S);
    var r=orig.call(this,dt);
    var a0=snap(S);
    var A=window.__at; A.n++;
    if(A.n>4&&A.rows.length<1200){
      // 触底块生效判据与产品同源：!(crossed||d<=minLen)&&vrelM<0 之一不满足就不生效
      var fired=((b0.cross||b0.pen>=0)&&b0.vrelM<0)?1:0;
      A.rows.push([A.n,st.phase,+b0.len.toFixed(1),
                   +b0.d.toFixed(3),+a0.d.toFixed(3),
                   +b0.E.toFixed(1),+a0.E.toFixed(1),
                   +b0.vrel.toFixed(1),+a0.vrel.toFixed(1),
                   +b0.fpre.toFixed(0),fired,+b0.vperp.toFixed(3),
                   +b0.m0.toFixed(4),+b0.m1.toFixed(4),+b0.mu.toFixed(4)]);
    }
    return r;
  };
  window.__wrapped=true; return 'ok';
}"""

READ = r"""()=>({n:window.__at?window.__at.n:0,
                rows:window.__at?window.__at.rows:[],
                phase:window.__d77?window.__d77.phase:0,
                done:!!(window.__d77&&window.__d77.done)})"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(800)
        print("包装 stepSprings:", pg.evaluate(WRAP))
        st = pg.evaluate(SETUP)
        print("夹具: ks=%s len=%s minLen=%s damp=%s PH=%s wall=%s"
              % (st["ks"], st["len"], st["minLen"], st["damp"], st["PH"], st["anchored"]))
        for _ in range(60):
            pg.wait_for_timeout(300)
            r = pg.evaluate(READ)
            if r["done"]:
                break
        r = pg.evaluate(READ)
        rows = r["rows"]
        print("stepSprings 调用 %d 次，记录 %d 行" % (r["n"], len(rows)))
        if not rows:
            print("！！没有记录 —— 包装没生效（stepSprings 不在全局？）")
            print("PAGEERRORS:", errs)
            br.close(); return

        print("\n=== 口径自检 ===")
        print("  m0=%s m1=%s 诊断口径 μ=0.5（不符则 KE 记账比例错）  记录里最大横向速度=%s"
              % (rows[0][12], rows[0][13], max(x[11] for x in rows)))
        print("  |fpre| 最大 = %.0f（限幅 24000）" % max(abs(x[9]) for x in rows))

        # 按相位切开：phase 1 = 控制（不触底），phase 2 = 实验（必触底）
        ph2 = [x for x in rows if x[1] == 2]
        print("\n=== 阶段 2：逐帧归因（帧号 / d / E / Δ内 Δ外 / fpre / 触底）===")
        print("  调用序 |   d前  →  d后   |    E前    | ΔE内  | ΔE外  |  |vrel|前 | fpre  | 触底")
        tot_in = tot_out = 0.0
        prev = None
        nfire = 0
        det = []
        for x in ph2:
            n, p, ln, d0, d1, e0, e1, v0, v1, fpre, fired, vp = x[:12]
            din = e1 - e0
            dout = (e0 - prev[6]) if prev else 0.0
            tot_in += din
            tot_out += dout
            if fired:
                nfire += 1
            det.append((n, d0, e0, din, dout, v0, fpre, fired))
            prev = x
        # 只打印「触底帧 + 其后 2 帧 + 触底前 2 帧」的窗口，太长打不下
        for i, (n, d0, e0, din, dout, v0, fpre, fired) in enumerate(det):
            near = any(det[j][7] for j in range(max(0, i - 2), min(len(det), i + 3)))
            if near:
                print("  %6d | %8.2f | %9.0f | %+7.0f | %+7.0f | %8.1f | %6.0f | %s"
                      % (n, d0, e0, din, dout, v0, fpre, "★" if fired else ""))
        print("  ……（只列触底帧 ±2 帧）")
        print("\n  阶段 2 全程：Σ ΔE内 = %+.0f    Σ ΔE外 = %+.0f    触底帧数 = %d"
              % (tot_in, tot_out, nfire))
        if ph2:
            print("  阶段 2 首帧 E = %.0f，末帧 E = %.0f" % (ph2[0][5], ph2[-1][6]))

        ph1 = [x for x in rows if x[1] == 1]
        if ph1:
            ti = to = 0.0
            prev = None
            for x in ph1:
                ti += x[6] - x[5]
                if prev:
                    to += x[5] - prev[6]
                prev = x
            print("\n=== 阶段 1（控制，不触底）同样口径 ===")
            print("  Σ ΔE内 = %+.0f    Σ ΔE外 = %+.0f    首 E=%.0f 末 E=%.0f"
                  % (ti, to, ph1[0][5], ph1[-1][6]))

        print("\nPAGEERRORS:", errs)
        br.close()


if __name__ == "__main__":
    main()
