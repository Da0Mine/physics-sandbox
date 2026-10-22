# -*- coding: utf-8 -*-
"""_shot3_r106h.py —— 只画铰链到白底（无方框边框污染），导出 PNG 供人眼比对。

`_cmp3/_cmp4` 的教训：截图里销钉就钉在方框边上 ⇒ 任何「销周围墨迹」统计都被
方框自身边框淹没（改前改后环带读数完全一样）。本脚本走**探针同款干净口径**：
清空 canvas → 只 drawHinge → toDataURL 导出，画面里除了铰链什么都没有。

用法：D:/python3.12.1/python.exe _shot3_r106h.py [基线.html] [tag]
"""
import os
import sys
import base64
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
TAG = sys.argv[2] if len(sys.argv) > 2 else "cur"
print("R106h 铰链净画取证   基线 = %s  tag = %s" % (HTML, TAG))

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
  window.__g1=function(){
    window.__clear();ensureMatter();GRAV=0;
    var A=window.__box(650,300,750,400,false);
    var H=makeHinge(650,350);springTryAnchor(H);
    window.__A=A;window.__H=H;
    return {anc:[!!H.anc[0],!!H.anc[1]],d:+Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y).toFixed(2)};};
  /* ★转 90°：锚点在左边中点 ⇒ r=50，理论 d = 100·sin(θ/2) = 70.7px，
     臂从销心各伸出 ±35px，远超销钉本体（半径 7.2px）⇒ 视觉与像素判据都一目了然。 */
  window.__rot90=function(){var A=window.__A;if(!A||!A.mb)return {err:'no A'};
    Matter.Body.setAngle(A.mb,A.mb.angle+Math.PI/2);return {th:+A.mb.angle.toFixed(4)};};
  /* ★净画：清白底 → 只画铰链 → 导出 dataURL + 销心（同一次 evaluate 内取完，原子取数） */
  window.__pure=function(){
    var H=window.__H;if(!H)return {err:'no hinge'};
    var W=cv.width,Hh=cv.height;
    cvx.setTransform(1,0,0,1,0,0);
    cvx.fillStyle='#ffffff';cvx.fillRect(0,0,W,Hh);
    drawHinge(H);
    var url=cv.toDataURL('image/png');
    var d=Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y);
    var both=!!(H.anc&&H.anc[0]&&H.anc[1]);
    var out={url:url,pin:[+((H.e0.x+H.e1.x)/2).toFixed(1),+((H.e0.y+H.e1.y)/2).toFixed(1)],
             d:+d.toFixed(2),arm:(!both&&d>1.5),W:W,H:Hh,
             e0:[+H.e0.x.toFixed(1),+H.e0.y.toFixed(1)],
             e1:[+H.e1.x.toFixed(1),+H.e1.y.toFixed(1)]};
    cvx.setTransform(1,0,0,1,0,0);
    if(typeof resize==='function')resize();
    return out;};
  return 'shot3_ready';}"""


def save_png(pg, name, tag):
    r = pg.evaluate("()=>window.__pure()")
    if "url" not in r:
        print("  !! 净画失败:", r); return None
    raw = base64.b64decode(r["url"].split(",", 1)[1])
    p = "_shot3_r106h_%s_%s.png" % (tag, name)
    with open(p, "wb") as fh:
        fh.write(raw)
    print("  净画 %-10s d=%.2f arm=%s 销=(%s) e0=%s e1=%s -> %s"
          % (name, r["d"], r["arm"], r["pin"], r["e0"], r["e1"], p))
    return {"file": p, "pin": r["pin"], "d": r["d"], "arm": r["arm"]}


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    meta = {}
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)
        pg.evaluate("()=>{ensureMatter();return 1;}")
        f = pg.evaluate("()=>window.__g1()")
        print("夹具:", json.dumps(f))
        pg.wait_for_timeout(600)
        meta["idle"] = save_png(pg, "1_idle", TAG)
        pg.evaluate("()=>window.__rot90()")
        pg.wait_for_timeout(400)
        meta["rot90"] = save_png(pg, "2_rot90", TAG)
        s.chk("Z9 无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
    with open("_shot3_r106h_%s.json" % TAG, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
    print("\nSHOT3_R106H_OK:", not s.failed)


if __name__ == "__main__":
    main()
