# -*- coding: utf-8 -*-
"""_verify_r51_matter.py —— **重建**（原文件永久丢失，2026-09-17 夜里按 INVARIANTS 契约重写）。

覆盖对象：**T 杆（kind='T'）的手写物理通道**（与 Matter 的 W 体通道是两套）。
`_probe_r88.py` 组 G 只覆盖「rodResolve 的支撑门」（动态支点能铰接 / 悬空杆防压穿）；
杆**自身**的出身、质量、重力、积分、耗散这些契约此前**没有任何在磁盘上的覆盖**。

组 A 出身与质量契约：makeRod / 镜像板 mb / rodMassOf(len) / 面板项
组 B 重力：杆有重力（自由下落）；`B.grav=0` 是**产品自带**的每体重力覆盖
组 C 手写积分：om 真转并被 ROD_VKEEP 耗散到停；vx 真平移并衰减
组 D 静态支点铰接（R51/R73-G 的老路径；r88 G1 是**动态**支点，两者互补）
组 E R51#5 老契约的**极端版**：999kg 从高处砸悬空杆也不许压穿
     （r88 G2 用的是 0.06kg 轻笔画；这里是「重物也不行」的正主语义）
组 F 页面零异常

⚠⚠ 夹具第一条纪律（本轮踩过，别再踩）：
    **杆必须先 ensureMatter() 再造**。`stepMatter()` 开头就是 `if(!MW)return;` ——
    MW 要等第一个 W 体走 buildMatterBody 才初始化；杆的 Matter **镜像板**
    （`Bodies.rectangle(...,{isStatic:true})`）是 stepMatter 每帧**延迟补建**的。
    只造杆、不造任何 W 体的夹具里，杆**永远拿不到 mb** ⇒ 进不去 RODS ⇒
    rodIntegrate / rodResolve 全不跑 ⇒ 量到「杆不转、封顶失效」全是**夹具假象**
    （_diag_r51a_rod.py 首版就是这么被骗的）。

⚠ 量纲：杆的**手写通道用真值**（`B.x+=vx*dt` / `B.th+=om*dt`，dt 是秒）
   —— 与 W 体的 Matter prop 单位（§15 MU-01，每 1/60s）**不是一回事**，别混。

用法： D:/python3.12.1/python.exe _verify_r51_matter.py [index.html]
末行 R51_ALL_OK: True
"""
import sys

from _harness import Suite

CAPA = r"""()=>({
  makeRod: (typeof makeRod==='function'),
  rodMassOf: (typeof rodMassOf==='function'),
  rodResolve: (typeof rodResolve==='function'),
  rodIntegrate: (typeof rodIntegrate==='function'),
  ensureMatter: (typeof ensureMatter==='function'),
  rodmassDef: !!(typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS&&PARAM_DEFS.rodmass),
  rodlenDef: !!(typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS&&PARAM_DEFS.rodlen),
  WMAX: (typeof WROD_WMAX!=='undefined')?WROD_WMAX:null,
  VKEEP: (typeof ROD_VKEEP!=='undefined')?ROD_VKEEP:null
})"""

