# -*- coding: utf-8 -*-
"""_diag_r122b.py —— R122：方块惯量 4 倍的**可见症状量化**（A/B 跨基线）

## 症状选型（为什么是这个场景）
用户能自己复现、且**不依赖任何隐藏开关**的一幕：**把方块拖到空中、斜着松手，
它落在地上**。真实物理里，一个斜着落地的方块会**绕接触角翻一下**（单点接触 ⇒ 地面法向
冲量作用在质心之外 ⇒ 有角冲量）。转动惯量越大，翻转越迟钝。

`ω = J·r_perp / I`（J = 地面法向冲量、r_perp = 接触点到质心的力臂）
⇒ 同一个几何、同一个落高 ⇒ **ω ∝ 1/I**。
方块现在的 `I` 是物理值的 **4 倍**（Matter `Body._inertiaScale=4`）⇒ **ω 应只有物理值的 1/4**。
把方块那一支的惯量写回物理值之后，同一个手势应量到 **ω ≈ 4 倍**。

★ 这条不是「我觉得肉眼看得出」—— 它是 `_diag_r122a.py` 量出的 `lam=4.0000` 的**下游后果**，
  本文件负责把「lam=4」翻译成「用户屏幕上的一秒里差了 4 倍的转速」。

## 夹具（唯一变量 = 产品那一行 setInertia；其余全部写死）
  1. 清场 + 大学模式（μ=0.08）+ 出厂重力
  2. 形状工具造一个方块（真鼠标点画布 ⇒ `shapeDefault` ⇒ 产品的创建路径）
  3. **摆位**：抬到空中 y=300、给 20° 倾角、速度清零、唤醒
     ★用 `Matter.Body.setPosition`（**不直写 position** —— R119 纪律：直写只挪质心不动 vertices，
       宽相读 bounds ⇒ 体对求解器「原地不动」）
  4. 页面内 `afterUpdate` 逐子步记 `y / th / om`（240 条/模拟秒），等落地后 1.2s
  5. 判据量 = **落地后 500ms 窗口内的 `max|ω|`**（单次脉冲型 ⇒ 取 max 合理；
     ★与振荡类不同：这里一个碰撞事件只有一个峰，不存在「相位网格」问题）

## 用法
    python _diag_r122b.py [基线.html] [期望lam]
`期望lam` 缺省 4.0（＝缺陷在位，此时期望 ω 只有物理值的 1/4）。
末行 `R122B_ALL_OK: <bool>`。
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A

HERE = os.path.dirname(os.path.abspath(__file__))
FLOOR_Y = 720.0


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


DROP_RECT = r"""(arg)=>{
  TOOL.mode='shape';TOOL.shape='rect';TOOL.cont=false;TOOL.armedKey='shape:rect';
  return {armed:TOOL.armedKey};
}"""

# ---- 摆位 + 开轨迹（★原子取数：几何两个量在同一次 evaluate 内读完）----
SETUP_ARM = r"""(arg)=>{
  // 找到刚造出来的那个 W 多边体（离落点最近）
  var B=null,i,b,bd=1e9;
  for(i=0;i<bodies.length;i++){
    b=bodies[i];
    if(b.kind!=='W'||!b.mb)continue;
    if(b.wshape==='circle')continue;
    var dd=Math.hypot(b.mb.position.x-arg.spawn.x,b.mb.position.y-arg.spawn.y);
    if(dd<bd){bd=dd;B=b;}
  }
  if(!B)return {err:'no-body'};
  var mb=B.mb;
  // ★睡眠体：Matter 的 Engine._bodiesUpdate 直接跳过 isSleeping 的体 ⇒ 写了速度也不动。
  Matter.Sleeping.set(mb,false);mb.sleepCounter=0;
  Matter.Body.setPosition(mb,{x:arg.px,y:arg.py});      // ★不直写 position（R119）
  Matter.Body.setAngle(mb,arg.th);
  Matter.Body.setVelocity(mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(mb,0);
  Matter.Sleeping.set(mb,false);mb.sleepCounter=0;
  // ---- 逐子步轨迹（页面内采样，不跨进程往返）----
  if(!window.__RB){
    window.__RB={rows:[],installed:false};
    Matter.Events.on(MW.engine,'afterUpdate',function(){
      var L=window.__RB; if(!L||!L.trace)return;
      var m=L.mb; if(!m||m.dead)return;
      L.rows.push({t:+(performance.now()-L.t0).toFixed(1),
        x:+m.position.x.toFixed(2),
        y:+m.position.y.toFixed(2),
        th:+m.angle.toFixed(4),
        om:+(m.angularVelocity*60).toFixed(2),
        sl:m.isSleeping?1:0});
    });
  }
  var R=Math.max(mb.bounds.max.x-mb.bounds.min.x, mb.bounds.max.y-mb.bounds.min.y);
  var out={ok:true, m:+(+mb.mass).toFixed(4), I:+(+mb.inertia).toFixed(3),
           parts:mb.parts?mb.parts.length:1,
           bw:+(mb.bounds.max.x-mb.bounds.min.x).toFixed(2),
           bh:+(mb.bounds.max.y-mb.bounds.min.y).toFixed(2),
           pos:[+mb.position.x.toFixed(1),+mb.position.y.toFixed(1)]};
  window.__RB.mb=mb;window.__RB.rows=[];window.__RB.t0=performance.now();window.__RB.trace=true;
  return out;
}"""

TRAJ = r"""()=>{
  var L=window.__RB; if(!L)return {err:'no-trace'};
  L.trace=false;
  return {n:L.rows.length,rows:L.rows};
}"""


def run(html, px=400.0, py=300.0, th=0.3491, wait_ms=2600):
    url = make_url(html)
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url)
        pg.wait_for_timeout(1000)
        pg.evaluate(A.SETUP, {"scn": "R122B"})
        pg.wait_for_timeout(300)
        spawn = (px, 600)                     # 先落在空地上，随后再摆到空中
        pg.evaluate(DROP_RECT, {})
        pg.mouse.click(spawn[0], spawn[1])
        pg.wait_for_timeout(600)
        info = pg.evaluate(SETUP_ARM, {"spawn": {"x": spawn[0], "y": spawn[1]},
                                       "px": px, "py": py, "th": th})
        if info.get("err"):
            print("  !! 夹具失效：%s" % info)
            br.close()
            return None, errs
        pg.wait_for_timeout(wait_ms)
        tr = pg.evaluate(TRAJ)
        br.close()
    return {"info": info, "traj": tr}, errs


def analyze(res):
    info = res["info"]
    rows = res["traj"]["rows"]
    if not rows:
        return None
    # 落地判据：方块底边到达地面。用 y 是否已接近「末态 y」+ 角速度是否已被激励过
    ylast = rows[-1]["y"]
    # 落地时刻 = |ω| 第一次越过 5% 峰值的时刻（碰撞激励）；用峰值前后定位
    peak = 0.0
    for r in rows:
        if abs(r["om"]) > peak:
            peak = abs(r["om"])
    # 落地后窗口 = 首次 |ω| ≥ 2% 峰值 的时刻起 500ms
    t_hit = None
    for r in rows:
        if abs(r["om"]) >= max(1.0, 0.02 * peak):
            t_hit = r["t"]
            break
    win = [r for r in rows if t_hit is not None and t_hit <= r["t"] <= t_hit + 500]
    wpeak = max((abs(r["om"]) for r in win), default=0.0)
    # ★两个更贴近肉眼的量：
    #   · dth_win = 落地后 500ms 内**累计转过的角度**（"翻了多少"）—— 角速度是瞬时量，
    #     用户看到的是"翻了没有/翻了几度"。★累加 |Δθ| 而不是取首末差：落地过程可能来回摆，
    #     首末差会把"翻过去又回来"读成 0（R122B 首版 Δθ 就是这么被抹平的）。
    dth_acc = 0.0
    prev = None
    for r in win:
        if prev is not None:
            d = r["th"] - prev
            if d > 3.14159265:
                d -= 6.2831853
            if d < -3.14159265:
                d += 6.2831853
            dth_acc += abs(d)
        prev = r["th"]
    #   · x_drift = 质心水平位移（翻滚会带着方块"走"一段）
    x_drift = rows[-1]["x"] - rows[0]["x"]
    th0 = rows[0]["th"]
    th_end = rows[-1]["th"]
    return {"m": info["m"], "I": info["I"], "parts": info["parts"],
            "bw": info["bw"], "bh": info["bh"],
            "wpeak": wpeak, "t_hit": t_hit, "y_last": ylast,
            "dth_win_deg": dth_acc * 180.0 / 3.14159265,
            "x_drift": x_drift,
            "dth_deg": (th_end - th0) * 180.0 / 3.14159265,
            "n": len(rows), "sl_last": rows[-1]["sl"]}


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    want = float(sys.argv[2]) if len(sys.argv) > 2 else 4.0
    py = float(sys.argv[3]) if len(sys.argv) > 3 else 300.0
    tag = os.path.basename(html)
    print("== R122B 方块「斜落地翻滚」A/B —— 基线：%s（落高 y=%.0f）==" % (tag, py))
    res, errs = run(html, py=py)
    if not res:
        print("  夹具失效，无读数")
        print("\nR122B_ALL_OK: False")
        return 0
    g = analyze(res)
    i = res["info"]
    print("  方块：m=%s  I=%s  parts=%d  bbox=%.1fx%.1f  （摆位 x=400 y=%.0f θ=20°）"
          % (i["m"], i["I"], i["parts"], i["bw"], i["bh"], py))
    if not g:
        print("  没记到子步（夹具没跑起来）")
        print("\nR122B_ALL_OK: False")
        return 0
    print("  子步 %d 条；落地（首次 |ω| 越过阈值）t=%s ms；末态 y=%.1f（地面 %.0f）"
          % (g["n"], ("%.0f" % g["t_hit"]) if g["t_hit"] is not None else "—",
             g["y_last"], FLOOR_Y))
    print("  ★落地后 500ms 窗口内 max|ω| = %.2f rad/s（×60 口径）" % g["wpeak"])
    print("  ★落地后 500ms 内累计转过 %.1f°（「翻了多少」）；质心水平位移 %+.1f px"
          % (g["dth_win_deg"], g["x_drift"]))
    print("  末态转角 Δθ = %.1f°（首末差；会被「翻过去又回来」抹平，仅作参考）" % g["dth_deg"])
    rows = res["traj"]["rows"]
    seg = []
    for dt in (0, 50, 100, 200, 400, 800, 1200):
        hit = None
        for r in rows:
            if hit is None or abs(r["t"] - dt) < abs(hit["t"] - dt):
                hit = r
        if hit is not None:
            seg.append("t%d:y=%.0f/ω=%.1f/x=%.0f" % (dt, hit["y"], hit["om"], hit["x"]))
    print("  轨迹：%s" % "  ".join(seg))
    print("  页面异常：%s" % (errs[:3] if errs else "无"))
    fixture_ok = g["wpeak"] > 1.0 and g["t_hit"] is not None
    print("  [%s] 夹具自证：落地确实激励了旋转（max|ω|=%.2f > 1.0 且找到了落地时刻）"
          % ("OK" if fixture_ok else "FAIL", g["wpeak"]))
    if not fixture_ok:
        print("     ⇒ 该臂作废（夹具没造出「单点接触 ⇒ 翻一下」的状态），不得据此判 PASS/FAIL")
    # ★产品判据（W1）：物理惯量下三档落高实测 12.17 / 14.52 / 15.60；
    #   4 倍惯量下 5.20 / 6.21 / 6.68 ⇒ 阈值 8.0 落在两者之间。
    #   为什么不是「=4 倍」：落地是**连续接触**（不是瞬时冲量），方块的回转本身会改变接触点的
    #   相对速度 ⇒ J 也随 I 变，实测比值稳定在 **2.34×**（三档落高一致）而不是 4×。
    #   ⚠ 若产品重力或方块默认尺寸变了，本阈值要按「落速 ⇒ 角冲量」重估（本轮未做）。
    prod = g["wpeak"] >= 8.0
    print("  [%s] W1   ★方块惯量是物理值：落地峰值自旋 %.2f rad/s（阈值 ≥8.0；4 倍惯量下 5.2~6.7）"
          % ("OK" if prod else "FAIL", g["wpeak"]))
    ok = fixture_ok and prod
    print("\nR122B_ALL_OK: %s" % (ok and not errs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
