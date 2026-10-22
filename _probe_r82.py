# -*- coding: utf-8 -*-
"""R82 验收：空心圆（圆环 wshape='ring'）。

用户需求（原话）：「参照一下这里面他是怎么实现圆在凹槽里无能量损失的，把圆改成空心的，
里面可以放东西进去，因为有时也需要圆形轨道」

本探针要证明的（分四组）：
  A 几何与构造：shapeOutline('ring') 给出中线圆（rad，CIRCLE_SIDES 点）；
    buildMatterBody 把它变成「一圈墨线」的复合体（CIRCLE_SIDES 根定向矩形），
    外壁 = rad+BND_INK、内壁 = rad−BND_INK（与渲染那条 BND_HH*1.55 描边逐位对齐），
    每个 part 带 _ringOut/_ringIn 标记（解析通道要用）。
  B UI 全链路（真鼠标）：点工具条「圆环」按钮 → 画布上拖 160×160 → 出来一个 ring 体。
  C 物理：环内球（600 / 3000 px/s）猛冲也关得住（**逐子步**球心距 max ≤ 空腔−球半径+容差）；
    环外球（900 / 3000 px/s）横向撞来被外壁挡住，**永不进入空腔**；方块能落在空腔内壁上。
    ⚠ C 组必须先过两道夹具关，否则那些不等式毫无意义：
      · 「记录器有效」：逐子步计数 > 300 且极值不是哨兵（1e9/-1e9）——
        球没建出来时 dmax=-1e9，`dmax<=lim` 会**假通过**；
      · 「单位自证」：`Matter.Body.setVelocity` 的单位是「px / 1 个 1/60 步」（产品源码 1301
        行原话），传 px/s 必须 /60。初版漏了这一步 ⇒「600px/s」实际 36000px/s，C1/C2 的
        FAIL 全是夹具单位错。自证量刻意取 Δx（重力只在 y 上做功 ⇒ 免疫重力污染）。
  D 解析通道（R79 那条「环 vs 圆」分支）：命中率 100%、法线偏径向 ≡0°、力臂 ≡0；
    并带**负对照**（RING_ANALYTIC=false 时命中率必须掉到 0），以及一条针对本支最容易犯的
    错（拿 part.position 当环心）的守卫：part 中心必须落在中线上。
    另两条守卫属于 R82 新增的**去重**机器：token 推进器必须真的装上并在跑（否则去重静默停用），
    且去重必须真的挡下过接触（`RING_DBG.dedup > 0`）—— 只证明 emit>0 是不够的。

用法： D:/python3.12.1/python.exe _probe_r82.py [index.html]
"""
import sys

from _harness import Suite

# ---- A 组：几何与构造（页内直调，无等待） ------------------------------------
A_GEOM = r"""()=>{
  var out={};
  var o=shapeOutline('ring',100,60,300,260);            // 200x200 -> rad=100
  out.shape=o.shape; out.rad=o.rad; out.nPts=o.pts.length; out.circleSides=CIRCLE_SIDES;
  var rr=o.pts.map(function(p){return Math.round(Math.hypot(p[0]-200,p[1]-160)*1e6)/1e6;});
  out.ptRmin=Math.min.apply(null,rr); out.ptRmax=Math.max.apply(null,rr);

  var B=mkBoundary(o.pts,{shape:'ring',rad:o.rad,closed:true});
  if(!B){out.err='no-body';return out;}
  out.closed=B.closed; out.wshape=B.wshape; out.label=nameBase(B);
  out.parts=B.mb.parts.length;
  var ro=(B.rad||0)+BND_INK, ri=(B.rad||0)-BND_INK;
  out.wantOut=ro; out.wantIn=ri;
  // part 标记
  var nMark=0,radii=[],all=[];
  for(var i=1;i<B.mb.parts.length;i++){
    var P=B.mb.parts[i];
    if(P._ringOut===ro&&P._ringIn===ri)nMark++;
    radii.push(Math.hypot(P.position.x-B.mb.position.x,P.position.y-B.mb.position.y));
    for(var k=0;k<P.vertices.length;k++)all.push(P.vertices[k]);
  }
  out.nMark=nMark;
  out.partRmin=Math.min.apply(null,radii); out.partRmax=Math.max.apply(null,radii);
  // 每根矩形在**径向**上的覆盖：把顶点投影到「环心 -> 该 part 中心」的单位向量上。
  // 这才是真正要断言的东西 —— 它必须恰好是 [rad−BND_INK, rad+BND_INK]（= 那条描边的墨带）。
  // （直接看顶点到环心的距离是不行的：矩形的**角点**比面多探出 √(hw²+…) 一点。）
  var fMin=1e9,fMax=-1e9;
  for(var q=1;q<B.mb.parts.length;q++){
    var P2=B.mb.parts[q];
    var vx=P2.position.x-B.mb.position.x, vy=P2.position.y-B.mb.position.y;
    var vl=Math.hypot(vx,vy)||1e-12; vx/=vl; vy/=vl;
    for(var k2=0;k2<P2.vertices.length;k2++){
      var t=(P2.vertices[k2].x-B.mb.position.x)*vx+(P2.vertices[k2].y-B.mb.position.y)*vy;
      if(t<fMin)fMin=t; if(t>fMax)fMax=t;
    }
  }
  out.faceMin=fMin; out.faceMax=fMax;
  out.bndM=B.bndM; out.expectCirc=2*Math.PI*o.rad;
  out.mass=B.mb.mass; out.inertia=B.mb.inertia;
  out.compPos=[B.mb.position.x,B.mb.position.y]; out.Bxy=[B.x,B.y];
  return out;
}"""

