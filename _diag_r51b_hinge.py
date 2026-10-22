# -*- coding: utf-8 -*-
"""_diag_r51b_hinge.py —— 复核 _probe_r88.py 组 G 的杠杆夹具：**真绿还是仪器失效**？

起因：_diag_r51a 实测 `makeRod()` 直造的杆 180 帧后仍然 `B.mb == false`，
而 `RODS` 的筛子是 `B.kind==='T' && B.mb` —— 没有 mb 就进不去 rodResolve，
`B._hinge` 根本不会被写。可是 _probe_r88 组 G 的 G1a「hingeN > 0」在 core 里是 PASS 的。
两者必有一假。这里把 r88 的杠杆夹具**原样**搬过来，把杆自己的状态也一起打出来。
"""
import sys
from _harness import Suite
from _probe_r88 import LEVER_FIX, LEVER_READ

# 在 r88 的读数上补一句：杆到底有没有 mb（决定它能不能进 RODS）
ROD_STATE = r"""()=>{
  var g=window.__g,Q=window.__rec;
  return {rodMb:!!(g.rod&&g.rod.mb), rodInBodies:bodies.indexOf(g.rod),
          rodKind:g.rod.kind, rodHinge:!!g.rod._hinge,
          rodLen:g.rod.len, rodMass:(typeof rodMassOf==='function')?rodMassOf(g.rod):null,
          fulMb:!!(g.ful&&g.ful.mb), fulFixed:!!(g.ful&&g.ful.fixed),
          Lmb:!!(g.L&&g.L.mb), Rmb:!!(g.R&&g.R.mb),
          frames:Q.n};
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        pg.goto(s.url); pg.wait_for_timeout(800)
        print("=" * 100)
        print("_diag_r51b_hinge  基线 = %s" % html)
        print("=" * 100)

        for tag, cfg in (
            ("A 固定支点（静态）", {"fulcrum": True, "fixedFul": True, "dropH": 220, "rm": 500}),
            ("B 画出来的支点（动态）", {"fulcrum": True, "fixedFul": False, "dropH": 220, "rm": 500}),
        ):
            st = pg.evaluate(LEVER_FIX, cfg)
            pg.wait_for_timeout(7200)          # r88 用 420 帧 ≈ 7s
            q = pg.evaluate(LEVER_READ)
            rs = pg.evaluate(ROD_STATE)
            print("\n-- %s --" % tag)
            print("   夹具返回: %s" % st)
            print("   杆: mb=%s inBodies=%s kind=%s len=%s mass=%s _hinge=%s"
                  % (rs["rodMb"], rs["rodInBodies"], rs["rodKind"],
                     rs["rodLen"], rs["rodMass"], rs["rodHinge"]))
            print("   支点: mb=%s fixed=%s   左块 mb=%s  右块 mb=%s"
                  % (rs["fulMb"], rs["fulFixed"], rs["Lmb"], rs["Rmb"]))
            print("   观测: hingeN=%s 左块上升=%.2fpx 杆下沉=%.2fpx 杆om峰值=%.4f 右块下落=%.2fpx frames=%s"
                  % (q["hingeN"], q["左块上升px"], q["杆y下沉px"],
                     q["杆om峰值"], q["右块下落px"], q["frames"]))

        print("\nPAGEERRORS: %s" % (s.pageerrors[:3] or "无"))


if __name__ == "__main__":
    main()
