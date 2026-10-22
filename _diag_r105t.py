# -*- coding: utf-8 -*-
"""_diag_r105t.py —— R105-1 机制②补丁**回归**的根因定位（先量后改）。

背景：把机制②（绕销展开 `hingeContactUnfold`）写进 index.html 后，core 回归红了三套，
全部落在铰链射程内：

    _probe_r101.py  I7  相对转动不被约束（载荷转过 > 30°）—— 补丁前 172.1°，补丁后 **2.6°**
    _probe_r102.py  D1  双击铰链 → 至少一端被解开        —— 补丁前 anc0=null，补丁后 anc0='A'
    _probe_r104.py  F2  铰链连两个自由体，拖一个另一个同步跟走 —— 补丁前过，补丁后不过

这三套在 R104 收尾时都是全绿的（`_reg_r104_core.log`：pass 33/flaky 0/fail 0），所以是**真回归**。

## 假设（先写下来，再用读数判对错）

r101 的 I3 夹具：A 方块 (422,260) 占 y 242..278、B 方块 (440,300) 占 y 282..318 —— **画的墨线**
之间留了 4px 空隙，两者「不重叠」。但 `hingePairDepth` 量的是 Matter 的**碰撞多边形**，
而 W 体的碰撞几何 = 墨迹中线**外扩 BND_INK=2.325** ⇒

    A 碰撞体下沿 = 278 + 2.325 = 280.325
    B 碰撞体上沿 = 282 − 2.325 = 279.675
    ⇒ 天生的重叠 **0.65px**（纯几何产物，屏幕上完全看不见）

而 `HINGE_UF_EPS = 0.15` ⇒ 展开**每帧都进循环**，牛顿步 Δθ = depth/R ≈ 0.65/40.2 ≈ 0.016rad
（≈0.93°/帧 ≈ 56°/s）绕销把 B 往「离开 A」的方向转 —— 而 B 绕销的**自然摆动**正好是反方向。
展开于是变成一根每帧反向 0.93° 的**角弹簧**，把铰链焊住了（跨度 172.1° → 2.6°）。

## 组别（同一会话、同一夹具，只切一个开关）

  G0  ★历史值 EPS=0.15（期望复现 I7 的 2.6°）
  G1  ★产品现值 EPS=2.0（期望 over=0、跨度恢复到 ~173°）—— 这就是最终采用的阈值
  G2  反面案例 EPS=5.0（=2·BND_INK+0.35，曾试过；它也能修 I3，但在 pair1 上把残差顶到 4.417px、
      帧边界 |Δθ| 劣化到 0.1147rad ⇒ 被弃。留在这里是为了让「为什么不是 5」有据可查）
  G3  负对照：展开函数整体换成 `return 0`（补丁消失）—— 期望 ~172° 且**计数器为 0**
  G4  自证：把 B 抬到离 A 足够远（bx=440,by=340，碰撞体不再天生重叠）⇒ 入口深度应 ≈0、
      展开不触发；用来证明「G0 的展开触发**只**来自那 0.65px 的天生重叠」

读数（都是产物）：
  · θ 跨度（B.th 的 max−min，度）—— I7 判据本体
  · 入口深度直方图（`depMax` / `over` = depth>EPS 的次数 / `nonzero` = 展开真的转了）
  · 全过程 max d（销不许被破坏）

用法： D:/python3.12.1/python.exe _diag_r105t.py [基线html名]
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite
from _diag_r101h_devices import SETUP, READ, collect, sim_running

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R105t 机制②回归根因定位  基线 = %s" % HTML)

TOOLS = r"""()=>{
  window.__st_={calls:0,over:0,nonzero:0,applied:0,depMax:0,depOverMax:0,ret:0};
  window.__install=function(){
    if(!window.__uf0){window.__uf0=window.hingeContactUnfold;window.__EPS0=HINGE_UF_EPS;}
    window.hingeContactUnfold=function(B,h0,h1){
      var s=window.__st_;
      s.calls++;
      try{
        if(h0&&h1&&h0.mb&&h1.mb){
          var dep=hingePairDepth(h0.mb,h1.mb);
          if(dep>s.depMax)s.depMax=dep;
          if(dep>HINGE_UF_EPS){s.over++;if(dep>s.depOverMax)s.depOverMax=dep;}
        }
      }catch(e){}
      var r=window.__uf0.apply(null,arguments);
      if(r>0){s.nonzero++;s.applied+=r;}
      s.ret=r;
      return r;};
    return {eps:HINGE_UF_EPS,pos:typeof HINGE_UF_EPS};};
  window.__kill=function(){
    window.__install();
    window.hingeContactUnfold=function(){window.__st_.calls++;return 0;};};
  window.__setEPS=function(v){HINGE_UF_EPS=v;return HINGE_UF_EPS;};
  window.__stat=function(){return JSON.parse(JSON.stringify(window.__st_));};
  window.__eps=function(){return HINGE_UF_EPS;};
  /* ★R105 收尾修：原来这里有 `__rawDepth(bx,by)`，但它**从不使用 bx/by**（死参数），
     读的是 B 的**当前**位置 —— 两次 evaluate 之间物理在跑，铰链约束会把 B 从 (440,340)
     拉回 (440,300)，「远摆」半路变「近摆」⇒ T8 约 1/2 概率假红。已删除，改在 main 里
     用**同一次 evaluate 内建场景 + 立刻量深度**（见 RAW_AT）。 */
  return 'r105t_ready';}"""

I3 = dict(which="hinge", ax=422, ay=260, bx=440, by=300, e0=[422, 300], e1=[422, 300], grav=None)


def run(pg, title, cfg, eps=None, kill=False, restore=False, ms=2000):
    # ★R105 收尾修（仪器缺陷，2026-09-20 夜）：`__setEPS` 写的是**产品那个全局**
    #   `HINGE_UF_EPS`，**会留在页面里**。原来 G1 用 `eps=None` 表示「不设 = 用产品现值」，
    #   但 G0 刚把全局改成 0.15 ⇒ G1 实际在 0.15 下跑，量到的是**焊接态**（跨度 2.6°），
    #   T5 恒红 —— 尺子没换挡，不是产品退化（同一页 j/q 两把尺子都绿）。
    #   `__install` 首次调用时已把产品原值存进 `window.__EPS0`，这里显式恢复它。
    print("\n############ %s ############" % title)
    pg.evaluate("()=>{window.__st_={calls:0,over:0,nonzero:0,applied:0,depMax:0,depOverMax:0,ret:0};}")
    if kill:
        pg.evaluate("()=>window.__kill()")
    else:
        pg.evaluate("()=>window.__install()")
        if eps is not None:
            pg.evaluate("()=>window.__setEPS(%s)" % eps)
        elif restore:
            pg.evaluate("()=>window.__setEPS(window.__EPS0)")
    print("   EPS =", pg.evaluate("()=>window.__eps()"))
    st = pg.evaluate(SETUP, cfg)
    print("   SETUP", json.dumps(st, ensure_ascii=False))
    rows = collect(pg, ms)
    thr = [r["bth"] for r in rows]
    span = max(thr) - min(thr)
    dmax = max(r["d"] for r in rows)
    cnt = pg.evaluate("()=>window.__stat()")
    print("   θ %.1f°→%.1f° 跨度=%.1f°（峰值 %.1f°/最小 %.1f°）；max d=%.4f"
          % (thr[0], thr[-1], span, max(thr), min(thr), dmax))
    print("   计数", json.dumps(cnt, ensure_ascii=False))
    return dict(span=span, dmax=dmax, **cnt)


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        print("TOOLS:", pg.evaluate(TOOLS))
        print("安装:", json.dumps(pg.evaluate("()=>window.__install()"), ensure_ascii=False))
        print("HINGE_UF_EPS 全局性:", pg.evaluate(
            "()=>[typeof HINGE_UF_EPS,String(Object.getOwnPropertyDescriptor(window,'HINGE_UF_EPS')!=null)].join('/')"))
        print("BND_INK =", pg.evaluate("()=>(typeof BND_INK!=='undefined')?BND_INK:null"))
        print("跑起来:", sim_running(pg))

        g0 = run(pg, "G0 ★历史值 EPS=0.15（复现 I7 的红：θ 跨度 2.6°）", I3, eps=0.15)
        g1 = run(pg, "G1 ★产品现值 EPS=2.0（期望：over=0、跨度恢复）", I3, restore=True)
        g2 = run(pg, "G2 反面案例 EPS=5.0（曾试过、当场红过 pair1；这里只证明它也能修 I3）", I3, eps=5.0)
        g3 = run(pg, "G3 负对照：展开整体关掉（补丁消失）", I3, kill=True)

        # G4 —— ⚠ 第一版把它当「不重叠的对照」，**断言写错了**：把 B 抬到 by=340 并不能让两框
        #   分开 —— 铰链的约束要求两端重合，而 A 的锚 (422,300) 是固定的 ⇒ 销最后仍落到
        #   (422,300)、B 仍被拉回 (440,300)，B 只是**晚一点**才摆到同一个位置（读数也确实
        #   nonzero=85，不是 0）。所以它不能证明「不触发」。
        #   要证明「触发源就是那 0.65px」，用两条更强的：T8（纯几何直量天生重叠 = 0.6500px）
        #   + T9（G0 的每一帧入口深度都 < 1.2px ⇒ 没有任何一帧存在真穿透）。
        #   本组保留为**数据点**、不进判据。
        far = dict(I3)
        far["by"] = 340
        far["e0"] = [422, 300]
        far["e1"] = [422, 340]
        g4 = run(pg, "G4 数据点（不进判据）：B 初始抬到 by=340 —— 约束会把它拉回同一个构型", far, eps=0.15)

        # 纯几何：**在同一次 evaluate 内**建好场景并立刻量天生重叠量（原子 —— 中间不许有
        # 一帧 rAF 插进来，否则铰链约束会把 B 拉回 (440,300)，「远摆」被污染成「近摆」）。
        RAW_AT = ("(cfg)=>{var f=%s;f(cfg);var A=window.__A,B=window.__B;"
                  "if(!A||!B)return -1;"
                  "return +hingePairDepth(A.mb,B.mb).toFixed(4);}") % SETUP
        near = pg.evaluate(RAW_AT, I3)
        farr = pg.evaluate(RAW_AT, far)
        print("\n纯几何天生重叠：近摆 by=300 ⇒ %.4fpx ；远摆 by=340 ⇒ %.4fpx" % (near, farr))

        print()
        s.chk("T1 复现：产品现值（EPS=0.15）下 I7 真的红（θ 跨度 < 30°）",
              g0["span"] < 30.0, "跨度=%.1f°" % g0["span"])
        s.chk("T2 根因确认：展开在 EPS=0.15 下每帧都超阈值（over==calls）且大批帧真的转了（nonzero>0.4*calls）",
              g0["calls"] > 0 and g0["over"] == g0["calls"] and g0["nonzero"] > 0.4 * g0["calls"],
              "calls=%d over=%d nonzero=%d" % (g0["calls"], g0["over"], g0["nonzero"]))
        s.chk("T3 入口深度就在 EPS 附近（0.1 < depOverMax < 1.5）—— 即「不可见的 0.65px」",
              0.1 < g0["depOverMax"] < 1.5, "depMax=%.4f depOverMax=%.4f" % (g0["depMax"], g0["depOverMax"]))
        s.chk("T4 负对照：展开关掉 ⇒ θ 跨度恢复（≥150°，与补丁前 172.1° 同量级）且展开零触发",
              g3["span"] >= 150.0 and g3["nonzero"] == 0, "跨度=%.1f° nonzero=%d" % (g3["span"], g3["nonzero"]))
        s.chk("T5 候选 EPS=2.0 ⇒ θ 跨度恢复（≥150°）",
              g1["span"] >= 150.0, "跨度=%.1f° nonzero=%d" % (g1["span"], g1["nonzero"]))
        s.chk("T6 候选 EPS=5.0 ⇒ θ 跨度恢复（≥150°）",
              g2["span"] >= 150.0, "跨度=%.1f° nonzero=%d" % (g2["span"], g2["nonzero"]))
        s.chk("T7 销全程不被破坏（四组 max d ≤ 1.5px）",
              max(g0["dmax"], g1["dmax"], g2["dmax"], g3["dmax"]) <= 1.5,
              "d: G0=%.4f G1=%.4f G2=%.4f G3=%.4f" % (g0["dmax"], g1["dmax"], g2["dmax"], g3["dmax"]))
        s.chk("T8 纯几何：近摆天生重叠 ≈0.65px、远摆 ≈0 —— 证明 T3 的触发源就是它",
              abs(near - 0.65) < 0.25 and farr < 1e-6, "近=%.4f 远=%.4f" % (near, farr))
        s.chk("T9 触发源不含任何真穿透：G0 每一帧的入口深度都 < 1.2px（152/152 帧）",
              g0["over"] == g0["calls"] and 0 < g0["depOverMax"] < 1.2,
              "over=%d/%d depOverMax=%.4f" % (g0["over"], g0["calls"], g0["depOverMax"]))
        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))

    print("\nDIAG_R105T_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
