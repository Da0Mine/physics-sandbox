"""
_probe_r91.py —— 三代契约的守卫：**R117 highPureRoll 必须不存在（最新）** + **R115 滚动摩擦链必须不存在**。

历史：R91① 给圆加了独立的「滚动摩擦 wroll」（每子步对 ω 指数衰减，面板一条滑块 +
逐物配对第三通道 roll）。R115（用户 2026-09-22）判定它是「这两个模式都不行」的元凶：
「大概是引入了滚动摩擦导致的问题，把滚动摩擦的参数调节删了，回退回之前没有滚动摩擦的
相关圆的运动代码，就只留一个调节摩擦系数的」。⇒ R91① 整套已从产品里删除（详录见
index.html 的 `PARAM_DEFS` 注释块与 INVARIANTS §43.27）。
R117（用户 2026-09-22，同日）：R91②（`highPureRoll` 高中纯滚动约束）**也被回退**——
「关于那个圆的转动问题还要再往前找备份，找到没有分滚动摩擦和滑动摩擦的那一版，
然后把这个圆的运动回退回去，用之前的来」。目标锚点 = `index_20260917_R91_pre.html`
（highPureRoll=0）。R116 实测定位（INVARIANTS §44.1）：高中带自旋的球一撞东西，
ω 从保留 99.3% 掉到 0.2% —— 根因就是该函数在「接触 + v 掉到噪声」时把真实自旋改写成噪声值。
⇒ 圆的运动回到 R91_pre 语义：纯 Matter + μ 一个旋钮，高中不再有任何「写 ω」的通道。
**★覆盖损失如实登记（R117）**：原组 B1（「推一下就滚」：纯平动 kick 接触后 ω=v/R 到位）
的守卫对象就是 highPureRoll，随回退**永久失去判据**，改为大声 SKIP —— 不许伪造判据填坑。

判据（全部走产品真路径：TOOL 画圆 + 真点模式按钮 + 真调 applyParam）：

组 A —— R115/R117 结构守卫：两代「写 ω/滚阻」的链必须**整体不存在**
        （负对照 = R115_noroll_pre / R114c_post，逐条红）：
  A1 PARAM_DEFS 里没有 'wroll'（参数定义已删）。
  A2 三个符号都不存在：applyWRoll（消费）/ wRollEff（生效值）/ ROLL_GRIP_SLIP（门限常量）。
  A3 圆的 paramDef **只剩 μ 一个摩擦旋钮**：含 'wfrict'、不含 'wroll'，且摩擦类条目恰好 1 条。
  A4 PARAM_DEFS 里没有任何 label 含「滚动摩擦」（用户可见文案层也不许残留）。
  A5 圆体上没有 wRoll 残字段（防「只删 UI、字段还在被读」）。
  A6 highPureRoll 不存在（R117 回退目标状态；负对照 = R114c_post 及之后任一版 ⇒ 红）。

组 B —— 高中圆的运动（R117 回退后的行为守卫）：
  B0 夹具自证（kick 前球已落地）。
  ~~B1「推一下就滚」~~ —— R117 起 **SKIP**（守卫对象 highPureRoll 已被用户回退删除）。
  B2 高中（μ=air=0）恒速滚动：漂移 <5% 且 vx>600（读数）—— 现在守的是
     「删掉约束**之后**球仍不被任何通道减速」（μ=0 无滑动摩擦、air=0 无空气阻力）。
  B3 用户显式调过 μ 的圆显出滑动耗散：显式 μ=0.5 ⇒ 末速明显低于 B2。

组 C —— 圆的运动（R115 行为守卫：删掉滚阻后必须回到「无滚阻」那条基线）：
  C1 ★大学默认（无滚阻）水平 kick ⇒ 末速 ≈ 读数 **640**（= 纯滚动收敛值 **2v₀/3**）。
     ⚠ R121 重估（原来写的是「≈读数 320 = v₀/3」）：那个 1/3 是 Matter `Body._inertiaScale=4`
       把圆盘惯量放成 `2mR²`（λ'=I/(mR²)=2）的产物；R121 把圆惯量改回物理值 `½mR²`（λ'=0.5）
       ⇒ `v_f = v₀/(1+λ') = 2v₀/3`。kick 读数 960 ⇒ 收敛值 **640**（`_diag_r121a.py` S1 臂
       独立测得保留 67.3%，两边一致）。**判据形态（「滑到纯滚动后不再衰减」）一字未改**，
       改的只是那个被旧惯量决定的数值。
     负对照（R115_noroll_pre 默认 wroll=0.01）⇒ 球会停下 ⇒ 本判据仍红（见下 B3 的 M-B 实证）。
     ⚠ 同一事实的另一面：**纯滚动从此没有耗散通道**，理想的球会一直滚下去
       （这是用户已知并接受的取舍，想让它停就调 μ 或空气阻力）。
  C2 空中自旋不衰减（悬空给 ω，300ms 内读数 ≈32=8rad/s×4 且全程无接触）——
     守「没有别的通道在偷偷耗散自旋」。
  C3 μ=0 极值体 rest=1（R76-B 语义）未被删除动作洗掉。
  C4 页面零异常。

⚠ 量纲（MU-01，从内联 Matter v0.20 源码推出）：setVelocity 入参 = px/s ÷60；
  setAngularVelocity 入参 = rad/s ÷60（两者都与 _baseDelta=1/60s 同构）；
  探针里的 `__S` 采样读数 `mb.velocity × 240` = 真值 ×4。

用法： D:/python3.12.1/python.exe _probe_r91.py [index.html]
末行 R91_ALL_OK: True
"""
import sys

