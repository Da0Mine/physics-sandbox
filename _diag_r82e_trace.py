# -*- coding: utf-8 -*-
"""R82-C 追踪：环内球逐**子步**打印 —— 只打印，不改产品。

`_diag_r82c_dup.py` 已经把「同一子步 6~8 条重复接触」这条路堵死了（去重后条数=1），
但末态球心距 518 —— 球还是飞出去了。所以「重复冲量」不是 C1 的根因（或至少不是全部）。
本脚本换一种问法：**飞出去之前那几个子步里，球和环到底发生了什么？**

每个子步记录：
  · 球心距 pd / 球速 (vx,vy) / 球相对环心的**径向速度分量** vr（正=向外）
  · 本子步环解析接触的详情：part id、depth、normal·u（u = 环心→球单位向量，
      +1 ⇒ 法线朝外，被推的球会**朝里**；−1 ⇒ 法线朝里，球被推向**外**）
  · 环的 part 里有没有 AABB 跟球相交（区分「根本没进 broad-phase」和「进了但没接触」）

判读：如果某个子步的 depth 突然变大、或 vr 由负变正且幅值暴涨 ⇒ 就是它把球推出去的。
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
  // ⚠ 单位（产品源码 1301 行原话）：`Matter.Body.setVelocity` 的 velocity 单位是
  //   「px / 1 个 1/60 步」—— 传 px/s 必须 /60。初版这里直接传 600，实际是 36000px/s
  //   （实测每个 1/240 子步位移 150px，与 600·(1/240)·60 逐位吻合）⇒ C1/C2 测的根本不是
  //   「600px/s 的球」，而是一发炮弹。cfg.vx/cfg.vy 现在按 **px/s** 解释。
  Matter.Body.setVelocity(ball.mb,{x:(cfg.vx||0)/60,y:(cfg.vy||0)/60});
  Matter.Body.setAngularVelocity(ball.mb,0);
  Matter.Sleeping.set(ball.mb,false);
  refreshAllPairs();

  var bm=ball.mb, rm=ring.mb;
  // ---- C0 自证：夹具派生量必须等于由初态推导的期望值（哨兵 -1e9，且显式断言对象非空）----
  var self={};
  self.circleR=(typeof bm._circleR==='number')?bm._circleR:-1e9;
  self.p0=null;
  var part1=rm.parts[1]||null;
  self.ringOut=part1?(part1._ringOut||-1e9):-1e9;
  self.ringIn =part1?(part1._ringIn ||-1e9):-1e9;
  self.nParts=rm.parts.length;
  self.bmNull=(bm===null||bm===undefined);
  self.p0=Math.hypot(bm.position.x-cx,bm.position.y-cy);
  // 期望：球面与内壁刚好相切 ⇒ pd0 = ringIn − circleR
  self.wantP0=self.ringIn-self.circleR;
  self.partsHitAtStart=0;
  for(var q=1;q<rm.parts.length;q++){
    var pb=rm.parts[q].bounds, bb=bm.bounds;
    if(bb.max.x>=pb.min.x&&bb.min.x<=pb.max.x&&bb.max.y>=pb.min.y&&bb.min.y<=pb.max.y)self.partsHitAtStart++;
  }

  window.__t={rows:[],sub:0,nContact:0,nBroad:0};
  window.__colOrig=Matter.Collision.collides;
  var orig=window.__colOrig;
  window.__t.cur=[];
  Matter.Collision.collides=function(bA,bB,pairs){
    var c=orig(bA,bB,pairs);
    try{
      var rp=(bA&&bA._ringOut>0)?bA:((bB&&bB._ringOut>0)?bB:null);
      var cb=(bA&&bA._circleR>0)?bA:((bB&&bB._circleR>0)?bB:null);
      if(rp&&cb){
        window.__t.nBroad++;
        var rec={part:rp.id};
        if(c&&c.collided&&c._ringX){
          var ctr=(!rp.parent||rp.parent===rp)?rp:rp.parent;
          var dx=cb.position.x-ctr.position.x,dy=cb.position.y-ctr.position.y;
          var d=Math.hypot(dx,dy)||1e-12;
          rec.depth=Math.round(c.depth*1e4)/1e4;
          rec.nDotU=Math.round((c.normal.x*dx/d+c.normal.y*dy/d)*1e4)/1e4;
          rec.Ais=(c.bodyA===cb)?'ball':'ring';
        }else{
          rec.depth=null;rec.nDotU=null;rec.Ais=null;
        }
        window.__t.cur.push(rec);
      }
    }catch(e){window.__t.err=(window.__t.err||0)+1;}
    return c;
  };
  var upd=Matter.Engine.update;
  Matter.Engine.update=function(E,dt){
    window.__t.cur=[];
    var p0=Math.hypot(bm.position.x-cx,bm.position.y-cy);
    var v0={x:bm.velocity.x,y:bm.velocity.y};
    var r=upd(E,dt);
    var p1=Math.hypot(bm.position.x-cx,bm.position.y-cy);
    var v1={x:bm.velocity.x,y:bm.velocity.y};
    var ux=(bm.position.x-cx)/(p1||1e-12), uy=(bm.position.y-cy)/(p1||1e-12);
    var nr=window.__t.cur.filter(function(q){return q.depth!==null;});
    window.__t.sub++;
    window.__t.nContact+=nr.length;
    if(window.__t.rows.length<220||nr.length){
      window.__t.rows.push({s:window.__t.sub,
        p0:Math.round(p0*1e3)/1e3,p1:Math.round(p1*1e3)/1e3,
        v0x:Math.round(v0.x*10)/10,v0y:Math.round(v0.y*10)/10,
        v1x:Math.round(v1.x*10)/10,v1y:Math.round(v1.y*10)/10,
        vr0:Math.round((v0.x*ux+v0.y*uy)*10)/10,
        vr1:Math.round((v1.x*ux+v1.y*uy)*10)/10,
        nb:window.__t.cur.length,nc:nr.length,c:nr.slice(0,3)});
    }
    return r;
  };
  window.__g={ring:ring,ball:ball,cx:cx,cy:cy,IN:IN,OUT:OUT,rbCol:rbCol,rad:rad,self:self};
  return {rad:rad,IN:IN,OUT:OUT,rbCol:rbCol,nParts:rm.parts.length,self:self};
}"""

