# -*- coding: utf-8 -*-
"""R82-D 诊断：环解析分支的**去重到底是不是必要的**？—— 只打印，不改产品。

`_diag_r82c_dup.py` 已经量到：不去重时同一子步吐出 6~8 条几何完全相同的接触。
但「条数多」本身还不是罪证 —— 要证明它**真的毁掉了物理**，得看轨迹。

A/B（同一次会话、同一个夹具、只切 RING_DBG.off 这一个开关）：
  · dedup ON ：每子步每对（环, 圆）只留一条解析接触
  · dedup OFF：恢复「每个相交 part 各吐一条」的旧行为
量：最大穿透 depthMax、逐子步球心距极值 dmin/dmax、是否还在空腔内、接触条数。

顺带量一条**加固前提**（代码注释里那条「球心 x 逐位相同」的合取是否成立）：
  · 同一个子步内的多次调用，球心 x 是否**逐位相同**？（必须=1 个不同值）
  · 相邻子步之间，球心 x 是否**必然改变**？（运动中的球必须改变，否则加固退路不成立）
"""
import sys

from _harness import Suite

FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  var cx=cfg.cx,cy=cfg.cy,rad=cfg.rad;
  var o=shapeOutline('ring',cx-rad,cy-rad,cx+rad,cy+rad);
  var ring=mkBoundary(o.pts,{shape:'ring',rad:o.rad,closed:true});
  ring.fixed=true;Matter.Body.setStatic(ring.mb,true);
  var IN=rad-BND_INK,OUT=rad+BND_INK,rb=cfg.rb,rbCol=rb+BND_INK;
  var bp=[],k,a;
  for(k=0;k<40;k++){a=k/40*6.2832;bp.push([cx+Math.cos(a)*rb,cy+Math.sin(a)*rb]);}
  var ball=mkBoundary(bp,{shape:'circle',rad:rb,closed:true});
  var a0=(cfg.a0||240)*Math.PI/180;
  Matter.Body.setPosition(ball.mb,{x:cx+Math.cos(a0)*(IN-rbCol),y:cy+Math.sin(a0)*(IN-rbCol)},false);
  // px/s -> px/(1/60 步)（产品源码 1301 行：setVelocity 的单位是「px / 1 个 1/60 步」）
  Matter.Body.setVelocity(ball.mb,{x:(cfg.vx||0)/60,y:(cfg.vy||0)/60});
  Matter.Body.setAngularVelocity(ball.mb,0);
  Matter.Sleeping.set(ball.mb,false);
  refreshAllPairs();

  var bm=ball.mb;
  window.__s={depthMax:0,dmin:1e9,dmax:-1e9,sub:0,curX:[],
              xDistinctMax:0,xChangedSteps:0,xSameSteps:0,lastPassX:null};
  window.__colOrig=Matter.Collision.collides;
  var orig=window.__colOrig;
  Matter.Collision.collides=function(bA,bB,pairs){
    var c=orig(bA,bB,pairs);
    try{
      var S=window.__s;
      var rp=(bA&&bA._ringOut>0)?bA:((bB&&bB._ringOut>0)?bB:null);
      var cb=(bA&&bA._circleR>0)?bA:((bB&&bB._circleR>0)?bB:null);
      if(rp&&cb){S.curX.push(Math.round(cb.position.x*1e9)/1e9);}
      if(c&&c.collided&&c._ringX){
        if(c.depth>S.depthMax)S.depthMax=c.depth;
      }
    }catch(e){window.__s.err=(window.__s.err||0)+1;}
    return c;
  };
  var upd=Matter.Engine.update;
  Matter.Engine.update=function(E,dt){
    window.__s.curX=[];
    var r=upd(E,dt);
    var S=window.__s;
    var dd=Math.hypot(bm.position.x-cx,bm.position.y-cy);
    S.sub++; if(dd<S.dmin)S.dmin=dd; if(dd>S.dmax)S.dmax=dd;
    // 合取②的前提（两问）：① 一子步内球心 x 只应有一个值；
    //                        ② 相邻子步之间应改变（球在动 ⇒ 加固退路成立）
    var ux={};for(var i=0;i<S.curX.length;i++)ux[S.curX[i]]=1;
    var nk=Object.keys(ux).length;
    if(nk>S.xDistinctMax)S.xDistinctMax=nk;
    if(S.lastPassX!==null&&nk>0){
      if(nk===1&&S.curX[0]===S.lastPassX)S.xSameSteps++; else S.xChangedSteps++;
    }
    if(nk>0)S.lastPassX=S.curX[0];
    return r;
  };
  window.__g={ring:ring,ball:ball,cx:cx,cy:cy,IN:IN,OUT:OUT,rbCol:rbCol,rad:rad};
  return {IN:IN,OUT:OUT,rbCol:rbCol,nParts:ring.mb.parts.length};
}"""

READ = r"""()=>{
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  var S=window.__s,g=window.__g,b=g.ball.mb;
  var D=(typeof RING_DBG!=='undefined')?RING_DBG:{emit:-1,dedup:-1,tokWrapPass:-1};
  return {emit:D.emit,dedup:D.dedup,tokWrapPass:D.tokWrapPass,off:D.off,
          depthMax:S.depthMax,dmin:S.dmin,dmax:S.dmax,sub:S.sub,
          xDistinctMax:S.xDistinctMax,xChanged:S.xChangedSteps,xSame:S.xSameSteps,
          endD:Math.round(Math.hypot(b.position.x-g.cx,b.position.y-g.cy)*100)/100,
          IN:g.IN,OUT:g.OUT,rbCol:g.rbCol};
}"""


def arm(pg, url, off, vpx):
    pg.goto(url); pg.wait_for_timeout(700)
    if off:
        got = pg.evaluate("()=>(typeof RING_DBG!=='undefined')?RING_DBG.off=true:false")
        assert got is True, "负对照开关没设上"
    st = pg.evaluate(FIX, {"cx": 700, "cy": 360, "rad": 80.0, "rb": 20.0,
                           "a0": 240, "vx": vpx, "vy": 0})
    pg.wait_for_timeout(3000)
    r = pg.evaluate(READ)
    r["st"] = st
    return r


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    vpx = float(sys.argv[2]) if len(sys.argv) > 2 else 3000.0
    with Suite(html=html) as s:
        pg = s.page
        a = arm(pg, s.url, False, vpx)
        b = arm(pg, s.url, True, vpx)

        print("\n" + "=" * 104)
        print("环内球 v=%.0f px/s（夹具：rad=80 空腔 %.3f 球半径 %.3f 相切球心距 %.3f）"
              % (vpx, a["st"]["IN"], a["st"]["rbCol"], a["st"]["IN"] - a["st"]["rbCol"]))
        print("=" * 104)
        hdr = ("臂", "RING_DBG.off", "发射", "去重掉", "最大穿透", "球心距 min", "球心距 max",
               "仍在空腔", "末球心距")
        print("%-14s %-14s %8s %8s %10s %11s %11s %10s %10s" % hdr)
        tang = a["st"]["IN"] - a["st"]["rbCol"]
        for tag, r in (("dedup=ON", a), ("dedup=OFF", b)):
            inside = "是" if r["dmax"] <= tang + 3.0 else "**否**"
            print("%-14s %-14s %8d %8d %10.3f %11.3f %11.3f %10s %10.2f"
                  % (tag, str(r["off"]), r["emit"], r["dedup"], r["depthMax"],
                     r["dmin"], r["dmax"], inside, r["endD"]))
        print("\n加固前提（去重判据的第二条合取「球心 x 逐位相同」）：")
        print("  同一子步内球心 x 的不同取值个数 max = %d（必须 = 1，否则同子步的重复接触会被漏掉）"
              % a["xDistinctMax"])
        print("  相邻子步球心 x **相同**的步数 = %d，**改变**的步数 = %d"
              % (a["xSame"], a["xChanged"]))
        print("  ⇒ token 冻住时，%d/%d 的子步仍会照常出接触（优雅降级；只有球恰好静止才漏一拍）"
              % (a["xChanged"], a["xSame"] + a["xChanged"]))
        print("\n  token 推进器：tokWrapPass=%s（>0 表示在跑；dedup=OFF 时去重不执行但 token 照推）"
              % a["tokWrapPass"])
        print("  PAGEERRORS:", s.pageerrors[:3])


if __name__ == "__main__":
    main()
