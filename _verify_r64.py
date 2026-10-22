# -*- coding: utf-8 -*-
"""R64 验收（真实入口 / 真鼠标）：

用户原话：
  ①「给弹簧也增加一个固定方向的功能，右键弹簧点击固定方向后，弹簧的方向不再发生变化，
     即只能往那个方向运动拉伸」
  ②「给那些物体的参数里面增加可以调控质量大小，与地面的摩擦系数大小，如果此时该物体
     还接触了其他的物体，则还会临时显示与该物体的摩擦系数大小」

实现要点：
  ① 方向锁 = 导轨模型：S.dirLock 记下锁定瞬间的（中点, 方向），端点在 refreshSpringGeom
     （唯一咽喉）投影到导轨 —— 渲染/弹力方向/镜像板全部自动锁定；锚点相对导轨的纯垂直
     偏移产生「导向力」（springGuideForce，走 springForceOn → R63 限幅自动生效）。
  ② W 体参数：wmass = 质量乘数（JS B.mass 与 Matter setMass(自然质量×乘数) 同步）；
     wfrict 写本体 + 所有 parts，并**刷新活动碰撞对**（pair.friction 只在 collisionStart
     算一次，不刷新就「贴地调速无效」）；面板接触区逐帧列出活动对的配对摩擦（临时显示）。

本脚本按两组断言：
  组1 方向锁：菜单路径锁定/解除、锁后垂直拖不动方向、导向力白盒数值、拖整体搬导轨、复制继承
  组2 质量/摩擦：乘数同步（JS + Matter）、弹簧响应 ∝ 1/m、活动对实时刷新、面板接触显示、复制继承

跑法：D:/python3.12.1/python.exe _verify_r64.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite, dock_center, drag_letter, grab_pt_A as grab_pt, drag_rel

FAILED = []


def chk(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + ("  " + info if info else ""))
    if not cond:
        FAILED.append(name)


S64_SETUP = """
(o)=>{
  clearAll();GRAV=2600;SPR_KS_DEF=180;
  var y0=720-o.hh;
  var r1=shapeOutline('rect',430,y0-o.hh,430+2*o.hw,y0+o.hh);
  var A=mkBoundary(r1.pts,{shape:'poly',closed:true});
  var r2=shapeOutline('rect',430+2*o.hw+o.gap,y0-o.hh,430+4*o.hw+o.gap,y0+o.hh);
  var B=mkBoundary(r2.pts,{shape:'poly',closed:true});
  window.__A=A;window.__B=B;
  var S=makeSpring(A.x+A.hw,A.y,B.x-B.hw,B.y);
  // ★R130：钉回**锚点工作点**（gain=1 的标定点）——旧夹具浮在出厂默认上（第 4 次复发）。
  //   默认 150→300 且夹子锚点冻结后，不钉就吃 gain=2 的 2.7g 天花板 ⇒ 1d2 的 1.35g 限幅
  //   根本不触发（假红）。旧基线无 SPR_KS_ANCHOR ⇒ 回落 SPR_KS_DEF（no-op）。
  if(typeof applyParam==='function')applyParam(S,PARAM_DEFS.sk,
      (typeof SPR_KS_ANCHOR!=='undefined')?SPR_KS_ANCHOR:SPR_KS_DEF);
  S.anc[0]={B:A};springAnchorOffset(S,0);
  S.anc[1]={B:B};springAnchorOffset(S,1);
  springSyncEnds(S);window.__S=S;
  window.__th0=S.th;
  return {len:S.len,th:+(S.th*57.29578).toFixed(2)};}
"""

S64_STATE = """
()=>{var S=window.__S;
  var L=S.dirLock;
  var out={th:+(S.th*57.29578).toFixed(3),cur:+S.cur.toFixed(2),
           lock:!!L,railDev:null};
  if(L){out.mx=L.mx;out.my=L.my;out.ux=L.ux;out.uy=L.uy;
    // e0/e1 到导轨线的垂直距离（应恒为 0）
    var d0=Math.abs((S.e0.x-L.mx)*L.uy-(S.e0.y-L.my)*L.ux);
    var d1=Math.abs((S.e1.x-L.mx)*L.uy-(S.e1.y-L.my)*L.ux);
    out.railDev=+Math.max(d0,d1).toFixed(6);}
  return out;}