# ---- B 组：真鼠标全链路 ------------------------------------------------------
B_PICK = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  var btn=document.querySelector('#tsub [data-shape="ring"]');
  return {exists:!!btn, title:btn?btn.getAttribute('title'):null};
}"""

B_READ = r"""()=>{
  var r=null;
  for(var i=0;i<bodies.length;i++)if(bodies[i].kind==='W')r=bodies[i];
  if(!r)return {nW:0};
  var nW=0;for(var j=0;j<bodies.length;j++)if(bodies[j].kind==='W')nW++;
  return {nW:nW, wshape:r.wshape, rad:r.rad, label:nameBase(r),
          closed:r.closed, parts:(r.mb&&r.mb.parts)?r.mb.parts.length:0,
          pos:[Math.round(r.x),Math.round(r.y)]};
}"""

# ---- C/D 组：物理 + 解析通道（自由运行 + rAF 采样） ---------------------------
FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  // ⚠ 单位归一（**产品源码第 1301 行的原话**）：
  //   `Matter.Body.setVelocity` 的 velocity 单位是「px / 1 个 1/60 步」，传 px/s 必须 /60。
  //   本探针初版漏了这一步 ⇒ C1 的「600px/s」实际是 36000px/s、C2 的「900px/s」实际是
  //   54000px/s（逐子步实测位移 150px，与 600·(1/240)·60 逐位吻合；3000px/s 那组是 750px）。
  //   4.65px 厚的环壁在炮弹面前当然像纸 ⇒ C1/C2 的 FAIL 是**夹具单位错**，不是产品缺陷。
  //   现在 cfg.vx/vy 统一按 **px/s** 解释，只在这里换算一次，下面各行不再动。
  cfg.vx=(cfg.vx||0)/60; cfg.vy=(cfg.vy||0)/60;
  if(window.__rec)window.__rec.on=false;
  window.__g=null;window.__rec=null;window.__arm=null;

  var cx=cfg.cx, cy=cfg.cy, rad=cfg.rad;
  var o=shapeOutline('ring',cx-rad,cy-rad,cx+rad,cy+rad);
  if(o.shape!=='ring')return {err:'not-ring'};
  var ring=mkBoundary(o.pts,{shape:'ring',rad:o.rad,closed:true});
  if(!ring)return {err:'no-ring'};
  ring.fixed=true;Matter.Body.setStatic(ring.mb,true);

  var IN=rad-BND_INK, OUT=rad+BND_INK, rb=cfg.rb, rbCol=rb+BND_INK;
  var ball=null,blk=null;
  if(cfg.mode==='inside'||cfg.mode==='tunnel'){
    var bp=[],k,a;
    for(k=0;k<40;k++){a=k/40*6.2832;bp.push([cx+Math.cos(a)*rb,cy+Math.sin(a)*rb]);}
    ball=mkBoundary(bp,{shape:'circle',rad:rb,closed:true});
    if(!ball)return {err:'no-ball'};
    var a0=(cfg.a0||240)*Math.PI/180, dist=IN-rbCol;
    Matter.Body.setPosition(ball.mb,{x:cx+Math.cos(a0)*dist,y:cy+Math.sin(a0)*dist},false);
    Matter.Body.setVelocity(ball.mb,{x:cfg.vx||0,y:cfg.vy||0});
    Matter.Body.setAngularVelocity(ball.mb,0);
    Matter.Sleeping.set(ball.mb,false);
  }else if(cfg.mode==='outside'){
    var bp2=[],k2,a2;
    for(k2=0;k2<40;k2++){a2=k2/40*6.2832;bp2.push([cx+Math.cos(a2)*rb,cy+Math.sin(a2)*rb]);}
    ball=mkBoundary(bp2,{shape:'circle',rad:rb,closed:true});
    if(!ball)return {err:'no-ball'};
    var x0=cx-(OUT+rbCol+60);
    Matter.Body.setPosition(ball.mb,{x:x0,y:cy},false);
    Matter.Body.setVelocity(ball.mb,{x:cfg.vx||900,y:0});
    Matter.Body.setAngularVelocity(ball.mb,0);
    Matter.Sleeping.set(ball.mb,false);
  }else if(cfg.mode==='block'){
    var hb=cfg.blkH||16, bx2=cx, by2=cy+(IN-(hb+BND_INK));
    blk=mkBoundary([[bx2-hb,by2-hb],[bx2+hb,by2-hb],[bx2+hb,by2+hb],[bx2-hb,by2+hb]],
                   {shape:'poly',closed:true});
    if(!blk)return {err:'no-blk'};
    Matter.Body.setVelocity(blk.mb,{x:0,y:0});
    Matter.Sleeping.set(blk.mb,false);
  }
  refreshAllPairs();

  // ---- 解析通道计数 + 几何量测 ----
  window.__arm={n:0,ana:0,sat:0,ringX:0,devMax:0,levMax:0,levSum:0,depthMax:0,partOffMax:0};
  window.__colOrig=Matter.Collision.collides;
  var orig=window.__colOrig;
  Matter.Collision.collides=function(bA,bB,pairs){
    var c=orig(bA,bB,pairs);
    try{
      if(c&&c.collided){
        var rp=[bA,bB].filter(function(x){return x&&x._ringOut>0;})[0];
        var cb=[bA,bB].filter(function(x){return x&&x._circleR>0;})[0];
        if(rp&&cb){
          var A=window.__arm;A.n++;
          if(c._ringX)A.ringX++;else if(c._circleX)A.ana++;else A.sat++;
          var ctr=(!rp.parent||rp.parent===rp)?rp:rp.parent;
          // 「拿 part.position 当环心」守卫：part 必须在中线上（距 root 质心 ≈ (radIn+radOut)/2）
          var off=Math.hypot(rp.position.x-ctr.position.x,rp.position.y-ctr.position.y);
          if(Math.abs(off-(rad))>0.4&&off>A.partOffMax)A.partOffMax=off;
          var dx=cb.position.x-ctr.position.x, dy=cb.position.y-ctr.position.y;
          var d=Math.hypot(dx,dy)||1e-12;
          var ux=dx/d,uy=dy/d,nv=c.normal;
          var dev=Math.acos(Math.min(1,Math.abs(nv.x*ux+nv.y*uy)))*180/Math.PI;
          if(dev>A.devMax)A.devMax=dev;
          if(c.depth>A.depthMax)A.depthMax=c.depth;
          for(var si=0;si<2;si++){
            var sp=c.supports&&c.supports[si];if(!sp)continue;
            var rx=sp.x-cb.position.x, ry=sp.y-cb.position.y;
            A.levSum+=Math.abs(rx*nv.y-ry*nv.x);
            var lv=Math.abs(rx*nv.y-ry*nv.x);
            if(lv>A.levMax)A.levMax=lv;
          }
        }
      }
    }catch(e){window.__arm.err=(window.__arm.err||0)+1;}
    return c;
  };

  window.__g={ring:ring,ball:ball,blk:blk,cx:cx,cy:cy,IN:IN,OUT:OUT,rb:rb,rbCol:rbCol};
  window.__rec={on:true,d:[],bmin:1e9,bmax:-1e9,n:0,
                dmin:1e9,dmax:-1e9,sub:0,          // 逐**子步**精确极值（哨兵：1e9 / -1e9）
                calN:0,calDx:0,calOn:true};        // 单位自证：**连续无接触**子步的 Δx 累计
  // ① 为什么极值要**逐子步**记，而不是用 rAF 采样：
  //    本项目的故障模式是**单个子步穿壁**（0.2ms 量级），60Hz 采样一轮要看 4 个子步，
  //    穿壁那一下可以整帧落在两次采样之间 —— R75 的奈奎斯特教训在这里同样成立。
  // ② 为什么单位自证量 **Δx** 而不是 |Δp|：重力只在 y 方向做功，Δx 天然免疫重力污染。
  // ③ 哨兵写成 1e9/-1e9 就必须**显式断言记录器真的跑过**（sub 计数 + 极值非哨兵），
  //    否则「球压根没建出来」会让 `dmax <= lim` 这个不等式**假通过**（-1e9 ≤ 任何数）。
  (function(){
    var mbf=window.__g.ball?window.__g.ball.mb:(window.__g.blk?window.__g.blk.mb:null);
    if(!mbf)return;
    var upd=Matter.Engine.update;
    Matter.Engine.update=function(E,dt){
      var n0=(window.__arm&&window.__arm.n)||0;
      var x0=mbf.position.x;
      var rr=upd(E,dt);
      var R=window.__rec;
      if(!R||!R.on)return rr;
      var dd=Math.hypot(mbf.position.x-cx,mbf.position.y-cy);
      R.sub++;
      if(dd<R.dmin)R.dmin=dd;
      if(dd>R.dmax)R.dmax=dd;
      // 单位自证**只累计「连续无接触」的前导子步**：
      //   高速度下球 4~5 个子步就撞上环壁了（3000px/s ⇒ 12.5px/子步，空腔半弦 55.35px），
      //   撞击那一子步的 Δx 被法向冲量改掉，混进来会把自证值压低
      //   —— 实测就是这个坑：3000px/s 量成 2665/2148，而 600px/s 量得毫厘不差。
      //   做法：一旦某子步环-圆接触计数增长，就停止累计（不再重启），最多累计 6 个。
      var n1=(window.__arm&&window.__arm.n)||0;
      if(R.calOn&&R.calN<6&&n1===n0){R.calN++;R.calDx+=(mbf.position.x-x0);}
      else R.calOn=false;
      return rr;
    };
  })();
  (function loop(){
    var R=window.__rec;if(!R||!R.on)return;
    var mb=window.__g.ball?window.__g.ball.mb:(window.__g.blk?window.__g.blk.mb:null);
    if(mb){
      var dd=Math.hypot(mb.position.x-cx,mb.position.y-cy);
      R.d.push(Math.round(dd*1000)/1000);
      if(dd<R.bmin)R.bmin=dd; if(dd>R.bmax)R.bmax=dd;
    }
    R.n++;requestAnimationFrame(loop);
  })();
  return {mode:cfg.mode,rad:rad,IN:IN,OUT:OUT,rb:rb,rbCol:rbCol,
          ringParts:ring.mb.parts.length,ballStart:ball?[Math.round(ball.mb.position.x),Math.round(ball.mb.position.y)]:null,
          blkStart:blk?[Math.round(blk.mb.position.x),Math.round(blk.mb.position.y)]:null};
}"""

