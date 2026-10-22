"""
_probe_r89.py —— 用户⑥：「换到高中模式后，再换回来后，无论怎么调节摩擦系数和碰撞系数都没效果了」

R89a 诊断（_diag_r89a_modefric.py，跑在旧基线上）已坐实的机制：
  · applyWFrict 行7018 对 wFrict==null 的体：高中→写 mb.friction=0；大学→**早退**不恢复
    ⇒ 往返后未调过的体被**钉死**在高中值（friction=0 / frictionStatic=0 / restitution=0 /
    frictionAir=0 全是高中默认；大学默认应为 0.08 / 0.6 / 0 或 BALL_REST / 0）。地面 pair
    f=0.000 fs=0.000 r=0.000 也全部钉死 —— 场面就是「高中模式的味道甩不掉」。
  · 模式切换处理器（行8633）只调 applyWFrict，不刷 applyWBounc/applyEffRest/applyWAir
    ⇒ e 链全靠 applyWFrict 的连带调用，wFrict==null 时连带也不发生。

诊断同时证明：**调参路径本身是通的**（切回后 applyParam / 真 DOM 交互调 μ/e 均完全生效）。
所以修复 = 「模式切换时把未调过的体按**当前模式**的默认值真正写进 Matter 体」，
并且**不许洗掉**用户显式调过的值（wFrict/wBounc != null 的体必须原样保留）。

探针判据（对旧基线有判别力 —— 旧基线上 I1/I2 必红）：
  I1 未调过的方块：大学→高中→大学 往返后 mb.friction 恢复 0.08、frictionStatic 恢复 0.6、
     pair 同步恢复（f=0.080/fs=0.500）。旧基线 friction=0 ⇒ FAIL。
  I2 未调过的圆：往返后 mb.restitution 恢复 BALL_REST=0.52。旧基线 0 ⇒ FAIL。
  I3 高中模式当场：未调过的方块 mb.friction=0、圆 e=0（R76/R74-D 语义保留，不许被修复破坏）。
  I4 切回大学后调参路径仍生效（μ=0.55 → pair f=0.550；e=0.9 → pair r=0.900）。
  I5 已调过的体（wFrict=0.55/wBounc=0.9）再往返一轮后值**保留**（不洗用户值）。
  I6 高中模式下新画的体（未调参）也吃高中默认；切回大学后同样恢复 0.08。
  I7 页面零异常。

夹具：产品真路径（TOOL 拖形状 + 真点 #smenu .sbtn + 真调 applyParam）。判据钉在
「模式切换返回那一刻」（点击返回后 wait 若干帧再读一次 evaluate）—— 不量绝对运动。

用法： D:/python3.12.1/python.exe _probe_r89.py [index.html]
末行 R89_ALL_OK: True
"""
import sys

from _harness import Suite