"""

S64_GUIDE = """
(o)=>{
  var A=window.__A,S=window.__S;
  Matter.Body.setPosition(A.mb,{x:A.x,y:A.y-o.off});A.y=A.y-o.off;
  Matter.Body.setVelocity(A.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(A.mb,0);
  var v0=A.mb.velocity.y;
  springGuideForce(S,1/60);
  return {dv:+(A.mb.velocity.y-v0).toFixed(4),
          exp:+(S.ks*o.off/1*(1/60)/60).toFixed(4)};}
"""

S64_RIGMOVE = """
(o)=>{var S=window.__S;
  // ★ 2026-09-18 修 flaky（核心回归里 1e 时红时绿）：**把「读 → 动 → 比」压进同一次 evaluate**。
  //   旧形态是「先 evaluate(S64_STATE) 取 mx/my → 再 evaluate(S64_RIGMOVE) 搬 → 拿两个数相减」，
  //   两次 evaluate 之间会**跑帧**：springRailFollow 每帧按锚点的实时垂直偏移重算导轨
  //   （锚点宿主是自由体、air=0 永不停），于是「搬之前的 mx」在机器忙时已经不是搬的时刻的值
  //   ⇒ 少读/多读一帧的漂移直接落在 0.5px 的容差里。忙机器上失败、空机器上通过 = 判据在量负载。
  //   这与 _reg_all.sh 头部 RETRY POLICY 的第 ② 条修法同源（导轨每帧重算 ⇒ 不许留帧缝）。
  var L0=S.dirLock,mx0=L0?L0.mx:null,my0=L0?L0.my:null;   // 同一次 evaluate 内取「前值」
  springMoveRig(S,o.dx,o.dy);
  var L=S.dirLock;
  return {mx0:mx0,my0:my0,mx:+L.mx.toFixed(2),my:+L.my.toFixed(2)};}
"""

S64_COPYSPR = """
()=>{var S=window.__S;
  // ★ 同 1e：源导轨的 mx/my 必须在**复制之前、同一次 evaluate 内**取，否则两次 evaluate 之间
  //   跑帧 ⇒ springRailFollow 已经搬过导轨 ⇒ 「副本 = 源 + (56,44)」的差值里混进帧缝漂移。
  var L0=S.dirLock,sx=L0?L0.mx:null,sy=L0?L0.my:null;
  copyBody(S);
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(B.kind==='S'&&B!==S)return {lock:!!B.dirLock,srcMx:sx,srcMy:sy,
      mx:B.dirLock?+B.dirLock.mx.toFixed(1):null,
      my:B.dirLock?+B.dirLock.my.toFixed(1):null};}
  return {lock:false,srcMx:sx,srcMy:sy};}
"""

S64_SETUP2 = """
(o)=>{
  clearAll();GRAV=2600;SPR_KS_DEF=180;
  var y0=720-o.hh;
  var r1=shapeOutline('rect',500,y0-o.hh,500+2*o.hw,y0+o.hh);
  var A=mkBoundary(r1.pts,{shape:'poly',closed:true});
  window.__A=A;
  return {nat:+A._natMass.toFixed(4),mbMass:+A.mb.mass.toFixed(4)};}
"""

S64_MASS = """
(o)=>{var A=window.__A;
  applyParam(A,PARAM_DEFS.wmass,o.mul);
  var out={jsMass:+A.mass.toFixed(3),mbMass:+A.mb.mass.toFixed(4),
           nat:+A._natMass.toFixed(4)};
  Matter.Body.setVelocity(A.mb,{x:0,y:0});
  var v0=A.mb.velocity.x;
  springForceOn(A,1000,0,1/60,null,null);        // 1000 < 限幅 0.9g·2.5·asp —— 不削
  out.dvx=+(A.mb.velocity.x-v0).toFixed(5);
  out.expDv=+(1000/o.mul/1*(1/60)/60).toFixed(5);
  return out;}
