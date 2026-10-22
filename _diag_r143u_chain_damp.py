# -*- coding: utf-8 -*-
"""_diag_r143u_chain_damp.py —— 组2（2 个）为什么一直在振？

只做一件事：把同一套夹具在几个 `damp` 下各跑 20s，按 2s 窗口统计「伸长」的幅度。
  · 各窗口幅度单调下降 ⇒ 只是**阻尼不足**（ζ≈0.03），换个判据等待时间即可
  · 幅度不降 / 反而变大 ⇒ **铰链约束在注入能量**，那是产品 bug，得修
运行：`python _diag_r143u_chain_damp.py [html]`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""([damp, n, secs])=>{
  clearAll(); TIME_SCALE=1;
  var TOPY=30, TOP=150, R=26, D=2*R, X=420;
  var ceil=mkBoundary([[X-200,20],[X+200,20],[X+200,32],[X-200,32]],{closed:true,shape:'poly'});
  ceil.fixed=true; if(ceil.mb)Matter.Body.setStatic(ceil.mb,true);
  var cs=[];
  for(var i=0;i<n;i++){
    var cy=TOP+i*D;
    var o=shapeOutline('circle', X-R, cy-R, X+R, cy+R);
    var c=mkBoundary(o.pts,{closed:true,shape:'circle',rad:R});
    c.x=X;c.y=cy; if(c.mb)Matter.Body.setPosition(c.mb,{x:X,y:cy});
    c.vx=0;c.vy=0; cs.push(c);
  }
  var s=makeSpring(X,TOPY,X,TOP-R);
  s.e0.x=X;s.e0.y=TOPY;s.e1.x=X;s.e1.y=TOP-R;
  s.anc[0]={B:ceil};s.anc[1]={B:cs[0]};
  springAnchorOffset(s,0);springAnchorOffset(s,1);springSyncEnds(s);
  if(damp!=null)s.damp=damp;
  for(var k=1;k<n;k++){
    var h=makeHinge(X,(cs[k-1].y+cs[k].y)/2);
    h.anc[0]={B:cs[k-1]};h.anc[1]={B:cs[k]};
    springAnchorOffset(h,0);springAnchorOffset(h,1);springSyncEnds(h);
  }
  window.__S=s; window.__DAMP=(s.damp!=null?s.damp:'def');
  window.__TR=[];
  (function rec(){
    var S=window.__S;
    if(S&&!S.dead){
      window.__TR.push(+((Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y))-S.len).toFixed(2));
    }
    if(window.__TR.length<1200) requestAnimationFrame(rec);
  })();
  return {n:n, damp:s.damp, len:s.len,
          keff:(typeof springKEff==='function')?springKEff(s.ks):-1,
          GRAV:(typeof GRAV!=='undefined')?GRAV:null};
}"""


def run(s, n, damp, secs=20.0):
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
    pg.wait_for_timeout(150)
    info = pg.evaluate(SETUP, [damp if damp is not None else None, n, secs])
    pg.wait_for_timeout(int(secs * 1000))
    tr = pg.evaluate("()=>window.__TR")
    fps = len(tr) / secs
    lines = []
    for k in range(0, 10):
        a, b = int(k * 2 * fps), int((k + 1) * 2 * fps)
        w = tr[a:b]
        if len(w) < 5:
            break
        lines.append("%2ds-%2ds: %6.2f~%6.2f 幅度%6.2f" % (
            k * 2, k * 2 + 2, min(w), max(w), max(w) - min(w)))
    print("  n=%d damp=%s 帧率≈%.1f 理论静伸长=%.2f" % (
        n, info["damp"] if info["damp"] is not None else "默认(0.8)",
        fps, info["GRAV"] / info["keff"] * n))
    for ln in lines:
        print("     " + ln)
    return tr


def main():
    with Suite(html=HTML, viewport=(1280, 800)) as s:
        print("=" * 96)
        print(" 组2（2 个）振幅随时间 ｜ 产品=%s" % HTML)
        print("=" * 96)
        print(" ① 默认阻尼（0.8）")
        run(s, 2, None, 20.0)
        print(" ② damp=20")
        run(s, 2, 20, 20.0)
        print(" ③ damp=60")
        run(s, 2, 60, 20.0)
        print(" ④ 对照组 n=3 默认阻尼")
        run(s, 3, None, 20.0)
        print("  页内错误：%s" % s.pageerrors[:3])
        print("R143U_CHAINDAMP_DIAG_DONE: True")


if __name__ == "__main__":
    main()
