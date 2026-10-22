# -*- coding: utf-8 -*-
"""R83 验收：① 高中模式弹簧的「只能竖直/水平」在**连接物体之后**仍然成立；③ 圆环段数自适应。

用户原话（R83）：
  ①「不是说了高中模式下弹簧只能有竖直和水平两个方向吗，怎么弹簧连接物体后，还是可以往其他方向转」
  ②「弹簧在空中固定一个球，让球摆动时也会左右转动」
  ③「那个空心球一看就不是正圆，要不你尝试着增加多边形的边数，让它尽量接近圆？」

本探针要证明的（分 A/B 两组）：
  A ① 的修复：`makeSpring` 在高中模式给弹簧挂上**自动**方向锁 `dirLock.auto`，
    `springSyncLocks` 跳过自动锁（不冻结宿主自转，保住 R77「球照样能滚」的契约），
    `springAssemblyRotate` 整体旋转也只落 90° 整数倍 ⇒ 弹簧方向在**全生命周期**钉在轴上，
    而不是「只在画出来和拖手柄那一刻吸附」。
    A 组夹具 = 空中锚块 + 弹簧吊球（hang）、弹簧两端各一球（two）；横向拉开后放手，rAF 逐帧采样。
    关键判据 A1 = 偏离轴的度量 max{min(|sinθ|,|cosθ|)}；修复前实测 0.6772（摆到 45°），修复后 0.0000。
    ⚠ 必须有负对照 A3（同夹具、只把 PHYS_MODE 换成 uni）：若无它，A1 的绿可能只是
      「夹具把 th 冻住了」而非「产品锁轴」。A3 要求 devMax 明显 > 0。
    另两条防退化：A2 球真的动了（否则夹具是死的）、A4 弹簧仍能伸缩（否则「锁轴」被做成刚性杆）。

  B ③ 的修复：`outlineSides(R)` 把半径偏差峰峰钉在 OUTLINE_PP_MAX 以下，且 **R≤140 精确返回 48**
    （与旧行为逐位相同 ⇒ 旧探针零改动）。B 组同时守住两件事：
      · B2 兼容守卫：CIRCLE_SIDES 仍=48、R=80/R=100 仍 48 段 —— 这是「旧断言不许被静默改动」的显式契约；
      · B5 渲染=碰撞：R=300 的 pts 是 **71** 边形（不是 48）、parts=72、每根矩形径向覆盖恰好是
        [rad−BND_INK, rad+BND_INK] —— 段数变了但「画出来的线 = 唯一的实体」这条纪律不能变。
    负对照 B6：只注入 `OUTLINE_PP_MAX=1e9` 把段数锁回 48，偏差立刻回到 0.644px > 上限 ⇒ B3 判据有判别力。
    ⚠ 仪器纪律（R83 翻过车）：段数**不是常量**，任何按 48 写死的口径（谐波次数、相位折叠周期、
      理论公式）都会在大环上失效；本探针的期望值一律**由公式现算**，不写死。

用法： D:/python3.12.1/python.exe _probe_r83.py [index.html]
"""
import math
import sys

from _harness import Suite


def sec(t):
    print("\n" + "-" * 96)
    print(t)
    print("-" * 96)