FIX_READ = r"""()=>{window.__rec.on=false;
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  var g=window.__g,mb=g.ball?g.ball.mb:(g.blk?g.blk.mb:null);
  return {n:window.__rec.n,d:window.__rec.d,bmin:window.__rec.bmin,bmax:window.__rec.bmax,
          sub:window.__rec.sub,dmin:window.__rec.dmin,dmax:window.__rec.dmax,
          calN:window.__rec.calN,calDx:window.__rec.calDx,
          arm:window.__arm,
          end:mb?[Math.round(mb.position.x*10)/10,Math.round(mb.position.y*10)/10]:null};}"""


# ---- G 组：真鼠标把方块拖进空腔 --------------------------------------------------
# 产品端 BND_INK = BND_HH*1.55/2 = 3.0*1.55/2；这里硬写一份只为算判据，
# 页内实测值（A6 的 faceMin/faceMax）会在 A 组逐位校核这个常数，所以不算「抄产品码」。
BND_INK_V = 3.0 * 1.55 / 2.0

G_FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  var cx=cfg.cx,cy=cfg.cy,rad=cfg.rad;
  var o=shapeOutline('ring',cx-rad,cy-rad,cx+rad,cy+rad);
  var ring=mkBoundary(o.pts,{shape:'ring',rad:o.rad,closed:true});
  if(!ring)return {err:'no-ring'};
  ring.fixed=true;Matter.Body.setStatic(ring.mb,true);
  var IN=rad-BND_INK, hb=cfg.hb||14;
  var bx=cx-(rad+140), by=cy;                       // 方块起点：环外左侧
  var blk=mkBoundary([[bx-hb,by-hb],[bx+hb,by-hb],[bx+hb,by+hb],[bx-hb,by+hb]],
                     {shape:'poly',closed:true});
  if(!blk)return {err:'no-blk'};
  Matter.Body.setVelocity(blk.mb,{x:0,y:0});
  Matter.Sleeping.set(blk.mb,false);
  refreshAllPairs();
  // 拖拽期追踪最深球心距（证明「拖拽无视阻碍、确实穿过壁」）
  window.__pen=0;
  var upd=Matter.Engine.update;
  Matter.Engine.update=function(E,dt){
    var r=upd(E,dt);
    var mx=blk.mb.position.x-cx, my=blk.mb.position.y-cy;
    var d=Math.hypot(mx,my);
    if(window.__pen===0||d<window.__pen)window.__pen=d;
    return r;
  };
  window.__g={ring:ring,blk:blk,cx:cx,cy:cy,IN:IN,hb:hb};
  return {cx:cx,cy:cy,IN:IN,hb:hb,
          blk:[Math.round(blk.mb.position.x),Math.round(blk.mb.position.y)]};
}"""

G_READ = r"""()=>{var g=window.__g,b=g.blk.mb;
  return {d:Math.round(Math.hypot(b.position.x-g.cx,b.position.y-g.cy)*100)/100,
          pos:[Math.round(b.position.x*10)/10,Math.round(b.position.y*10)/10],
          pen:Math.round(window.__pen*100)/100,IN:g.IN,hb:g.hb};}"""


def sec(t):
    print("\n" + "=" * 78)
    print(t)
    print("=" * 78)


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html) as s:
        pg = s.page

        # ---------------- A ----------------
        sec("A  几何与构造")
        pg.goto(s.url); pg.wait_for_timeout(700)
        a = pg.evaluate(A_GEOM)
        if "err" in a:
            s.chk("A0 建体成功", False, str(a))
        else:
            s.chk("A1 shapeOutline('ring') 是 ring 形状", a["shape"] == "ring",
                  "shape=%s（旧基线会退化成 'poly'）" % a["shape"])
            s.chk("A2 中线圆：rad=100，且弦中点落在半径 rad 的圆上（外接多边形）",
                  abs(a["rad"] - 100) < 1e-9
                  and abs(a["partRmin"] - 100) < 0.01 and abs(a["partRmax"] - 100) < 0.01,
                  "rad=%.3f part 中心半径 %.4f~%.4f" % (a["rad"], a["partRmin"], a["partRmax"]))
            s.chk("A3 点数 = CIRCLE_SIDES, closed, wshape='ring'",
                  a["nPts"] == a["circleSides"] and a["closed"] and a["wshape"] == "ring",
                  "nPts=%d/%d closed=%s wshape=%s" % (a["nPts"], a["circleSides"],
                                                      a["closed"], a["wshape"]))
            s.chk("A4 复合体 = 1 根 + CIRCLE_SIDES 个 part", a["parts"] == a["circleSides"] + 1,
                  "parts=%d（含 root）" % a["parts"])
            s.chk("A5 每个 part 都带 _ringOut/_ringIn", a["nMark"] == a["circleSides"],
                  "nMark=%d / %d" % (a["nMark"], a["circleSides"]))
            s.chk("A6 每根矩形的**径向覆盖** = [rad−BND_INK, rad+BND_INK]（= 渲染墨带）",
                  abs(a["faceMin"] - a["wantIn"]) < 0.002 and abs(a["faceMax"] - a["wantOut"]) < 0.002,
                  "实测 [%.4f, %.4f] 期望 [%.4f, %.4f]（差 %.4f / %.4f）"
                  % (a["faceMin"], a["faceMax"], a["wantIn"], a["wantOut"],
                     a["faceMin"] - a["wantIn"], a["faceMax"] - a["wantOut"]))
            s.chk("A7 part 中心都在中线上（'拿 part 当环心'那个 bug 的守卫）",
                  abs(a["partRmin"] - a["rad"]) < 0.01 and abs(a["partRmax"] - a["rad"]) < 0.01,
                  "part 半径 %.4f~%.4f（中线 %.3f）"
                  % (a["partRmin"], a["partRmax"], a["rad"]))
            s.chk("A8 质量/惯量 > 0（不是退化体）", a["mass"] > 0 and a["inertia"] > 0,
                  "mass=%.2f inertia=%.1f" % (a["mass"], a["inertia"]))
            s.chk("A9 质心 = 环心（对称环）",
                  abs(a["compPos"][0] - a["Bxy"][0]) < 0.01
                  and abs(a["compPos"][1] - a["Bxy"][1]) < 0.01,
                  "mb.pos=%s B=(%s,%s)" % (a["compPos"], a["Bxy"][0], a["Bxy"][1]))
            # R102（用户规格）：圆环改叫「圆轨」—— 内部键 wshape='ring' 不动，只改显示名/默认固定。
        s.chk("A10 名称标签 = '圆轨'（R102 改名，旧口径'圆环'）",
              a["label"] == "圆轨", "label=%s" % a["label"])

        # ---------------- B ----------------
        sec("B  UI 全链路（真鼠标：点工具按钮 + 画布拖拽）")
        pg.goto(s.url); pg.wait_for_timeout(700)
        b0 = pg.evaluate(B_PICK)
        s.chk("B1 工具条里有「圆轨」按钮（R102 改名）", b0["exists"] and b0["title"] and "圆轨" in b0["title"],
              "exists=%s title=%s" % (b0["exists"], b0["title"]))
        if b0["exists"]:
            # 真实用户路径：先点左上角工具开关展开工具行，再点「预设物体」行进形状模式，
            # 最后点圆环 chip。
            pg.click('#ttoggle')
            pg.wait_for_timeout(150)
            pg.click('#trow [data-tool="shape"]')
            pg.wait_for_timeout(200)
            pg.click('#tsub [data-shape="ring"]')
            pg.wait_for_timeout(200)
            st = pg.evaluate("()=>({shape:TOOL.shape,mode:TOOL.mode,"
                             "act:!!document.querySelector('#tsub [data-shape=\\'ring\\']').classList.contains('act')})")
            s.chk("B2 点击后 TOOL.shape='ring' 且按钮高亮",
                  st["shape"] == "ring" and st["mode"] == "shape" and st["act"], str(st))
            # 真鼠标在画布上拖 160x160
            pg.mouse.move(600, 300); pg.mouse.down()
            pg.mouse.move(680, 380, steps=6); pg.wait_for_timeout(30)
            pg.mouse.move(760, 460, steps=6); pg.wait_for_timeout(40); pg.mouse.up()
            pg.wait_for_timeout(900)
            br = pg.evaluate(B_READ)
            s.chk("B3 画布上出现了 W 体（自动落到地面）", br.get("nW", 0) >= 1, str(br))
            if br.get("nW", 0) >= 1:
                s.chk("B4 那个 W 体就是环（wshape='ring'，名字='圆轨'，R102 改名）",
                      br["wshape"] == "ring" and br["label"] == "圆轨",
                      "wshape=%s label=%s" % (br["wshape"], br["label"]))
                s.chk("B5 拖 160x160 ⇒ rad≈80、part=CIRCLE_SIDES+1",
                      abs(br["rad"] - 80) < 1.0 and br["parts"] == 49,
                      "rad=%.2f parts=%d" % (br["rad"], br["parts"]))

        # ---------------- C ----------------
        sec("C  物理：关得住 / 挡得住 / 放得进（自由运行 3s，逐**子步**精确极值 + 单位自证）")
        # 每条臂的第三个元素 = 设定的**物理**速度（px/s），用来做夹具单位自证；None = 不适用。
        arms = [("inside600", dict(mode="inside", a0=240, vx=600, vy=0), 600.0),
                ("inside3000", dict(mode="inside", a0=240, vx=3000, vy=0), 3000.0),
                ("outside900", dict(mode="outside", vx=900), 900.0),
                ("outside3000", dict(mode="outside", vx=3000), 3000.0),
                ("block", dict(mode="block", blkH=16), None)]
        for tag, extra, want_v in arms:
            pg.goto(s.url); pg.wait_for_timeout(700)
            cfg = {"cx": 700, "cy": 360, "rad": 80.0, "rb": 20.0}
            cfg.update(extra)
            st = pg.evaluate(FIX, cfg)
            if "err" in st:
                s.chk("C[%s] 建夹具" % tag, False, str(st))
                continue
            pg.wait_for_timeout(3000)
            r = pg.evaluate(FIX_READ)
            IN, OUT, rbCol = st["IN"], st["OUT"], st["rbCol"]
            # ---- 记录器有效性（先过这一关，后面的不等式才有意义）----
            s.chk("C[%s] 记录器有效（逐子步 > 300 且极值非哨兵）" % tag,
                  r["sub"] > 300 and r["dmax"] > 0 and r["dmin"] < 1e8,
                  "sub=%d dmin=%.3f dmax=%.3f（哨兵应为 1e9/-1e9）"
                  % (r["sub"], r["dmin"], r["dmax"]))
            # ---- 单位自证：前 6 个自由子步的 Δx ⇒ 实际速度（px/s）----
            if want_v is not None:
                calN = r.get("calN", 0)
                cal = (r["calDx"] / calN * 240.0) if calN else -1e9
                s.chk("C[%s] 单位自证：实测 %.0f px/s ≈ 设定 %.0f px/s（±8%%）"
                      % (tag, cal, want_v),
                      calN >= 3 and abs(cal - want_v) / want_v < 0.08,
                      "连续无接触子步 calN=%d Δx合计=%.4f ⇒ %.1f px/s（漏 /60 时这里会是 60 倍）"
                      % (calN, r["calDx"], cal))
            if tag.startswith("inside"):
                lim = IN - rbCol + 3.0
                s.chk("C[%s] 环内球关得住：逐子步球心距 max ≤ %.2f（空腔−球半径+3）" % (tag, lim),
                      r["dmax"] <= lim,
                      "d 范围 %.2f~%.2f（相切 %.3f）末位置 %s"
                      % (r["dmin"], r["dmax"], IN - rbCol, r["end"]))
            elif tag.startswith("outside"):
                s.chk("C[%s] 环外球被外壁挡住：逐子步球心距 min ≥ 外半径 %.2f" % (tag, OUT - 0.5),
                      r["dmin"] >= OUT - 0.5,
                      "d 范围 %.2f~%.2f（外半径 %.2f；穿墙会掉到 <%.0f）末位置 %s"
                      % (r["dmin"], r["dmax"], OUT, OUT, r["end"]))
                s.chk("C[%s] 球确实走到了外壁（不是半路停下）" % tag,
                      r["dmin"] <= OUT + rbCol + 6.0,
                      "min d=%.2f 期望 ≈%.2f" % (r["dmin"], OUT + rbCol))
            else:
                s.chk("C[%s] 方块落在空腔内壁上：方块中心距 ≤ 空腔半径" % tag,
                      r["dmax"] <= IN + 0.5,
                      "d 范围 %.2f~%.2f 空腔 %.2f | 末位置 %s"
                      % (r["dmin"], r["dmax"], IN, r["end"]))
            A = r["arm"]
            print("     接触 %d（环解析 %d / 圆解析 %d / SAT %d）法线偏径向 max=%.4f° 力臂 max=%.2e depth max=%.2f"
                  % (A["n"], A["ringX"], A["ana"], A["sat"], A["devMax"], A["levMax"], A["depthMax"]))

        # ---------------- D ----------------
        sec("D  解析通道：命中率 / 径向法线 / 零力臂 + 负对照")
        pg.goto(s.url); pg.wait_for_timeout(700)
        cfg = {"cx": 700, "cy": 360, "rad": 80.0, "rb": 20.0, "mode": "inside",
               "a0": 240, "vx": 0, "vy": 0}
        st = pg.evaluate(FIX, cfg)
        if "err" in st:
            s.chk("D0 建夹具", False, str(st))
        else:
            pg.wait_for_timeout(3000)
            r = pg.evaluate(FIX_READ)
            A = r["arm"]
            s.chk("D1 解析通道确实在跑（环解析命中 > 100 次）", A["ringX"] > 100,
                  "环解析 %d / 总接触 %d" % (A["ringX"], A["n"]))
            s.chk("D2 环-圆接触 100% 走解析（SAT 命中=0）",
                  A["n"] > 0 and A["sat"] == 0 and A["ringX"] == A["n"],
                  "ringX=%d sat=%d n=%d" % (A["ringX"], A["sat"], A["n"]))
            s.chk("D3 法线 = 真径向（偏离 max < 0.001°）", A["devMax"] < 1e-3,
                  "devMax=%.6f°（多边形路径实测 8.086°）" % A["devMax"])
            s.chk("D4 接触力臂 ≡ 0（max < 1e-6 px）", A["levMax"] < 1e-6,
                  "levMax=%.3e 均值=%.3e" % (A["levMax"], A["levSum"] / max(1, A["n"] * 2)))
            # D5 的旧写法（我改错过一次，留作教训）：曾写成
            #   `dmin >= 相切 − 3 && dmax <= 相切 + 3`
            # —— 那是「球必须一直贴着内壁滚」的断言，可空腔是**空的**，球当然可以在里面自由
            #   飞（实测 vx=0 摆动臂球心距一路到 27.69）。把自由飞行判成故障 = 判据写错，不是产品错。
            # 正确的不穿墙判据分两层：
            #   D5  **位置**层：球心始终在空腔内（球心距 ≤ 空腔−球半径+容差）；
            #   D5b **几何**层：解析通道报出的最大穿透 depth < 球半径 − 壁半厚 = rrr − (OUT−IN)/2
            #       = 22.325 − 2.325 = 20.0px。这是「球心从未越过壁中线」的充要刻度，
            #       ⇒ 直接由**接触几何**证明不可能穿墙，不依赖任何位置采样。
            #       对照：本项目真出现过的 bug（拿 part.position 当环心）会给 depth=67.9px。
            dep_lim = st["rbCol"] - (st["OUT"] - st["IN"]) / 2.0
            s.chk("D5 球心始终在空腔内（逐子步球心距 ≤ 空腔−球半径+3）",
                  r["dmax"] <= st["IN"] - st["rbCol"] + 3.0,
                  "d 范围 %.2f~%.2f（相切 %.3f；空腔 %.3f）"
                  % (r["dmin"], r["dmax"], st["IN"] - st["rbCol"], st["IN"]))
            s.chk("D5b 解析通道最大穿透 depth < %.2f（= 球半径−壁半厚 ⇒ 球心从未越过壁中线）"
                  % dep_lim,
                  A["depthMax"] < dep_lim,
                  "depthMax=%.3f（拿 part.position 当环心那个 bug 会给 67.9）" % A["depthMax"])

            # ---- R82 去重机器：两道守卫（都必须在**同一次会话里真的跑过**才算数）----
            # 只断言「解析接触 > 0」是不够的：去重若被静默停用（token 推进器没装上），
            # 一个子步会照旧吐出 6~8 条重复接触，而 D1 的 ringX>100 依然成立。
            dbg = pg.evaluate("()=>({d:(typeof RING_DBG!=='undefined')?RING_DBG:{},"
                              "wrap:!!(Matter.Engine&&Matter.Engine._ringTokWrap)})")
            D = dbg["d"]
            s.chk("D8 去重的 token 推进器已装上且真的在跑（Engine.update 包装 + tok 计数）",
                  dbg["wrap"] and D.get("wrap") and D.get("tokWrapPass", 0) > 300,
                  "wrap=%s DBG.wrap=%s tokWrapPass=%s tok=%s（>300 才说明每子步都推进过）"
                  % (dbg["wrap"], D.get("wrap"), D.get("tokWrapPass"), D.get("tok")))
            s.chk("D9 去重真的挡下过接触（RING_DBG.dedup > 0，不是形同虚设）",
                  D.get("dedup", 0) > 0 and D.get("emit", 0) > 0,
                  "emit=%s dedup=%s（球静止时每子步同时压住 3~6 根 part ⇒ dedup 必然 > 0）"
                  % (D.get("emit"), D.get("dedup")))

            # 负对照：同夹具、同会话、只把 RING_ANALYTIC 关掉
            pg.goto(s.url); pg.wait_for_timeout(700)
            pg.evaluate("()=>{RING_ANALYTIC=false;}")
            pg.evaluate(FIX, cfg)
            pg.wait_for_timeout(3000)
            r2 = pg.evaluate(FIX_READ)
            A2 = r2["arm"]
            s.chk("D6 负对照 RING_ANALYTIC=false ⇒ 环解析命中 = 0（开关真的在起作用）",
                  A2["ringX"] == 0 and A2["n"] > 0,
                  "ringX=%d（关掉后应 0）总接触 %d，法线偏径向 %.3f°"
                  % (A2["ringX"], A2["n"], A2["devMax"]))
            s.chk("D7 负对照下球仍被关在环内（关掉解析不破坏功能）",
                  r2["bmax"] <= st["IN"] - st["rbCol"] + 3.0,
                  "max d=%.2f" % r2["bmax"])

        # ---------------- F ----------------
        sec("F  去重机器的 A/B（同会话同夹具，只切 RING_DBG.off —— 负对照/证伪记录）")
        # 这一组把「去重到底买到了什么」钉死。留在这里是因为它同时是**一条被证伪假设的墓碑**：
        # 曾经以为重复接触会把球推穿薄壁，A/B 实测否掉了 —— 关掉去重后穿透量逐位不变。
        # 若哪天有人（包括未来的我）想「顺手删掉这段没用的去重」，F1 会用 5.9 倍的数字拦住他。
        fcfg = {"cx": 700, "cy": 360, "rad": 80.0, "rb": 20.0, "mode": "inside",
                "a0": 240, "vx": 3000, "vy": 0}
        F = {}
        for tag, off in (("ON", False), ("OFF", True)):
            pg.goto(s.url); pg.wait_for_timeout(700)
            if off:
                pg.evaluate("()=>{RING_DBG.off=true;}")
            stf = pg.evaluate(FIX, fcfg)
            pg.wait_for_timeout(3000)
            rf = pg.evaluate(FIX_READ)
            F[tag] = {"n": rf["arm"]["n"], "depthMax": rf["arm"]["depthMax"],
                      "dmax": rf["dmax"], "dmin": rf["dmin"], "sub": rf["sub"],
                      "tang": stf["IN"] - stf["rbCol"]}
            print("     dedup=%-3s 接触 %5d 条  depthMax=%.3f  球心距 %.3f~%.3f  子步 %d"
                  % (tag, F[tag]["n"], F[tag]["depthMax"], F[tag]["dmin"],
                     F[tag]["dmax"], F[tag]["sub"]))
        s.chk("F0 两臂记录器都有效（子步 > 300）",
              F["ON"]["sub"] > 300 and F["OFF"]["sub"] > 300,
              "ON sub=%d OFF sub=%d" % (F["ON"]["sub"], F["OFF"]["sub"]))
        s.chk("F1 去重真的在省求解量：关掉后接触条数 ≥ 3× 开着时",
              F["ON"]["n"] > 0 and F["OFF"]["n"] >= 3 * F["ON"]["n"],
              "ON=%d → OFF=%d（%.1f×）" % (F["ON"]["n"], F["OFF"]["n"],
                                          F["OFF"]["n"] / max(1, F["ON"]["n"])))
        s.chk("F2 【证伪记录】去重**不是**防穿墙机制：关掉去重，最大穿透与球心距极值都不变，"
              "球仍在空腔内",
              abs(F["OFF"]["depthMax"] - F["ON"]["depthMax"]) < 0.01
              and abs(F["OFF"]["dmax"] - F["ON"]["dmax"]) < 0.05
              and F["OFF"]["dmax"] <= F["OFF"]["tang"] + 3.0,
              "depthMax %.3f→%.3f  dmax %.3f→%.3f（相切 %.3f）⇒ 当初 C1/C2 的穿墙是"
              "夹具单位错，不是重复冲量" % (F["ON"]["depthMax"], F["OFF"]["depthMax"],
                                          F["ON"]["dmax"], F["OFF"]["dmax"], F["OFF"]["tang"]))

        # ---------------- G ----------------
        sec("G  真鼠标把方块**拖进**空腔（用户的原始需求：「里面可以放东西进去」）")
        # 为什么单开一组：C3 只是把方块**摆**在空腔内壁上，而用户要的是**用鼠标拖进去**。
        # 拖拽通道在 R81 已量明是「指针直接拥有位姿」（逐帧 setPosition 传送，能无视阻碍穿墙），
        # 所以「能不能拖进去」不是想当然 —— 必须真鼠标走一遍，并证明松手后它**留在里面**。
        pg.goto(s.url); pg.wait_for_timeout(700)
        gst = pg.evaluate(G_FIX, {"cx": 700, "cy": 300, "rad": 80.0, "hb": 14})
        if "err" in gst:
            s.chk("G0 建夹具", False, str(gst))
        else:
            d0 = ((gst["blk"][0] - gst["cx"]) ** 2 + (gst["blk"][1] - gst["cy"]) ** 2) ** 0.5
            s.chk("G1 起始状态：方块确实在环**外**（球心距 %.1f > 外半径 %.1f）"
                  % (d0, gst["IN"] + 2 * BND_INK_V), d0 > gst["IN"] + 2 * BND_INK_V, "d0=%.1f" % d0)
            x0, y0 = gst["blk"]
            pg.mouse.move(x0, y0)
            pg.mouse.down()
            for k in range(1, 7):
                t = k / 6.0
                pg.mouse.move(x0 + (gst["cx"] - x0) * t, y0 + (gst["cy"] - y0) * t, steps=4)
                pg.wait_for_timeout(35)
            pg.mouse.up()
            pg.wait_for_timeout(1800)
            gr = pg.evaluate(G_READ)
            lim = gst["IN"] - (gst["hb"] + BND_INK_V)
            s.chk("G2 拖动中确实穿过了环壁（穿透记录 > 0，坐实「指针拥有位姿」）",
                  gr["pen"] > 0, "拖拽期最深球心距 %.2f（空腔 %.2f 壁带 [%.2f, %.2f]）"
                  % (gr["pen"], gst["IN"], gst["IN"], gst["IN"] + 2 * BND_INK_V))
            s.chk("G3 松手后方块**留在空腔内**（中心距 ≤ 空腔−半块−墨厚+2 = %.2f）" % (lim + 2),
                  gr["d"] <= lim + 2.0,
                  "末中心距 %.2f 限 %.2f（若被壁弹出去会 > %.1f）| 末位置 %s"
                  % (gr["d"], lim + 2.0, lim + 2.0, gr["pos"]))
            s.chk("G4 方块是贴着内壁落定的（中心距 ≈ %.2f，不是空中悬浮）" % lim,
                  abs(gr["d"] - lim) < 3.0, "末中心距 %.2f 期望 ≈%.2f" % (gr["d"], lim))

        sec("E  全程无 JS 异常")
        s.chk("E1 无 pageerror", not s.pageerrors, str(s.pageerrors[:3]))
        print("\nR82_ALL_OK:", not s.failed)


if __name__ == "__main__":
    main()
