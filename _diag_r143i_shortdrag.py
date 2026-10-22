# -*- coding: utf-8 -*-
"""诊断（不入册）：用户截图场景的**定量复现**——弹簧最小自然长度 110 与「墙↔箱子」间距同量级。

用户截图量出来的事实（缩放标定：锚点圆点绘制半径 4.4 世界 px ⇒ 图上 8.55 px ⇒ 比例 1.943）：
  · 左端锚点圆点中心 **正好在墙的中线** 上（贴住墙）；
  · 右端锚点圆点中心 距箱子轮廓中线 **14.5 图 px = 7.5 世界 px**（在箱子**外面**），
    圆点边缘与箱子左边缘墨线只差 1.45 图 px —— 看上去「搭着」，细看是「没粘上」。
  · 两个圆点间距 190 图 px = **97.8 世界 px**。

`makeSpring` 里 `len=clamp(d,110,340)` —— 间距 97.8 < 110 ⇒ **长度被抬到 110**，
端点按 len 重算 ⇒ 会比用户松手的位置**多伸 12px 出去**。
本诊断把这条路径逐条跑一遍，看哪一条能让「右端圆点落在箱子外面 7.5px」。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

SETUP = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;                                  /* 只看静态几何 */
  function rect(cx,cy,hw,hh){
    return mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                      {shape:'poly',closed:true});
  }
  var WALL=rect(cfg.wallx,cfg.y,cfg.wallhw,140);
  if(!WALL)return {err:'no-wall'};
  WALL.fixed=true;try{if(WALL.mb)Matter.Body.setStatic(WALL.mb,true);}catch(e){}
  var BOX=rect(cfg.boxx,cfg.y,cfg.boxhw,25);
  if(!BOX)return {err:'no-box'};
  BOX.fixed=true;try{if(BOX.mb)Matter.Body.setStatic(BOX.mb,true);}catch(e){}
  window.__WALL=WALL;window.__BOX=BOX;

  /* 真实轮廓（ptsF 世界变换）最近点 */
  window.__outDist=function(H,px,py){
    var c=Math.cos(H.th||0),s=Math.sin(H.th||0);
    var pts=H.ptsF||H.pts||[],n=pts.length,last=H.closed?n:n-1,bd=1e9;
    for(var i=0;i<last;i++){
      var a=pts[i],b=pts[(i+1)%n];
      var ax=H.x+a[0]*c-a[1]*s,ay=H.y+a[0]*s+a[1]*c;
      var bx=H.x+b[0]*c-b[1]*s,by=H.y+b[0]*s+b[1]*c;
      var ex=bx-ax,ey=by-ay,L2=ex*ex+ey*ey;
      var t=L2>0?((px-ax)*ex+(py-ay)*ey)/L2:0;t=t<0?0:(t>1?1:t);
      var d=Math.hypot(px-(ax+ex*t),py-(ay+ey*t));
      if(d<bd)bd=d;
    }
    return bd;
  };

  /* 用户动作：从墙的右表面拖到箱子附近松手（松手点 = releaseOff 相对箱左轮廓的偏移，正=右侧/箱内） */
  var wsurf=cfg.wallx+cfg.wallhw;
  var boxL=cfg.boxx-cfg.boxhw;
  var ax=wsurf, ay=cfg.y;
  var bx=boxL+cfg.releaseOff, by=cfg.y;
  var S=makeSpring(ax,ay,bx,by);
  if(!S)return {err:'no-spring'};
  window.__S=S;
  var raw={e0:{x:S.e0.x,y:S.e0.y},e1:{x:S.e1.x,y:S.e1.y},len:S.len,
           dragD:Math.hypot(bx-ax,by-ay)};
  /* 松手 ⇒ 走产品自己的吸附入口 */
  if(typeof springTryAnchor==='function')springTryAnchor(S);
  var a0=S.anc[0],a1=S.anc[1];
  return {ok:true,wsurf:wsurf,boxL:boxL,boxR:cfg.boxx+cfg.boxhw,boxY:cfg.y,
          dragD:+raw.dragD.toFixed(2),len:raw.len,
          rawE1:{x:+raw.e1.x.toFixed(2),y:+raw.e1.y.toFixed(2)},
          e0:{x:+S.e0.x.toFixed(2),y:+S.e0.y.toFixed(2)},
          e1:{x:+S.e1.x.toFixed(2),y:+S.e1.y.toFixed(2)},
          anc0:!!a0,anc1:!!a1,
          anc1IsBox:!!(a1&&a1.B===BOX),
          e1_outOfBox:+window.__outDist(BOX,S.e1.x,S.e1.y).toFixed(2),
          e1_insideBox:(typeof hostInsideInk==='function')?hostInsideInk(BOX,S.e1.x,S.e1.y):null,
          e0_outOfWall:+window.__outDist(WALL,S.e0.x,S.e0.y).toFixed(2),
          e0_insideWall:(typeof hostInsideInk==='function')?hostInsideInk(WALL,S.e0.x,S.e0.y):null};
}"""


def run(pg, label, cfg):
    r = pg.evaluate(SETUP, cfg)
    print("· %s" % label)
    if r.get("err"):
        print("    err:", r["err"]); return
    print("    墙右面 x=%.1f  箱左轮廓 x=%.1f  拖拽距离=%.2f ⇒ len=%s"
          % (r["wsurf"], r["boxL"], r["dragD"], r["len"]))
    print("    makeSpring 后 e1=%s  →  springTryAnchor 后 e1=%s"
          % (r["rawE1"], r["e1"]))
    print("    锚: anc0=%s anc1=%s(是箱子=%s) | e1 距箱轮廓 %s（在箱内=%s）"
          % (r["anc0"], r["anc1"], r["anc1IsBox"], r["e1_outOfBox"], r["e1_insideBox"]))
    print("    e0 距墙轮廓 %s（在墙内=%s）" % (r["e0_outOfWall"], r["e0_insideWall"]))


def main():
    base = dict(wallx=300, wallhw=3, y=576, boxx=445, boxhw=39)
    # 墙右面 303，箱左轮廓 406 ⇒ 间距 103 < 110（与截图里的 97.8 同量级）
    with Suite(html="index.html", viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        run(pg, "A 松手点=箱左轮廓（间距 103 ⇒ len 被抬到 110）",
            dict(base, releaseOff=0))
        run(pg, "B 松手点=箱左轮廓外 8px",
            dict(base, releaseOff=-8))
        run(pg, "C 松手点=箱左轮廓内 8px",
            dict(base, releaseOff=8))
        run(pg, "D 间距 130（>110，长度不被抬）",
            dict(base, boxx=475, releaseOff=0))
        run(pg, "E 间距 130，松手点在箱外 8px",
            dict(base, boxx=475, releaseOff=-8))


if __name__ == "__main__":
    main()
