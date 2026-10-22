# -*- coding: utf-8 -*-
"""_shot_r106h.py —— 光滑铰链「半连接」外观取证（截图 + 人眼；外观无机器判据）。

场景照用户描述：**方框上角/边**接一根光滑铰链，拖动它 —— 看画面上还有没有那条线。
四格：① 半连接静置 ② 半连接拖动中 ③ 半连接+方框转动 ④ 双连接（负对照）
产出 `_shot_r106h_1x.png`（原尺寸）+ 放大对照。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
TAG = sys.argv[2] if len(sys.argv) > 2 else "cur"
print("R106h 外观取证   基线 = %s  tag = %s" % (HTML, TAG))

TOOLS = r"""()=>{
  window.__box=function(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(!K)return null;
    if(fixed){K.fixed=true;if(K.mb)Matter.Body.setStatic(K.mb,true);}
    return K;};
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(!B.dead)try{killBody(B);}catch(e){}}
    window.__A=null;window.__H=null;return bodies.length;};
  /* 场景：地面上一个方框，铰链锚在它的**上边中点**（半连接） */
  window.__sc=function(){
    window.__clear();ensureMatter();
    window.__box(400,680,1000,720,true);            // 地面
    var A=window.__box(600,560,760,680,false);      // 160×120 方框
    var H=makeHinge(680,560);                       // 上边中点
    springTryAnchor(H);
    window.__A=A;window.__H=H;
    return {anc:[!!H.anc[0],!!H.anc[1]],pin:[+H.e0.x.toFixed(1),+H.e0.y.toFixed(1)]};};
  window.__pin=function(){var H=window.__H;return {x:(H.e0.x+H.e1.x)/2,y:(H.e0.y+H.e1.y)/2};};
  window.__spin=function(w){if(window.__A&&window.__A.mb)
    Matter.Body.setAngularVelocity(window.__A.mb,w/60);return 1;};
  return 'ok';}"""


def shot(pg, name):
    p = "_shot_r106h_%s_%s.png" % (TAG, name)
    pg.screenshot(path=p)
    print("  截图:", p)
    return p


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    outs = []
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)
        pg.evaluate("()=>{ensureMatter();return 1;}")
        f = pg.evaluate("()=>window.__sc()")
        print("夹具:", f)
        pg.wait_for_timeout(800)
        outs.append(shot(pg, "1_idle"))

        # 拖动中：抓铰链往右上拖
        pin = pg.evaluate("()=>window.__pin()")
        pg.mouse.move(pin["x"], pin["y"])
        pg.wait_for_timeout(60)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        cur = pg.evaluate("()=>({x:pointer.x,y:pointer.y})")
        for i in range(1, 7):
            pg.mouse.move(cur["x"] + 180 * i / 6, cur["y"] - 150 * i / 6)
            pg.wait_for_timeout(25)
        pg.wait_for_timeout(600)
        outs.append(shot(pg, "2_dragging"))
        pg.mouse.up()
        pg.wait_for_timeout(500)

        # 方框转动（销在方框上，跟着走）
        pg.evaluate("()=>window.__spin(40)")
        pg.wait_for_timeout(500)
        outs.append(shot(pg, "3_spinning"))
        pg.wait_for_timeout(200)

        # 负对照：双连接
        pg.evaluate("""()=>{window.__clear();ensureMatter();
          window.__box(400,680,1000,720,true);
          var A=window.__box(600,560,760,680,false);
          var B=window.__box(770,600,850,650,false);
          var H=makeHinge(765,625);springTryAnchor(H);
          window.__A=A;window.__H=H;return [!!H.anc[0],!!H.anc[1]];}""")
        pg.wait_for_timeout(800)
        outs.append(shot(pg, "4_both"))
        s.chk("Z9 无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
    print("\nSHOT_R106H_OK:", not s.failed, "|", outs)


if __name__ == "__main__":
    main()