"""

S64_FRICT = """
(o)=>{var A=window.__A;
  applyParam(A,PARAM_DEFS.wfrict,o.mu);
  // ★★2026-10-04 随 R132-9v 新语义重写（旧判据期望 mb/parts.friction == μ，现在必然为 0）：
  //   用户**显式调过 μ** 的 W 体改走 `wfSelfFriction` 自算库仑摩擦 ⇒ `applyWFrict` 里
  //   `B.mb.friction = _own ? 0 : v`，且所有 parts 同样置 0（把 Matter 自己的摩擦通道关掉，
  //   否则两个来源叠加、减速度变成 0.65g+1.7μg 那种非教科书形态）。
  //   μ 的**真源**是 JS 侧的 `B.wFrict`（面板参数链），不再是 Matter 字段。
  //   静摩擦仍跟随 μ：`frictionStatic = wfStaticOf(μ)`（μ>0.6 才放开，否则保持 0.6）。
  var pf=A.mb.parts||[],partsZero=true;
  for(var i=0;i<pf.length;i++)if(Math.abs(pf[i].friction)>1e-9)partsZero=false;
  // 配对静摩擦 = refreshWPairs 刷新生效时**唯一可观测**的通道（pair.friction 恒 0，无信息量）
  var pairFs=null;
  var list=MW.engine.pairs.list;
  for(var k=0;k<list.length;k++){
    var pr=list[k];
    var a=pr.bodyA.parent||pr.bodyA,b=pr.bodyB.parent||pr.bodyB;
    if(a!==A.mb&&b!==A.mb)continue;
    pairFs=+pr.frictionStatic.toFixed(4);break;
  }
  return {wFrict:(A.wFrict==null?null:+A.wFrict.toFixed(4)),
          ownFric:!!A._ownFric,
          mbF:+A.mb.friction.toFixed(4),partsZero:partsZero,
          pairFs:pairFs};}
"""

S64_CONTACTS = """
()=>{var A=window.__A;
  openParams(A,null);
  return {open:document.getElementById('pbox').classList.contains('on')};}
"""

S64_CONTACT_READ = """
()=>{var el=document.getElementById('pcontacts');
  /* ★★★R143-l（用户 2026-10-16 原话：「把参数面板最底下这个**给删了**，不需要显示这个全场和
     什么什么接触或什么的对象」）—— 接触区**整块已从产品删除**。本常量照 `snapWToGround`
     （R132-9i）的先例改成**退场填空壳**：读不到元素就返回 `absent:true`。
     为什么要改：原来 `el` 为 null 时 `.classList` 直接抛 TypeError，Playwright 把异常抛到
     Python 侧 ⇒ **整支脚本崩在这里**（不是断言失败，是「尺子自己坏了」）。
     正确的表现是「大声报出一条明确的断言」，不是 Traceback。 */
  if(!el)return {on:false,txt:'',absent:true};
  return {on:el.classList.contains('on'),txt:el.textContent};}
"""

# R77 收尾新增：把接触区按「行」结构化读出来（行标记 ●/○ + 对方名 + 数值文本）。
# ★R143-l：接触区已删除 ⇒ 本常量同样改成退场填空壳（见上面 S64_CONTACT_READ 的说明）。
S64_CONTACT_ROWS = """
()=>{var el=document.getElementById('pcontacts');
  if(!el)return {on:false,title:null,rows:[],absent:true};
  var rs=el.querySelectorAll('.pc-r'),out=[];
  for(var i=0;i<rs.length;i++){
    var sp=rs[i].querySelectorAll('span');if(sp.length<2)continue;
    var nm=sp[0].textContent;
    var mark=(nm.indexOf('\\u25cf')>=0)?'on':(nm.indexOf('\\u25cb')>=0?'off':'?');
    out.push({mark:mark,name:nm.replace(/[\\u25cf\\u25cb\\s]/g,''),txt:sp[1].textContent});
  }
  var t=el.querySelector('.pc-t');
  return {on:el.classList.contains('on'),title:t?t.textContent:null,rows:out};}
"""

S64_COPYW = """
()=>{var A=window.__A;
  copyBody(A);
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(B.kind==='W'&&B!==A)return {mMul:B.mMul||null,wFrict:(B.wFrict!=null)?B.wFrict:null,
      mbOK:B._natMass?Math.abs(B.mb.mass-B._natMass*B.mMul)<1e-6:false};}
  return {};}