# ---- 夹具 ----------------------------------------------------------------
SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  return {mode:PHYS_MODE,nBodies:bodies.length};
}"""

ARM_RECT = r"""()=>{TOOL.mode='shape';TOOL.shape='rect';return TOOL.shape;}"""
ARM_CIRCLE = r"""()=>{TOOL.mode='shape';TOOL.shape='circle';return TOOL.shape;}"""

# ★★R138-E④（用户 2026-10-08）：「高中模式」设置项已随「删除高中模式」一起删掉，
#   `.sbtn[data-mode="high"]` 在页面上已**不存在** ⇒ 旧写法 querySelector 拿到 null、
#   判据「切到高中模式」必假红（规格变更导致的尺子过期，不是产品回归）。
#   改为**直接赋 `PHYS_MODE`** 并**复刻原切换委托的全部副作用**：
#     ① syncModeUI()；② 扫 W 体 applyWFrict + applyWBounc（μ 与 e 两条链同源）；
#     ③ 可动 W 体 ω 归零；④ S 体逐端 springAnchorOffset + dirLock.auto 补/摘。
#   —— 与 `_verify_r129.py` 同一范式。★为什么不删这个用例：`high` 分支在产品里**刻意保留**
#   为死路径（值恒 'uni'，行为与删前逐位一致），直接赋值能继续覆盖它 —— UI 入口没了，
#   但**代码覆盖不损失**。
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

# 全链读数：mb 链 + pair 链（方块 = wshape!=='circle' 的第一个 W 体；圆 = wshape==='circle' 的第一个）
READ = r"""()=>{
  var out={phys:PHYS_MODE,err:null};
  var box=null,ball=null,i;
  for(i=bodies.length-1;i>=0;i--){
    if(bodies[i].kind!=='W')continue;
    if(!box&&bodies[i].wshape!=='circle')box=bodies[i];
    if(!ball&&bodies[i].wshape==='circle')ball=bodies[i];
  }
  function grab(B){
    if(!B)return null;
    var mb=B.mb,pr=null;
    if(MW&&mb){
      var L=MW.engine.pairs.list;
      for(var k=0;k<L.length;k++){
        var a=L[k].bodyA.parent||L[k].bodyA,b=L[k].bodyB.parent||L[k].bodyB;
        if(a===mb||b===mb){pr={f:L[k].friction,fs:L[k].frictionStatic,r:L[k].restitution};break;}
      }
    }
    return {wFrict:(B.wFrict==null)?null:B.wFrict,
            wBounc:(B.wBounc==null)?null:B.wBounc,
            f:mb.friction,fs:mb.frictionStatic,r:mb.restitution,air:mb.frictionAir,
            pair:pr};
  }
  out.box=grab(box);
  out.ball=grab(ball);
  out.nBodies=bodies.length;
  return out;
}"""

# 真调参数（applyParam —— 面板所有行的最终落点）；shape 选目标体
SETP = r"""(arg)=>{
  var target=null,i;
  for(i=bodies.length-1;i>=0;i--){
    if(bodies[i].kind!=='W')continue;
    if(arg.shape==='circle'?(bodies[i].wshape==='circle'):(bodies[i].wshape!=='circle'))target=bodies[i];
  }
  if(!target)return {err:'no-target'};
  if(arg.mu!=null)applyParam(target,PARAM_DEFS.wfrict,arg.mu);
  if(arg.e!=null)applyParam(target,PARAM_DEFS.wbounc,arg.e);
  return {wFrict:target.wFrict,wBounc:target.wBounc};
}"""


def _n(v):
    return "null" if v is None else "%g" % v


def show(tag, q):
    def fmt(o):
        if o is None:
            return "—"
        pr = o["pair"]
        return ("wF=%-5s wB=%-5s | mb f=%-5s fs=%-5s r=%-5s air=%-5s | pair f=%-6s fs=%-6s r=%-6s"
                % (_n(o["wFrict"]), _n(o["wBounc"]), _n(o["f"]), _n(o["fs"]),
                   _n(o["r"]), _n(o["air"]),
                   _n(pr["f"]) if pr else "—", _n(pr["fs"]) if pr else "—",
                   _n(pr["r"]) if pr else "—"))
    print("  %-30s [%s]" % (tag, q["phys"]))
    print("     方块 %s" % fmt(q["box"]))
    print("     圆   %s" % fmt(q["ball"]))
    sys.stdout.flush()


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 118)
        print("_probe_r89  基线 = %s" % html)
        print("=" * 118)

        pg.goto(s.url); pg.wait_for_timeout(700)

        # ---- 阶段1：大学模式造两体（矩形 + 圆，都未调参）--------------------
        st = pg.evaluate(SETUP)
        s.chk("I0 清场后场上无残留体", st["nBodies"] == 0, str(st))

        pg.evaluate(ARM_RECT)
        pg.mouse.move(500, 300); pg.mouse.down()
        for k in range(1, 9):
            pg.mouse.move(500 + 12 * k, 300 + 9 * k)
        pg.mouse.up()
        pg.evaluate(ARM_CIRCLE)
        pg.mouse.move(900, 260); pg.mouse.down()
        pg.mouse.move(1050, 410)
        pg.mouse.up()
        pg.wait_for_timeout(2200)          # 两体落地、pair 建立
        q0 = pg.evaluate(READ)
        show("初始（大学，未调参）", q0)
        s.chk("I-pre 两体都建成",
              q0["box"] is not None and q0["ball"] is not None,
              "box=%s ball=%s" % (q0["box"] is not None, q0["ball"] is not None))
        if q0["box"] is None or q0["ball"] is None:
            ok = s.finish()
            print("R89_ALL_OK: %s" % ok)
            return
        s.chk("I-pre1 初始方块默认 μ=0.08 / fs=0.6",
              abs(q0["box"]["f"] - 0.08) < 1e-9 and abs(q0["box"]["fs"] - 0.6) < 1e-9,
              "f=%s fs=%s" % (q0["box"]["f"], q0["box"]["fs"]))
        s.chk("I-pre2 初始圆默认 e=BALL_REST=0.52",
              abs(q0["ball"]["r"] - 0.52) < 1e-9,
              "r=%s (期望 0.52)" % q0["ball"]["r"])

        # ---- 阶段2：切高中 —— 未调过的体吃高中默认 --------------------------
        rc = pg.evaluate(CLICKMODE, "high")
        pg.wait_for_timeout(400)
        q2 = pg.evaluate(READ)
        show("切到高中（未调参）", q2)
        s.chk("I3 高中当场：方块 mb.friction=0（R76 语义保留）",
              rc.get("phys") == "high" and q2["box"]["f"] == 0,
              "click=%s f=%s" % (rc, q2["box"]["f"]))
        s.chk("I3b 高中当场：圆 e=0",
              q2["ball"]["r"] == 0, "r=%s" % q2["ball"]["r"])
        s.chk("I3c 高中当场：方块 pair f=0",
              q2["box"]["pair"] is not None and q2["box"]["pair"]["f"] == 0,
              "pair=%s" % (q2["box"]["pair"] or {}))

        # ---- 阶段3：切回大学 —— 修复的核心判据 ------------------------------
        pg.evaluate(CLICKMODE, "uni")
        pg.wait_for_timeout(600)
        q3 = pg.evaluate(READ)
        show("切回大学（未再调参）", q3)
        s.chk("I1 未调过的方块恢复默认 μ=0.08 / fs=0.6",
              abs(q3["box"]["f"] - 0.08) < 1e-9 and abs(q3["box"]["fs"] - 0.6) < 1e-9,
              "f=%s fs=%s" % (q3["box"]["f"], q3["box"]["fs"]))
        s.chk("I2 未调过的圆恢复默认 e=BALL_REST=0.52",
              abs(q3["ball"]["r"] - 0.52) < 1e-9,
              "r=%s (期望 0.52)" % q3["ball"]["r"])
        # ★I1b 判据**显式更新**（R132-9r，不是放宽）：原来写死 `pair.fs = 0.500`，
        #   那个 0.5 是**静态框 `frictionStatic` 的默认值**在配对 min 里露出来的天花板
        #   （体侧 0.6 被它压到 0.5）⇒ 「物体 μ 调到 1 也是死区」（用户原话）。
        #   R132-9r 把静态框显式抬到 1.0（`ensureMatter`）⇒ 天花板变成物体自己，
        #   未调过的体（μ=0.08 ⇒ 体侧 fs=0.6）现在配对得到 **0.6**。
        #   本判据的**意图**是「pair 与体同步、往返后不残留高中值」，那个 0.500 只是 incidental。
        s.chk("I1b pair 同步恢复（f=0.080；fs=0.6 —— 静态框已抬到 1，天花板不再是 0.5）",
              q3["box"]["pair"] is not None
              and abs(q3["box"]["pair"]["f"] - 0.08) < 1e-9
              and abs(q3["box"]["pair"]["fs"] - 0.6) < 1e-9,
              "pair=%s" % q3["box"]["pair"])
        s.chk("I1c air 恢复 0（大学默认）",
              abs(q3["box"]["air"]) < 1e-9, "air=%s" % q3["box"]["air"])

        # ---- 阶段4：切回后调参必须仍然生效（修复不得弄断调参路径）------------
        r4 = pg.evaluate(SETP, {"shape": "rect", "mu": 0.55, "e": 0.9})
        pg.wait_for_timeout(400)
        q4 = pg.evaluate(READ)
        show("切回后调 μ=0.55 e=0.9", q4)
        # ★R132-9v 判据**显式更新**：显式设过 μ 的体走**自算库仑摩擦**（`wfSelfFriction`），
        #   Matter 摩擦通道被关掉 ⇒ `pair.friction` 必须是 0；「调参路径仍生效」由
        #   `B.wFrict == 0.55` + `paramV == 0.55` 守，摩擦真的生效由 `_diag_r365_fricown.py` 守。
        s.chk("I4 调参路径仍生效（μ=0.55 落到权威值/面板；Matter 通道按新架构为 0）",
              r4.get("wFrict") == 0.55 and q4["box"]["pair"] is not None
              and abs(q4["box"]["pair"]["f"]) < 1e-9
              and abs((q4["box"].get("f") or 0)) < 1e-9,
              "set=%s pair=%s" % (r4, q4["box"]["pair"]))
        s.chk("I4b 调参路径仍生效（e=0.9 → pair r=0.900）",
              r4.get("wBounc") == 0.9 and q4["box"]["pair"] is not None
              and abs(q4["box"]["pair"]["r"] - 0.9) < 1e-9,
              "pair r=%s" % (q4["box"]["pair"] or {}).get("r"))

        # ---- 阶段5：再往返一轮 —— 已调过的体值**保留**（不许被修复洗掉）------
        pg.evaluate(CLICKMODE, "high"); pg.wait_for_timeout(400)
        pg.evaluate(CLICKMODE, "uni"); pg.wait_for_timeout(400)
        q5 = pg.evaluate(READ)
        show("已调值再往返后保留", q5)
        s.chk("I5 用户调过的 μ=0.55 保留",
              q5["box"]["wFrict"] == 0.55, "wFrict=%s" % q5["box"]["wFrict"])
        s.chk("I5b 用户调过的 e=0.9 保留（mb.r=0.9）",
              abs(q5["box"]["r"] - 0.9) < 1e-9, "r=%s" % q5["box"]["r"])

        # ---- 阶段6：高中模式下新画的体也吃高中默认 ---------------------------
        pg.evaluate(CLICKMODE, "high"); pg.wait_for_timeout(300)
        pg.evaluate(ARM_RECT)
        pg.mouse.move(700, 200); pg.mouse.down()
        for k in range(1, 7):
            pg.mouse.move(700 + 10 * k, 200 + 8 * k)
        pg.mouse.up()
        pg.wait_for_timeout(1800)
        q6 = pg.evaluate(READ)
        show("高中模式新画的方块（未调参）", q6)
        s.chk("I6 高中新画的体 mb.friction=0",
              q6["box"] is not None and q6["box"]["f"] == 0,
              "f=%s" % (q6["box"] or {}).get("f"))
        s.chk("I6b 高中新画的体 e=0",
              q6["box"]["r"] == 0, "r=%s" % q6["box"]["r"])

        # ---- 阶段7：切回大学 —— 新画的体也恢复默认 --------------------------
        pg.evaluate(CLICKMODE, "uni"); pg.wait_for_timeout(500)
        q7 = pg.evaluate(READ)
        show("切回大学（含高中新画的体）", q7)
        s.chk("I7 高中新画体切回后也恢复 μ=0.08",
              q7["box"]["f"] == 0.08, "f=%s" % q7["box"]["f"])

        # ---- 阶段8：页面异常 -------------------------------------------------
        s.chk("I8 页面零异常", not s.pageerrors,
              str(s.pageerrors[:3]) if s.pageerrors else "无")

        print()
        print("R89_ALL_OK: %s" % (len(s.failed) == 0))


if __name__ == "__main__":
    main()
