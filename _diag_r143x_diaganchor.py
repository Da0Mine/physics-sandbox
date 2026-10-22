# -*- coding: utf-8 -*-
"""_diag_r143x_diaganchor.py —— 用户「斜着连接后一直摆」是否还在？

录屏 `rec_2026-10-18-05-05-03.json`：弹簧一端挂天花板、另一端**斜着**吸到一个方块表面，
之后方块沿 x 来回摆（实测 x 501↔652，全周期 ≈0.66s），5.7s 都没停。

夹具：天花板(fixed) 在 (560,226)；弹簧 len=110、ks=250；方块 72×64 挂在斜下方，
弹簧两端都锚上。GRAV 保持 2600，TIME_SCALE=3，跑 12s（≈36s 物理时间）。
读数：方块 x/y 的极差 + 弹簧长度极差 + 末窗振幅。
运行：`python _diag_r143x_diaganchor.py [html]`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  clearAll(); TIME_SCALE=3;
  var ceil=mkBoundary([[460,214],[660,214],[660,226],[460,226]],{closed:true,shape:'poly'});
  ceil.fixed=true;
  if(ceil.mb){Matter.Body.setStatic(ceil.mb,true);Matter.Sleeping.set(ceil.mb,false);}
  /* 方块：72×64，斜下方（与录屏同款相对位置） */
  var bx=598, by=360, hw=36, hh=32;
  var box=mkBoundary([[bx-hw,by-hh],[bx+hw,by-hh],[bx+hw,by+hh],[bx-hw,by+hh]],
                     {closed:true,shape:'poly'});
  box.x=bx;box.y=by; if(box.mb)Matter.Body.setPosition(box.mb,{x:bx,y:by});
  box.vx=0;box.vy=0;
  /* 弹簧：从天花板斜着下来，len=110 */
  var s=makeSpring(560,226,598,360-hh);
  s.e0.x=560;s.e0.y=226;s.e1.x=598;s.e1.y=360-hh;
  s.anc[0]={B:ceil};s.anc[1]={B:box};
  springAnchorOffset(s,0);springAnchorOffset(s,1);springSyncEnds(s);
  window.__S=s; window.__B=box; window.__TR=[];
  (function rec(){
    var S=window.__S,B=window.__B;
    if(S&&!S.dead&&B&&!B.dead){
      window.__TR.push([+B.x.toFixed(2),+B.y.toFixed(2),
                        +Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y).toFixed(2)]);
    }
    if(window.__TR.length<2600) requestAnimationFrame(rec);
  })();
  return {len:s.len, ks:s.ks, d0:+Math.hypot(s.e1.x-s.e0.x,s.e1.y-s.e0.y).toFixed(2)};
}"""


def main():
    with Suite(html=HTML, viewport=(1280, 800)) as s:
        pg = s.page
        print("=" * 96)
        print(" 斜着连接后是否一直摆 ｜ 产品=%s" % HTML)
        print("=" * 96)
        pg.goto(s.url)
        pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
        pg.wait_for_timeout(200)
        info = pg.evaluate(SETUP)
        print("  len=%s ks=%s 起手 d0=%.2f" % (info["len"], info["ks"], info["d0"]))
        pg.wait_for_timeout(12000)
        tr = pg.evaluate("()=>window.__TR")
        n = len(tr)
        print("  采样 %d 帧（≈%.0fs 物理时间）" % (n, n / 60.0 * 3))
        for k in range(6):
            a, b = int(k * n / 6), int((k + 1) * n / 6)
            w = tr[a:b]
            if len(w) < 5:
                continue
            xs = [r[0] for r in w]
            ys = [r[1] for r in w]
            ds = [r[2] for r in w]
            print("    %3d%%-%3d%%：x 极差 %6.2f ｜ y 极差 %6.2f ｜ 弹簧长 %6.2f~%6.2f" % (
                k * 16, (k + 1) * 16, max(xs) - min(xs), max(ys) - min(ys),
                min(ds), max(ds)))
        xs = [r[0] for r in tr]
        print("  全程 x ∈ [%.1f, %.1f] ｜ 末值 x=%.1f 弹簧长=%.2f（自然长 %s）" % (
            min(xs), max(xs), tr[-1][0], tr[-1][2], info["len"]))
        print("  页内错误：%s" % s.pageerrors[:3])
        print("R143X_DIAGANCHOR_DIAG_DONE: True")


if __name__ == "__main__":
    main()