"""


def rail_menu(pg, on=True):
    """右键弹簧 -> 点「固定方向/取消固定方向」。
    注意（L024/L026 的几何陷阱重演）：makeSpring 自然长度钳到 >=110px，gap=45 时弹簧穿过
    方块；nearInk 判定带 15px、弹簧抓取带 16px。合法点击点是一条窄缝，且 1e/1f 搬移/复制后
    几何会变 —— 依次尝试多个候选点，直到菜单确实属于弹簧再点条目。"""
    cands = pg.evaluate("""()=>{var S=window.__S;
      var dx=S.e1.x-S.e0.x,dy=S.e1.y-S.e0.y,d=Math.hypot(dx,dy)||1;
      var pts=[[25,d/2],[0.5*d,0.5],[Math.max(17,d-25),d-25]];
      var out=[];
      for(var i=0;i<pts.length;i++){var t=pts[i][0];
        out.push([S.e0.x+dx/d*t,S.e0.y+dy/d*t]);
        out.push([S.e0.x-dx/d*t,S.e0.y-dy/d*t]);}
      return out;}""")
    for pt in cands:
        pg.mouse.move(pt[0], pt[1]); pg.wait_for_timeout(80)
        pg.mouse.click(pt[0], pt[1], button='right'); pg.wait_for_timeout(200)
        ok = pg.evaluate("""()=>{var it=document.querySelector('#menu [data-act="dirlock"]');
          return {on:document.getElementById('menu').classList.contains('on'),
                  hidden:it?it.classList.contains('hide'):null,
                  bodyKind:(typeof menuBody!=='undefined'&&menuBody)?menuBody.kind:null};}""")
        if ok['on'] and ok['hidden'] is False and ok['bodyKind'] == 'S':
            pg.evaluate("""()=>{document.querySelector('#menu [data-act="dirlock"]').click();}""")
            pg.wait_for_timeout(150)
            return True
        pg.evaluate("()=>closeMenu()")
    print("      (所有候选点都没命中弹簧菜单)")
    return False


with Suite(viewport=(1400, 900)) as s:
    pg = s.page
    pg.goto(s.url); pg.wait_for_timeout(900)

    # ---------------- 组1 方向锁 ----------------
    print("组1 弹簧固定方向（导轨模型）")
    st = pg.evaluate(S64_SETUP, {"hw": 45, "hh": 45, "gap": 45})
    pg.wait_for_timeout(1300)
    th0 = st['th']
    rail_menu(pg)                                  # 右键 -> 固定方向
    st1 = pg.evaluate(S64_STATE)
    chk("1a 菜单锁定：dirLock 记下导轨，方向 == 锁定瞬间的弹簧朝向",
        st1['lock'] is True and abs(st1['th'] - th0) < 0.5 and (st1['railDev'] if st1['railDev'] is not None else 99) < 0.02,
        "lock=%s th=%.2f°(初 %.2f°) 导轨偏差 %s" % (st1['lock'], st1['th'], th0, st1['railDev']))

    # 1g 解除锁定：再点一次菜单（紧跟 1a 做 —— 1e/1f 的搬移+复制会把右键窄窗几何弄乱）。
    # 方块还在沿导轨滑行时右键窄窗会漂移 —— 整个「右键+点击」流程重试最多 4 次。
    ok1g = False
    st3 = None
    for _ in range(4):
        if rail_menu(pg):
            st3 = pg.evaluate(S64_STATE)
            if st3['lock'] is False:
                ok1g = True
                break
        pg.wait_for_timeout(400)
    chk("1g 菜单再点解除锁定（dirLock 清空）", ok1g and st3 is not None and st3['lock'] is False,
        "lock=%s" % (st3['lock'] if st3 else None))
    # 重新锁定，跑后续几何断言（同样带重试）
    stR = None
    for _ in range(4):
        if rail_menu(pg):
            stR = pg.evaluate(S64_STATE)
            if stR['lock'] is True:
                break
        pg.wait_for_timeout(400)
    chk("1g2 重新锁定成功", stR is not None and stR['lock'] is True)

    # 1b 锁定后垂直拖宿主：弹簧方向纹丝不动，端点贴在导轨上
    x0, y0 = grab_pt(pg)
    steps = 14
    pg.mouse.move(x0, y0); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(40)
    for i in range(1, steps + 1):
        pg.mouse.move(x0 - 6 * i, y0 - 60 * i / steps)
        pg.wait_for_timeout(28)
    pg.wait_for_timeout(120)                       # 保持按住，垂直偏移已达 60px
    held = pg.evaluate(S64_STATE)
    pg.mouse.up(); pg.wait_for_timeout(1600)
    aft = pg.evaluate(S64_STATE)
    chk("1b 锁定后垂直拖 A 60px（按住时）：弹簧方向不变、端点仍在导轨上",
        abs(held['th'] - th0) < 0.5 and (held['railDev'] if held['railDev'] is not None else 99) < 0.02,
        "按住时 th=%.2f° 导轨偏差 %spx" % (held['th'], held['railDev']))
    chk("1c 松手落回后方向依旧锁定",
        abs(aft['th'] - th0) < 1.0 and (aft['railDev'] if aft['railDev'] is not None else 99) < 0.02,
        "松手后 th=%.2f° 导轨偏差 %spx" % (aft['th'], aft['railDev']))

    # 1d 导向力白盒：锚点垂直偏移 -> 指向导轨的恢复力（未触及竖直限幅 1.35g 的档位）
    g = pg.evaluate(S64_GUIDE, {"off": 10})
    chk("1d 导向力 Δvy == ks·off/m·dt/60（off=10，方向指向导轨）",
        abs(g['dv'] - g['exp']) < 0.05 and g['dv'] > 0,
        "实测 %.4f / 理论 %.4f" % (g['dv'], g['exp']))
    g2 = pg.evaluate(S64_GUIDE, {"off": 30})       # 30px 时力 5400 > 1.35g=3510 → 被限幅
    chk("1d2 大偏移时导向力被 R63 竖直限幅压到 1.35g（3510/3600=0.975）",
        abs(g2['dv'] - 0.975) < 0.03, "实测 %.4f" % g2['dv'])

    # 1e 拖整体 = 导轨跟着搬
    #   ⚠ 前值改为由 S64_RIGMOVE 在同一次 evaluate 内回传（mx0/my0），不再用上一句 S64_STATE 的读数
    #     —— 两次 evaluate 之间的帧缝会让 springRailFollow 先把导轨搬走（详见 S64_RIGMOVE 注释）。
    rm = pg.evaluate(S64_RIGMOVE, {"dx": 50, "dy": 25})
    chk("1e springMoveRig 平移整条弹簧时导轨原点同步平移 (+50,+25)",
        abs(rm['mx'] - (rm['mx0'] + 50)) < 0.5 and abs(rm['my'] - (rm['my0'] + 25)) < 0.5,
        "mx %.1f->%.1f  my %.1f->%.1f（同一次 evaluate 内取前值，无帧缝）"
        % (rm['mx0'], rm['mx'], rm['my0'], rm['my']))

    # 1f 复制整体：副本继承方向锁（导轨平移 +56,+44）
    cp = pg.evaluate(S64_COPYSPR)
    chk("1f copyBody 复制的弹簧继承 dirLock，导轨随副本平移",
        cp['lock'] and abs(cp['mx'] - (cp['srcMx'] + 56)) < 2 and abs(cp['my'] - (cp['srcMy'] + 44)) < 2,
        "副本 mx=%.1f my=%.1f（源 %.1f,%.1f，同为复制前同一次 evaluate 内读数）"
        % (cp['mx'], cp['my'], cp['srcMx'], cp['srcMy']))

    # 1g 已提前到 1a 之后（几何干净时走菜单路径）；此处只保留搬移/复制的断言

    print("组2 W 体质量/摩擦 + 接触摩擦显示")
    st = pg.evaluate(S64_SETUP2, {"hw": 45, "hh": 45})
    pg.wait_for_timeout(1400)                      # 落地贴稳，与地面建立接触对
    ms = pg.evaluate(S64_MASS, {"mul": 2.5})
    chk("2a 质量乘数 ×2.5：JS B.mass 与 Matter mb.mass(=自然质量×2.5) 同步",
        abs(ms['jsMass'] - 2.5) < 1e-6 and abs(ms['mbMass'] - ms['nat'] * 2.5) < 1e-3,
        "JS %.3f  Matter %.3f = 自然 %.3f × 2.5" % (ms['jsMass'], ms['mbMass'], ms['nat']))
    chk("2a2 弹簧响应 ∝ 1/m（Δv == f/2.5·dt/60，未被限幅）",
        abs(ms['dvx'] - ms['expDv']) < 0.01,
        "实测 %.5f / 理论 %.5f" % (ms['dvx'], ms['expDv']))
    fr = pg.evaluate(S64_FRICT, {"mu": 0.85})
    # ★★2026-10-04 判据随 R132-9v 重写（旧口径「mb/parts.friction == μ」在新设计下必然读 0 ——
    #   用户调过 μ 的 W 体把 Matter 摩擦通道关掉、改走 `wfSelfFriction` 自算库仑摩擦）。
    #   现在要守的是**参数链完整 + 让位语义正确**：μ 进 `B.wFrict`、`_ownFric` 立起、
    #   Matter 侧 friction 归零（否则两个来源叠加 ⇒ 减速度变成非教科书的 0.65g+1.7μg）。
    chk("2b 摩擦 0.85 写入参数真源 B.wFrict；Matter 摩擦通道按 R132-9v 让位（mb/全部 parts friction=0）",
        fr['wFrict'] is not None and abs(fr['wFrict'] - 0.85) < 1e-9
        and fr['ownFric'] and abs(fr['mbF']) < 1e-9 and fr['partsZero'],
        "B.wFrict=%s  _ownFric=%s  mb.friction=%.2f  parts 全 0=%s"
        % (fr['wFrict'], fr['ownFric'], fr['mbF'], fr['partsZero']))
    # 读对之前先唤醒并等它重新贴稳：springForceOn/setMass 会唤醒方块，若读取瞬间恰好
    # 与地面短暂分离（pair 被移除），断言会假 FAIL —— 2d 的接触区（500ms 后读）就正常
    pg.evaluate("()=>{var A=window.__A;Matter.Sleeping.set(A.mb,false);A.mb.positionPrev={x:A.mb.position.x,y:A.mb.position.y};}")
    pg.wait_for_timeout(500)
    fr2 = pg.evaluate(S64_FRICT, {"mu": 0.05})
    # ★观测点换到 **pair.frictionStatic**：新设计下 pair.friction 恒 0（mb.friction=0）无信息量，
    #   而静摩擦跟随 μ —— μ=0.85(> WF_STATIC_CAP 0.6) ⇒ 0.85；μ=0.05 ⇒ 回到 0.6。
    #   从 0.85 降到 0.6 **就是**「贴地调 μ 让活动对实时刷新」的可观测证据
    #   （若 refreshWPairs 没跑，pair 会停在上一个 0.85）。
    chk("2c 贴地调 μ 实时生效：活动对的静摩擦被刷新（μ=0.85→0.05 ⇒ pair.frictionStatic 0.85→0.6）",
        fr2['pairFs'] is not None and abs(fr2['pairFs'] - 0.6) < 1e-6,
        "pair frictionStatic=%s（上一档 μ=0.85 时为 %.4f；0.6 = wfStaticOf(0.05)）"
        % (fr2['pairFs'], fr['pairFs'] if fr['pairFs'] is not None else -1))

    ct = pg.evaluate(S64_CONTACTS)
    pg.wait_for_timeout(500)
    # ★★★R143-l：2d / 2d1 / 2d2 三条判据（贴地列出「地面」+ 配对摩擦 0.05、●/○ 标记、
    #   悬空后改成 ○）守的是**「参数面板接触区」这个功能** —— 而用户 2026-10-16 明确要求：
    #     「把参数面板最底下这个**给删了**，不需要显示这个全场和什么什么接触或什么的对象」
    #   ⇒ 被守的对象已经不存在 ⇒ 三条整组退役，改立一条**正向守卫**：
    #     那个块必须不存在，面板里也不许再出现那两段文案。
    #   （口径同 `snapWToGround` 的退场填空壳 / R115 删滚动摩擦时 `_probe_r91` 组 A 的反转：
    #     **功能删除 ⇒ 守卫反转**，不做「静默跳过」。）
    pb_txt = pg.evaluate("()=>({has:!!document.getElementById('pcontacts'),"
                         "txt:((document.getElementById('pbox')||{}).textContent)||''})")
    chk("2d ★接触区整块已按用户要求删除（元素不存在 ∧ 面板无『配对摩擦』『全场对象』文案）",
        (not pb_txt["has"]) and ("配对摩擦" not in pb_txt["txt"])
        and ("全场对象" not in pb_txt["txt"]),
        "元素存在=%s ｜ 面板含『配对摩擦』=%s 『全场对象』=%s ｜ 用户原话：「把参数面板最底下"
        "这个给删了，不需要显示这个全场和什么什么接触或什么的对象」"
        % (pb_txt["has"], "配对摩擦" in pb_txt["txt"], "全场对象" in pb_txt["txt"]))
    pg.evaluate("()=>closeParams()")

    cw = pg.evaluate(S64_COPYW)
    chk("2e 复制的 W 体继承质量乘数与摩擦（Matter 质量按副本自然质量重算）",
        cw.get('mMul') == 2.5 and cw.get('wFrict') == 0.05 and cw.get('mbOK'),
        "mMul=%s wFrict=%s" % (cw.get('mMul'), cw.get('wFrict')))

    print("PAGEERRORS:", s.pageerrors[:3])
    chk("3a 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))

    print("================================")
    if FAILED:
        print("R64_ALL_OK: False  失败项：%s" % FAILED)
    else:
        print("R64_ALL_OK: True")
