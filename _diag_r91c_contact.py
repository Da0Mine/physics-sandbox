# -*- coding: utf-8 -*-
"""_diag_r91c_contact.py —— 复核 _probe_r83 组 A2「两球相连」为何红在「球不自转」。

假设：R91 的 `highPureRoll` 接触判据是「有**任意**活动 pair 就算在滚」；
      「两球相连」时两球互碰（或碰到别的体）就满足条件，于是被强加 ω=vx/R，
      打破了 r83 的旧契约「高中模式 + 弹簧不施力矩 ⇒ 球不自转（|ω|<1e-6）」。

要量的东西：**触发时刻，接触对方到底在球的哪个方位**。
  真·滚动 = 对方在球心**下方**（有东西托着/垫着，同 rodResolve 支撑门的方向判据）。
  若对方在侧面/上方 ⇒ 判据过宽，是我的 R91 引入的副作用。
"""
import sys
from _harness import Suite
from _probe_r83 import A_FIX, A_READ

# 在 r83 的夹具之上追加一个「接触方位」采样器
WATCH = r"""()=>{
  var out=[];
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(!(B.kind==='W'&&B.wshape==='circle'&&B.mb))continue;
    var rec={id:B.mb.id, y:B.y, x:B.x, vx:B.mb.velocity.x, om:B.mb.angularVelocity,
             wFrict:(B.wFrict==null?'null':B.wFrict), hinge:!!B._hinge, contacts:[]};
    if(MW){
      var L=MW.engine.pairs.list;
      for(var k=0;k<L.length;k++){
        if(!L[k].isActive)continue;
        var a=L[k].bodyA.parent||L[k].bodyA, b=L[k].bodyB.parent||L[k].bodyB;
        var oth=null;
        if(a===B.mb)oth=b; else if(b===B.mb)oth=a; else continue;
        // 正 = 对方中心在球心**下方**（托着）；负 = 在上方；≈0 = 侧面
        rec.contacts.push({dy:+(oth.position.y-B.y).toFixed(2),
                           dx:+(oth.position.x-B.x).toFixed(2),
                           lbl:oth.label||'', stat:!!oth.isStatic});
      }
    }
    out.push(rec);
  }
  return out;
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 100)
        print("_diag_r91c_contact  基线 = %s" % html)
        print("=" * 100)
        pg.goto(s.url); pg.wait_for_timeout(700)
        st = pg.evaluate(A_FIX, {"cx": 700, "ay": 200.0, "by": 400.0, "rb": 22.0,
                                 "mode": "two", "pull": 80.0, "phmode": "high"})
        print("夹具: %s" % st)
        for t in (300, 900, 1800, 3000):
            pg.wait_for_timeout(t if t == 300 else 600)
            w = pg.evaluate(WATCH)
            r = pg.evaluate(A_READ)
            print("\n  -- t≈%dms  |ω| max=%.3e --" % (t, r["omgMax"]))
            for b in w:
                cs = "，".join(["dy=%+.1f dx=%+.1f %s%s" %
                                (c["dy"], c["dx"], c["lbl"], "(static)" if c["stat"] else "")
                                for c in b["contacts"]]) or "无接触"
                print("     球#%s  y=%.1f vx=%.2f ω=%.5f wFrict=%s  接触: %s"
                      % (b["id"], b["y"], b["vx"], b["om"], b["wFrict"], cs))
        print("\nPAGEERRORS: %s" % (s.pageerrors[:3] or "无"))


if __name__ == "__main__":
    main()
