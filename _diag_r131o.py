# -*- coding: utf-8 -*-
# _diag_r131o.py —— 绳「卡进卡出」帧间抖动审计（XPBD 专项的量尺）。
#   场景：绳两端锚定（上固定框 / 下可动图形），中间一个障碍方块压在绳线上
#   ⇒ 绳绷直且被障碍顶住（最容易「卡进卡出」的构型）。
#   逐帧记录每个节点的：位置、是否在障碍 Matter 体内。
#   输出三项判据：
#     ① jitter  = 帧间位移的二阶差分均值（px）—— 抖动幅度
#     ② flip    = 节点「进/出障碍」状态切换总次数 —— 卡进卡出频率
#     ③ pen     = 末态最大穿深（px，产品墨线口径）
import os, sys
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(!grab||grab==null)grab={kind:null};
  PHYS_MODE=(window.__MODE||'uni');
  // 上：固定框
  var p0=[];for(var k=0;k<4;k++){var a=k/4*6.2832+0.7854;p0.push([600+Math.cos(a)*55,180+Math.sin(a)*34]);}
  var A=mkBoundary(p0,{shape:'poly',closed:true});A.fixed=true;if(A.mb)Matter.Body.setStatic(A.mb,true);
  // 下：可动图形（重物，把绳拉直）
  var p2=[];for(k=0;k<4;k++){a=k/4*6.2832+0.7854;p2.push([600+Math.cos(a)*40,560+Math.sin(a)*30]);}
  var C=mkBoundary(p2,{shape:'poly',closed:true});
  Matter.Sleeping.set(C.mb,false);
  // 障碍：压在绳线（x=600, y 214~530）上
  var p1=[];for(k=0;k<4;k++){a=k/4*6.2832+0.7854;p1.push([600+Math.cos(a)*32,370+Math.sin(a)*24]);}
  var OB=mkBoundary(p1,{shape:'poly',closed:true});OB.fixed=true;if(OB.mb)Matter.Body.setStatic(OB.mb,true);
  var rope=makeRope(600,214,600,530);
  springTryAnchor(rope);
  window.__A=A;window.__C=C;window.__OB=OB;window.__rope=rope;
  return {a0:!!(rope.anc[0]&&rope.anc[0].B===A),a1:!!(rope.anc[1]&&rope.anc[1].B===C),
          len:+rope.len.toFixed(1),nodes:rope.nodes.length};
}"""

# 每帧采样：节点位置数组 + 每节点是否在障碍内
SNAP = r"""()=>{
  var r=window.__rope,ob=window.__OB.mb,out=[];
  var pts=[[r.e0.x,r.e0.y]];
  for(var i=0;i<r.nodes.length;i++)pts.push([r.nodes[i].x,r.nodes[i].y]);
  pts.push([r.e1.x,r.e1.y]);
  for(i=0;i<pts.length;i++){
    var h=Matter.Query.point([ob],{x:pts[i][0],y:pts[i][1]});
    var q=hostClosestPoint(window.__OB,pts[i][0],pts[i][1]);
    var d=q?Math.hypot(q.x-pts[i][0],q.y-pts[i][1]):0;
    out.push({x:+pts[i][0].toFixed(2),y:+pts[i][1].toFixed(2),in:h&&h.length?1:0,d:+d.toFixed(2)});
  }
  return {pts:out,de:+Math.hypot(r.e1.x-r.e0.x,r.e1.y-r.e0.y).toFixed(2),len:+r.len.toFixed(2)};}"""

def analyze(snaps):
    """snaps: list of frames, each {pts:[...],de,len}"""
    n = len(snaps[0]["pts"])
    jit = []
    flip = 0
    for i in range(n):
        prev_d = None
        for t in range(1, len(snaps)):
            dx = snaps[t]["pts"][i]["x"] - snaps[t-1]["pts"][i]["x"]
            dy = snaps[t]["pts"][i]["y"] - snaps[t-1]["pts"][i]["y"]
            d = (dx*dx + dy*dy) ** 0.5
            if prev_d is not None and t >= 2:
                jit.append(abs(d - prev_d))
            prev_d = d
    for i in range(n):
        for t in range(1, len(snaps)):
            if snaps[t]["pts"][i]["in"] != snaps[t-1]["pts"][i]["in"]:
                flip += 1
    # pen = 末态「在障碍体内」的节点的穿深（体外点不计）
    last = snaps[-1]["pts"]
    ins = [p["d"] for p in last if p["in"] == 1]
    taut = sum(1 for f in snaps if f["de"] >= f["len"] - 0.5)
    pen = max(ins) if ins else 0.0
    avg_jit = sum(jit)/len(jit) if jit else 0
    return {"jitter": round(avg_jit, 3), "flip": flip, "pen": round(pen, 2),
            "jmax": round(max(jit) if jit else 0, 2), "tautFrames": taut, "frames": len(snaps)}

def main():
    mode = sys.argv[2] if len(sys.argv) > 2 else "uni"
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1400, "height": 1000})
        pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
        pg.wait_for_timeout(700)
        pg.evaluate("(m)=>{window.__MODE=m;}", mode)
        r = pg.evaluate(SETUP, {})
        print("=== %s setup: %s ===" % (mode, r))
        snaps = []
        for f in range(70):
            pg.wait_for_timeout(16)
            snaps.append(pg.evaluate(SNAP, {}))
        a = analyze(snaps[10:])       # 跳过前 10 帧（落定过程）
        print("   判据:", a)
        pg.screenshot(path=("_shot_rope_jit_%s.png" % mode), clip={"x":480,"y":150,"width":260,"height":450})
        br.close()
    print("DONE")

main()
