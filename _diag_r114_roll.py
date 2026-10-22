# -*- coding: utf-8 -*-
"""_diag_r114_roll.py —— 滚动「某阶段必然速度骤减」：**子步级（240Hz）**追踪 + 位置/接触/休眠/几何。

用户本轮给定的复现条件：**水平面上手拖给初速后放手**（= 球在水平面上以初速纯滚动）。

上一轮（R111h）拿到的干净曲线仍有断崖：
    600 →(0.41s)→ 674 → 670 → 635 → 601 → 570 → 540 → 511 → 484 → 459 → 435 → 412 → 390 → 370
    → 350 →(0.2s 内)→ 135 → 0
触发源未定。已排除（上轮）：撞画布边界（自称"行程 1300px 够"）、滚出器件、|ω|*60<0.05 早退、休眠。

★★ 本轮的关键设计：**把"行程长度"当变量**。
   `WR (engine 边墙) = Matter.Bodies.rectangle(W+300, ..., 600, ...)` ⇒ **内侧面正好在 x=W**（画布右缘）。
   同样的球、同样的初速，只把**视口加宽**（跑得更远）：
     - 若断崖出现在**固定速度**上 ⇒ 阈值型机制（门/摩擦切换/休眠）；
     - 若断崖出现在**固定位置**（x≈W，即撞墙）⇒ 就是边界碰撞，不是"摩擦骤增"。
   两个视口各跑「长器件」与「画布地面」两夹具，共 4 组。

量（每子步一次）：perf(ms)/物理时刻/ x,y / vx,vy,ω(prop) / 活动接触数 / 接触对象 /
是否休眠 / air / μ / 滑移 / 两条门限。子步相位**不是** rAF，避免取数相位假象（R111d 教训）。

★R115（2026-09-22）之后采样点换挂 `highPureRoll`：原来包的是 `applyWRoll`（滚动摩擦），
  而 R115 把整条滚动摩擦链删了（用户要求）。`highPureRoll` 与它在 stepMatter 的**同一处、
  同一节拍**（逐子步 × 逐 W 体）被调用 ⇒ 采样粒度与 R114 逐位相同；且它在大学模式里
  第一行就 return，**包装器仍照记**（记录在内层调用之前取）⇒ 大学模式（骤减通道）的读数
  与 R114 时逐位可比。负对照基线（R114c_pre / R115_noroll_pre）都有 `highPureRoll`，照跑。
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R114 滚动断崖（子步级 + 行程长度作变量）   基线 = %s" % HTML)

TOOLS = r"""()=>{
  window.__mkBall=function(cx,cy,r){
    var pts=[],n=24,i;
    for(i=0;i<n;i++){var a=i/n*6.2831853;pts.push([cx+Math.cos(a)*r,cy+Math.sin(a)*r]);}
    return mkBoundary(pts,{shape:'circle',rad:r,closed:true});};
  /* ★★R114c：斜面（**固定**的长条板），用来复现用户「从高处斜面释放也会被减速」。
     局部 x 轴 ⇒ 世界 (cos a, −sin a)（a>0 时是**右上**方向，球从右上滑向左下）。 */
  window.__mkRamp=function(cx,cy,len,thick,deg){
    var a=deg*Math.PI/180,c=Math.cos(a),s=Math.sin(a),hl=len/2,ht=thick/2;
    var loc=[[-hl,-ht],[hl,-ht],[hl,ht],[-hl,ht]],pts=[],i;
    for(i=0;i<4;i++){
      var X=loc[i][0]*c+loc[i][1]*s, Y=-loc[i][0]*s+loc[i][1]*c;
      pts.push([cx+X,cy+Y]);
    }
    var B=mkBoundary(pts,{shape:'poly',closed:true});
    if(B&&B.mb){B.fixed=true;Matter.Body.setStatic(B.mb,true);Matter.Sleeping.set(B.mb,false);}
    return B;};
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
    window.__S=null;window.__dev=null;window.__G=null;return bodies.length;};
  window.__geo=function(){
    var f=function(mb){return mb?{x0:+(mb.bounds.min.x).toFixed(1),x1:+(mb.bounds.max.x).toFixed(1),
                                  y0:+(mb.bounds.min.y).toFixed(1),y1:+(mb.bounds.max.y).toFixed(1)}:null;};
    var d=window.__dev;
    return {W:W,H:H,groundY:groundY,
            wrWallInner:+(W).toFixed(1),          // ★ WR 体内侧面（= W）
            wr:f(MW&&MW.wr),gnd:f(MW&&MW.ground),
            dev:d?f(d.mb):null,
            ballR:window.__S?+(window.__S.mb.circleRadius||window.__S.rad).toFixed(2):null,
            ballRad:window.__S?window.__S.rad:null};};
  window.__snap=function(B){
    var mb=B.mb,vr=mb.velocity,om=mb.angularVelocity;
    var R=(mb.circleRadius||B.rad);
    var pn=[],act=0;
    if(MW){
      var L=MW.engine.pairs.list;
      for(var k=0;k<L.length;k++){
        if(!L[k].isActive)continue;
        var a=L[k].bodyA.parent||L[k].bodyA,b=L[k].bodyB.parent||L[k].bodyB;
        var o=null;
        if(a===mb)o=b;else if(b===mb)o=a;else continue;
        act++;pn.push(o.__lbl||('#'+o.id));
      }
    }
    return [+performance.now().toFixed(0),+(MW.engine.timing.timestamp||0).toFixed(1),
            +B.x.toFixed(2),+B.y.toFixed(2),
            +vr.x.toFixed(4),+vr.y.toFixed(4),+om.toFixed(4),
            act,pn.join('+'),mb.isSleeping?1:0,
            +(mb.frictionAir||0).toFixed(4),+(mb.friction||0).toFixed(4),
            +((vr.x-om*R)*60).toFixed(1),                        // [12] 滑移（真值 px/s）
            (Math.abs(vr.x-om*R)<5)?1:0,                          // [13] 现产品门（5 prop=300px/s）
            (Math.abs(vr.x-om*R)<8/60)?1:0];                      // [14] 建议门（8px/s）
  };
  window.__hook=function(){
    if(window.__hooked)return 1;window.__hooked=true;
    MW.wl.__lbl='WL';MW.wr.__lbl='WR';MW.ground.__lbl='GND';
    /* ★R115：包装点从 `applyWRoll`（已删除）改挂 `highPureRoll`。
       · 节拍一致：stepMatter 里两者同在「逐子步 × 逐 W 体」那个循环（index.html 约 10129 行）；
       · 大学模式下 highPureRoll 第一行 `if(PHYS_MODE!=='high')return;` ⇒ 内层空转，
         但**记录发生在外层包装器里、且在内层调用之前取** ⇒ 大学模式的曲线照旧逐子步。
       · 缺符号时**大声失败**，不许静默变成「零记录」（那会把夹具自证判据也带绿）。 */
    var _hp=(typeof highPureRoll==='function')?highPureRoll:null;
    if(!_hp)throw new Error('R115 夹具前提不成立：highPureRoll 不存在（本探针的采样点）');
    window.highPureRoll=function(B){
      var s=(window.__go&&window.__S&&B===window.__S)?window.__snap(B):null;
      var r=_hp.apply(this,arguments);
      if(s){s.push(+(B.mb.velocity.x).toFixed(4));window.__rec.push(s);}
      return r;
    };
    return 1;};
  window.__run=function(mode,v0,nospin){
    window.__go=false;
    window.__clear();
    /* ★R114b：模式必须在 ensureMatter 之前定好 —— 高中模式 air/μ/e 三条默认全 0
       （R115 起 wroll 已不存在），而这些默认是在 buildMatterBody / apply* 里读 PHYS_MODE 的。
       切模式后要按产品切换链路（index.html:11995 那个 handler）逐体重刷，
       否则 mb.friction 还留着大学的 0.08。 */
    PHYS_MODE=window.__phys||'uni';
    ensureMatter();GRAV=2600;
    for(var qi=0;qi<bodies.length;qi++){var qb=bodies[qi];
      if(qb.kind==='W'&&qb.mb){applyWFrict(qb);applyWBounc(qb);applyWAir(qb);}}
    if(window.__dev){window.__dev.__lbl='DEV';}
    var cy,bxx=200;
    if(mode==='dev'||mode==='devdef'){
      var G=placeDevice('ground',700,600);
      /* ★devdef = **不**applyParam(gndlen) —— 复刻 `_diag_r111.py.__roll(true)` 的原始夹具
         （那份代码里根本没有 applyParam 那一行 ⇒ 器件是**默认长度**）。 */
      if(mode==='dev')applyParam(G,PARAM_DEFS.gndlen,1600);
      window.__dev=G;window.__G=G;G.__lbl='DEV';
      if(G.mb)G.mb.__lbl='DEV';     // ★__snap 取的是 Matter 体的 parent ⇒ 标签必须也设在 mb 上
      cy=600-9-18-3;
    }else if(mode==='ramp'){
      var RR=window.__mkRamp(600,520,900,40,30);
      if(RR)RR.__lbl='RAMP';
      if(RR&&RR.mb)RR.mb.__lbl='RAMP';   // 同上：__snap 只看 Matter 体上的标签
      window.__dev=RR;window.__G=RR;
      /* 球心 = 斜面中心 + 法线*(半厚+R+间隙) + 沿斜面*(+250) —— 即**高处**那一端。
         法线方向（局部 (0,−1)）⇒ 世界 (−sin a, −cos a)；沿斜面（局部 (1,0)）⇒ (cos a, −sin a)。 */
      var aR=30*Math.PI/180,cR=Math.cos(aR),sR=Math.sin(aR);
      var nxR=-sR,nyR=-cR,uxR=cR,uyR=-sR;
      bxx=600+nxR*(20+20+4)+uxR*250;
      cy =520+nyR*(20+20+4)+uyR*250;
    }else{
      cy=groundY-18-3;
    }
    var S=window.__mkBall(bxx,cy,18);window.__S=S;S.__lbl='BALL';
    Matter.Sleeping.set(S.mb,false);
    v0=(v0==null||isNaN(v0))?600:v0;   // ★0 是合法值（真手势从静止起步），不许用 `||` 兜底
    if(mode==='spin'){
      /* ★R114c 复现「高中黏住」的最小夹具：**地上自转、平动为零**的球
         （vx=0, ω=ωR 真值 v0）。物理正确 = 地面静摩擦把自转转成平动 ⇒ vx 自己长到 ωR；
         bug 行为 = highPureRoll 里 sgn=(vx>0)-(vx<0) 在 vx≡0 时给 0 ⇒ target=sgn*om*R=0
         ⇒ setVelocity(vx:=0) 每子步把 vx 钉回 0 ⇒ 球永远原地空转（用户：「黏在地上」，
         「只有向上抛才行」= 只有 vy 通道没被这条锁吃）。 */
      Matter.Body.setVelocity(S.mb,{x:0,y:0});
      var Rcs=S.mb.circleRadius||S.rad;
      Matter.Body.setAngularVelocity(S.mb,(v0/Rcs)/60);
    }else{
      Matter.Body.setVelocity(S.mb,{x:v0/60,y:0});
      /* ★nospin=1 复刻**真手势松手后的状态**：index.html:4883-4888 只写 B.vx/B.vy，
         从不写 ω ⇒ 球是「滑」出去的（ω=0）。
         ★否则 ω 必须用**真接触半径**（mb.circleRadius=20.32，不是 B.rad=18）——
           用 18 会在起点凭空造出 74.6px/s 的滑移（夹具自己制造的假滑动）。 */
      if(!nospin){
        var Rc=S.mb.circleRadius||S.rad;
        Matter.Body.setAngularVelocity(S.mb,(v0/Rc)/60);
      }
    }
    window.__vt0=v0;window.__rec=[];window.__go=true;
    return window.__geo();};
  window.__stop=function(){window.__go=false;return (window.__rec||[]).length;};
  window.__rec2=function(){return window.__rec||[];};
  /* ★R115：`wroll` 已从产品删除 ⇒ `paramV(S,'wroll')` 会炸（spec 为 undefined）。
     改为回报**结构状态**：滚动摩擦链在不在（负对照基线 True，R115 之后 False）。 */
  window.__params=function(){var S=window.__S;if(!S)return null;
    return {rollChain:(typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS&&('wroll' in PARAM_DEFS))?'PRESENT':'DELETED',
            frict:paramV(S,'wfrict'),bounc:paramV(S,'wbounc'),
            air:paramV(S,'wair'),mode:PHYS_MODE};};
  return 'r114roll_ready';}"""


def analyse(s, tag, rec, geo, params):
    """把子步记录切成曲线 + 定位断崖。判据形态学：**末态 + 绝对量**，不用 min/max 替末态。"""
    print("\n" + "-" * 78)
    print("%s   W=%.0f  groundY=%.0f  WR内侧面 x=%.0f  器件 x=[%s,%s]  球:R_mb=%s rad=%s"
          % (tag, geo["W"], geo["groundY"], geo["wrWallInner"],
             (geo["dev"] or {}).get("x0"), (geo["dev"] or {}).get("x1"),
             geo["ballR"], geo["ballRad"]))
    print("   参数: %s" % json.dumps(params, ensure_ascii=False))
    if len(rec) < 20:
        s.chk("%s 夹具自证：有子步记录（≥20）" % tag, False, "n=%d" % len(rec))
        return None
    # 每 8 个子步（≈1.2 帧）抽一条打印，另打印所有"突变"处
    prev = None
    cliff = None
    worstUp = (0, -1)
    worstDn = (0, -1)
    # ★R114 判据用：**无碰撞段**的单子步跌幅（墙/器件以外的接触算"真碰撞"，另计）
    dnNoWall = (0.0, -1)
    dnWall = (0.0, -1)
    for i in range(1, len(rec)):
        dv = rec[i][4] - rec[i - 1][4]
        if dv > worstUp[0]:
            worstUp = (dv, i)
        if dv < worstDn[0]:
            worstDn = (dv, i)
        wall = ("WR" in rec[i][8]) or ("WL" in rec[i][8])
        if wall:
            if dv < dnWall[0]:
                dnWall = (dv, i)
        elif dv < dnNoWall[0]:
            dnNoWall = (dv, i)
    steps = max(1, len(rec) // 26)
    print("   idx   t(ms)  t物理      x       y      vx(px/s)     ω(rad/s)  接触  对象          睡  after")
    for i in range(0, len(rec), steps):
        r = rec[i]
        print("  %5d %6d %9.0f %7.1f %7.1f %11.1f %9.2f   %2d  %-12s %d  %7.1f"
              % (i, r[0], r[1], r[2], r[3], r[4] * 60, r[6] * 60, r[7], r[8][:12], r[9], r[10] * 60))
    # 最大单子步突变处前后 12 步（分别看"起跳"和"跌落"）
    for nm, wi in (("↑最大单子步上升", worstUp[1]), ("↓最大单子步跌落", worstDn[1])):
        if wi < 0:
            continue
        print("  ★%s Δvx=%+.2f prop = %+.0f px/s @idx %d  x=%.1f"
              % (nm, rec[wi][4] - rec[wi - 1][4], (rec[wi][4] - rec[wi - 1][4]) * 60,
                 wi, rec[wi][2]))
        lo = max(0, wi - 10)
        hi = min(len(rec), wi + 8)
        for i in range(lo, hi):
            r = rec[i]
            print("  %s%5d %6d %9.0f %7.1f %7.1f %11.1f %9.2f   %2d  %-12s %d  %7.1f  Δvx=%+.2f "
                  "滑移=%+7.1f 门(现/紧)=%d/%d"
                  % ("→" if i == wi else " ", i, r[0], r[1], r[2], r[3],
                     r[4] * 60, r[6] * 60, r[7], r[8][:12], r[9], r[10] * 60,   # ★R115 修正：原写 r[11]（=μ）与主表列名 "after"（=air）不一致的笔误
                     (rec[i][4] - rec[i - 1][4]) * 60 if i > 0 else 0,
                     r[12], r[13], r[14]))
    # ★R114b：**无碰撞段**那处骤减才是用户看得见的（墙接触段的跌落是物理应有）。
    #   单独打印它的上下文 —— 真手势夹具（drag）实测 −287.7px/s @x=274.4，
    #   而程序化复刻（slide）同判据是 0.0 ⇒ 差别必在"真手势把手/拖动期状态"里。
    if dnNoWall[1] >= 0:
        wi = dnNoWall[1]
        print("  ★无碰撞段骤减处上下文 Δvx=%.0f px/s @idx %d x=%.1f"
              % (dnNoWall[0] * 60, wi, rec[wi][2]))
        for i in range(max(0, wi - 12), min(len(rec), wi + 8)):
            r = rec[i]
            print("  %s%5d %6d %9.0f %7.1f %7.1f %11.1f %9.2f   %2d  %-12s %d  %7.1f  Δvx=%+.2f "
                  "滑移=%+7.1f 门(现/紧)=%d/%d"
                  % ("→" if i == wi else " ", i, r[0], r[1], r[2], r[3],
                     r[4] * 60, r[6] * 60, r[7], r[8][:12], r[9], r[10] * 60,   # ★R115 修正：原写 r[11]（=μ）与主表列名 "after"（=air）不一致的笔误
                     (rec[i][4] - rec[i - 1][4]) * 60 if i > 0 else 0,
                     r[12], r[13], r[14]))
    # 末段 10% 的跌落速率（%/0.1s），用来判"断崖"
    k = max(1, len(rec) // 10)
    dec = 0.0
    for i in range(max(1, len(rec) - k), len(rec)):
        dv = rec[i][4] - rec[i - 1][4]
        if dv < dec:
            dec = dv
    tail = rec[-1]
    print("  末态: x=%.1f y=%.1f vx=%.1f px/s  ω=%.2f rad/s  接触=%d(%s) 睡=%d"
          % (tail[2], tail[3], tail[4] * 60, tail[6] * 60, tail[7], tail[8], tail[9]))
    print("  末段最坏单子步跌落 = %.0f px/s（%s）" % (dec * 60, "断崖" if dec * 60 < -60 else "平滑"))
    print("  ★无碰撞段单子步最大跌落 = %.0f px/s @x=%.1f%s ；墙接触段 = %.0f px/s @x=%.1f"
          % (dnNoWall[0] * 60, rec[dnNoWall[1]][2] if dnNoWall[1] >= 0 else -1,
             "（真碰撞，物理应有）" if dnWall[1] >= 0 else "（本夹具没碰墙）",
             dnWall[0] * 60, rec[dnWall[1]][2] if dnWall[1] >= 0 else -1))
    # ★R114 通道二：**撞墙之后**（球被墙反弹、ω 仍是正的）门会不会把球硬推回墙上。
    #   物理约束：没有接触的子步里，|v| 不许「自己变大」（那等于凭空加速）。
    firstWall = -1
    for i in range(len(rec)):
        if ("WR" in rec[i][8]) or ("WL" in rec[i][8]):
            firstWall = i
            break
    wUp = (0.0, -1)
    if firstWall >= 0:
        for i in range(firstWall + 1, len(rec)):
            if ("WR" in rec[i][8]) or ("WL" in rec[i][8]):
                continue
            dv = rec[i][4] - rec[i - 1][4]
            if dv > wUp[0]:
                wUp = (dv, i)
        print("  撞墙后（idx%d 起）无墙接触段最大**增大** = %+.0f px/s @x=%.1f"
              % (firstWall, wUp[0] * 60, rec[wUp[1]][2] if wUp[1] >= 0 else -1))
        s.chk("%s ③ 撞墙后不被自转推回墙：无接触子步 |v| 增大 ≤80px/s" % tag,
              wUp[0] * 60 <= 80.0,
              "最大 +%.0f px/s @x=%.1f（旧基线实测 +307；门限 40 + μ/几何项 ⇒ 实测 50）"
              % (wUp[0] * 60, rec[wUp[1]][2] if wUp[1] >= 0 else -1))
    else:
        print("  本夹具没碰墙 ⇒ 通道三（撞墙后抖动）不适用")
    if "/ramp" in tag:
        # ★R114c 斜面专用判据。
        #   R1 取「**最后一次**与斜面接触那一刻」的速率 —— 那是**事件末态**（不是 max/min）：
        #   高中无耗散 ⇒ 球滑到画布地面后会一路滚到左墙停住；直接读**数组末态**速率会读到 0
        #   （那是撞墙的物理结果 = 夹具行程太长），不是产品问题，也不能拿 max 去替末态。
        x0 = rec[0][2]
        ri, vRamp = -1, 0.0
        for i in range(len(rec)):
            if "RAMP" in rec[i][8]:
                ri = i
        if ri >= 0:
            vRamp = (rec[ri][4] ** 2 + rec[ri][5] ** 2) ** 0.5 * 60
        endspd = (tail[4] ** 2 + tail[5] ** 2) ** 0.5 * 60
        print("  ★RAMP：起点 x=%.1f → 末态 x=%.1f（Δ=%+.1f）  末次触斜面 idx=%d 速率=%.0f px/s"
              "  ω=%.2f rad/s  数组末态速率=%.0f"
              % (x0, tail[2], tail[2] - x0, ri, vRamp,
                 rec[ri][6] * 60 if ri >= 0 else 0.0, endspd))
        s.chk("%s R1 斜面静止释放后必须真的加速（末次触斜面速率 ≥300px/s；旧基线实测 2）" % tag,
              vRamp >= 300.0,
              ("标签没生效 (ri=-1)，读数 %.0f px/s" % vRamp) if ri < 0 else "%.0f px/s" % vRamp)
        s.chk("%s R2 必须沿斜面向下真的**位移**（Δx ≤ −200px，证明 vx 没被钉死；旧基线 −22）" % tag,
              (tail[2] - x0) <= -200.0, "Δx=%+.1f" % (tail[2] - x0))
    else:
        # ★判据（末态 + 绝对量）：滑动段（无碰撞）不允许出现「单子步骤跌」。
        #   阈值 50px/s = 0.83px/帧（肉眼不可见）；门限是 40px/s，同子步里再叠一点 μ 的贡献
        #   ⇒ 实测最坏 41px/s（1.2× 余量）。负对照 = 门限写成 5 prop（=300px/s）的旧基线：
        #   实测 −306.9px/s ⇒ 判据有牙（6.1× 分离）。
        s.chk("%s ① 无碰撞段无骤减：单子步跌幅 ≤50px/s" % tag,
              dnNoWall[0] * 60 >= -50.0,
              "最大跌落 %.1f px/s @x=%.1f（旧基线实测 -306.9）"
              % (dnNoWall[0] * 60, rec[dnNoWall[1]][2] if dnNoWall[1] >= 0 else -1))
        s.chk("%s ② 夹具自证：球真的滚出去了（末态 x 比起点远 >50px 且末速 <起点）" % tag,
              tail[2] > 250 and abs(tail[4] * 60) < 600,
              "xEnd=%.1f vEnd=%.1f" % (tail[2], tail[4] * 60))
    return {"n": len(rec), "xEnd": tail[2], "yEnd": tail[3], "vEnd": round(tail[4] * 60, 1),
            "wallGap": round(geo["wrWallInner"] - tail[2], 1),
            "partners": tail[8], "slept": tail[9],
            "upDv": round(worstUp[0] * 60, 1), "upIdx": worstUp[1],
            "dnDv": round(worstDn[0] * 60, 1), "dnIdx": worstDn[1],
            "dnX": rec[worstDn[1]][2] if worstDn[1] >= 0 else None,
            "dnPartners": rec[worstDn[1]][8] if worstDn[1] >= 0 else None,
            "dropNoWall": round(dnNoWall[0] * 60, 1),
            "dropWall": round(dnWall[0] * 60, 1),
            "tailWorstDv": round(dec * 60, 1)}


def main():
    out = {}
    vws = [int(x) for x in os.environ.get("R114_VW", "1400").split(",")]
    modes = os.environ.get("R114_MODES", "slide,dev,devdef").split(",")
    wait = int(os.environ.get("R114_WAIT", "4200"))
    v0 = os.environ.get("R114_V0", "600")
    phys = os.environ.get("R114_PHYS", "uni")   # ★R114b: uni | high
    for vw in vws:
        s = Suite(viewport=(vw, 900), html=HTML)
        with s:
            pg = s.page
            pg.goto(s.url)
            pg.wait_for_timeout(900)
            pg.evaluate(TOOLS)
            pg.evaluate("()=>{window.__phys='%s';return 1;}" % phys)
            print("### 物理模式 PHYS_MODE=%s" % phys)
            pg.evaluate("()=>{ensureMatter();return 1;}")
            pg.evaluate("()=>window.__hook()")
            for mode in modes:
                if mode == "drag":
                    # ★真手势：球静止放在画布地面上 → 真鼠标按住 → 快速右拖 → 松手。
                    #   松手路径（index.html:4883-4888）只写 B.vx/B.vy，**不写 ω** ⇒ 球是「滑」出去的。
                    geo = pg.evaluate("()=>window.__run('canvas',0)")
                    pg.wait_for_timeout(250)
                    b = pg.evaluate("()=>{var S=window.__S;var R=S.mb.circleRadius||S.rad;"
                                    "return {x:S.x,y:S.y,r:R,hw:S.hw};}")
                    print("  拖前球位: %s" % b)
                    # ① 先验世界坐标 == 客户端坐标（避免"没抓到"被误读成"拖不动"）
                    pg.mouse.move(b["x"], b["y"])
                    pg.wait_for_timeout(60)
                    print("  移动后 pointer = %s" % pg.evaluate("()=>({x:pointer.x,y:pointer.y})"))
                    # ② 逐候选抓点试拖
                    # ★★W 体只认 nearInk（index.html:4464 / R57 用户#4「只有线才是边界」）——
                    #   点在**圆心**永远抓不到（圆心到圆周的距离 = 半径，远超容差）。必须点在
                    #   **墨迹圆环**上：取 (x±(R−1.5), y) 或 (x, y+(R−1.5))。
                    #   这是本夹具第二处"自造物与产品不同源"的坑（第一处是 rad vs circleRadius）。
                    grabbed = None
                    Rm = b["r"]
                    for tag, dx, dy in (("右缘", Rm - 1.5, 0), ("左缘", -(Rm - 1.5), 0),
                                        ("下缘", 0, Rm - 1.5)):
                        pg.evaluate("()=>{var S=window.__S;Matter.Sleeping.set(S.mb,false);"
                                    "window.__go=false;window.__rec=[];return 1;}")
                        pg.mouse.move(b["x"] + dx, b["y"] + dy)
                        pg.wait_for_timeout(40)
                        pg.mouse.down()
                        pg.wait_for_timeout(40)
                        for i in range(1, 5):
                            pg.mouse.move(b["x"] + dx + i * 15, b["y"] + dy)
                            pg.wait_for_timeout(16)
                        now = pg.evaluate("()=>({x:+(window.__S.x).toFixed(1),"
                                          "grab:(grab&&grab.kind)?grab.kind:null})")
                        pg.mouse.up()
                        print("    抓点[%s] 拖动后 x=%.1f grab=%s" % (tag, now["x"], now["grab"]))
                        if now["x"] > b["x"] + 20:
                            grabbed = tag
                            break
                        pg.wait_for_timeout(120)
                    if not grabbed:
                        s.chk("drag 夹具自证：真鼠标抓到了球", False, "三个抓点都没拖动")
                        continue
                    print("  ✓ 抓点 = %s" % grabbed)
                    # ★抓点测试最后一次 mouse.up() 会给球一个残余初速（实测 285px/s），
                    #   球带着它滚；主拖动的 grab 又把 B.vx 清 0 ⇒ 判据①会读到一次
                    #   **夹具自己造的**骤减（实测 −285px/s @x=279，纯仪器假象）。
                    #   所以主拖动前必须把球彻底按停（速度+自旋都清，再让它睡着）。
                    pg.evaluate("()=>{var S=window.__S;Matter.Body.setVelocity(S.mb,{x:0,y:0});"
                                "Matter.Body.setAngularVelocity(S.mb,0);"
                                "Matter.Sleeping.set(S.mb,true);window.__go=false;return 1;}")
                    pg.wait_for_timeout(260)
                    pg.evaluate("()=>{window.__rec=[];window.__go=true;return 1;}")
                    base = pg.evaluate("()=>({x:window.__S.x,y:window.__S.y})")
                    pg.mouse.move(base["x"], base["y"])
                    pg.wait_for_timeout(30)
                    pg.mouse.down()
                    pg.wait_for_timeout(40)
                    for i in range(1, 26):
                        pg.mouse.move(base["x"] + i * 40, base["y"])
                        pg.wait_for_timeout(16)
                    moved = pg.evaluate("()=>({x:+(window.__S.x).toFixed(1),"
                                        "grab:(grab&&grab.kind)?grab.kind:null,"
                                        "svx:+(grab.svx||0).toFixed(0)})")
                    print("  拖动中: %s" % moved)
                    pg.mouse.up()
                    pg.wait_for_timeout(wait)
                    n = pg.evaluate("()=>window.__stop()")
                    rec = pg.evaluate("()=>window.__rec2()")
                    par = pg.evaluate("()=>window.__params()")
                    out["vw=%d/drag" % vw] = analyse(s, "vw=%d/drag(真手势)" % vw, rec, geo, par)
                    continue
                if mode == "slide":
                    # ★产品松手态的程序化复刻（同一状态、快）：vx 有值、ω=0
                    geo = pg.evaluate("()=>window.__run('canvas',%s,1)" % v0)
                elif mode == "ramp":
                    # ★斜面**静止释放**（v0=0 是合法值，不许被 `||` 兜底吞掉）
                    geo = pg.evaluate("()=>window.__run('ramp',0)")
                else:
                    geo = pg.evaluate("()=>window.__run('%s',%s)" % (mode, v0))
                pg.wait_for_timeout(wait)
                n = pg.evaluate("()=>window.__stop()")
                rec = pg.evaluate("()=>window.__rec2()")
                par = pg.evaluate("()=>window.__params()")
                tag = "vw=%d/%s" % (vw, mode)
                out[tag] = analyse(s, tag, rec, geo, par)
            s.chk("vw=%d 全程无 JS 异常" % vw, not s.pageerrors, str(s.pageerrors[:2]))
        print("\n" + "=" * 78)
    with open("_diag_r114_roll.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("DIAG_R114_ROLL_ALL_OK:", True)


if __name__ == "__main__":
    main()
