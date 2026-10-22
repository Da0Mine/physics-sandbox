# -*- coding: utf-8 -*-
"""_diag_r95_relax.py —— 诊断（只打印数据，不下断言）：高中 + 水平导轨的「悬空抖动」在
R95（放松法向刚性）前后各是什么样子。

夹具直接复用 `_probe_r94.py` 的 SETUP（**不手抄副本** —— 抄一份就会与探针的夹具各自漂移）：
  kind='h'，X0=420，R=702 ⇒ A 落在 x=420/hh=45 的地上，B 在 x=670 悬空（B 的底边离 A 的顶边 16px）。
要回答的问题：
  ① B（悬空端）在旧版里是不是**永远落不下来**？新版能不能落到地面？
  ② 旧版每帧被 setPosition 搬多少（= 用户看到的抖动源）？新版呢？
  ③ A（压地端）的净空有没有被吃掉（穿模）？
  ④ 导轨 y 落在哪里、两端连接点相对锚点的偏移 |o| 有多大（= R93「连接点不滑」的放松量）。

用法： C:/Users/.../python.exe _diag_r95_relax.py
"""
import io
import contextlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

_argv = sys.argv
sys.argv = ["_diag_r95_relax.py"]                 # 挡住被导入模块对 argv[1] 的取用
with contextlib.redirect_stdout(io.StringIO()):
    import _probe_r94 as P                        # 借它的 SETUP / RECON / REGOFF / ALIVE
sys.argv = _argv

from _harness import Suite                        # noqa: E402

R = 800 - 45 - 53                                 # 与 _probe_r94.py 组 A/B 同一几何
FINAL = r"""()=>{var S=window.__S,A=window.__A,B=window.__B,L=S.dirLock;
  var p0=springAnchoredWorld(S,0),p1=springAnchoredWorld(S,1);
  var nx=-L.uy,ny=L.ux;
  return {railY:+L.my.toFixed(2),ux:+L.ux.toFixed(6),uy:+L.uy.toFixed(6),
          ay:+A.mb.position.y.toFixed(2),by:+B.mb.position.y.toFixed(2),
          ax:+A.mb.position.x.toFixed(2),bx:+B.mb.position.x.toFixed(2),
          a0y:+p0.y.toFixed(2),a1y:+p1.y.toFixed(2),
          o0:+((p0.x-L.mx)*nx+(p0.y-L.my)*ny).toFixed(2),
          o1:+((p1.x-L.mx)*nx+(p1.y-L.my)*ny).toFixed(2),
          cur:+S.cur.toFixed(2),len:S.len,th:+(S.th*57.29578).toFixed(3),
          supA:railHostSupported(A),supB:railHostSupported(B)};}"""


def run(tag, html, cfg, label):
    with Suite(viewport=(1500, 1000), html=html) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        c = dict(cfg)
        c["recNow"] = True
        st = pg.evaluate(P.SETUP, c)
        if st.get("err"):
            print("%-22s 夹具失败 %s" % (tag, st))
            return
        # 等模拟真的在跑（R93 的纪律：页面刚 goto 完可能录到一整窗「一动不动」）
        t0 = pg.evaluate(P.ALIVE)["t"]
        for _ in range(30):
            pg.wait_for_timeout(100)
            t1 = pg.evaluate(P.ALIVE)["t"]
            if t0 is not None and t1 is not None and t1 > t0:
                break
            t0 = t1
        pg.wait_for_timeout(4000)
        tr = pg.evaluate(P.REGOFF)["d"]
        fin = pg.evaluate(FINAL)
        n = len(tr)
        k2 = 2 * n // 3
        mvA = [abs(r[8]) for r in tr]
        mvB = [abs(r[10]) for r in tr]
        penA = [r[11] for r in tr]
        ya = [r[1] for r in tr]
        yb = [r[3] for r in tr]

        def tail_mean(v):
            return sum(v[k2:]) / max(1, n - k2)

        def amp(v):
            return max(v) - min(v) if v else 0.0

        cap = pg.evaluate("()=>({r:(typeof springRailRelaxed==='function')&&springRailRelaxed._r95===true,"
                          "sup:(typeof railHostSupported==='function')})")
        print("\n=== %s ｜ %s ｜ %s ===" % (label, tag, html))
        print("  样本 %d 帧 ｜ R95=%s  起态 supA=%s supB=%s ｜ 能力 railHostSupported=%s"
              % (n, cap["r"], st["supA"], st["supB"], cap["sup"]))
        print("  B(悬空端) y: 起 %.1f → 末 %.1f ｜ 末段振幅 %.2f px ｜ 末尾 24 帧 y: %s"
              % (yb[0], yb[-1], amp(yb[k2:]),
                 " ".join("%.1f" % v for v in yb[k2:][::max(1, (n - k2) // 8)])))
        print("  A(压地/固定端) y: 起 %.1f → 末 %.1f ｜ 末段振幅 %.2f px ｜ 最低 %.1f"
              % (ya[0], ya[-1], amp(ya[k2:]), min(ya)))
        print("  每帧被搬动（末段均值）: A %.4f  B %.4f px/帧 ｜ 全窗峰值 A %.3f B %.3f"
              % (tail_mean(mvA), tail_mean(mvB), max(mvA), max(mvB)))
        print("  A 净空（全窗均值）: %.2f px" % (sum(penA) / n))
        print("  末态: railY=%.2f A.y=%.2f B.y=%.2f |o0|=%.2f |o1|=%.2f cur=%.1f(len=%.0f) th=%.2f°"
              % (fin["railY"], fin["ay"], fin["by"], abs(fin["o0"]), abs(fin["o1"]),
                 fin["cur"], fin["len"], fin["th"]))
        if s.pageerrors:
            print("  [页内错误] %s" % s.pageerrors)


CASES = [
    ("A 压地 + B 悬空（R94 组 B 原夹具）", {"kind": "h", "X0": 420, "R": R}),
    ("A 固定半空 + B 悬空（一端 static）", {"kind": "h", "X0": 420, "R": R, "aFix": True}),
    ("两端都悬空（都无接触）", {"kind": "h", "X0": 420, "R": 460}),
    ("竖直导轨：A 压地 + B 悬空", {"kind": "v", "X0": 640, "Y0": 505, "Ay": 800 - 46}),
]

for label, cfg in CASES:
    for tag, f in (("旧版R94", "backups/index_20260918_R95_pre.html"),
                   ("新版R95", "index.html")):
        run(tag, f, cfg, label)
print()

