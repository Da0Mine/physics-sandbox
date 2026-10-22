# -*- coding: utf-8 -*-
"""_diag_r143w_topo.py —— 用户第 2 条：连地面的连接体「删不完整」。
把「连接数变多」拆成 8 种拓扑逐一量：抓**最靠近地面的那个连接件**拖进垃圾桶，
看还剩下什么（期望：除了地面/天花板/对照组，什么都不剩）。

  T1 地面—弹簧—A
  T2 地面—弹簧—A—弹簧—B
  T3 地面—弹簧—A—铰链—B—杆—C
  T4 地面—绳—A—弹簧—B
  T5 地面—弹簧—A，A 再挂 3 根弹簧到 B/C/D（分叉）
  T6 地面—弹簧—A—弹簧—B—弹簧—C—弹簧—D—弹簧—E（5 级）
  T7 两组**共用同一个地面**：地面—弹簧—A 与 地面—弹簧—B（同抓其中一根，另一组必须留着）
  T8 共用中间体：地面—弹簧—A；A—弹簧—B；A—弹簧—C
运行：`python _diag_r143w_topo.py [html]`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# 建体原语（每个拓扑自己搭，标签 A..F / 连接件 S1..S5/R1/H1/ROPE）
COMMON = r"""
  var X0=520, GY=760, R=24;
  function ground(){
    var g=mkBoundary([[40,GY],[1240,GY],[1240,GY+18],[40,GY+18]],{closed:true,shape:'poly'});
    g.fixed=true; g.tag='G';
    if(g.mb){Matter.Body.setStatic(g.mb,true);Matter.Sleeping.set(g.mb,false);}
    return g;
  }
  function circle(cx,cy,tag){
    var o=shapeOutline('circle', cx-R, cy-R, cx+R, cy+R);
    var c=mkBoundary(o.pts,{closed:true,shape:'circle',rad:R});
    c.x=cx;c.y=cy; if(c.mb)Matter.Body.setPosition(c.mb,{x:cx,y:cy});
    c.vx=0;c.vy=0; c.tag=tag; return c;
  }
  function link(x0,y0,x1,y1,h0,h1,tag,kind){
    var s;
    if(kind==='rope')s=makeRope(x0,y0,x1,y1);
    else if(kind==='hinge')s=makeHinge(x0,y0);
    else s=makeSpring(x0,y0,x1,y1);
    s.e0.x=x0;s.e0.y=y0;s.e1.x=x1;s.e1.y=y1;
    s.anc[0]={B:h0};s.anc[1]={B:h1};
    springAnchorOffset(s,0);springAnchorOffset(s,1);springSyncEnds(s);
    s.tag=tag; return s;
  }
  function rod(cx,cy,len,h0,h1,tag){
    var q=makeRod(cx,cy,0,0);
    if(typeof setRodLen==='function')setRodLen(q,len,true);
    q.th=Math.PI/2;
    q.anc[0]={B:h0,ox:0,oy:0};q.anc[1]={B:h1,ox:0,oy:0};
    q.tag=tag;
    if(typeof rodSyncAnchors==='function')rodSyncAnchors(q,0);
    return q;
  }