from _harness import Suite

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  // ⚠ 时代标记要在这里也 +1：RUN 的采样器是靠 __SG 退场的，而它退场的**唯一检查点是在
  //   自己的 tick 里**。如果上一轮的采样器还没跑完（400 帧在忙机器上会超过外面等待的
  //   6800ms）就被下一个 SETUP 清场，它下一帧拿到的是已经 removeMatterBody 过的球 ——
  //   `B.mb` 变成 null ⇒ `mb.velocity` 抛 TypeError ⇒ pageerror ⇒ 「C3 页面零异常」假红
  //   （2026-09-18 实测）。SETUP 里把号一加，残留采样器下一帧就退场，不再碰死引用。
  window.__SG=(window.__SG||0)+1;
  return {mode:PHYS_MODE};
}"""

ARM = r"""(sh)=>{TOOL.mode='shape';TOOL.shape=sh;return TOOL.shape;}"""

# ★★R138-E④（用户 2026-10-08）：「高中模式」设置项已删，`.sbtn[data-mode="high"]` 不存在
#   ⇒ 旧写法必假红（规格变更导致尺子过期，不是产品回归）。改为**直接赋 PHYS_MODE** +
#   **复刻原切换委托全部副作用**（syncModeUI / W 体 applyWFrict+applyWBounc / 可动 W 体 ω 归零 /
#   S 体 springAnchorOffset + dirLock.auto 补摘），与 `_verify_r129.py` 同一范式。
#   ★不删用例：`high` 分支在产品里刻意保留为死路径，直接赋值继续覆盖它。
CLICKMODE = r"""(m)=>{
  if(typeof PHYS_MODE==='undefined')return {err:'no-physmode'};
  PHYS_MODE=m;
  if(typeof syncModeUI==='function')syncModeUI();
  for(var i=0;i<bodies.length;i++){
    if(bodies[i].kind!=='W')continue;
    if(typeof applyWFrict==='function')applyWFrict(bodies[i]);
    if(typeof applyWBounc==='function')applyWBounc(bodies[i]);
  }
  for(var j=0;j<bodies.length;j++){
    var BW=bodies[j];
    if(BW.kind!=='W'||!BW.mb||BW.dead||BW.mb.isStatic)continue;
    Matter.Body.setAngularVelocity(BW.mb,0);
  }
  for(var k=0;k<bodies.length;k++){
    var S=bodies[k];
    if(S.kind!=='S'||S.dead)continue;
    for(var e=0;e<2;e++){if(S.anc[e]&&S.anc[e].B)springAnchorOffset(S,e);}
    if(PHYS_MODE==='high'){
      if(!S.dirLock){
        var dx=S.e1.x-S.e0.x,dy=S.e1.y-S.e0.y,dd=Math.hypot(dx,dy)||1e-6;
        S.dirLock={mx:S.x,my:S.y,ux:dx/dd,uy:dy/dd,auto:true};
        refreshSpringGeom(S);
      }
    }else if(S.dirLock&&S.dirLock.auto){S.dirLock=null;refreshSpringGeom(S);}
  }
  return {phys:PHYS_MODE};
}"""

# ★ 纪律：所有 helper 都**自己找球**，不许依赖 window.__B（跨场景打架：
#   SETUP 之后 __B 是死引用、RUN 之前是 undefined —— 这是本探针首跑崩溃的根因）。
FIND = "var B=null,i;for(i=bodies.length-1;i>=0;i--){" \
       "if(bodies[i].kind==='W'&&bodies[i].wshape==='circle')B=bodies[i];}"

# kick = 240px/s 纯平动（无自旋），rAF 采样 frames 帧，存 window.__S
RUN = r"""(arg)=>{
  %s
  if(!B)return {err:'no-ball'};
  if(window.__SG==null)window.__SG=0;
  window.__SG++;
  var gen=window.__SG;                 // 时代标记：上一轮残留的采样器见号就退场
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setVelocity(B.mb,{x:240/60,y:0});   // px/s → /60（MU-01）
  Matter.Body.setAngularVelocity(B.mb,0);
  window.__S=[];
  var n=arg.frames||400;
  (function tick(){
    if(window.__SG!==gen)return;
    if(window.__S.length>=n)return;
    var mb=B.mb;
    // 兜底：清场（removeMatterBody）之后 B.mb 是 null —— 宁可静默退场，也别抛异常污染
    // 「页面零异常」那条断言（那条断言要抓的是**产品**的异常，不是仪器自己的）。
    if(!mb||mb.dead)return;
    // tch = 本帧球是否**真的在接触**（同 OMREAD 的 pair 扫描）。
    // ⚠ 必须有这一列：B1 那条「接触即到位」的判据如果从**固定帧号**（1..6）起量，
    //   就把「球什么时候落地」也算了进去 —— draw_circle 只等固定毫秒，机器忙的时候
    //   球还在空中就被 kick，前几帧 ω 恒 0 ⇒ |v−ωR| 直接等于整个 kick（读数 960）
    //   并假红（2026-09-18 实测 _reg_all.sh core 里就是这么红的）。
    var tch=false;
    if(MW){
      var LP=MW.engine.pairs.list;
      for(var q=0;q<LP.length;q++){if(!LP[q].isActive)continue;
        var pa=LP[q].bodyA.parent||LP[q].bodyA,pb=LP[q].bodyB.parent||LP[q].bodyB;
        if(pa===mb||pb===mb){tch=true;break;}}
    }
    window.__S.push({vx:+(mb.velocity.x*240).toFixed(2),
                     om:+(mb.angularVelocity*240).toFixed(4),
                     x:+mb.position.x.toFixed(2),   // R130：停止**距离**（比帧号/墙钟都稳的量）
                     sl:!!mb.isSleeping, tch:tch});
    requestAnimationFrame(tick);
  })();
  return {ok:true,R:B.rad,cr:B.mb.circleRadius||B.rad};   // 真接触半径（diag 实测 rad=10≠12.325）
}""" % FIND


# A6：把静止的球抬高 250px（肯定脱离接触）+ 给 ω=8rad/s
HOVER = r"""(arg)=>{
  %s
  if(!B)return {err:'no-ball'};
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setPosition(B.mb,{x:B.mb.position.x,y:B.mb.position.y-250});
  Matter.Body.setVelocity(B.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(B.mb,arg.om/60);   // rad/s → /60（MU-01）
  return {y0:B.mb.position.y,R:B.rad};
}""" % FIND

OMREAD = r"""()=>{
  %s
  if(!B)return {err:'no-ball'};
  var tch=false;
  if(MW){var L=MW.engine.pairs.list;
    for(var k=0;k<L.length;k++){if(!L[k].isActive)continue;
      var a=L[k].bodyA.parent||L[k].bodyA,b=L[k].bodyB.parent||L[k].bodyB;
      if(a===B.mb||b===B.mb){tch=true;break;}}}
  return {om:+(B.mb.angularVelocity*240).toFixed(4),
          y:+B.mb.position.y.toFixed(1),touching:tch,
          sleeping:!!B.mb.isSleeping};
}""" % FIND

# ★R115：`roll` 通道已删 —— 产品里没有 `PARAM_DEFS.wroll`，再传 arg.roll 会直接 TypeError
#   （旧版探针正是靠这里写「显式关掉 wroll 隔离滑动通道」，现在改为**默认即无滚阻**）。
#   本 helper 只剩 μ 可调，正是用户要的「只留一个调节摩擦系数的」。
SETP = r"""(arg)=>{
  %s
  if(!B)return {err:'no-ball'};
  if(arg.mu!=null)applyParam(B,PARAM_DEFS.wfrict,arg.mu);
  return {wFrict:B.wFrict,
          pv_frict:(typeof paramV==='function')?paramV(B,'wfrict'):'?'};
}""" % FIND

# ★R115 夹具坑（自己踩的，记下来）：原版签名是 `(sh)=>{...sh==='circle'?圆:非圆...}`，
#   而调用侧写的是 `pg.evaluate(PDEF, {"sh":"rect"})` —— Playwright 单参数时把**整个 dict**
#   当第一个实参，于是 `sh==='circle'` 恒 false ⇒ **恒走「找非圆」那一支**。旧 A5 要的正是矩形，
#   所以它一直「靠巧合正确」；R115 的 A3 要圆，就当场退化成 `{err:'no-circle'}`（而我的打印
#   用了 `dc.get("ids") or []`，把 err 吞成空列表 ⇒ 看起来像「找到了但 ids 为空」，误导）。
#   ⇒ 改成**无参**、只找圆，并让 err 一路打印出来。
PDEF = r"""()=>{
  var B=null,i;
  for(i=bodies.length-1;i>=0;i--){
    if(bodies[i].kind==='W'&&bodies[i].wshape==='circle')B=bodies[i];
  }
  if(!B)return {err:'no-circle'};
  /* ★A5 的写入探针（**有牙的形态**）：原版只读 `typeof B.wRoll` —— 而「未调过」的产品
     本来就不建这个字段，旧基线也是 False ⇒ **两个基线同解 = 没有判别力**（负对照实测绿）。
     改成**主动走一次产品写入链**：旧基线里 `PARAM_DEFS.wroll` 存在 ⇒ 下面这行会真的把
     0.4 写进 `B.wRoll`（= 用户担心的「只删 UI、字段还在被读」）；R115 之后参数定义都没了
     ⇒ `canWrite=false`，这条写入链**连入口都没有** ⇒ 字段仍不存在。
     ⚠ `canWrite=false` 时**不许**调用 applyParam（spec 为 undefined 会在 `spec.key` 上抛
       TypeError，污染「页面零异常」那条断言 —— 那是仪器自伤，不是产品问题）。 */
  var canWrite=!!(typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS&&PARAM_DEFS.wroll);
  if(canWrite)applyParam(B,PARAM_DEFS.wroll,0.4);
  return {ids:paramDef(B),hasRollField:(typeof B.wRoll!=='undefined'),
          canWrite:canWrite};
}"""

# ★R115 结构守卫：滚动摩擦链的三个符号 + 参数定义 + 可见文案，一次取完（原子取数）。
R115CHK = r"""()=>({
  defs:(typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS)?Object.keys(PARAM_DEFS):null,
  labels:(typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS)
    ?Object.keys(PARAM_DEFS).map(function(k){return (PARAM_DEFS[k]&&PARAM_DEFS[k].label)||'';}):[],
  fnApply:(typeof applyWRoll==='function'),
  fnEff:(typeof wRollEff==='function'),
  constGrip:(typeof ROLL_GRIP_SLIP!=='undefined'),
  hasHP:(typeof highPureRoll==='function')
})"""

FETCH = r"""()=>{
  %s
  if(!B)return {err:'no-ball'};
  var pr=null;
  if(MW){
    var L=MW.engine.pairs.list;
    for(var k=0;k<L.length;k++){
      var a=L[k].bodyA.parent||L[k].bodyA,b=L[k].bodyB.parent||L[k].bodyB;
      if(a===B.mb||b===B.mb){pr={f:L[k].friction,r:L[k].restitution};break;}
    }
  }
  return {S:window.__S,pair:pr,wFrict:B.wFrict,
          rest:B.mb.restitution,pv_frict:paramV(B,'wfrict')};
}""" % FIND


def pick(S, i):
    return S[min(i, len(S) - 1)]


def stop_dist(S):
    """R130：停止**距离**（px）= 从 kick 那一刻到「读数 |vx| 首次 <30」走过的 x。
    为什么用距离不用帧号/墙钟（§0.2）：rAF 帧率不等于 60Hz，帧号与墙钟都会随负载漂；
    而「走了多远才停」是纯几何量、与采样率无关。
    ⚠ 若全程没停到 30 以下（= 滚阻没生效），返回**全程位移**，让调用侧的比值判据自然打红。"""
    if not S:
        return 0.0
    x0 = S[0].get("x", 0.0)
    for r in S:
        if abs(r["vx"]) < 30 and r is not S[0]:
            return abs(r.get("x", 0.0) - x0)
    return abs(S[-1].get("x", 0.0) - x0)


def max_slip(S, i0, i1, R):
    m = 0.0
    for r in S[i0:i1]:
        m = max(m, abs(r["vx"] - r["om"] * R))
    return m


def first_touch(S):
    """第一帧「球真的在接触」的下标；没有则 None。"""
    for i, r in enumerate(S):
        if r.get("tch"):
            return i
    return None


def wait_touch(pg, max_ms=6000, step=150):
    """等球真的落地（touching=True）再 kick —— phase-independent 的前半段。

    ⚠ 为什么不能只靠 draw_circle 里那个固定毫秒的 settle：那个等待是**墙钟**，而
      「球落到地面」是**帧数**驱动的。机器一忙（比如并行跑别的套件），同样的 2600ms 里
      球还在空中，kick 就打在空中的球上 —— 高中纯滚动要求「接触才写 ω」，
      于是前几帧 ω 恒 0、|v−ωR| 直接等于整个 kick 读数 960，B1 假红
      （2026-09-18 `_reg_all.sh core` 实测就是这么翻的，重试才过）。

    ⚠ 谓词必须是 `touching **或** sleeping`：Matter 的**睡着了**的刚体不进 broadphase，
      `engine.pairs.list` 里根本没有它那一对 ⇒ 只看 touching 会一直 False（实测等满 6000ms），
      而它明明是「已经落稳了」——那正是我们要等的前置条件。
    """
    waited = 0
    while waited < max_ms:
        r = pg.evaluate(OMREAD)
        if r.get("touching") or r.get("sleeping"):
            return True, waited
        pg.wait_for_timeout(step); waited += step
    return False, waited


def draw_circle(pg, x=400, y0=150, y1=320, settle=2600):
    pg.evaluate(ARM, "circle")
    pg.mouse.move(x, y0); pg.mouse.down()
    pg.mouse.move(x, y1)
    pg.mouse.up()
    pg.wait_for_timeout(settle)


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 112)
        print("_probe_r91  基线 = %s" % html)
        print("=" * 112)
        pg.goto(s.url); pg.wait_for_timeout(700)

        # ★ 能力体检（纪律：往旧基线跑不许 Traceback，缺符号大声 SKIP）。
        #   R117 起 highPureRoll **应当缺席** —— 那不是「缺能力」，而是 R117 的**目标状态**
        #   （由组 A 的 A6 正面断言，不能在这里当 SKIP 放走）。前提只剩 wfrict。
        capa = pg.evaluate(r"""()=>({
          wfrictDef: !!(typeof PARAM_DEFS!=='undefined' && PARAM_DEFS && PARAM_DEFS.wfrict)
        })""")
        miss = [k for k, v in capa.items() if not v]
        if miss:
            print()
            print("!! 基线缺少本探针的**前提能力**：%s" % ", ".join(miss))
            print("!! （wfrict = 圆唯一剩下的摩擦旋钮）")
            print("!! 判定 = False（不是 SKIP：缺前提即视为未通过，回归脚本按红处理）。")
            print()
            print("R91_ALL_OK: False")
            return

        # ================= 组 A：R115 —— 滚动摩擦链必须整体不存在 =================
        #   负对照 = backups/index_20260922_R115_noroll_pre.html（R91① 还在）⇒ A1~A5 逐条红。
        k = pg.evaluate(R115CHK)
        print("  组 A（R115 结构守卫）：PARAM_DEFS 键 = %s" % k.get("defs"))
        print("    applyWRoll=%s  wRollEff=%s  ROLL_GRIP_SLIP=%s  highPureRoll=%s"
              % (k.get("fnApply"), k.get("fnEff"), k.get("constGrip"), k.get("hasHP")))
        s.chk("A1 PARAM_DEFS 里没有 'wroll'（参数定义已整体删除）",
              k.get("defs") is not None and "wroll" not in k["defs"],
              "defs=%s" % k.get("defs"))
        s.chk("A2 applyWRoll / wRollEff / ROLL_GRIP_SLIP 三个符号都不存在",
              (not k.get("fnApply")) and (not k.get("fnEff")) and (not k.get("constGrip")),
              "applyWRoll=%s wRollEff=%s ROLL_GRIP_SLIP=%s"
              % (k.get("fnApply"), k.get("fnEff"), k.get("constGrip")))
        # 圆的参数行 —— 「只留一个调节摩擦系数的」的机器判据
        pg.evaluate(SETUP)
        draw_circle(pg)
        dc = pg.evaluate(PDEF)
        ids = dc.get("ids")
        # ⚠ 夹具自证先于判据：`ids` 为 None 说明**没找到圆**（夹具问题），不是「圆的参数是空的」。
        #   上一版把 err 吞成 [] 导致 FAIL 的归因指向产品 —— 这正是「先问夹具抓到了吗」。
        s.chk("A3a 夹具自证：找到了圆且 paramDef 可读（不是 err:'no-circle'）",
              isinstance(ids, list) and len(ids) > 0, "dc=%s" % dc)
        ids = ids if isinstance(ids, list) else []
        fric_ids = [x for x in ids if x in ("wfrict", "wroll")]
        print("    圆的 paramDef = %s（摩擦类条目 %s）  B.wRoll 残字段=%s"
              % (ids, fric_ids, dc.get("hasRollField")))
        s.chk("A3 圆的参数面板只剩 μ 一个摩擦旋钮（含 wfrict、不含 wroll，摩擦类恰好 1 条）",
              "wfrict" in ids and "wroll" not in ids and len(fric_ids) == 1,
              "ids=%s fric=%s" % (ids, fric_ids))
        s.chk("A4 PARAM_DEFS 里没有任何 label 含「滚动摩擦」（用户可见文案层）",
              all("滚动摩擦" not in L for L in (k.get("labels") or [])),
              "labels=%s" % (k.get("labels"),))
        s.chk("A5 滚动摩擦的写入链已断：连参数定义都没有，主动写也造不出 B.wRoll",
              dc.get("canWrite") is False and dc.get("hasRollField") is False,
              "canWrite=%s hasRollField=%s（旧基线实测 canWrite=True ⇒ 写出 wRoll=0.4）"
              % (dc.get("canWrite"), dc.get("hasRollField")))
        # A6（R117）：highPureRoll 不存在 = 回退目标状态。负对照 = R114c_post 及之后任一版 ⇒ 红。
        s.chk("A6 highPureRoll 不存在（R117 把圆的运动回退到 R91_pre）",
              not k.get("hasHP"), "hasHP=%s" % k.get("hasHP"))

        # ================= 组 B：高中纯滚动（R91② 保留契约）=================
        pg.evaluate(SETUP)
        pg.evaluate(CLICKMODE, "high")
        pg.wait_for_timeout(400)
        draw_circle(pg)
        okw, wms = wait_touch(pg)
        # ⚠ 只跑 120 帧（≈2s）：高中纯滚动不吃能量，球会一路滚到右墙（默认 e=0 ⇒ 撞墙即停），
        #   6.8s 的窗口会让「恒速」判据撞墙失真（首跑就是这么红的）。
        rB = pg.evaluate(RUN, {"frames": 120})
        R = rB["cr"]      # ★真接触半径（slip 判据要用它；组 A 结构守卫里量不出来）
        pg.wait_for_timeout(2300)
        qB = pg.evaluate(FETCH)
        SB = qB["S"] or []
        k0 = first_touch(SB)
        i0 = k0 if k0 is not None else 1
        slip1 = max_slip(SB, i0, i0 + 6, R)
        drift = abs(SB[-1]["vx"] - SB[10]["vx"]) / max(1.0, abs(SB[10]["vx"]))
        print("  B 组（高中）：kick 前等落地 %.0fms/%s；首触帧=%s 帧1-6 最大|v−ωR|=%.2f；"
              "末 vx=%.2f 帧10 vx=%.2f 漂移=%.2f%%"
              % (wms, okw, k0, slip1, SB[-1]["vx"], SB[10]["vx"], drift * 100))
        # ⚠ 判据从**第一次接触**那一帧起量，不从固定帧号起量：纯滚动只在接触时写入
        #   （highPureRoll 要求 touching），从固定帧号起量等于把「球什么时候落地」也算进判据。
        s.chk("B0 夹具自证：kick 之前球已经落在地上（否则 B1 量的是空中段）",
              okw and k0 is not None and k0 < 20,
              "touching=%s 首触帧=%s 等待=%.0fms" % (okw, k0, wms))
        # ★R117：原 B1（「推一下就滚」：接触后 6 帧内 |v−ωR|<60）的守卫对象就是
        #   highPureRoll —— 用户已把它整体回退（回 R91_pre），**覆盖损失如实登记，
        #   不许伪造判据填坑**（与 R115 退休 _probe_r92 组 D 同一条纪律）。
        #   「高中接触后 ω 是否贴近平动/R」这条全项目暂时无人守。
        s.skip("B1 高中纯滚动：ω=0 的纯平动 kick 在**接触后的 6 帧内**到位"
               "（|v−ωR|<60 读数）",
               "R117 回退：守卫对象 highPureRoll 已被用户整体删除（观测值 max|v−ωR|=%.2f，仅记录不判)" % slip1)
        # 读数单位下 kick 240px/s ⇒ 读数 960；R117 起（无约束、μ=0、air=0）无任何减速通道 ⇒ 应恒在 960 附近
        s.chk("B2 高中（μ=air=0，R117 回退后无任何「写 ω/写 v」通道）⇒ 恒速滚动（漂移<5% 且 vx>600）",
              drift < 0.05 and SB[-1]["vx"] > 600,
              "drift=%.2f%% vx_end=%s" % (drift * 100, SB[-1]["vx"]))

        # B3：显式 μ 的圆显出滑动摩擦耗散（μ=0.5）
        pg.evaluate(SETUP)
        pg.evaluate(CLICKMODE, "high")
        pg.wait_for_timeout(300)
        draw_circle(pg)
        pg.evaluate(SETP, {"mu": 0.5})
        wait_touch(pg)
        pg.evaluate(RUN, {"frames": 400})
        pg.wait_for_timeout(6800)
        S3 = (pg.evaluate(FETCH)["S"] or [])
        # ★R121 两处重估（都属于「夹具/判据浮在旧惯量上」）：
        #   ① 量点从 `S3[-1]`（末条）改成 `pick(S3,50)`（第 50 帧）：400 帧 × 6.8s 的窗口里，
        #      R121 之后球**跑得更快**（2v₀/3 而不是 v₀/3），会在窗口内撞到右墙
        #      （高中默认 e=0 ⇒ 撞墙即停）⇒ 实测末条 −9.64，量到的是「撞墙之后」而不是
        #      「耗散后的滚动值」。C1 早就用帧索引取样点（`pick(SC,20/50)`）避开了这个坑，
        #      B3 没有 ⇒ 本轮补齐（同一份文件里两种口径并存，本身就是隐患）。
        #   ② 数值从「200~600 远低于 B2」改成 2v₀/3 的带宽 560~720：纯滑动 kick 的收敛值
        #      只由 λ'=I/(mR²) 决定（与 μ 无关），R121 后 = 960×2/3 = **640**；
        #      B2（μ=0 ⇒ 无过渡）= 960 ⇒ 两者仍分离 1.5×，「显式 μ 造出滑动耗散」这个意图不变。
        # ★★R130 语义换代（用户原话「高中一般不考虑球的滚动…当做一个整体摩擦力」）：
        #   高中圆 = **质点** ⇒ 没有「滑→滚收敛到 2v₀/3」这回事（那是刚体圆的答案），
        #   只有 μ·N 的整体摩擦 ⇒ 一路减速**到停**。旧期望 560~720（=2v₀/3）作废。
        #   牙：删掉 `circleRollStep` 的高中分支 ⇒ 球变回刚体 ⇒ 滑→滚收敛到 640 后匀速滚
        #       ⇒ 末速 640 ≠ 0 ⇒ 红；μ 不生效 ⇒ 末速 960 ⇒ 也红。
        _b3 = pick(S3, 50)
        print("  B3（高中显式 μ=0.5）：f50 vx=%.2f（B2 同 kick %.2f）｜末 vx=%.2f"
              % (_b3["vx"], SB[-1]["vx"], S3[-1]["vx"]))
        s.chk("B3 ★R130 新语义：高中圆是**质点** ⇒ 显式 μ=0.5 的圆被整体摩擦耗散到停"
              "（末读数<30、f50<200，远低于 B2 的 960；旧期望 2v₀/3 已作废）",
              abs(S3[-1]["vx"]) < 30 and _b3["vx"] < 200,
              "f50=%s 末=%s (B2=%s)" % (_b3["vx"], S3[-1]["vx"], SB[-1]["vx"]))

        # ================= 组 C：圆的运动（R115 行为守卫）=================
        # ★C1 = 用户那句「回退回之前没有滚动摩擦的相关圆的运动代码」的**机器判据**。
        #   旧 R91 探针的 A4 要**显式**把 wroll 调 0 才能测到这条读数（默认 0.01 会耗散掉速度）；
        #   R115 之后**默认即无滚阻** ⇒ 同一场景不做任何设置就必须给出同一读数。
        #   负对照 = backups/index_20260922_R115_noroll_pre.html（默认 wroll=0.01）⇒ 球会停下 ⇒ 红。
        pg.evaluate(SETUP)
        pg.evaluate(CLICKMODE, "uni")
        pg.wait_for_timeout(400)
        draw_circle(pg)
        pg.evaluate(RUN, {"frames": 200})
        pg.wait_for_timeout(3500)
        SC = (pg.evaluate(FETCH)["S"] or [])
        print("  C1（大学默认 μ=0.08）：f20 vx=%.2f f50 vx=%.2f（R130 起：μ=滚阻 ⇒ 一路减到停）"
              % (pick(SC, 20)["vx"], pick(SC, 50)["vx"]))
        # ★★R130 语义换代（用户原话「大学模式下的参数，摩擦力系数也是控制的**滚动摩擦**的，
        #   这个球不打滑一般，一般只考虑滚动」）：C1 原本守的是反面 —— 「默认**无**滚阻、
        #   滑到 2v₀/3 就不再衰减」（R115 回退后的基线）。用户本轮的要**正是**滚阻：
        #   「圆在地面上的停止不应该是一种加速度恒定的运动吗」⇒ 判据必须翻转。
        #   新判据：① 球最终**停下**；② 停止距离 ∝ 1/μ（尺度无关，不依赖帧率/墙钟）。
        #   牙：ROLL_RESIST_G=0（变异体 _mut_r130_nores）⇒ ① 末速回到 640、永不接近 0 ⇒ 红。
        s.chk("C1 ★R130 新语义：大学默认圆被**滚阻**匀减速到停（末读数<30；"
              "旧期望「滑到 2v₀/3 后不再衰减」已被用户本轮原话翻转）",
              abs(SC[-1]["vx"]) < 30,
              "f20=%s f50=%s 末=%s（修前恒在 640=2v₀/3；_mut_r130_nores 变异体即该读数 ⇒ 本判据红）"
              % (pick(SC, 20)["vx"], pick(SC, 50)["vx"], SC[-1]["vx"]))
        # C1b：停止距离 ∝ 1/μ（解析：d = v₀²/(2μg)，两段（滑移段+滚阻段）加起来正好是这个值）。
        #   取**比值** ⇒ 与 Matter 摩擦偏强的那个 ~2× 因子、与帧率、与 GRAV 全都无关。
        d1 = stop_dist(SC)
        pg.evaluate(SETUP)
        pg.evaluate(CLICKMODE, "uni")
        pg.wait_for_timeout(400)
        draw_circle(pg)
        pg.evaluate(SETP, {"mu": 0.16})          # μ 加倍
        pg.evaluate(RUN, {"frames": 200})
        pg.wait_for_timeout(3500)
        SC2 = (pg.evaluate(FETCH)["S"] or [])
        d2 = stop_dist(SC2)
        rt = (d1 / d2) if d2 else 0.0
        print("  C1b 停止距离：μ=0.08 → %.1fpx ；μ=0.16 → %.1fpx ；比值=%.2f（解析 2.00）"
              % (d1, d2, rt))
        s.chk("C1b 停止距离 ∝ 1/μ：μ 加倍 ⇒ 停止距离减半（比值 1.6~2.4，解析 2.00）",
              1.6 <= rt <= 2.4,
              "d(0.08)=%.1fpx d(0.16)=%.1fpx 比值=%.2f" % (d1, d2, rt))

        # C2：空中自旋不衰减（原 A6 搬家）。滚阻当年有接触门（空中不衰减）；
        #   它删掉之后这条守的是「没有别的通道在偷偷耗散自旋」——防止将来又悄悄接进来一条。
        pg.evaluate(SETUP)
        draw_circle(pg)
        h0 = pg.evaluate(HOVER, {"om": 8.0})
        pg.wait_for_timeout(300)
        h1 = pg.evaluate(OMREAD)
        # 读数 = 真值×4 ⇒ 真值 8rad/s 的读数期望 32
        print("  C2（悬空）：y0=%.0f → y=%.0f touching=%s ω读数=%.3f（期望 32=8rad/s×4）"
              % (h0["y0"], h1["y"], h1["touching"], h1["om"]))
        s.chk("C2 空中自旋不衰减（300ms 内 ω 读数≈32 且全程无接触）",
              abs(h1["om"] - 32.0) < 0.64 and not h1["touching"],
              "期望读数 32 实读=%s touching=%s" % (h1["om"], h1["touching"]))

        pg.evaluate(SETUP)
        draw_circle(pg)
        pg.evaluate(SETP, {"mu": 0.0})
        pg.wait_for_timeout(600)
        qC3 = pg.evaluate(FETCH)
        # ⚠ 原先读 pair.restitution：μ=0 的球 rest=1 全程弹跳，采样常抓到「空中」这一瞬
        #   ⇒ pair=None，判据变成掷骰子。改读**体级** mb.restitution（applyEffRest 唯一写入点，
        #   effRest 对 wMuIdeal 恒返回 1），与采样时刻无关。pair 只留作附注。
        s.chk("C3 显式 μ=0 圆的体级 rest=1（极值语义未被删除动作洗掉）",
              abs(qC3["rest"] - 1.0) < 1e-9,
              "mb.restitution=%s（pair=%s 仅附注）" % (qC3["rest"], qC3["pair"]))

        s.chk("C4 页面零异常", not s.pageerrors,
              str(s.pageerrors[:3]) if s.pageerrors else "无")

        print()
        print("R91_ALL_OK: %s" % (len(s.failed) == 0))


if __name__ == "__main__":
    main()
