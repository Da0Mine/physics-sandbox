# -*- coding: utf-8 -*-
"""_diag_r143u_settle.py —— 「未解决的那条」：三条链自由悬挂应该静止在 1:2:3。

上一轮的失败结论是「夹具一直摆，1 个圆也落 10~19px 而不是 41.5」。
本轮**先量根因**，不改判据、不放宽阈值：
  Q1 单个圆从静止释放，弹簧长度随时间怎么走？收敛到多少？周期性摆动吗？
  Q2 若收敛值 ≠ mg/k，是被谁吃掉了？（限幅 / 刚度账本 / 阻尼 / 约束投影）
  Q3 链条摆动是否被 conPull/conProj 每帧注入能量。

输出：逐帧 trace（每 6 帧一行）+ 末态统计。**只读，不改产品。**
运行：`python _diag_r143u_settle.py`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  clearAll(); TIME_SCALE=1;
  var X=420, TOP=140, R=26;
  var ceil=mkBoundary([[X-200,20],[X+200,20],[X+200,30],[X-200,30]],{closed:true,shape:'poly'});
  ceil.fixed=true; if(ceil.mb)Matter.Body.setStatic(ceil.mb,true);
  var o=shapeOutline('circle', X-R, TOP-R, X+R, TOP+R);
  var c=mkBoundary(o.pts,{closed:true,shape:'circle',rad:R});
  c.x=X;c.y=TOP; if(c.mb)Matter.Body.setPosition(c.mb,{x:X,y:TOP}); c.vx=0;c.vy=0;
  var s=makeSpring(X,30,X,TOP-R);
  s.e0.x=X;s.e0.y=30;s.e1.x=X;s.e1.y=TOP-R;
  s.anc[0]={B:ceil};s.anc[1]={B:c};
  springAnchorOffset(s,0);springAnchorOffset(s,1);springSyncEnds(s);
  window.__C=c; window.__S=s;
  /* 逐帧记录：挂 rAF 采样（与产品同一帧序） */
  window.__TR=[];
  (function rec(){
    var S=window.__S,C=window.__C;
    if(S&&!S.dead){
      var d=Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y);
      window.__TR.push([+d.toFixed(2), +(C.y||0).toFixed(2),
                        +(C.mb?C.mb.velocity.y:0).toFixed(3),
                        +(S.ks||0), +(S.len||0),
                        (typeof springKEff==='function')?+springKEff(S.ks).toFixed(1):-1]);
    }
    if(window.__TR.length<900) requestAnimationFrame(rec);
  })();
  return {GRAV:(typeof GRAV!=='undefined')?GRAV:null,
          PHYS_MODE:(typeof PHYS_MODE!=='undefined')?PHYS_MODE:null,
          ks:s.ks, len:s.len,
          mass:(typeof c.mass==='number')?c.mass:null,
          mmass:(c.mb&&c.mb.mass)?+c.mb.mass.toFixed(3):null,
          y0:c.y, e0y:s.e0.y, e1y:s.e1.y, d0:Math.hypot(s.e1.x-s.e0.x,s.e1.y-s.e0.y)};
}"""


def main():
    with Suite(html=HTML, viewport=(1280, 800)) as s:
        pg = s.page
        print("=" * 96)
        print(" R143-u 单圆自由悬挂 逐帧 trace ｜ 产品=%s" % HTML)
        print("=" * 96)
        pg.goto(s.url)
        pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
        pg.wait_for_timeout(200)
        init = pg.evaluate(SETUP)
        print("  GRAV=%s PHYS_MODE=%s ks=%s len=%s m=%s mb.mass=%s" % (
            init["GRAV"], init["PHYS_MODE"], init["ks"], init["len"],
            init["mass"], init["mmass"]))
        print("  y0=%.2f e0.y=%.2f e1.y=%.2f d0=%.2f" % (
            init["y0"], init["e0y"], init["e1y"], init["d0"]))
        pg.wait_for_timeout(9000)
        tr = pg.evaluate("()=>window.__TR")
        print("  采样帧数：%d" % len(tr))
        print("  %5s %9s %9s %10s %8s" % ("帧", "弹簧长", "圆y", "vy(px/step)", "伸长"))
        L0 = init["len"] or 110.0
        for i in range(0, len(tr), 6):
            r = tr[i]
            print("  %5d %9.2f %9.2f %10.3f %8.2f" % (i, r[0], r[1], r[2], r[0] - L0))
        if tr:
            tail = tr[-60:]
            ds = [r[0] for r in tail]
            print("  末 60 帧：min=%.2f max=%.2f 幅度=%.2f 末值=%.2f 伸长=%.2f" % (
                min(ds), max(ds), max(ds) - min(ds), ds[-1], ds[-1] - L0))
            print("  画出来的圆 y 末值=%.2f（起点 %.2f ⇒ 下移 %.2f）" % (
                tr[-1][1], init["y0"], tr[-1][1] - init["y0"]))
            print("  理论静伸长 mg/k = %s" % (
                ("%.2f" % (init["GRAV"] * (init["mass"] or 1) / tr[-1][5]))
                if tr[-1][5] > 0 else "keff 未知"))
        print("  页内错误：%s" % s.pageerrors[:3])
        print("R143U_SETTLE_DIAG_DONE: True")


if __name__ == "__main__":
    main()
