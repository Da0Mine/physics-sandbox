# -*- coding: utf-8 -*-
"""复现 #33「M 压在方块上**一直不断冒粒子**」（用户原话：

    「不是，我的意思不是抖不抖的问题，而是那里一直卡bug，一直不断冒出只有碰撞散架
      才会出现的粒子效果，等于是一直在冒粒子」）

## 真因（改前已定位，见 `index.html` 的 `impact()`）

`impact()` 里的 `burstParticles(P.gx,P.gy,12,0.9)` 落在**每帧都执行**的那一段
（位置修正 `P.gx=C.cx+nx*(rad-0.25)` 与 `shake()` 同在；`firstContact` 门只罩住
 knock / torque / 反弹）。而 `impact()` 由 `stepShots` **每帧（每个子步）**调用：

    重力把弹丸压进方块 0.33px → `shotVsBox` 判接触 → `impact()` → 爆 12 个粒子
      → 位置修正推回 `rad-0.25`（**仍算接触**）→ 下一帧再来一次 → …

⇒ 只要弹丸停在方块上，就是 **12 个粒子/帧、无穷无尽**。

## 这把尺子怎么量（★不改产品一个字节）

在**探针侧**把全局 `window.burstParticles` 包一层只读计数器（`burstParticles` 是
顶层函数声明 ⇒ 就是 `window` 的属性；`impact()` 里的调用按**调用时**的词法查找解析到它，
所以包一层即可拦到，且**不改变任何行为**）。

★关键设计：按参数**签名**分离出 #33 这一条通道 —— `(n===12 && sp===0.9)` 在全文件是
**唯一**的（另一处 `(…,12,1)` 的 sp 是 1；`(…,14,0.9)` 的 n 是 14）。于是计数天然免疫
其它一次性爆粒子（碎块、黑洞、爆炸…）。

判据（**绝对量**）：

    静置窗口内 `imp`（签名计数）的增量
        改前（坏样本）： ≈ 1/帧  ⇒ 几百
        改后（修复版）： 1~3（只在首撞那一下）

★自校验：修复版必须**仍见到 ≥1** 次 —— 那一下"撞上"本身的粒子要保留；若读到 0，
说明坏的是仪器（包装没生效）而不是产品。所以探针里先做一次 `burstParticles(-9999,-9999,12,0.9)`
的**仪器自检**（counted==1 才继续）。

用法：
  D:/python3.12.1/python.exe _gm_q_particles.py --tag P1
  D:/python3.12.1/python.exe _gm_q_particles.py --tag BAD --url <备份 file:// URI>
  … --ch M --drop --drop-x 1636 --drop-y 330 --drop-vx 0 --drop-vy 0
"""
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import argparse
import pathlib

from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="PART")
ap.add_argument("--url", default=None, help="可指向备份/变异体做对照（file:// URI）")
ap.add_argument("--ch", default="M", help="用哪个质量字符发射（m / M），默认 M（用户口径）")
ap.add_argument("--dx", type=float, default=-130.0)
ap.add_argument("--dy", type=float, default=48.0)
ap.add_argument("--drop", action="store_true", default=True,
                help="发射后在半路把弹丸挪到塔顶上方，制造「压在方块上」的静置状态（默认开）")
ap.add_argument("--no-drop", dest="drop", action="store_false")
ap.add_argument("--drop-x", type=float, default=1636.0)
ap.add_argument("--drop-y", type=float, default=330.0)
ap.add_argument("--drop-vx", type=float, default=0.0)
ap.add_argument("--drop-vy", type=float, default=0.0)
ap.add_argument("--wait", type=int, default=120, help="注入后先等多久再开始采样（ms）")
ap.add_argument("--settle", type=int, default=0, help="采样前额外等待（ms）")
ap.add_argument("--frames", type=int, default=240, help="采样帧数（rAF）")
A = ap.parse_args()
if A.url:
    URL = A.url

REST_JS = """()=>{const g=window.__game;
  return {restX:g.sl.rx-g.CAM.x, restY:g.sl.ry, W:innerWidth,
          groundY:g.groundY, SQ:g.SQ, gap:g.TOWER_GAP};}"""
CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode,x:Math.round(g.CAM.x)}:null;}"""

# ---- 仪器：包一层只读计数器（不改产品行为） ----
INSTALL_JS = """()=>{
  if(window.__bp) return {ok:true, already:true};
  const orig = window.burstParticles;
  if(typeof orig !== 'function') return {ok:false, reason:'window.burstParticles 不是函数'};
  window.__bpOrig = orig;
  window.__bp = {all:0, imp:0};
  window.burstParticles = function(cx,cy,n,sp){
    try{ window.__bp.all++; if(n===12 && sp===0.9) window.__bp.imp++; }catch(e){}
    return orig.apply(this, arguments);
  };
  return {ok:true, replaced:(window.burstParticles!==orig)};
}"""
# ---- 仪器自检：直接经包装调用一次签名，必须 counted==1 ----
SELFTEST_JS = """()=>{
  const o = window.__bp ? window.__bp.imp : -1;
  try{ window.burstParticles(-9999,-9999,12,0.9); }catch(e){ return {err:String(e)}; }
  return {before:o, after:window.__bp.imp, counted:(window.__bp.imp-o)};
}"""

# ---- 原子取数：页面内 rAF 连采 N 帧 ----
SAMPLE_JS = """(n)=>new Promise(res=>{
  const g=window.__game, bp=window.__bp;
  const out=[]; let k=0;
  function step(){
    const P=(g.shots&&g.shots.length)?g.shots[g.shots.length-1]:null;
    out.push({x:P?+P.gx.toFixed(2):null, y:P?+P.gy.toFixed(2):null,
              vx:P?+P.gvx.toFixed(1):null, vy:P?+P.gvy.toFixed(1):null,
              all:bp.all, imp:bp.imp,
              p:(window.particles?window.particles.length:null)});
    if(++k<n)requestAnimationFrame(step); else res(out);
  }
  step();
})"""


def runs(seq):
    """把 [0,12,12,12,0,12] 压成 '1×0, 3×12, 1×0, 1×12' 便于肉眼读节奏。"""
    if not seq:
        return "-"
    out, cur, cnt = [], seq[0], 1
    for v in seq[1:]:
        if v == cur:
            cnt += 1
        else:
            out.append("%d×%d" % (cnt, cur))
            cur, cnt = v, 1
    out.append("%d×%d" % (cnt, cur))
    return ", ".join(out)


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(1500)

        # ★★第十六批 ①（#62）：桌面档托盘从此**恒折起且点不开**（用户口径「折起+锁死，
        #   完全同手机版」）⇒ 原「点一次把手展开」这条兜底在正臂上必然空转。而本支要测的是
        #   **别的机制**，它需要一个符号上场 ⇒ 只把**纯表现层**的那个类摘掉（`#panel` 的折起
        #   就是这一条 CSS 规则，没有任何玩法代码读它），玩法状态一个都没动。托盘自身的行为
        #   由 `_gm_q_panel.py` 专管，那一支不许用这段。
        #   ★对上一代（没有这个类的备份臂）是**空操作** ⇒ 老校准臂继续有效。
        if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
            pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
            pg.wait_for_timeout(420)

        t = 0
        while t < 15000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
            pg.wait_for_timeout(150)
            t += 150
        assert (pg.evaluate(CAM_JS) or {}).get("m") == "play", "开场视角没回到 play"

        R = pg.evaluate(REST_JS)
        print("[%s] 常量自检：groundY=%s SQ=%s TOWER_GAP=%s 屏宽=%s"
              % (A.tag, R["groundY"], R["SQ"], R["gap"], R["W"]))

        # ---- 装仪器（必须在发射前） ----
        ins = pg.evaluate(INSTALL_JS)
        print("[%s] 仪器安装：%s" % (A.tag, ins))
        if not ins.get("ok"):
            print("[%s] ⇒ 仪器装不上，本轮读数无效" % A.tag)
            br.close()
            raise SystemExit(2)
        st = pg.evaluate(SELFTEST_JS)
        print("[%s] 仪器自检（直接调一次签名 (12,0.9)）：counted=%s%s"
              % (A.tag, st.get("counted"), "" if st.get("counted") == 1 else "  ★★自检不过"))
        if st.get("counted") != 1:
            print("[%s] ⇒ 包装没生效，读数无效" % A.tag)
            br.close()
            raise SystemExit(2)

        restX, restY = R["restX"], R["restY"]

        PM = pg.evaluate("""(ch)=>{const els=[...document.querySelectorAll('#panel .char')];
            const e=els.find(x=>x.textContent===ch)||els[0];
            const r=e.getBoundingClientRect();
            return {x:r.left+r.width/2,y:r.top+r.height/2,ch:e.textContent};}""", A.ch)
        print("[%s] 面板拖出 '%s' 从 (%g,%g)" % (A.tag, PM["ch"], PM["x"], PM["y"]))
        pg.mouse.move(PM["x"], PM["y"])
        pg.mouse.down()
        for i in range(1, 17):
            pg.mouse.move(PM["x"] + (restX - PM["x"]) * i / 16, PM["y"] + (restY - PM["y"]) * i / 16)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(120)
        assert pg.evaluate("()=>!!window.__game.sl.load"), "%s 没挂上弹弓" % PM["ch"]

        px, py = restX + A.dx, restY + A.dy
        for i in range(1, 14):
            pg.mouse.move(restX + (px - restX) * i / 13, restY + (py - restY) * i / 13)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(80)
        pg.mouse.up()

        if A.drop:
            pg.wait_for_timeout(120)
            ok = pg.evaluate("""(a)=>{const g=window.__game;
                const P=g.shots&&g.shots.length?g.shots[g.shots.length-1]:null;
                if(!P)return false;
                P.gx=a.x; P.gy=a.y; P.gvx=a.vx; P.gvy=a.vy;
                if('wx' in P)P.wx=a.x; if('wy' in P)P.wy=a.y;
                return true;}""", {"x": A.drop_x, "y": A.drop_y, "vx": A.drop_vx, "vy": A.drop_vy})
            print("[%s] 注入弹丸到 (%g,%g) 初速 (%g,%g)：%s"
                  % (A.tag, A.drop_x, A.drop_y, A.drop_vx, A.drop_vy, ok))
            pg.wait_for_timeout(A.wait)

        pg.wait_for_timeout(A.settle)
        sm = pg.evaluate(SAMPLE_JS, A.frames)

        # 仪器自检那一发也记进了 imp ⇒ 从时间序列里扣掉（它的 Δ 出现在第 0 帧）
        d_all = [sm[i]["all"] - sm[i - 1]["all"] for i in range(1, len(sm))]
        d_imp = [sm[i]["imp"] - sm[i - 1]["imp"] for i in range(1, len(sm))]
        tot_all = sm[-1]["all"] - sm[0]["all"]
        tot_imp = sm[-1]["imp"] - sm[0]["imp"]

        alive = [k for k, s in enumerate(sm) if s["x"] is not None]
        print("[%s] 采样 %d 帧；弹丸在场 %d 帧（%s ~ %s）"
              % (A.tag, len(sm), len(alive), alive[0] if alive else "-", alive[-1] if alive else "-"))
        print("[%s] 末帧弹丸 = %s" % (A.tag, {k: sm[-1][k] for k in ("x", "y", "vx", "vy")}))
        print("[%s] 粒子池长度：首 %s → 末 %s（峰值 %s）"
              % (A.tag, sm[0]["p"], sm[-1]["p"], max((s["p"] or 0) for s in sm)))

        # ---- 静置窗口：弹丸在场 且 位移几乎为零的那一段 ----
        W = 120
        rest_from = None
        for a in range(0, max(1, len(sm) - W)):
            xs = [sm[i]["x"] for i in range(a, a + W)]
            if any(v is None for v in xs):
                continue
            if max(xs) - min(xs) < 2.0:
                rest_from = a
                break
        if rest_from is None:
            print("[%s] ★没找到 %d 帧的静置窗口（弹丸一直在动/被回收）" % (A.tag, W))
            rest_from = max(0, len(sm) - W)
        win = d_imp[rest_from:rest_from + W]
        win_sum = sum(win)
        print("[%s] 静置窗口：帧 %d~%d（共 %d 帧）" % (A.tag, rest_from, rest_from + W, len(win)))
        print("[%s]   该窗口 imp 增量节奏：%s" % (A.tag, runs(win)))
        print("[%s]   该窗口 imp 增量合计 = %d（= %d 个粒子）" % (A.tag, win_sum, win_sum * 12))
        print("[%s] 全程累计：burstParticles 调用 %d 次 / 其中签名 (12,0.9) %d 次"
              % (A.tag, tot_all, tot_imp))

        thr = max(20, int(0.25 * len(win)))
        flood = win_sum >= thr
        print("[%s] 判据：静置窗口 imp 增量 %d  >=  %d（0.25×%d 且不低于 20）⇒ **粒子泛滥 = %s**"
              % (A.tag, win_sum, thr, len(win), flood))
        if not flood and win_sum == 0:
            print("[%s] ★★注意：读到 0 —— 请先确认上面「仪器自检 counted=1」；"
                  "若自检通过而这里 0，说明这一段静置里弹丸其实没贴在方块上（换 --drop-* 再试）" % A.tag)
        print("[%s] 末尾 24 帧 y/vy：" % A.tag)
        print("      " + " ".join("%s/%s" % (s["y"], s["vy"]) for s in sm[-24:]))
        print("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        print("[%s] VERDICT: %s" % (A.tag, "FLOOD" if flood else "OK"))
        br.close()


main()
