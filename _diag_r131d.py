# -*- coding: utf-8 -*-
# _diag_r131d.py —— 绳「出生形态」量化：弯曲度 / 晃动度 / 锯齿度（真鼠标路径）。
#   用户原话：「首先我刚拖出来的时候他就不是绷直的，他就已经是弯弯曲曲并且在摇晃着，
#   且还是一段一段的，并不是以前那样像真实的绳子一样」。
#   三个可量判据（对 B.nodes 相对**弦线 e0→e1** 的垂距序列 d[i]）：
#     sag   = max|d[i]|                      —— 弯曲程度（松弛垂度）
#     wig   = 相邻两次采样间节点最大位移      —— 摇晃（应随时间 →0）
#     kink  = 相邻节点垂距的符号交替次数×幅度 —— 一段一段的锯齿感
#   路径：placeDevice('rope') 放下 → 真鼠标抓中点拖一段 → 松手 → 实时观察 3s。
# 用法：python _diag_r131d.py [html]
import os, sys
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  var g=placeDevice('ground',700,900);
  var B=placeDevice('rope',600,400);          // 唯一创建咽喉：110px 水平绳，中心 (600,400)
  window.__B=B;
  return {ok:!!B, len:B?+B.len.toFixed(1):null, n:B&&B.nodes?B.nodes.length:0,
          e0:B?[+B.e0.x.toFixed(1),+B.e0.y.toFixed(1)]:null,
          e1:B?[+B.e1.x.toFixed(1),+B.e1.y.toFixed(1)]:null};
}"""

# 量测：垂距序列 + 节点当前坐标快照（两次调用间自行差分出 wig）
MEAS = r"""()=>{
  var B=window.__B;if(!B||!B.nodes)return null;
  var x0=B.e0.x,y0=B.e0.y,dx=B.e1.x-x0,dy=B.e1.y-y0,L=Math.hypot(dx,dy)||1e-6;
  var ux=dx/L,uy=dy/L,ns=B.nodes,d=[],pts=[];
  for(var i=0;i<ns.length;i++){
    var rx=ns[i].x-x0,ry=ns[i].y-y0;
    var along=rx*ux+ry*uy;
    var dperp=rx*(-uy)+ry*ux;              // 有符号垂距
    d.push(dperp);pts.push([ns[i].x,ns[i].y]);
  }
  var sag=0;for(i=0;i<d.length;i++)if(Math.abs(d[i])>Math.abs(sag))sag=d[i];
  // 锯齿：相邻垂距符号交替的次数 + 交替处的平均幅度
  var flips=0,flipAmp=0;
  for(i=1;i<d.length;i++){if(d[i-1]*d[i]<0&&Math.abs(d[i-1])>0.8&&Math.abs(d[i])>0.8){flips++;flipAmp+=(Math.abs(d[i-1])+Math.abs(d[i]))/2;}}
  return {de:+L.toFixed(1),len:+B.len.toFixed(1),sag:+sag.toFixed(2),
          flips:flips,kink:flips?+(flipAmp/flips).toFixed(2):0,pts:pts};
}"""

SETUP_SLACK = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var g=placeDevice('ground',700,900);
  function circ(cx,cy,r){var p=[];for(var k=0;k<48;k++){var a=k/48*6.2832;p.push([cx+Math.cos(a)*r,cy+Math.sin(a)*r]);}
    var c=mkBoundary(p,{shape:'circle',rad:r,closed:true});c.fixed=true;if(c.mb)Matter.Body.setStatic(c.mb,true);return c;}
  var A=circ(500,300,40), C2=circ(700,300,40);
  var rope=makeRope(500,340,700,340);        // 跨度 200 = len（绷直）
  springTryAnchor(rope);
  springSetLen(rope,260);                    // 加长 60px ⇒ 真松弛（两端已被锚定钉死）
  window.__B=rope;
  return {a0:!!(rope.anc[0]&&rope.anc[0].B===A),a1:!!(rope.anc[1]&&rope.anc[1].B===C2),
          len:+rope.len.toFixed(0),n:rope.nodes.length};
}"""

WIG = r"""(pts0)=>{   // 与上次 pts 快照差分 → 节点最大位移
  var B=window.__B;if(!B||!B.nodes)return null;
  var ns=B.nodes,mx=0;
  if(pts0&&pts0.length===ns.length){
    for(var i=0;i<ns.length;i++){
      var dd=Math.hypot(ns[i].x-pts0[i][0],ns[i].y-pts0[i][1]);
      if(dd>mx)mx=dd;}
  }
  return +mx.toFixed(2);
}"""

def observe(pg, label, seconds=3.0, step=0.25):
    import time
    t0 = time.time()
    rows = []
    prev = None
    while time.time() - t0 < seconds:
        m = pg.evaluate(MEAS, {})
        wig = pg.evaluate(WIG, prev)
        prev = m["pts"] if m else None
        if m:
            rows.append((m["de"], m["sag"], wig, m["flips"], m["kink"]))
        pg.wait_for_timeout(int(step * 1000))
    print("  %s（每 0.25s：端距 / 垂距sag / 晃动wig / 锯齿翻转 / 锯齿幅）" % label)
    for r in rows:
        print("    de=%6.1f  sag=%7.2f  wig=%6.2f  flips=%d  kink=%.2f" % r)
    return rows

def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1400, "height": 1000})
        pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
        pg.wait_for_timeout(700)
        r = pg.evaluate(SETUP, {})
        print("setup:", r)

        print("=== A: 放下后不动 2s（应保持绷直/或安静下垂，不晃）===")
        observe(pg, "静置", 2.0)

        print("=== B: 真鼠标抓中点拖一段再松手，观察 3s ===")
        pg.mouse.move(600, 400); pg.wait_for_timeout(120)
        pg.mouse.down(); pg.wait_for_timeout(120)
        for xy in [(640, 430), (690, 460), (730, 480)]:
            pg.mouse.move(xy[0], xy[1]); pg.wait_for_timeout(80)
        pg.wait_for_timeout(150)
        pg.mouse.up()
        observe(pg, "拖拽后", 3.0)

        print("=== C: 双端锚定后 springSetLen 加长（真松弛 60px），观察 3s ===")
        pg.evaluate(SETUP_SLACK, {})
        observe(pg, "松弛", 3.0)
        br.close()
    print("DONE")

main()
