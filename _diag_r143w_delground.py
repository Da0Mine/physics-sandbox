# -*- coding: utf-8 -*-
"""_diag_r143w_delground.py —— 用户第 2 条：「弹簧连接了地面和物体，那还是无法完整删除
这个连接体；数量继续增加、连接更多连接体，也无法一并删除」。

场景：**地面（fixed 长条）** — 弹簧1 — A — 弹簧2 — B — 铰链 — C — 杆 — D，
另有一个远处的对照组。

分别**抓不同的成员**拖进垃圾桶，看哪一次删不干净：
  R1 抓弹簧1（连地面的那根）
  R2 抓最下面的 D
  R3 抓中间的铰链
每次都用**新建**的场景（clearAll 重建），互不污染。
运行：`python _diag_r143w_delground.py [html]`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  clearAll(); TIME_SCALE=0;
  var X=520, GY=760, R=26;
  /* 地面：一条很长的固定条 */
  var ground=mkBoundary([[40,GY],[1240,GY],[1240,GY+18],[40,GY+18]],{closed:true,shape:'poly'});
  ground.fixed=true; ground.tag='G';
  if(ground.mb){Matter.Body.setStatic(ground.mb,true);Matter.Sleeping.set(ground.mb,false);}
  function circle(cx,cy,tag){
    var o=shapeOutline('circle', cx-R, cy-R, cx+R, cy+R);
    var c=mkBoundary(o.pts,{closed:true,shape:'circle',rad:R});
    c.x=cx;c.y=cy; if(c.mb)Matter.Body.setPosition(c.mb,{x:cx,y:cy});
    c.vx=0;c.vy=0; c.tag=tag; return c;
  }
  var A=circle(X,200,'A'), B=circle(X,330,'B'), C=circle(X,460,'C');
  function box(cx,cy,tag){
    var w=46,h=46;
    var b=mkBoundary([[cx-w/2,cy-h/2],[cx+w/2,cy-h/2],[cx+w/2,cy+h/2],[cx-w/2,cy+h/2]],
                     {closed:true,shape:'poly'});
    b.x=cx;b.y=cy; if(b.mb)Matter.Body.setPosition(b.mb,{x:cx,y:cy});
    b.vx=0;b.vy=0; b.tag=tag; return b;
  }
  var D=box(X,600,'D');
  function spring(x0,y0,x1,y1,h0,h1,tag){
    var s=makeSpring(x0,y0,x1,y1);
    s.e0.x=x0;s.e0.y=y0;s.e1.x=x1;s.e1.y=y1;
    s.anc[0]={B:h0};s.anc[1]={B:h1};
    springAnchorOffset(s,0);springAnchorOffset(s,1);springSyncEnds(s);
    s.tag=tag; return s;
  }
  function hinge(cx,cy,h0,h1,tag){
    var h=makeHinge(cx,cy);
    h.anc[0]={B:h0};h.anc[1]={B:h1};
    springAnchorOffset(h,0);springAnchorOffset(h,1);springSyncEnds(h);
    h.tag=tag; return h;
  }
  var S1=spring(X,GY,X,200-R,ground,A,'S1');
  var S2=spring(X,200+R,X,330-R,A,B,'S2');
  var H =hinge(X,(330+R+460-R)/2,B,C,'H');
  var RD=makeRod(X,(460+R+600-23)/2,0,0);
  if(typeof setRodLen==='function')setRodLen(RD,(600-23)-(460+R),true);
  RD.anc[0]={B:C,ox:0,oy:R};RD.anc[1]={B:D,ox:0,oy:-23};
  RD.tag='RD';
  if(typeof rodSyncAnchors==='function')rodSyncAnchors(RD,0);
  /* 对照组 */
  var L=circle(950,300,'L');
  return {n:bodies.length,
          grab:{spring:{x:X,y:GY-40},  bottom:{x:X,y:600},
                hinge:{x:X,y:(330+R+460-R)/2}}};
}"""

STATE = r"""()=>{
  var tags={}, kinds={};
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(!B||B.dead)continue;
    kinds[B.kind]=(kinds[B.kind]||0)+1;
    if(B.tag)tags[B.tag]=(tags[B.tag]||0)+1;
  }
  return {n:bodies.length, tags:tags, kinds:kinds};
}"""


def drag(pg, tr, pt):
    pg.mouse.move(pt["x"], pt["y"]); pg.wait_for_timeout(80)
    pg.mouse.down(); pg.wait_for_timeout(120)
    pg.mouse.move((pt["x"] + tr["x"]) / 2, (pt["y"] + tr["y"]) / 2); pg.wait_for_timeout(90)
    pg.mouse.move(tr["x"], tr["y"]); pg.wait_for_timeout(200)
    pg.mouse.up(); pg.wait_for_timeout(400)


def main():
    with Suite(html=HTML, viewport=(1280, 800)) as s:
        pg = s.page
        print("=" * 100)
        print(" 连地面的连接体删除 ｜ 产品=%s" % HTML)
        print("=" * 100)
        pg.goto(s.url)
        pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
        pg.wait_for_timeout(200)
        tr = pg.evaluate("()=>{var r=document.getElementById('trash').getBoundingClientRect();"
                         "return {x:r.left+r.width/2,y:r.top+r.height/2};}")
        for name, key in (("抓弹簧1（连地面的那根）", "spring"),
                          ("抓最下面的方块 D", "bottom"),
                          ("抓中间的铰链 H", "hinge")):
            st = pg.evaluate(SETUP)
            pg.wait_for_timeout(200)
            before = pg.evaluate(STATE)
            drag(pg, tr, st["grab"][key])
            after = pg.evaluate(STATE)
            gone = sorted(set(before["tags"]) - set(after["tags"]))
            print("  %-22s 拖前 %2d 只 → 拖后 %2d 只 ｜ 消失 %s ｜ 剩下 %s" % (
                name, before["n"], after["n"], gone, after["tags"]))
        print("  页内错误：%s" % s.pageerrors[:3])
        print("R143W_DELGROUND_DIAG_DONE: True")


if __name__ == "__main__":
    main()