# ---------------------------------------------------------------- A 组：弹簧轴锁
A_FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  PHYS_MODE=cfg.phmode;
  if(typeof refreshAllPairs==='function')refreshAllPairs();

  var cx=cfg.cx, ay=cfg.ay, by=cfg.by, rb=cfg.rb;
  function ballAt(x,y){
    var bp=[],k,a;
    for(k=0;k<40;k++){a=k/40*6.2832;bp.push([x+Math.cos(a)*rb,y+Math.sin(a)*rb]);}
    return mkBoundary(bp,{shape:'circle',rad:rb,closed:true});
  }
  var out={phmode:PHYS_MODE};

  if(cfg.mode==='hang'){
    var ha=10;
    var anc=mkBoundary([[cx-ha,ay-ha],[cx+ha,ay-ha],[cx+ha,ay+ha],[cx-ha,ay+ha]],
                       {shape:'poly',closed:true});
    if(!anc)return {err:'no-anchor'};
    anc.fixed=true;Matter.Body.setStatic(anc.mb,true);
    var ball=ballAt(cx,by);
    if(!ball)return {err:'no-ball'};
    var S=makeSpring(cx,ay,cx,by);
    S.anc[0]={B:anc};  springAnchorOffset(S,0);
    S.anc[1]={B:ball}; springAnchorOffset(S,1);
    refreshAllPairs();
    out.th0=S.th; out.len0=S.len; out.cur0=S.cur;
    out.dirLock0=!!S.dirLock; out.auto0=!!(S.dirLock&&S.dirLock.auto);
    Matter.Body.setPosition(ball.mb,{x:cx+cfg.pull,y:by},false);
    Matter.Body.setVelocity(ball.mb,{x:0,y:0});
    Matter.Body.setAngularVelocity(ball.mb,0);
    Matter.Sleeping.set(ball.mb,false);
    window.__g={S:S,ball:ball,anc:anc,cx:cx,ay:ay,by:by,rb:rb};
  }else{
    var b1=ballAt(cx,ay+60), b2=ballAt(cx,by);
    if(!b1||!b2)return {err:'no-balls'};
    var S2=makeSpring(cx,ay+60,cx,by);
    S2.anc[0]={B:b1}; springAnchorOffset(S2,0);
    S2.anc[1]={B:b2}; springAnchorOffset(S2,1);
    refreshAllPairs();
    out.th0=S2.th; out.len0=S2.len; out.cur0=S2.cur;
    out.dirLock0=!!S2.dirLock; out.auto0=!!(S2.dirLock&&S2.dirLock.auto);
    Matter.Body.setPosition(b2.mb,{x:cx+cfg.pull,y:by},false);
    Matter.Body.setVelocity(b2.mb,{x:0,y:0});
    Matter.Body.setAngularVelocity(b2.mb,0);
    Matter.Sleeping.set(b2.mb,false);
    window.__g={S:S2,ball:b1,ball2:b2,cx:cx,ay:ay,by:by,rb:rb};
  }

  // 逐帧 rAF 采样（60Hz）。evaluate 往返 ~110ms、被测周期 ~0.5s ⇒ 只有 2.5 采样/周期，
  // 必然给出拍频假象；页内 rAF 才有 ~28 采样/周期（R83-A 的教训）。
  window.__rec={on:true,n:0,rows:[],
                thMax:-1e9,thMin:1e9,devMax:0,omgMax:0,
                // ⚠ R91 之后「球不自转」不再是「弹簧不施力矩」的干净度量：
                //   高中模式一旦球**接触**到东西，R91 的 highPureRoll 就按「只考虑滚动」
                //   给 ω=vx/R；而高中 μ=0 且无滚动摩擦（R115 起后者整条链已删）⇒ 无耗散
                //   ⇒ 这个 ω 会**永久保留**。
                //   于是「全程 |ω|<1e-6」测的其实是「球有没有落地/撞过」，不是弹簧。
                //   真正要守的是：**首次接触之前**球从未有过自旋（弹簧没给它加力矩）。
                firstTouchN:-1,omgMaxPre:0,
                latMax:0,dirLockSeen:false,autoSeen:false,curMin:1e9,curMax:-1e9};
  (function loop(){
    var R=window.__rec;if(!R||!R.on)return;
    var g=window.__g,S=g.S;
    var th=S.th;
    // 偏离轴的度量：竖直(±90°)时 |cos|=0；水平(0/180°)时 |sin|=0
    var dev=Math.min(Math.abs(Math.sin(th)),Math.abs(Math.cos(th)));
    if(dev>R.devMax)R.devMax=dev;
    if(th>R.thMax)R.thMax=th;
    if(th<R.thMin)R.thMin=th;
    if(S.cur>R.curMax)R.curMax=S.cur;
    if(S.cur<R.curMin)R.curMin=S.cur;
    var lat=Math.abs(g.ball.mb.position.x-g.cx);
    if(lat>R.latMax)R.latMax=lat;
    var om=g.ball.mb.angularVelocity;
    if(Math.abs(om)>R.omgMax)R.omgMax=Math.abs(om);
    // ── 首次接触之前的自旋峰值（弹簧力矩的干净度量，见 __rec 的注释）────────
    var bs=[g.ball]; if(g.ball2)bs.push(g.ball2);
    var touching=false;
    if(MW){
      var PL=MW.engine.pairs.list;
      for(var kk=0;kk<PL.length&&!touching;kk++){
        if(!PL[kk].isActive)continue;
        var pa=PL[kk].bodyA.parent||PL[kk].bodyA,pb=PL[kk].bodyB.parent||PL[kk].bodyB;
        for(var qq=0;qq<bs.length;qq++){if(pa===bs[qq].mb||pb===bs[qq].mb){touching=true;break;}}
      }
    }
    if(touching&&R.firstTouchN<0)R.firstTouchN=R.n;
    if(R.firstTouchN<0){
      for(var q2=0;q2<bs.length;q2++){
        var o2=Math.abs(bs[q2].mb.angularVelocity||0);
        if(o2>R.omgMaxPre)R.omgMaxPre=o2;
      }
    }
    if(S.dirLock){R.dirLockSeen=true;if(S.dirLock.auto)R.autoSeen=true;}
    if(R.rows.length<400)R.rows.push([Math.round(th*18000/Math.PI)/100,
                                      Math.round(lat*10)/10,
                                      Math.round(dev*10000)/10000]);
    R.n++;requestAnimationFrame(loop);
  })();
  return out;
}"""

A_READ = r"""()=>{window.__rec.on=false;
  var g=window.__g,S=g.S,R=window.__rec;
  return {n:R.n,thMax:R.thMax,thMin:R.thMin,devMax:R.devMax,omgMax:R.omgMax,
          omgMaxPre:R.omgMaxPre,firstTouchN:R.firstTouchN,
          latMax:R.latMax,curMin:R.curMin,curMax:R.curMax,
          dirLockSeen:R.dirLockSeen,autoSeen:R.autoSeen,
          thEnd:S.th,cur:S.cur,len:S.len,dirLock:!!S.dirLock,PHYS_MODE:PHYS_MODE};}"""


# ---------------------------------------------------------------- B 组：段数自适应
B_QUERY = r"""(Rs)=>{
  function nOf(R){var o=shapeOutline('ring',0,0,2*R,2*R);return o.pts.length;}
  var out={pp:OUTLINE_PP_MAX,lo:OUTLINE_MIN_SIDES,hi:OUTLINE_MAX_SIDES,
           circleSides:CIRCLE_SIDES,sides:{}};
  for(var i=0;i<Rs.length;i++)out.sides[Rs[i]]=nOf(Rs[i]);
  return out;
}"""

# R=300 的建体几何（600x600 拖拽 ⇒ rad=300）。与 _probe_r82.py 的 A_GEOM 同口径，
# 只把半径从 100 换成 300 —— 因为「段数随半径变」这件事只有在大环上才看得见。
B_GEOM = r"""()=>{
  var out={};
  var o=shapeOutline('ring',300,100,900,700);
  out.rad=o.rad; out.nPts=o.pts.length; out.circleSides=CIRCLE_SIDES;
  var cx=600, cy=400;
  var rr=[],mid=[];
  for(var i=0;i<o.pts.length;i++){
    var p=o.pts[i],q=o.pts[(i+1)%o.pts.length];
    rr.push(Math.hypot(p[0]-cx,p[1]-cy));
    mid.push(Math.hypot((p[0]+q[0])/2-cx,(p[1]+q[1])/2-cy));
  }
  function mm(a){var lo=1e9,hi=-1e9;for(var k=0;k<a.length;k++){if(a[k]<lo)lo=a[k];if(a[k]>hi)hi=a[k];}return [lo,hi];}
  out.vert=mm(rr); out.chord=mm(mid);

  var B=mkBoundary(o.pts,{shape:'ring',rad:o.rad,closed:true});
  if(!B){out.err='no-body';return out;}
  out.wshape=B.wshape; out.closed=B.closed;
  out.parts=B.mb.parts.length;
  var ro=(B.rad||0)+BND_INK, ri=(B.rad||0)-BND_INK;
  out.wantOut=ro; out.wantIn=ri; out.INK=BND_INK;
  var nMark=0;
  for(var i2=1;i2<B.mb.parts.length;i2++){
    var P=B.mb.parts[i2];
    if(P._ringOut===ro&&P._ringIn===ri)nMark++;
  }
  out.nMark=nMark;
  // 每根矩形在**径向**上的覆盖（把顶点投影到「环心→part 中心」的单位向量上）。
  // 矩形的角点比面多探出 √(hw²+…) 一点，直接看顶点到环心距离是不行的。
  var fMin=1e9,fMax=-1e9;
  for(var q2=1;q2<B.mb.parts.length;q2++){
    var P2=B.mb.parts[q2];
    var vx=P2.position.x-B.mb.position.x, vy=P2.position.y-B.mb.position.y;
    var vl=Math.hypot(vx,vy)||1e-12; vx/=vl; vy/=vl;
    for(var k2=0;k2<P2.vertices.length;k2++){
      var t=(P2.vertices[k2].x-B.mb.position.x)*vx+(P2.vertices[k2].y-B.mb.position.y)*vy;
      if(t<fMin)fMin=t; if(t>fMax)fMax=t;
    }
  }
  out.faceMin=fMin; out.faceMax=fMax;
  return out;
}"""

# 负对照：只注入一处差异（OUTLINE_PP_MAX 抬到 1e9 ⇒ 反解出的 n<48 ⇒ 走下限 ⇒ 退回旧的固定 48 段）。
# 同一轮里立刻复原，并断言复原成功 —— 注入是空操作 / 忘了复原，都不许它悄悄影响后面的断言。
B_NEG = r"""()=>{
  var before=outlineSides(300);
  var keep=OUTLINE_PP_MAX;
  OUTLINE_PP_MAX=1e9;
  var after=outlineSides(300);
  var n=shapeOutline('ring',300,100,900,700).pts.length;
  OUTLINE_PP_MAX=keep;
  return {before:before,after:after,npts:n,restored:(outlineSides(300)===before),
          keep:keep};
}"""


def expect_sides(R, pp, lo=48, hi=256):
    """由公式现算期望段数 —— 不写死任何常量（段数已不是常量）。"""
    n = math.ceil(math.pi * math.sqrt(R / (2.0 * pp)))
    if n <= lo:
        return lo
    if n > hi:
        n = hi
    return n


def dev_pp(R, n):
    """ρ(θ) 的折线感峰峰 = R·(1/cos(π/N) − 1)（R83 修正：ρ 是弦心距，没有 2 倍）。"""
    return R * (1.0 / math.cos(math.pi / n) - 1.0)


def deg(r):
    return r * 180.0 / 3.14159265358979


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html) as s:
        pg = s.page

        # ================================================================ A
        sec("A  ① 高中模式弹簧「只能竖直/水平」在连接物体后仍然成立")
        # (tag, mode, pull, phmode, negative)
        arms = [("A1 hang 空中吊球", "hang", 60.0, "high", False),
                ("A2 two  两球相连", "two", 80.0, "high", False),
                ("A3 负对照 uni 同夹具", "hang", 60.0, "uni", True)]
        for tag, mode, pull, phmode, neg in arms:
            pg.goto(s.url)
            pg.wait_for_timeout(700)
            st = pg.evaluate(A_FIX, {"cx": 700, "ay": 200.0, "by": 400.0, "rb": 22.0,
                                     "mode": mode, "pull": pull, "phmode": phmode})
            print("\n  arm %s（PHYS_MODE=%s，横向拉开 %.0fpx 后放手）" % (tag, phmode, pull))
            if "err" in st:
                s.chk("%s A0 夹具建体成功" % tag, False, str(st))
                continue
            # C0 自证：建好那一刻的方向、锁、长度 —— 以及夹具真的把球挪走了
            print("    建好时: th0=%.2f° len0=%.1f cur0=%.1f dirLock=%s auto=%s"
                  % (deg(st["th0"]), st["len0"], st["cur0"], st["dirLock0"], st["auto0"]))
            s.chk("%s A0 夹具自证：竖直弹簧（th0=90.00°±0.01）" % tag,
                  abs(deg(st["th0"]) - 90.0) < 0.01, "th0=%.4f°" % deg(st["th0"]))
            s.chk("%s A0 夹具自证：弹簧两端都拴上了（cur0>0 且 len0>0）" % tag,
                  st["cur0"] > 0 and st["len0"] > 0,
                  "cur0=%.2f len0=%.2f" % (st["cur0"], st["len0"]))
            pg.wait_for_timeout(3000)
            r = pg.evaluate(A_READ)
            cur_span = r["curMax"] - r["curMin"]
            print("    采样 %d 帧：th %.2f°~%.2f°，偏离轴 max=%.4f，横移 max=%.1fpx，"
                  "|ω| max=%.3f，弹簧长度 %.1f~%.1f（跨度 %.2f）"
                  % (r["n"], deg(r["thMin"]), deg(r["thMax"]), r["devMax"], r["latMax"],
                     r["omgMax"], r["curMin"], r["curMax"], cur_span))
            print("    末态 th=%.2f° cur=%.1f dirLock=%s" % (deg(r["thEnd"]), r["cur"], r["dirLock"]))
            # 夹具活着（两条臂都要，负对照也要 —— 否则「没动」会被读成「锁住了」）
            s.chk("%s A0 夹具自证：球真的被拉出去并运动过（横移 max > 10px）" % tag,
                  r["latMax"] > 10.0, "横移 max=%.1fpx" % r["latMax"])
            if not neg:
                s.chk("%s A1 dirLock 是**自动**挂上的（makeSpring 在高中模式补的）" % tag,
                      st["dirLock0"] and st["auto0"],
                      "dirLock=%s auto=%s" % (st["dirLock0"], st["auto0"]))
                s.chk("%s A2 th 全程恒为 90.00°（偏离轴 < 1e-3；修复前实测 0.6772 = 摆到 45°）" % tag,
                      r["devMax"] < 1e-3,
                      "偏离轴 max=%.4f  th 范围 %.2f°~%.2f°"
                      % (r["devMax"], deg(r["thMin"]), deg(r["thMax"])))
                s.chk("%s A3 全程 dirLock 都在（且是 auto 的那种）" % tag,
                      r["dirLockSeen"] and r["autoSeen"],
                      "dirLockSeen=%s autoSeen=%s" % (r["dirLockSeen"], r["autoSeen"]))
                # 防退化：锁的是**方向**，不是把弹簧做成刚性杆
                s.chk("%s A4 弹簧仍能伸缩（长度跨度 > 2px ⇒ 没被锁成刚性杆）" % tag,
                      cur_span > 2.0, "长度跨度=%.2fpx（%.1f~%.1f）"
                      % (cur_span, r["curMin"], r["curMax"]))
                # 高中模式无力矩：弹簧力沿连线过质心 ⇒ 球不该被转起来。
                # ⚠ 判据口径（2026-09-17 深夜，R91 之后）：只认**首次接触之前**的 |ω|。
                #   R91 落地/碰撞后按「高中只考虑滚动」写入 ω=vx/R 且无耗散通道保留它，
                #   所以「全程 |ω|<1e-6」测的是「球有没有碰过东西」，不再测弹簧力矩。
                #   对照实测（同夹具、同轨迹）：R91_pre 上球落到底 ω 恒 0；新产品上
                #   落地后 ω=0.031 恒定 —— 差别全在 R91，与弹簧无关（_diag_r91c_contact.py）。
                s.chk("%s A5 弹簧不给球加力矩（首次接触前 |ω| < 1e-6）" % tag,
                      r["omgMaxPre"] < 1e-6,
                      "接触前 |ω| max=%.3e（首次接触于第 %d 帧；全程 |ω| max=%.3e 含落地滚动，R91 起）"
                      % (r["omgMaxPre"], r["firstTouchN"], r["omgMax"]))
            else:
                # 负对照：同夹具只换 PHYS_MODE。它必须**红**，否则 A2 的绿说明不了任何事。
                s.chk("%s A3 负对照：uni 模式同夹具下弹簧**确实会斜**（偏离轴 > 0.05）" % tag,
                      r["devMax"] > 0.05,
                      "偏离轴 max=%.4f（若 ≈0，说明 A2 的绿是夹具把 th 冻住了，不是产品锁轴）"
                      % r["devMax"])
                s.chk("%s A3 负对照：uni 模式下没有自动锁（dirLock0=False）" % tag,
                      (not st["dirLock0"]), "dirLock=%s auto=%s" % (st["dirLock0"], st["auto0"]))

        # ================================================================ B
        sec("B  ③ 圆环段数按半径自适应（R≤140 逐位兼容旧基线）")
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        Rs = [20, 80, 100, 140, 141, 200, 300, 600, 1000, 2000]
        q = pg.evaluate(B_QUERY, Rs)
        pp, lo, hi, cs = q["pp"], q["lo"], q["hi"], q["circleSides"]
        sides = {int(k): q["sides"][k] for k in q["sides"]}
        print("  OUTLINE_PP_MAX=%s  MIN=%s  MAX=%s  CIRCLE_SIDES=%s" % (pp, lo, hi, cs))
        print("  段数表（实测 / 由公式现算的期望 / 偏差峰峰）：")
        for R in Rs:
            n = sides[R]
            print("     R=%-5d n=%-4d 期望=%-4d dev=%.4f px"
                  % (R, n, expect_sides(R, pp, lo, hi), dev_pp(R, n)))
        # B1 派生量 == 由公式推导的期望值（夹具自证：防止「公式改了但断言没跟」）
        bad = [R for R in Rs if sides[R] != expect_sides(R, pp, lo, hi)]
        s.chk("B1 段数 == 由 OUTLINE_PP_MAX 公式现算的期望（全部 %d 个半径）" % len(Rs),
              not bad, "不符的半径=%s" % bad)
        # B2 兼容守卫 —— 把「旧断言为什么不用改」写成显式契约
        s.chk("B2a CIRCLE_SIDES 仍 = 48（旧探针引用的常量口径没被动过）", cs == 48,
              "CIRCLE_SIDES=%s" % cs)
        s.chk("B2b R=80 与 R=100 的环仍**精确** 48 段（_probe_r82.py 的 A3/A4/A5/B5 因此原样通过）",
              sides[80] == 48 and sides[100] == 48,
              "R80=%d R100=%d（曾因 `return n|1` 变成 49 / 51）" % (sides[80], sides[100]))
        # B3 偏差上限：这才是「接近圆」的量化落点
        over = [(R, sides[R], dev_pp(R, sides[R])) for R in Rs
                if sides[R] > lo and dev_pp(R, sides[R]) > pp * 1.05]
        s.chk("B3 所有「已自适应」的半径偏差峰峰 ≤ PP_MAX×1.05（= %.4f px）" % (pp * 1.05),
              not over, "超限=%s" % [(R, n, round(d, 4)) for R, n, d in over])
        # B4 单调不减（防止分支写反导致大圆反而段数更少）
        seq = [sides[R] for R in sorted(Rs)]
        s.chk("B4 段数随半径单调不减", all(seq[i] <= seq[i + 1] for i in range(len(seq) - 1)),
              "seq=%s" % seq)
        # B5 渲染 = 碰撞（段数变了，但这条纪律不能变）
        g = pg.evaluate(B_GEOM)
        if "err" in g:
            s.chk("B5 R=300 建体成功", False, str(g))
        else:
            print("  R=300：nPts=%d parts=%d 顶点半径 %.4f~%.4f（跨度 %.2e）"
                  " 弦中点 %.4f~%.4f"
                  % (g["nPts"], g["parts"], g["vert"][0], g["vert"][1],
                     g["vert"][1] - g["vert"][0], g["chord"][0], g["chord"][1]))
            print("           径向覆盖 [%.4f, %.4f]  期望 [%.4f, %.4f]（BND_INK=%.4f）"
                  % (g["faceMin"], g["faceMax"], g["wantIn"], g["wantOut"], g["INK"]))
            s.chk("B5a R=300 ⇒ 71 段（不是 48）", g["nPts"] == expect_sides(300, pp, lo, hi) == 71,
                  "nPts=%d" % g["nPts"])
            s.chk("B5b pts 是**规则** 71 边形（顶点半径跨度 < 1e-6 px）",
                  (g["vert"][1] - g["vert"][0]) < 1e-6, "跨度=%.3e px" % (g["vert"][1] - g["vert"][0]))
            s.chk("B5c 弦中点半径 == rad（外接多边形约定：弦中点才落在 rad 上）",
                  abs(g["chord"][0] - g["rad"]) < 1e-6 and abs(g["chord"][1] - g["rad"]) < 1e-6,
                  "弦中点=%.6f rad=%.6f" % (g["chord"][0], g["rad"]))
            s.chk("B5d 复合体 = 1 根 + 71 个 part", g["parts"] == g["nPts"] + 1,
                  "parts=%d nPts=%d" % (g["parts"], g["nPts"]))
            s.chk("B5e 每个 part 都带 _ringOut/_ringIn", g["nMark"] == g["nPts"],
                  "nMark=%d / %d" % (g["nMark"], g["nPts"]))
            s.chk("B5f 每根矩形的径向覆盖 = [rad−BND_INK, rad+BND_INK]（画出来的线 = 唯一的实体）",
                  abs(g["faceMin"] - g["wantIn"]) < 0.002 and abs(g["faceMax"] - g["wantOut"]) < 0.002,
                  "实测 [%.4f, %.4f] 期望 [%.4f, %.4f]"
                  % (g["faceMin"], g["faceMax"], g["wantIn"], g["wantOut"]))
        # B6 负对照：只注入一处差异
        nz = pg.evaluate(B_NEG)
        s.chk("B6a 负对照注入生效：OUTLINE_PP_MAX=1e9 ⇒ outlineSides(300)=48",
              nz["after"] == 48, "注入后=%s（若不是 48，这臂在量空气）" % nz["after"])
        s.chk("B6b 负对照下 R=300 的偏差 %.4f px > 上限 %.4f px（⇒ B3 有判别力）"
              % (dev_pp(300, 48), pp * 1.05),
              dev_pp(300, 48) > pp * 1.05, "dev(48)=%.4f" % dev_pp(300, 48))
        s.chk("B6c 注入已复原（outlineSides(300) 回到 %d）" % nz["before"], nz["restored"],
              "keep=%s restored=%s" % (nz["keep"], nz["restored"]))

        # ================================================================ Z
        sec("Z  全局")
        s.chk("Z1 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:3]))
        print("\nR83_ALL_OK:", not s.failed)
        if s.failed:
            print("FAILED:", s.failed)


if __name__ == "__main__":
    main()