"""

TOPOS = {
    "T1 地面—弹簧—A": r"""
      var G=ground(), A=circle(X0,300,'A');
      var S1=link(X0,GY,X0,300-R,G,A,'S1');
      return {grab:{x:X0,y:GY-45}};""",
    "T2 地面—弹簧—A—弹簧—B": r"""
      var G=ground(), A=circle(X0,240,'A'), B=circle(X0,420,'B');
      link(X0,GY,X0,240-R,G,A,'S1');
      link(X0,240+R,X0,420-R,A,B,'S2');
      return {grab:{x:X0,y:GY-45}};""",
    "T3 地面—弹—A—铰—B—杆—C": r"""
      var G=ground(), A=circle(X0,200,'A'), B=circle(X0,300,'B'), C=circle(X0,430,'C');
      link(X0,GY,X0,200-R,G,A,'S1');
      link(X0,(200+R+300-R)/2,X0,(200+R+300-R)/2,A,B,'H1','hinge');
      rod(X0,(300+R+430-R)/2,(430-R)-(300+R),B,C,'RD');
      return {grab:{x:X0,y:GY-45}};""",
    "T4 地面—绳—A—弹簧—B": r"""
      var G=ground(), A=circle(X0,240,'A'), B=circle(X0,430,'B');
      link(X0,GY,X0,240-R,G,A,'ROPE','rope');
      link(X0,240+R,X0,430-R,A,B,'S2');
      return {grab:{x:X0,y:GY-45}};""",
    "T5 分叉：A 挂 3 根": r"""
      var G=ground(), A=circle(X0,240,'A');
      var B=circle(X0-140,380,'B'), C=circle(X0,380,'C'), D=circle(X0+140,380,'D');
      link(X0,GY,X0,240-R,G,A,'S1');
      link(X0-30,240+10,X0-140,380-R,A,B,'S2');
      link(X0,240+R,X0,380-R,A,C,'S3');
      link(X0+30,240+10,X0+140,380-R,A,D,'S4');
      return {grab:{x:X0,y:GY-45}};""",
    "T6 5 级链": r"""
      var G=ground();
      var ys=[180,300,420,540,660], cs=[];
      for(var i=0;i<5;i++)cs.push(circle(X0,ys[i],'ABCDE'[i]));
      link(X0,GY,X0,180-R,G,cs[0],'S1');
      for(var k=1;k<5;k++)link(X0,ys[k-1]+R,X0,ys[k]-R,cs[k-1],cs[k],'S'+(k+1));
      return {grab:{x:X0,y:GY-45}};""",
    "T7 两组共用地面": r"""
      var G=ground(), A=circle(X0,300,'A'), B=circle(X0+300,300,'B');
      link(X0,GY,X0,300-R,G,A,'S1');
      link(X0+300,GY,X0+300,300-R,G,B,'S9');
      return {grab:{x:X0,y:GY-45}};""",
    "T8 共用中间体 A": r"""
      var G=ground(), A=circle(X0,240,'A'), B=circle(X0-130,400,'B'), C=circle(X0+130,400,'C');
      link(X0,GY,X0,240-R,G,A,'S1');
      link(X0-30,250,X0-130,400-R,A,B,'S2');
      link(X0+30,250,X0+130,400-R,A,C,'S3');
      return {grab:{x:X0,y:GY-45}};""",
}

SETUP_TMPL = r"""()=>{
  clearAll(); TIME_SCALE=0;
""" + COMMON + r"""
  %s
}"""

STATE = r"""()=>{
  var tags={};
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(!B||B.dead)continue;
    if(B.tag)tags[B.tag]=(tags[B.tag]||0)+1;
  }
  return {n:bodies.length, tags:tags};
}"""


def main():
    with Suite(html=HTML, viewport=(1280, 800)) as s:
        pg = s.page
        print("=" * 104)
        print(" 连接体删除拓扑扫描（抓最靠地面的连接件） ｜ 产品=%s" % HTML)
        print("=" * 104)
        for name, body in TOPOS.items():
            pg.goto(s.url)
            pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
            pg.wait_for_timeout(150)
            st = pg.evaluate(SETUP_TMPL % body)
            pg.wait_for_timeout(150)
            before = pg.evaluate(STATE)
            tr = pg.evaluate("()=>{var r=document.getElementById('trash').getBoundingClientRect();"
                             "return {x:r.left+r.width/2,y:r.top+r.height/2};}")
            g = st["grab"]
            pg.mouse.move(g["x"], g["y"]); pg.wait_for_timeout(70)
            pg.mouse.down(); pg.wait_for_timeout(110)
            pg.mouse.move((g["x"] + tr["x"]) / 2, (g["y"] + tr["y"]) / 2); pg.wait_for_timeout(90)
            pg.mouse.move(tr["x"], tr["y"]); pg.wait_for_timeout(200)
            pg.mouse.up(); pg.wait_for_timeout(400)
            after = pg.evaluate(STATE)
            left = sorted(after["tags"].keys())
            ok = (left == ['G'])
            print("  %-26s 前 %2d 只 → 后 %2d 只 ｜ 剩 %-22s %s" % (
                name, before["n"], after["n"], str(left), "✓" if ok else "✗"))
        print("  页内错误：%s" % s.pageerrors[:3])
        print("R143W_TOPO_DIAG_DONE: True")


if __name__ == "__main__":
    main()
