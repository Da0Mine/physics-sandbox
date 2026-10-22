# -*- coding: utf-8 -*-
"""_diag_r143u_pump.py —— 谁在给链条注入能量？

隔离台：GRAV=0（去掉重力这个恒定源）、damp 默认、给弹簧一个 +40px 的初始伸长，
看振幅随时间的走势：
  · 衰减（ζ≈0.03 时半衰期 ~2s）⇒ 正常，只是阻尼小
  · 上升/持平            ⇒ 有通道在**每帧注入能量**
对照：n=1（无铰链）vs n=2（一个铰链）⇒ 能分辨是不是铰链约束干的。
运行：`python _diag_r143u_pump.py [html]`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""([n, disp])=>{
  clearAll(); TIME_SCALE=1;
  try{ GRAV=0; }catch(e){}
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
  for(var k=1;k<n;k++){
    var h=makeHinge(X,(cs[k-1].y+cs[k].y)/2);
    h.anc[0]={B:cs[k-1]};h.anc[1]={B:cs[k]};
    springAnchorOffset(h,0);springAnchorOffset(h,1);springSyncEnds(h);
  }
  /* 初始伸长：把每个圆整体下移 disp（速度清零），弹簧就被拉开 disp */
  for(var q=0;q<cs.length;q++){
    if(cs[q].mb){Matter.Body.setPosition(cs[q].mb,{x:cs[q].x,y:cs[q].y+disp});
                 Matter.Body.setVelocity(cs[q].mb,{x:0,y:0});}
    cs[q].y+=disp;
  }
  springSyncEnds(s);
  window.__S=s;
  window.__TR=[];
  (function rec(){
    var S=window.__S;
    if(S&&!S.dead)window.__TR.push(+((Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y))-S.len).toFixed(2));
    if(window.__TR.length<1200) requestAnimationFrame(rec);
  })();
  return {n:n, len:s.len, damp:(s.damp!=null?s.damp:'def'), GRAV:GRAV,
          d0:+((Math.hypot(s.e1.x-s.e0.x,s.e1.y-s.e0.y))-s.len).toFixed(2)};
}"""


def run(s, n, disp=40.0, secs=12.0):
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
    pg.wait_for_timeout(150)
    info = pg.evaluate(SETUP, [n, disp])
    pg.wait_for_timeout(int(secs * 1000))
    tr = pg.evaluate("()=>window.__TR")
    fps = len(tr) / secs
    print("  n=%d damp=%s GRAV=%s 起手伸长=%.2f 帧率≈%.1f" % (
        n, info["damp"], info["GRAV"], info["d0"], fps))
    for k in range(0, 6):
        a, b = int(k * 2 * fps), int((k + 1) * 2 * fps)
        w = tr[a:b]
        if len(w) < 5:
            break
        print("      %2ds-%2ds：%7.2f~%7.2f 幅度%7.2f" % (
            k * 2, k * 2 + 2, min(w), max(w), max(w) - min(w)))


def main():
    with Suite(html=HTML, viewport=(1280, 800)) as s:
        print("=" * 96)
        print(" GRAV=0 隔离台：初始 +40px 伸长后的振幅走势 ｜ 产品=%s" % HTML)
        print("=" * 96)
        print(" ① n=1（无铰链）")
        run(s, 1)
        print(" ② n=2（一个铰链）")
        run(s, 2)
        print(" ③ n=3（两个铰链）")
        run(s, 3)
        print("  页内错误：%s" % s.pageerrors[:3])
        print("R143U_PUMP_DIAG_DONE: True")


if __name__ == "__main__":
    main()