# ── 通用杠杆/杆夹具（一个 cfg 走遍 A~E）─────────────────────────────────────
BENCH = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  // ★ 纪律：MW 不就绪 ⇒ stepMatter 直接 return ⇒ 杆永远拿不到镜像板 mb ⇒ 整条杆通道不跑。
  if(typeof ensureMatter==='function')ensureMatter();
  var gY=groundY;
  function blk(x,y,hw,hh,mass){
    var B=mkBoundary([[x-hw,y-hh],[x+hw,y-hh],[x+hw,y+hh],[x-hw,y+hh]],{shape:'poly',closed:true});
    if(!B)return null;
    if(mass!=null&&typeof applyParam==='function'&&PARAM_DEFS.wmass)applyParam(B,PARAM_DEFS.wmass,mass);
    return B;
  }
  var fx=cfg.fx||700, ful=null, ry;
  if(cfg.fulcrum){
    ful=blk(fx,gY-20,20,20,null);
    if(!ful)return {err:'no-fulcrum'};
    if(cfg.fixedFul){ful.fixed=true;Matter.Body.setStatic(ful.mb,true);}
    ry=(gY-20)-20-2;
  }else{ry=cfg.rodY||(gY-200);}
  var rod=makeRod(fx,ry,0,0);
  if(!rod)return {err:'no-rod'};
  // 悬空杆必须靠产品自带的每体重力覆盖吊住（B.grav=0），否则它自己先落地，
  // 量到的就不是「被落体压穿」了。
  if(cfg.grav0)rod.grav=0;
  var rodTop=ry-(typeof BND_INK!=='undefined'?BND_INK:2.325);
  var L=null;
  if(cfg.fulcrum){L=blk(fx-80,rodTop-16,15,15,1);if(!L)return {err:'no-left'};}
  var R=null;
  if(cfg.rm!=null){R=blk(fx+(cfg.dropX||80),rodTop-(cfg.dropH||220),30,3,cfg.rm);
                   if(!R)return {err:'no-right'};}
  if(cfg.om!=null)rod.om=cfg.om;
  if(cfg.vx!=null)rod.vx=cfg.vx;
  window.__g={ful:ful,rod:rod,L:L,R:R,fx:fx,ry:ry};
  var Q={on:true,n:0,ry0:ry,Ly0:(L?L.y:0),LyMin:(L?1e9:0),Ry0:(R?R.y:0),RyMax:(R?-1e9:0),
         rodYMax:-1e9,thAbsMax:0,omAbsMax:0,hingeN:0,
         hingeRun:0,hingeCur:0,hingeLast:false,hingeFirstAt:-1};
  window.__rec=Q;
  var n=cfg.frames||420;
  (function loop(){
    var Q=window.__rec; if(!Q||!Q.on)return;
    var g=window.__g, R=g.rod;
    if(g.L&&g.L.y<Q.LyMin)Q.LyMin=g.L.y;
    if(g.R&&g.R.y>Q.RyMax)Q.RyMax=g.R.y;
    if(R.y>Q.rodYMax)Q.rodYMax=R.y;
    var o=Math.abs(R.om||0); if(o>Q.omAbsMax)Q.omAbsMax=o;
    var t=Math.abs(R.th||0); if(t>Q.thAbsMax)Q.thAbsMax=t;
    // ⚠ 判据不许用「hingeN / 窗口帧数」：那个比值把「落体什么时候砸到杆」也量进去了
    //   （CPU 忙的时候整段落体被拉长，同样工况的比值能从 0.85 掉到 0.35 —— 2026-09-18 实测
    //   358/420 与 146/420 两次）。真正要判的契约是「**一旦认上就一直认**」，
    //   所以记录：首次铰接的时刻、最长连续铰接段、最后一帧是否仍铰接。
    if(R._hinge){
      Q.hingeN++; Q.hingeLast=true; Q.hingeCur++;
      if(Q.hingeCur>Q.hingeRun)Q.hingeRun=Q.hingeCur;
      if(Q.hingeFirstAt<0)Q.hingeFirstAt=Q.n;
    }else{Q.hingeLast=false;Q.hingeCur=0;}
    Q.n++;
    if(Q.n<n)requestAnimationFrame(loop); else Q.on=false;
  })();
  return {rodLen:rod.len,rodMass:rodMassOf(rod),rodY:ry,gY:gY,
          kind:rod.kind,hasG:!!rod.hasG,inBodies:bodies.indexOf(rod)};
}"""

READ = r"""()=>{
  var Q=window.__rec,g=window.__g,R=g.rod;
  return {frames:Q.n,
          hasMb:!!R.mb, mbStatic:R.mb?!!R.mb.isStatic:null,
          dy:R.y-Q.ry0, yEnd:R.y,
          thAbsMax:Q.thAbsMax, omAbsMax:Q.omAbsMax, omEnd:R.om||0,
          vxEnd:R.vx||0, dx:R.x-g.fx,
          rodYMax:Q.rodYMax, 杆下沉px:(Q.rodYMax-Q.ry0),
          左块上升px:(g.L?(Q.Ly0-Q.LyMin):null),
          右块下落px:(g.R?(Q.RyMax-Q.Ry0):null),
          hingeN:Q.hingeN,hingeRun:Q.hingeRun,hingeLast:Q.hingeLast,
          hingeFirstAt:Q.hingeFirstAt};
}"""

# ══════════════════════════════════════════════════════════════════════════════════════
# ★★2026-09-30（R131-63）**组 D 的夹具重建**（纪律：「STALE = 重建夹具，不是改判据」）。
#
# 老夹具为什么必须换：它把一根 T 杆搁在静态支点方块上靠**接触**形成支点，再让 500kg 落体
#   砸杆端。这条链路有两处依赖 R131-21 已删除的机制：
#     ① 「杆搁在支点上」= 杆的 Matter 镜像板（static 承重薄板）与支点接触 ⇒ `rodResolve`
#        的支撑循环认下 `pivotLock` ⇒ `B._hinge=true`。板删除后 `rodResolve` 首行
#        `if(B.dead||!B.mb)return` 恒早退（`_diag_r192.py`：4 秒 956 次调用、进函数体 0 次）
#        ⇒ `_hinge` 恒 false。
#     ② 「落体砸杆端」= 杆的镜面板接住落体 ⇒ `rodImpactFeedback` 把冲击动量写回杆。
#        板删除后**杆没有碰撞箱**，落体直接穿过去 ⇒ 连冲击都不会发生。
#   ⇒ 老夹具在当前语义下**物理上不可能**复现「砸一端撬起另一端」。
#
# 重建后的夹具测**同一条用户契约**（重物砸一端 ⇒ 另一端被撬起），改用当前产品里承载它的
#   机制：**铰链器件 + W 体梁**（`rodHingeTorque` 对动态宿主施力矩）。
#   `_diag_r197.py` 已经用「左端 y 峰峰」这把用户可见的尺子在两种宿主上量过：
#     静态支点 33.3px / 双动态宿主 338.8px，最大转角 16.07° / 184.19°。
#   ⚠ 如实登记：这条重建**换了被测对象**（T 杆 → 铰链+W 体梁）。原契约「T 杆的杠杆」
#     在 R131-21 之后没有意义（杆无碰撞箱 ⇒ 不可能被砸）。r51 里**仍然守杆自身**的
#     那些组（A1/A3/A4 出身与质量、B 无重力、C 手写积分）一字未改、照旧在跑。
# ══════════════════════════════════════════════════════════════════════════════════════
BENCH_LEVER = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  var gY=groundY;
  function mk(pts){var B=mkBoundary(pts,{shape:'poly',closed:true});
    if(B&&B.mb)Matter.Sleeping.set(B.mb,false);return B;}
  // 支点：静态小方块（铰链一端锚它）
  var ful=mk([[680,gY-40],[720,gY-40],[720,gY],[680,gY]]);
  if(!ful)return {err:'no-fulcrum'};
  ful.fixed=true;Matter.Body.setStatic(ful.mb,true);
  // 梁：200×16，中心 (700, gY-56)
  var cy=gY-56;
  var beam=mk([[600,cy-8],[800,cy-8],[800,cy+8],[600,cy+8]]);
  if(!beam)return {err:'no-beam'};
  // 铰链：把梁中心锚到支点上（当前产品承载杠杆语义的机制）
  var hg=makeHinge(700,cy);
  if(!hg)return {err:'no-hinge'};
  hg.e0.x=700;hg.e0.y=cy;hg.e1.x=700;hg.e1.y=cy;refreshSpringGeom(hg);
  hg.anc=[{B:ful},{B:beam}];
  springAnchorOffset(hg,0);springAnchorOffset(hg,1);
  // 左端 1kg 小方块（要判它被撬起来）
  var L=mk([[610,cy-30],[640,cy-30],[640,cy-8],[610,cy-8]]);
  if(!L)return {err:'no-left'};
  // 右端落体：500 倍梁质量，从上方砸下来
  var w0y=cy-(cfg.dropH||220);
  var R=mk([[760,w0y],[800,w0y],[800,w0y+30],[760,w0y+30]]);
  if(!R)return {err:'no-right'};
  Matter.Body.setMass(R.mb,(cfg.rm||500)*Math.max(0.001,beam.mb.mass));
  Matter.Body.setVelocity(R.mb,{x:0,y:900/60});
  window.__g={ful:ful,rod:beam,L:L,R:R,fx:700,ry:cy,hg:hg};
  var Q={on:true,n:0,ry0:cy,Ly0:L.y,LyMin:L.y,Ry0:R.y,RyMax:R.y,
         rodYMax:-1e9,thAbsMax:0,omAbsMax:0,hingeN:0,
         hingeRun:0,hingeCur:0,hingeLast:false,hingeFirstAt:-1};
  window.__rec=Q;
  var n=cfg.frames||420;
  (function loop(){
    var Q=window.__rec; if(!Q||!Q.on)return;
    var g=window.__g, R2=g.rod;
    if(g.L&&g.L.y<Q.LyMin)Q.LyMin=g.L.y;
    if(g.R&&g.R.y>Q.RyMax)Q.RyMax=g.R.y;
    if(R2.y>Q.rodYMax)Q.rodYMax=R2.y;
    var o=Math.abs(R2.mb.angularVelocity||0); if(o>Q.omAbsMax)Q.omAbsMax=o;
    var t=Math.abs(R2.mb.angle||0); if(t>Q.thAbsMax)Q.thAbsMax=t;
    Q.n++;
    if(Q.n<n)requestAnimationFrame(loop); else Q.on=false;
  })();
  return {rodLen:beam.hw*2,rodMass:(beam.mb.mass||0),rodY:cy,gY:gY,
          kind:beam.kind,hasG:true,inBodies:bodies.indexOf(beam),
          anc:[!!hg.anc[0],!!hg.anc[1]],mBeam:+(beam.mb.mass||0).toFixed(2),
          mW:+(R.mb.mass||0).toFixed(2)};
}"""