READ = r"""()=>{
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  var g=window.__g,b=g.ball.mb;
  return {sub:window.__t.sub,nContact:window.__t.nContact,nBroad:window.__t.nBroad,
          err:window.__t.err||0,rows:window.__t.rows,self:g.self,
          endD:Math.round(Math.hypot(b.position.x-g.cx,b.position.y-g.cy)*100)/100,
          endV:[Math.round(b.velocity.x*10)/10,Math.round(b.velocity.y*10)/10],
          IN:g.IN,OUT:g.OUT,rbCol:g.rbCol};
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    vx = float(sys.argv[2]) if len(sys.argv) > 2 else 600.0
    with Suite(html=html) as s:
        pg = s.page
        pg.goto(s.url); pg.wait_for_timeout(700)
        st = pg.evaluate(FIX, {"cx": 700, "cy": 360, "rad": 80.0, "rb": 20.0, "a0": 240,
                               "vx": vx, "vy": 0})
        print("\n" + "=" * 100)
        print("夹具: rad=%.3f IN=%.3f OUT=%.3f rbCol=%.3f parts=%d" %
              (st["rad"], st["IN"], st["OUT"], st["rbCol"], st["nParts"]))
        S = st["self"]
        print("C0 夹具自证: bmNull=%s _circleR=%s ringIn=%s ringOut=%s p0=%.4f 期望 p0=ringIn−circleR=%.4f"
              % (S["bmNull"], S["circleR"], S["ringIn"], S["ringOut"], S["p0"], S["wantP0"]))
        print("            球 AABB 与 %d 个 ring part 相交（broad-phase 入口数）" % S["partsHitAtStart"])
        ok = (not S["bmNull"] and S["circleR"] > -1e8 and S["ringIn"] > -1e8
              and abs(S["p0"] - S["wantP0"]) < 0.01 and S["partsHitAtStart"] > 0)
        print("            C0 判定:", "OK" if ok else "**FAIL**（夹具没建出来，下面的数字无意义）")
        print("=" * 100)
        pg.wait_for_timeout(2500)
        r = pg.evaluate(READ)
        print("子步 %d，环解析接触 %d 条，broad-phase 命中 %d，夹具异常 %d" %
              (r["sub"], r["nContact"], r["nBroad"], r["err"]))
        print("末态球心距 %.2f 末速 %s（内壁相切应为 %.3f）\n"
              % (r["endD"], r["endV"], r["IN"] - r["rbCol"]))
        hdr = ("子步", "pd前", "pd后", "vr前", "vr后", "vx后", "vy后", "盒", "触", "接触详情")
        print("%5s %9s %9s %8s %8s %9s %9s %6s %5s  %-28s" % hdr)
        for w in r["rows"]:
            cs = ""
            for c in w["c"]:
                cs += "[p%s d=%s n·u=%s %s]" % (c["part"], c["depth"], c["nDotU"], c["Ais"])
            print("%5d %9.3f %9.3f %8.1f %8.1f %9.1f %9.1f %6d %5d  %s"
                  % (w["s"], w["p0"], w["p1"], w["vr0"], w["vr1"], w["v1x"], w["v1y"],
                     w["nb"], w["nc"], cs))
        print("\nPAGEERRORS:", s.pageerrors[:3])


if __name__ == "__main__":
    main()
