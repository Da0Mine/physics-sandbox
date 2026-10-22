# -*- coding: utf-8 -*-
"""_diag_r143u_hinge_ab.py —— 铰链的哪一步在注入能量？

隔离台：GRAV=0、damp 默认、n=2（一个铰链）、初始 +40px 伸长。
逐个把 hingeSolve 里的四个子求解器替换成空函数（页面内 monkey-patch，**不改产品**）：
  ① hingeContactUnfold  —— 绕销旋转把互埋的角转出来（位置注入，嫌疑最大）
  ② conProj ×2          —— 位置投影
  ③ conPull             —— 位置拉回销
  ④ hingeFoldLimit      —— 折角限位（也是绕销旋转）
  ⑤ hingeConstraintSync —— 让位，改由 Matter 真 Constraint 持销
判据：哪一档的振幅**不再增长**（甚至单调衰减）⇒ 就是它。
运行：`python _diag_r143u_hinge_ab.py [html]`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""([off, disp])=>{
  clearAll(); TIME_SCALE=1;
  try{ GRAV=0; }catch(e){}
  window.__OFF=off||[];
  window.__BLOCKED=0;
  if(window.__OFF.indexOf('unfold')>=0){
    var _of=window.hingeContactUnfold;
    window.hingeContactUnfold=function(){window.__BLOCKED++;};
  }
  if(window.__OFF.indexOf('conproj')>=0){
    var _cp=window.conProj;
    window.conProj=function(){window.__BLOCKED++;};
  }
  if(window.__OFF.indexOf('conpull')>=0){
    var _cl=window.conPull;
    window.conPull=function(){window.__BLOCKED++;};
  }
  if(window.__OFF.indexOf('fold')>=0){
    window.hingeFoldLimit=function(){window.__BLOCKED++;};
  }
  if(window.__OFF.indexOf('constraint')>=0){
    window.hingeConstraintSync=function(){return null;};
  }
  var TOPY=30, TOP=150, R=26, D=2*R, X=420;
  var ceil=mkBoundary([[X-200,20],[X+200,20],[X+200,32],[X-200,32]],{closed:true,shape:'poly'});
  ceil.fixed=true; if(ceil.mb)Matter.Body.setStatic(ceil.mb,true);
  var cs=[];
  for(var i=0;i<2;i++){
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
  var h=makeHinge(X,(cs[0].y+cs[1].y)/2);
  h.anc[0]={B:cs[0]};h.anc[1]={B:cs[1]};
  springAnchorOffset(h,0);springAnchorOffset(h,1);springSyncEnds(h);
  window.__SEP0=+Math.hypot(cs[1].x-cs[0].x,cs[1].y-cs[0].y).toFixed(2);
  window.__DEP0=(typeof hingePairDepth==='function'&&cs[0].mb&&cs[1].mb)
      ?+hingePairDepth(cs[0].mb,cs[1].mb).toFixed(3):null;
  for(var q=0;q<cs.length;q++){
    if(cs[q].mb){Matter.Body.setPosition(cs[q].mb,{x:cs[q].x,y:cs[q].y+disp});
                 Matter.Body.setVelocity(cs[q].mb,{x:0,y:0});}
    cs[q].y+=disp;
  }
  springSyncEnds(s);
  window.__S=s; window.__TR=[]; window.__DEP=[];
  (function rec(){
    var S=window.__S;
    if(S&&!S.dead){
      window.__TR.push(+((Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y))-S.len).toFixed(2));
      if(typeof hingePairDepth==='function'&&cs[0].mb&&cs[1].mb)
        window.__DEP.push(+hingePairDepth(cs[0].mb,cs[1].mb).toFixed(3));
    }
    if(window.__TR.length<900) requestAnimationFrame(rec);
  })();
  return {len:s.len, sep0:window.__SEP0, dep0:window.__DEP0, off:window.__OFF};
}"""


def run(s, off, disp=40.0, secs=10.0):
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
    pg.wait_for_timeout(150)
    info = pg.evaluate(SETUP, [off, disp])
    pg.wait_for_timeout(int(secs * 1000))
    tr = pg.evaluate("()=>window.__TR")
    dep = pg.evaluate("()=>window.__DEP")
    blk = pg.evaluate("()=>window.__BLOCKED")
    fps = len(tr) / secs
    parts = []
    for k in range(0, 5):
        a, b = int(k * 2 * fps), int((k + 1) * 2 * fps)
        w = tr[a:b]
        if len(w) < 5:
            continue
        parts.append("%d-%ds:%6.1f" % (k * 2, k * 2 + 2, max(w) - min(w)))
    dstr = ""
    if dep:
        dstr = " ｜ 互埋深度 末=%.2f max=%.2f" % (dep[-1], max(dep))
    print("  %-22s 分离=%.1f 初始互埋=%s ｜ %s%s ｜ 拦截=%d" % (
        ("+".join(off) if off else "基线（全开）"), info["sep0"], info["dep0"],
        "  ".join(parts), dstr, blk))


def main():
    with Suite(html=HTML, viewport=(1280, 800)) as s:
        print("=" * 108)
        print(" 铰链消融实验：n=2、GRAV=0、初始 +40px ｜ 产品=%s" % HTML)
        print("=" * 108)
        for off in ([], ["unfold"], ["conproj"], ["conpull"], ["fold"], ["constraint"],
                    ["unfold", "fold"]):
            run(s, off)
        print("  页内错误：%s" % s.pageerrors[:4])
        print("R143U_HINGE_AB_DONE: True")


if __name__ == "__main__":
    main()