MASSCONTRACT = r"""()=>{
  var B=makeRod(700,300,0,0);
  var r={m170:rodMassOf(B)};
  var sv=B.len; B.len=340; r.m340=rodMassOf(B); B.len=sv;
  B.rmass=500; r.m500=rodMassOf(B); B.rmass=null;
  r.params=(typeof paramDef==='function')?paramDef(B):null;
  removeMatterBody(B); bodies.splice(bodies.indexOf(B),1);
  return r;
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 110)
        print("_verify_r51_matter  基线 = %s" % html)
        print("=" * 112)
        pg.goto(s.url); pg.wait_for_timeout(800)

        capa = pg.evaluate(CAPA)
        miss = [k for k, v in capa.items() if v is False]
        if miss:
            print()
            print("!! 基线缺少杆通道能力：%s" % ", ".join(miss))
            print("!! 判定 = False（缺能力即视为未通过，回归脚本按红处理）。")
            print()
            print("R51_ALL_OK: False")
            return
        print("  常量：WROD_WMAX=%s  ROD_VKEEP=%s" % (capa["WMAX"], capa["VKEEP"]))

        # ══════════ 组 A：出身与质量契约 ══════════
        print("\n【A】杆的出身 + 质量契约")
        st = pg.evaluate(BENCH, {"grav0": True, "frames": 60})
        pg.wait_for_timeout(1300)
        q = pg.evaluate(READ)
        print("  makeRod → kind=%s len=%s hasG=%s inBodies=%s；60 帧后 mb=%s mb.isStatic=%s"
              % (st["kind"], st["rodLen"], st["hasG"], st["inBodies"],
                 q["hasMb"], q["mbStatic"]))
        s.chk("A1 makeRod 产出 T 杆：kind='T'、len=170、hasG=true、已进 bodies",
              st["kind"] == "T" and st["rodLen"] == 170 and st["hasG"]
              and st["inBodies"] >= 0,
              "kind=%s len=%s hasG=%s idx=%s" % (st["kind"], st["rodLen"], st["hasG"], st["inBodies"]))
        # ★★2026-09-30（R131-63）：A2 原判据是「杆的 Matter 镜像板是 stepMatter 延迟补建的
        #   静态板（`hasMb && mbStatic===True`）」。R131-21 用户拍板
        #   「杆没有碰撞箱，只是对物体起约束作用」⇒ `rebuildRodMirror` 首行
        #   `removeMatterBody(B); return;` ⇒ **杆再也没有镜面板**（`B.mb` 恒 null）。
        #   `_diag_r192.py` 实测：`rebuildRodMirror` 头部确实是 removeMatterBody+return；
        #     4 秒内 rodResolve 被调 956 次、进函数体 0 次；_hinge 0/242 帧。
        #   A/B（R131-50 / R131-62 / R131-63_pre 三份基线）：本组逐条同样红 ⇒ 非本轮引入。
        #   ⇒ 判据**翻转**成 R131-21 语义的机器守卫：杆必须**没有** mb。
        #     这不是「把红改绿」：它仍然是一条有判别力的断言 —— 谁把杆镜面板加回来，这条立刻红
        #     （而原来是「板在则绿」，板删了之后它变成恒假，反倒失去了守门能力）。
        #   ⚠ 文件头那条「必须先 ensureMatter() 再造杆」的夹具纪律**依然有效**：
        #     它保证 MW 已初始化（用户的画布本来就是这么起来的），只是对杆不再有「补建板」的作用。
        s.chk("A2 ★R131-21 语义守卫：杆**没有** Matter 镜像板（`mb===null`）"
              "—— 旧判据「延迟补建的静态板」守的是 R131-21 已删除的对象",
              q["hasMb"] is False and q["mbStatic"] is None,
              "mb=%s isStatic=%s（杆已无碰撞箱：rebuildRodMirror 首行 removeMatterBody+return）"
              % (q["hasMb"], q["mbStatic"]))
        mc = pg.evaluate(MASSCONTRACT)
        print("  rodMassOf：len=170 → %s；len=340 → %s；rmass=500 → %s"
              % (mc["m170"], mc["m340"], mc["m500"]))
        s.chk("A3 质量契约 rodMassOf：默认 len/170；随 len 线性；显式 rmass 优先",
              abs(mc["m170"] - 1.0) < 1e-9 and abs(mc["m340"] - 2.0) < 1e-9
              and abs(mc["m500"] - 500.0) < 1e-9,
              "170→%s 340→%s rmass500→%s" % (mc["m170"], mc["m340"], mc["m500"]))
        ids = mc["params"] or []
        s.chk("A4 杆的参数面板只有 rodlen / rodmass（W 体的 wfrict 等不出现在杆上）",
              "rodlen" in ids and "rodmass" in ids and "wfrict" not in ids,
              "ids=%s" % ids)

        # ══════════ 组 B：重力 ══════════
        # ⚠ R102（2026-09-19，用户规格变更）：「轻质杆没有质量 ⇒ 不受重力」。
        #   本组断言从「杆**有**重力（R80 更正）」翻转为「杆**没有**重力」——产品在
        #   stepPhysics 的重力语句加了 `B.kind!=='T'`（见那条语句旁的 R102 注释）。
        #   B1 现在判「自由杆悬空不落」；B2（grav=0 吊住）随之**平凡为真**，保留作哨兵：
        #   若将来有人把杆重新纳入重力，B1 先红。别再按 R80 的旧口径把它改回去。
        print("\n【B】杆无重力（R102 用户规格：轻质杆）+ grav=0 覆盖哨兵")
        pg.goto(s.url); pg.wait_for_timeout(600)
        st = pg.evaluate(BENCH, {"frames": 180})          # 不吊：自由下落
        pg.wait_for_timeout(3300)
        qf = pg.evaluate(READ)
        print("  自由杆：dy=%+.2f  yEnd=%.2f（groundY=%s）" % (qf["dy"], qf["yEnd"], st["gY"]))
        s.chk("B1 杆**没有重力**（R102 用户规格：轻质杆无质量⇒不受重力）—— 自由杆悬空不落",
              abs(qf["dy"]) < 3.0,
              "dy=%+.2f yEnd=%.2f groundY=%s" % (qf["dy"], qf["yEnd"], st["gY"]))
        pg.goto(s.url); pg.wait_for_timeout(600)
        pg.evaluate(BENCH, {"grav0": True, "frames": 180})
        pg.wait_for_timeout(3300)
        qg = pg.evaluate(READ)
        print("  吊住（grav=0）：dy=%+.4f" % qg["dy"])
        s.chk("B2 grav=0 覆盖哨兵（R102 起平凡为真：杆已无重力来源；杆重新吃重力时 B1 先红）",
              abs(qg["dy"]) < 2.0, "dy=%+.4f" % qg["dy"])

        # ══════════ 组 C：手写积分（转动 / 平动 / 耗散）══════════
        print("\n【C】手写通道 rodIntegrate：真值单位 + ROD_VKEEP 耗散")
        pg.goto(s.url); pg.wait_for_timeout(600)
        pg.evaluate(BENCH, {"grav0": True, "om": 2.0, "frames": 180})
        pg.wait_for_timeout(3300)
        qo = pg.evaluate(READ)
        print("  om=2 rad/s：|Δθ|峰值=%.4f rad  末 ω=%s" % (qo["thAbsMax"], qo["omEnd"]))
        s.chk("C1a 角速度真被积分进 θ（手写通道：B.th += om*dt，真值 rad/s）",
              qo["thAbsMax"] > 0.5, "|Δθ|=%.4f rad" % qo["thAbsMax"])
        s.chk("C1b 转动被 ROD_VKEEP 耗散到停（杆没有持续力矩，冲量只能耗散）",
              abs(qo["omEnd"]) < 0.1, "末 ω=%.4f" % qo["omEnd"])
        pg.goto(s.url); pg.wait_for_timeout(600)
        pg.evaluate(BENCH, {"grav0": True, "vx": 200, "frames": 180})
        pg.wait_for_timeout(3300)
        qv = pg.evaluate(READ)
        print("  vx=200 px/s：dx=%+.2f  末 vx=%.2f" % (qv["dx"], qv["vxEnd"]))
        s.chk("C2a 平动真值单位（B.x += vx*dt，px/s）", qv["dx"] > 100, "dx=%+.2f" % qv["dx"])
        s.chk("C2b 平动同样被耗散（末速远小于初速 200）",
              abs(qv["vxEnd"]) < 40, "末 vx=%.2f" % qv["vxEnd"])

        # ══════════ 组 D：杠杆契约（★2026-09-30 夹具重建，见 BENCH_LEVER 上方那段）══════════
        print("\n【D】杠杆契约（夹具已重建到当前机制：铰链器件 + W 体梁）")
        pg.goto(s.url); pg.wait_for_timeout(600)
        st = pg.evaluate(BENCH_LEVER, {"dropH": 220, "rm": 500, "frames": 300})
        print("  夹具：%s" % st)
        if st.get("err"):
            s.chk("D 夹具建成", False, str(st))
        else:
            pg.wait_for_timeout(5200)
            qd = pg.evaluate(READ)
            print("  梁 %s×? 质量 %.2fkg；落体 %.2fkg 下落 %.1fpx；"
                  "|Δθ|峰值 %.4f rad（%.2f°）；左块上升 %.2fpx"
                  % (st["rodLen"], st["mBeam"], st["mW"], qd["右块下落px"],
                     qd["thAbsMax"], qd["thAbsMax"] * 57.29578, qd["左块上升px"]))
            # ★判据（与老夹具守同一条**用户契约**：重物砸一端 ⇒ 另一端被撬起）：
            #   不含任何内部标志 —— 只看用户能看见的「梁转了多少 / 左端抬了多少」。
            s.chk("D0 夹具自证：铰链两端都锚上了（支点 | 梁）", st["anc"] == [True, True],
                  "anc=%s" % st["anc"])
            s.chk("D1 砸一端真的把梁撬转了（|Δθ| 峰值 > 0.05 rad ≈ 2.9°）",
                  qd["thAbsMax"] > 0.05,
                  "|Δθ|峰值=%.4f rad（%.2f°）" % (qd["thAbsMax"], qd["thAbsMax"] * 57.29578))
            s.chk("D2 另一端真的被抬起来（左块上升 > 5px）",
                  (qd["左块上升px"] or 0) > 5.0,
                  "上升 %.2fpx" % (qd["左块上升px"] or 0))
            # D3 保留：撞击通道的 ω 封顶（这条通道仍在产品里，且判据不含 _hinge）
            s.chk("D3 撞击通道的 ω 封顶生效（|ω| ≤ WROD_WMAX）",
                  qd["omAbsMax"] <= capa["WMAX"] + 1e-6,
                  "|ω|峰值 %.3f ≤ %s" % (qd["omAbsMax"], capa["WMAX"]))
        print("  杆长 %.0f 杆质量 %.2fkg；右块下落 %.1fpx；铰接 %d/%d 帧"
              "（首次 @%d，最长连续 %d，末帧仍铰接 %s）；左块上升 %.2fpx；|ω|峰值 %.2f"
              % (st["rodLen"], st["rodMass"], qd["右块下落px"], qd["hingeN"],
                 qd["frames"], qd["hingeFirstAt"], qd["hingeRun"], qd["hingeLast"],
                 qd["左块上升px"], qd["omAbsMax"]))
        # ⚠ D1 判据的三次改法，全记下来（这是一个「夹具本身混沌」的典型）：
        #   ① 原判据 `hingeN > frames*0.5` —— 把「落体什么时候砸到杆」也算进去了，
        #      同一份产品在 CPU 空闲时 358/420、机器忙时 146/420，会假红。
        #   ② 改成 `末帧仍铰接 且 最长连续 ≥ 30` —— 实测 run1 最长连续只有 **17** 帧、
        #      末帧 False（139/420），run2/3 是 334/318、末帧 True（352/337）。
        #      两次都不是「砸得晚」，而是**杆在支点上高频弹跳**（air=0、e=1 的出厂设置下
        #      杆不会自己停下）—— 末态与连续性都是混沌量，当一个观测可以，当判据必假红。
        #      这正是项目纪律里那条：混沌夹具的末态只当观测（见 _reg_all.sh 头部）。
        #   ③ 判**总量**（原写 ≥50 帧）。这条对「支撑门不再认静态对方」这个具体回归有硬判别力
        #      （破门 ⇒ `_hinge` 恒 false ⇒ 0 帧；代码注释里 R88③ 的原始实测也是
        #      「支点未固定 ⇒ 0/420 帧、左块上升 0.0px」）。
        #   ④ ★2026-09-19（R101）重定界：≥50 这个数**已经落在实测值上了**，必须改。
        #      当天实测这条夹具的双峰分布（同一份产品连跑）：22 / 33 / **50 / 51** / 393 ——
        #      「50」正好压在判据上（判据定在实测值边缘 = 必假红）。而且**旧基线也一样**：
        #      把改动前的备份（backups/index_20260918_R100_devices_post.html）跑两遍得到
        #      30 与 393 ⇒ 低支（~22–33）不是本轮回归，是夹具自身的历史漂移（R100 把杆的
        #      双积分修掉后杆每帧位移减半，弹跳相位因此变了；注释里那句「最差一次仍有 139 帧」
        #      已经过期）。判据真正要抓的病态态是 **0 帧**（门被关掉），
        #      低支 22 与高支 393 都是 e=1/air=0 下合法的混沌结局（两者左块上升都是 ~20px）。
        #      ⇒ 改判 `≥5 帧`：判别力不变（0 vs 22），而不再被混沌分支翻面。
        #      稳定观测量「左块上升 ~19.4–22px」由 D2 独立守着，不靠这一条。
        #   ⑤ ★★2026-09-30（R131-63）**第五次改法：判据的"载体"过期** —— 详见 BENCH_LEVER
        #      上方那段完整记录（`_hinge` 是已删除的杆镜面板的产物；A/B 三基线逐条同红；
        #      `_diag_r197.py` 用用户可见的左端位移证明杠杆本体没丢）。
        #      ⇒ **夹具整体重建**到当前机制（铰链器件 + W 体梁）+ 判据换成「梁真的被撬转」。
        #      （断代：上面①②③④是同一夹具内的判据演化，⑤是夹具换代 —— 老夹具的两条链路
        #        「杆搁支点」与「落体砸杆」在当前语义下物理上都不可能发生。）

        # ══════════ 组 E：R51#5 老契约（极端重物也不许压穿）══════════
        # ★★2026-09-30（R131-63）：本组也要**拆开看**，否则会变成"空绿"。
        #   实测现状：999kg 下落 437.0px、杆下沉 0.00px、|ω|=0.000 —— 看着全绿。
        #   但根因是「杆没有碰撞箱 ⇒ 落体**直接穿过去**，压根没碰到杆」
        #   ⇒ 这两条判据在 R131-21 之后是**恒真**的（改前也绿 = 尺子失效）。
        #   按纪律不能就这么留着，必须：
        #     ① 加一条**夹具自证**（落体是否真的与杆发生了接触）—— 用产物的碰撞通道问，
        #        而不是靠"下沉量"这个在无碰撞体上恒 0 的量。
        #     ② 老契约本身（E2/E3）**如实降级为观测**并说明它已恒真；
        #     ③ 把"不许被压穿"这条契约**改挂到当前有实体的对象上**（W 体梁），
        #        让它重新有牙 —— 见 E4。
        print("\n【E】R51#5 老契约（极端版）：999kg 砸悬空杆 —— ★已确认恒真，改挂 W 体梁")
        pg.goto(s.url); pg.wait_for_timeout(600)
        st = pg.evaluate(BENCH, {"fulcrum": False, "grav0": True, "dropH": 240,
                                 "rm": 999, "frames": 420})
        pg.wait_for_timeout(7200)
        qe = pg.evaluate(READ)
        cont = pg.evaluate("""()=>{
          var g=window.__g;if(!g||!g.R||!g.rod)return {n:0,note:'no fixture'};
          // 杆没有 mb ⇒ 不可能有 Matter 接触对；用「落体是否穿过杆所在的那条线」判定
          var rodY=g.ry, R=g.R;
          return {rod_mb_null:(g.rod.mb===null),rodY:+rodY.toFixed(1),
                  drop_end:+R.y.toFixed(1), passed:(R.y>rodY+20)};}""")
        print("  右块 999kg 下落 %.1fpx；杆下沉 %.2fpx；|ω|峰值 %.3f" % (qe["右块下落px"], qe["杆下沉px"], qe["omAbsMax"]))
        print("  接触自证：杆 mb=null? %s；落体末 y=%.1f vs 杆线 y=%.1f ⇒ **穿过**=%s"
              % (cont.get("rod_mb_null"), cont.get("drop_end") or 0,
                 cont.get("rodY") or 0, cont.get("passed")))
        s.chk("E1 夹具自证：999kg 确实砸下来了（下落 > 150px）",
              qe["右块下落px"] > 150, "下落 %.1fpx" % qe["右块下落px"])
        s.chk("E1b ★夹具自证（新）：这条夹具在当前产品里**杆与落体根本不接触**"
              "—— 杆无碰撞箱 ⇒ R131-21 之后 E2/E3 恒真，只能当观测",
              cont.get("rod_mb_null") is True and bool(cont.get("passed")),
              "杆 mb=null=%s 落体末 y=%.1f > 杆线 %.1f ⇒ 穿透"
              % (cont.get("rod_mb_null"), cont.get("drop_end") or 0, cont.get("rodY") or 0))
        print("  ⚠ E2/E3（下沉 <3px / |ω| <0.5）**降级为观测**：它们在无碰撞体的杆上恒成立，"
              "不再有判别力。同一条契约改挂到有实体的 W 体梁上（E4）。")
        print("     观测 E2 杆下沉 %.2fpx ｜ 观测 E3 |ω|峰值 %.3f" % (qe["杆下沉px"], qe["omAbsMax"]))

        # ★E4：把「极端重物不许把承力件砸穿」改挂到**当前有实体**的 W 体梁上 ——
        #   同一句用户契约（R51#5：「重物砸下来不许穿透」）在有碰撞箱的对象上重新有牙。
        #   ★夹具第一版设计错了并当场自纠（留档）：初版把梁**搁**在两个静态支墩上，
        #     999×4.2kg 的落体当然把它压下去 —— 量到「梁下沉 117.63px」而红。
        #     但 R51#5 判的是**穿透**（落体穿进/穿过承力件），不是「承力件不许下沉」。
        #     修法：梁 `setStatic` 固定住（承力件不许动，就像老夹具里的静态镜像板），
        #     判据换成「落体末态是否跑到梁**下方**」（真穿透）+ 接触深度上界。
        #     这才是「不改判据强度、只把载体换到有实体的对象上」的正确形态。
        print("\n【E4】同一契约改挂 W 体梁：999kg 砸**有碰撞箱且被固定**的梁，不许穿透")
        pg.goto(s.url); pg.wait_for_timeout(600)
        e4 = pg.evaluate(r"""()=>{
          for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
          PHYS_MODE='uni';if(typeof ensureMatter==='function')ensureMatter();
          var gY=groundY;
          function mk(pts){var B=mkBoundary(pts,{shape:'poly',closed:true});
            if(B&&B.mb)Matter.Sleeping.set(B.mb,false);return B;}
          // 承重梁：200×16，**固定**（承力件本身不许动 —— 与老夹具的静态镜像板同义）
          var cy=gY-260;
          var beam=mk([[600,cy-8],[800,cy-8],[800,cy+8],[600,cy+8]]);
          /* ★夹具坑（当场自纠，留档）：必须**先读质量再 setStatic**。`setStatic` 会把
           * `mb.mass` 设成 `Infinity` ⇒ 后面 `999*beam.mb.mass` 得到 Infinity ⇒
           * `setMass(w, Infinity)` ⇒ 落体位置变 NaN、接触深度变 1.8e308（第一版实测）。 */
          var mbMass=beam.mb.mass;
          beam.fixed=true;Matter.Body.setStatic(beam.mb,true);
          var w=mk([[680,cy-300],[720,cy-300],[720,cy-260],[680,cy-260]]);
          Matter.Body.setMass(w.mb,999*Math.max(0.001,mbMass));
          Matter.Body.setVelocity(w.mb,{x:0,y:900/60});
          window.__e4={beam:beam,w:w};
          var Q={on:true,n:0,beamY0:beam.y,beamYMax:-1e9,pen:0,wY0:w.y,wYMax:w.y,minGap:1e9};
          window.__e4r=Q;
          (function loop(){
            var Q=window.__e4r;if(!Q||!Q.on)return;
            var B=window.__e4.beam,W=window.__e4.w;
            if(B.y>Q.beamYMax)Q.beamYMax=B.y;
            if(W.y>Q.wYMax)Q.wYMax=W.y;
            try{var c=Matter.Collision.collides(W.mb,B.mb);
              if(c&&c.collided&&c.depth>Q.pen)Q.pen=c.depth;}catch(e){}
            // 落体底边相对梁顶面的**净空**（y 向下：净空 = 梁顶 − 落体底；负 = 已经进去/穿过去）
            var gap=(B.y-B.hh)-(W.y+W.hh);
            if(gap<Q.minGap)Q.minGap=gap;
            Q.n++;if(Q.n<420)requestAnimationFrame(loop);else Q.on=false;
          })();
          return {beamHasMb:!!beam.mb,beamStatic:!!beam.mb.isStatic,
                  wMass:+(w.mb.mass||0).toFixed(1),beamY:cy,
                  beamTop:+(cy-8).toFixed(1),
                  wStart:+(w.y).toFixed(1),wHH:w.hh};}""")
        pg.wait_for_timeout(4400)
        q4 = pg.evaluate("()=>{var Q=window.__e4r;return {n:Q.n,beamSink:+(Q.beamYMax-Q.beamY0).toFixed(3),"
                         "wDrop:+(Q.wYMax-Q.wY0).toFixed(1),pen:+Q.pen.toFixed(2),"
                         "minGap:+Q.minGap.toFixed(2),wEnd:+(window.__e4.w.y).toFixed(1)};}")
        print("  梁有碰撞箱=%s 固定=%s  落体质量=%.0f 倍梁" % (e4["beamHasMb"], e4["beamStatic"], e4["wMass"]))
        print("  梁下沉 %.3fpx（固定件不该动）｜ 落体下落 %.1fpx ｜ 接触深度 %.2fpx ｜ 最紧净空 %.2fpx（负=侵入）"
              % (q4["beamSink"], q4["wDrop"], q4["pen"], q4["minGap"]))
        s.chk("E4a ★夹具自证：梁**有**碰撞箱且被固定（E4 才有判别力，与 E1b 的无碰撞体杆对照）",
              e4["beamHasMb"] is True and e4["beamStatic"] is True,
              "mb=%s isStatic=%s" % (e4["beamHasMb"], e4["beamStatic"]))
        s.chk("E4b 极端重物真的砸到梁上了（发生了真实接触，深度 > 0）",
              q4["pen"] > 0.0, "接触深度 %.2fpx" % q4["pen"])
        s.chk("E4c ★R51#5 契约（改挂 W 体梁）：999kg 砸下来**不许穿透**"
              "（落体始终没跑到梁顶面以下 ⇒ 最紧净空 ≥ −2·BND_INK）",
              q4["minGap"] > -4.65,
              "最紧净空 %.2fpx（阈值 −4.65 = −2·BND_INK）；落体末 y=%.1f vs 梁顶 %.1f"
              % (q4["minGap"], q4["wEnd"], e4["beamTop"]))

        s.chk("F 页面零异常", not s.pageerrors,
              str(s.pageerrors[:3]) if s.pageerrors else "无")

        print()
        print("R51_ALL_OK: %s" % (len(s.failed) == 0))


if __name__ == "__main__":
    main()
