# -*- coding: utf-8 -*-
"""_probe_r103.py —— R103 回归探针（登记 _reg_all.sh 用）。

覆盖（对应 R103 各项 + 本轮 B1/D1 修复）：
  组 G1 传送带高中模式摩擦（R103-2）：高中模式下带面 μ 不得被洗成 0，物体必须被带走。
  组 G2 杆连物体（R103-5）：锚点画小实心圆（非大黑圆）；静置不漂；拖杆带物。
  组 G3 铰链双击解除（R103-6 + B1）：铰链销双击 → 两端锚全清；不发生「松手即直锚」过约束。
  组 G4 铰链刚性（R103-7）：拖高释放 d→0（双边约束不可拉长）。
  组 G5 铰链限位+碰撞（R103-8 + D1）：风车摆角被限位兜住；两普通宿主**真碰撞**
        （Matter.Query.collides 深度 < 1.5px，AABB 贴住不算）。

━━ ★★2026-09-30（R131-63）两条判据的**过期根源**（A/B 已做，见每条断言旁注释）━━━━━━━━━━
本探针的两条红在 **R131-50 / R131-62 / R131-63_pre** 三个基线上逐条相同 ⇒ 不是某一轮引入。
根因是 **R131-21 的用户拍板**：「杆没有碰撞箱，只是对物体起约束作用」⇒ `rebuildRodMirror`
首行 `removeMatterBody(B); return;` ⇒ **杆的 `B.mb` 恒为 null**（`_diag_r192.py` 实测：
`rodResolve` 4 秒被调 956 次、**进函数体 0 次**；`_hinge` 为 true 的「杆·帧」计数 **0/242**）。
  · **G2**（原判据查 `R.mb.collisionFilter.group == -3`）—— 查的是**已被删除的杆镜面板**
    ⇒ `rg` 恒 null、永远 != -3，是**已废除语义**，不是产品回归。
    `_diag_r194.py` 实测：杆 `mb===null`、`rgroup=None`；而**有 Matter 体的那一端 C 仍进 −3**
    （`cgroup=-3 = HINGE_CGROUP`）⇒「C ↔ 杆互不碰撞」这条**用户可见契约仍被承担**，
    只是承担者从「杆镜面板」换成了「C 那一侧」。判据改写到这一端。
  · **G3**（原判据 `end['rodAnc0'] is False`）—— 判据形态写错了。
    `_diag_r195.py` 真鼠标复现 + 写入时刻追踪（包装 `rodTryAnchor` 记「写入前」快照）：
      双击前     H.anc = R|C      R.anc[0]=False
      双击后瞬间 H.anc = **None|None**  R.anc[0]=**True**
      `rodTryAnchor` 全程只被调 2 次；写入 `R.anc[0]` 那一次的「写入前」快照是
      `H=False/False` ⇒ **铰链已经解除**，这是「解除后杆自由端落在 C 上表面被常规吸附
      重新锚上」的**合法新约束**，不是 B1 要抓的「铰链 + 直锚并存 = 过约束」。
    判据改成**钉住真正的不变量**：不许在**铰链仍两端俱全**时写入直锚
    （即「R.anc[0] 由 false→true 的那一瞬，H 至少一端已空」）。

用法： D:/python3.12.1/python.exe _probe_r103.py [基线html名]
"""
import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("R103 探针  基线 = %s" % HTML)

PASS = []
CUR = "?"


def check(name, ok, info=""):
    PASS.append(bool(ok))
    tag = "OK " if ok else "红"
    print("  [%s] %s %s" % (tag, name, info))
    if not ok:
        print("  FAIL %s|%s" % (CUR, name))


CLEAR = r"""()=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  if(typeof ensureMatter==='function')ensureMatter();
  return bodies.length;}"""

ALIVE = "(ms)=>{var t0=MW.engine.timing.timestamp;var p=performance.now();" \
        "return new Promise(function(r){var id=setInterval(function(){" \
        "if(MW.engine.timing.timestamp>t0){clearInterval(id);r(true);}" \
        "else if(performance.now()-p>ms){clearInterval(id);r(false);}},40);});}"

# ★★R138-E④（用户 2026-10-08）：「高中模式」设置项已删，`.sbtn[data-mode="high"]` 不存在
#   ⇒ 旧写法必假红（规格变更导致尺子过期，不是产品回归）。改为**直接赋 PHYS_MODE** +
#   **复刻原切换委托全部副作用**（syncModeUI / W 体 applyWFrict+applyWBounc / 可动 W 体 ω 归零 /
#   S 体 springAnchorOffset + dirLock.auto 补摘），与 `_verify_r129.py` 同一范式。
#   ★不删用例：`high` 分支在产品里刻意保留为死路径，直接赋值继续覆盖它（传送带高中 μ=0 语义）。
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

# ---------------------------------------------------------------- G1 传送带
# 带子必须走产品器件入口 placeDevice（mkBoundary 画线不是带子）；带速字段 = B.conv。
G1_SETUP = r"""(cfg)=>{
  window.__R103={};
  ensureMatter&&ensureMatter();clearAll();
  var B=placeDevice('belt',cfg.bx,cfg.by);
  B.conv=0;                                   // 落体阶段不送（r99 教训）
  var sx=cfg.bx-60;
  var pts=[],r=cfg.r;
  for(var i=0;i<32;i++){var t=i/32*6.2832;pts.push([sx+Math.cos(t)*r,cfg.by-160+Math.sin(t)*r]);}
  var K=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  if(bodies.indexOf(K)<0)bodies.push(K);
  window.__B=B;window.__K=K;
  return {belt:!!B.belt,beltMu:B.wFrict,ballKind:K.kind,
          bx0:K?+K.x.toFixed(1):null};
}"""

G1_CONV = r"""(v)=>{var B=window.__B;B.conv=v;return {conv:B.conv};}"""

G1_READ = r"""()=>{var K=window.__K;
  return {bx:K?+K.x.toFixed(1):null,by:K?+K.y.toFixed(1):null};}"""


def g1_group(pg):
    global CUR
    CUR = "G1"
    print("\n=== G1 传送带高中模式摩擦（R103-2）===")
    rc = pg.evaluate(CLICKMODE, "high")
    print("  切高中模式 %s" % rc)
    check("切到高中模式", rc.get("phys") == "high")
    st = pg.evaluate(G1_SETUP, dict(bx=500, by=600, r=18))
    print("  G1_SETUP %s" % st)
    assert pg.evaluate(ALIVE, 2500), "模拟没在跑"
    check("带子建成（wFrict=0.6 保留）", st["belt"] is True and st["beltMu"] == 0.6,
          "belt=%s wFrict=%s" % (st["belt"], st["beltMu"]))
    pg.wait_for_timeout(900)            # 球落上带面、安顿
    pg.evaluate(G1_CONV, 130)
    pg.wait_for_timeout(1400)
    rd = pg.evaluate(G1_READ)
    print("  送带 1.4s 后 %s" % rd)
    check("高中模式球被带带走（Δx>25）", rd["bx"] is not None and rd["bx"] > st["bx0"] + 25,
          "bx %s → %s" % (st["bx0"], rd["bx"]))
    pg.evaluate(CLICKMODE, "uni")
    pg.wait_for_timeout(300)


# ---------------------------------------------------------------- 共用建模
# 固定块 + 杆 + 铰链 + 动块（B 组结构）
B_SETUP = r"""(cfg)=>{
  window.__R103={};
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  if(typeof ensureMatter==='function')ensureMatter();
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var A=box(cfg.ax,cfg.ay,cfg.ah);A.fixed=true;
  Matter.Body.setStatic(A.mb,true);Matter.Sleeping.set(A.mb,false);
  var R=makeRod(cfg.ax,cfg.ay+cfg.ah+cfg.len/2,0,0);
  if(typeof setRodLen==='function')setRodLen(R,cfg.len,false);
  R.th=Math.PI/2;refresh(R);rodTryAnchor(R);
  var jy=cfg.ay+cfg.ah+cfg.len;
  var H=makeHinge(cfg.ax,jy);
  H.e0.x=cfg.ax;H.e0.y=jy;H.e1.x=cfg.ax;H.e1.y=jy;refreshSpringGeom(H);
  springTryAnchor(H);
  var C=box(cfg.cx,cfg.cy,cfg.ch);
  Matter.Sleeping.set(C.mb,false);
  var q=hostClosestPoint(C,H.e0.x,H.e0.y);
  var i2=(H.anc[0]?1:0);
  var px=q?q.x:H.e0.x,py=q?q.y:H.e0.y;
  if(i2===0){H.e0.x=px;H.e0.y=py;}else{H.e1.x=px;H.e1.y=py;}
  refreshSpringGeom(H);springTryAnchor(H);
  window.__R103.R=R;window.__R103.H=H;window.__R103.A=A;window.__R103.C=C;
  function id(h){return h===A?'A':(h===C?'C':(h===R?'R':(h?'?':'null')));}
  return {rodAnc0:!!R.anc[0],rodAnc1:!!R.anc[1],
          hAnc0:H.anc[0]?id(H.anc[0].B):null,hAnc1:H.anc[1]?id(H.anc[1].B):null,
          pin:[Math.round(H.e0.x),Math.round(H.e0.y)],
          cgroup:(C.mb&&C.mb.collisionFilter)?C.mb.collisionFilter.group:null,
          rgroup:(R.mb&&R.mb.collisionFilter)?R.mb.collisionFilter.group:null};
}"""

B_READ = r"""()=>{var W=window.__R103,H=W.H,R=W.R,C=W.C;
  function id(h){return h===W.A?'A':(h===C?'C':(h===R?'R':(h?'?':'null')));}
  return {hAnc0:H.anc[0]?id(H.anc[0].B):null,hAnc1:H.anc[1]?id(H.anc[1].B):null,
          rodAnc0:!!R.anc[0],rodAnc1:!!R.anc[1],
          cx:+C.x.toFixed(1),cy:+C.y.toFixed(1)};}"""


def grab_obj(pg, x, y, objexpr, tries=4):
    """真鼠标按下并确认抓到 objexpr（eval 返回 true），按住状态返回。"""
    for _ in range(tries):
        pg.mouse.move(x, y)
        pg.mouse.down()
        pg.wait_for_timeout(80)
        g = pg.evaluate("()=>!!(%s)" % objexpr)
        if g:
            return True
        pg.mouse.up()
        pg.wait_for_timeout(250)
        x += 2  # 微调再试
    return False


def dblclick(pg, x, y, objexpr):
    """双击（两次按下-松开，间隔 <400ms），确认每次都抓到 objexpr。"""
    ok1 = grab_obj(pg, x, y, objexpr)
    if not ok1:
        pg.mouse.up()
        return False
    pg.mouse.up()
    pg.wait_for_timeout(120)
    ok2 = grab_obj(pg, x, y, objexpr, tries=2)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    return ok1 and ok2


def g2_group(pg):
    global CUR
    CUR = "G2"
    print("\n=== G2 杆连物体（R103-5）===")
    st = pg.evaluate(B_SETUP, dict(ax=500, ay=250, ah=28, len=150,
                                   cx=500, cy=520, ch=26))
    print("  G2_SETUP %s" % st)
    assert pg.evaluate(ALIVE, 2500), "模拟没在跑"
    check("杆上端锚定 A", st["rodAnc1"] is True)
    check("铰链两端 = 杆|C", st["hAnc0"] == "R" and st["hAnc1"] == "C",
          "%s|%s" % (st["hAnc0"], st["hAnc1"]))
    pg.wait_for_timeout(2000)
    rd = pg.evaluate(r"""()=>{var W=window.__R103,R=W.R,C=W.C;
      return {rg:(R.mb&&R.mb.collisionFilter)?R.mb.collisionFilter.group:null,
              cg:(C.mb&&C.mb.collisionFilter)?C.mb.collisionFilter.group:null,
              rod_mb_null:(R.mb===null),rod_mb_type:typeof R.mb,
              rcg:W.R._rcg||0,c_rcg:W.C._rcg||0,
              cx:+C.x.toFixed(1),cy:+C.y.toFixed(1)};}""")
    # ★★2026-09-30（R131-63）：原判据查**杆的镜面板**组号 —— R131-21 拍板删板后杆的 `mb`
    #   恒为 null（`_diag_r192.py`：刷新页后 rodResolve 进函数体 0 次、_hinge 0/242 帧），
    #   判据读到的 `rg` 恒 null、永远 != -3 ⇒ 尺子在**量一个已被删除的东西**，是已废除语义。
    #   `_diag_r194.py` A/B 实测：三个旧基线（R131-50/R131-62/R131-63_pre）本组逐条同样红。
    #   改写：查**有 Matter 体的那一端**（C）是否进 HINGE_CGROUP —— 这才是「C 与杆互不碰撞」
    #   这条**用户可见契约**在当前产品里的承担者（实测 cgroup=-3）。
    #   同时保留「杆确实没有镜面板」这条**结构断言**：它反过来是 R131-21 拍板的机器守卫，
    #   若哪天有人把杆镜面板加回来，这条会红（而不是像原来那样让 G2 变成恒假的空断言）。
    check("杆确实没有 Matter 镜面板（★R131-21 拍板语义的机器守卫：加回来就红）",
          rd["rod_mb_null"] is True, "mb=%s typeof=%s rg=%s"
          % (rd["rod_mb_null"], rd["rod_mb_type"], rd["rg"]))
    check("G2 铰链宿主 C 进 HINGE_CGROUP（−3；『C ↔ 杆互不碰撞』的承担者，杆侧已无板）",
          rd["cg"] == -3, "cgroup=%s（旧判据查的是已删除的杆镜面板 rg=%s）" % (rd["cg"], rd["rg"]))
    check("静置 2s C 不漂移（|dx|<3）", abs(rd["cx"] - 500.0) < 3, "cx=%s" % rd["cx"])
    # 拖杆带物
    rr = pg.evaluate(r"""()=>{var W=window.__R103,R=W.R;
      return {rx:Math.round(R.x),ry:Math.round(R.y)};}""")
    delivered = grab_obj(pg, rr["rx"], rr["ry"],
                         "grab.kind==='body'&&grab.obj===window.__R103.R")
    check("拖杆送达", delivered)
    if delivered:
        for k in range(1, 13):
            pg.mouse.move(rr["rx"] + 10 * k, rr["ry"])
            pg.wait_for_timeout(30)
        mid = pg.evaluate(r"""()=>{var W=window.__R103;
          return {cx:+W.C.x.toFixed(1)};}""")
        pg.mouse.up()
        pg.wait_for_timeout(600)
        end = pg.evaluate(B_READ)
        check("拖杆带物（Δx>60）", mid["cx"] > 560,
              "峰值 cx=%s" % mid["cx"])
        check("松手后 C 不回弹脱离", end["hAnc1"] == "C", "hAnc1=%s" % end["hAnc1"])
        # ★第三入口（rodTryAnchor）：拖杆松手时自由端正贴着铰链另一端的宿主 C，
        #   没有守卫的话杆自由端会被直锚到 C（过约束）。
        check("松手后杆自由端未被直锚到 C（第三入口守卫）", end["rodAnc0"] is False,
              "rodAnc0=%s" % end["rodAnc0"])


def g3_group(pg):
    global CUR
    CUR = "G3"
    print("\n=== G3 铰链双击解除（R103-6 + B1）===")
    st = pg.evaluate(B_SETUP, dict(ax=500, ay=250, ah=28, len=150,
                                   cx=500, cy=520, ch=26))
    print("  G3_SETUP %s" % st)
    assert pg.evaluate(ALIVE, 2500), "模拟没在跑"
    # ★★2026-09-30（R131-63）：装写入时刻追踪 —— 包一层 `rodTryAnchor`，把「被锚宿主是 R 的
    #   那一端由 false→true」的**写入前快照**记下来（含 H.anc 两端是否俱全）。
    #   为什么不只看末态：`_diag_r195.py` 真鼠标复现证明，双击解除后杆自由端落在 C 上表面
    #   会被**常规吸附**重新锚上（写入瞬间 H 已 None|None）⇒ 那是合法新约束，不是过约束。
    #   原判据 `end['rodAnc0'] is False` 把这条合法约束判成红 = 判据形态写错。
    pg.evaluate(r"""()=>{
      if(window.__r103g3)return window.__r103g3;
      window.__r103g3={events:[],calls:0};
      var orig=rodTryAnchor;
      window.rodTryAnchor=rodTryAnchor=function(B){
        var W=window.__R103;
        /* ★守卫必须连 W.H 一起查：G6/G7 会**重设** `window.__R103`（新对象没有 .H）
         *   ⇒ 只查 `!W` 会在那里抛 `Cannot read properties of undefined (reading 'anc')`，
         *   把异常注入页面、污染后续组的 pageerror 观测（第一版就踩了）。 */
        if(!B||!W||!W.H||B!==W.R)return orig(B);
        var h0=!!W.H.anc[0],h1=!!W.H.anc[1];
        var before={r0:!!B.anc[0],h0:h0,h1:h1};
        window.__r103g3.calls++;
        var r=orig(B);
        if(!before.r0&&!!B.anc[0]){
          window.__r103g3.events.push({call:window.__r103g3.calls,
            before:before,
            hinge_intact_at_write:(h0&&h1),
            host:(B.anc[0]&&B.anc[0].B===W.C)?'C':((B.anc[0]&&B.anc[0].B===W.A)?'A':'?')});
        }
        return r;};
      return window.__r103g3;}""")
    pg.wait_for_timeout(1500)
    rd = pg.evaluate(B_READ)
    check("初始不爬（C 停在 500±3）", abs(rd["cx"] - 500.0) < 3, "cx=%s" % rd["cx"])
    pin = pg.evaluate(r"""()=>{var H=window.__R103.H;
      return {x:Math.round(H.e0.x),y:Math.round(H.e0.y)};}""")
    ok = dblclick(pg, pin["x"], pin["y"],
                  "grab.kind==='body'&&grab.obj===window.__R103.C")
    check("双击销点两次都送达 C", ok)
    end = pg.evaluate(B_READ)
    print("  双击后 %s" % end)
    check("铰链两端锚全清", end["hAnc0"] is None and end["hAnc1"] is None,
          "%s|%s" % (end["hAnc0"], end["hAnc1"]))
    check("杆与 A 的锚保留（只解除销点）", end["rodAnc1"] is True)
    # ★判据改写到**真正的不变量**：不许在「铰链仍两端俱全」时写入直锚（那才是过约束）。
    #   B1 守卫的意图 = 「解除铰链后不许**同时**存在铰链 + 直锚」，
    #   **不是**「杆端永远不许被锚」（解除后落在宿主表面被吸附是正常功能，R106-3 用户要求过）。
    ev = pg.evaluate("()=>window.__r103g3")
    bad = [e for e in ev["events"] if e["hinge_intact_at_write"]]
    print("  rodTryAnchor 调用 %d 次；写入 R.anc[0] 的事件 %d 个；其中『铰链俱全时写入』%d 个"
          % (ev["calls"], len(ev["events"]), len(bad)))
    for e in ev["events"]:
        print("    · call#%d 写入前 R0=%s H=%s/%s → 铰链俱全=%s 宿主=%s"
              % (e["call"], e["before"]["r0"], e["before"]["h0"], e["before"]["h1"],
                 e["hinge_intact_at_write"], e["host"]))
    check("B1 守卫：解除铰链后不存在「铰链 + 直锚」。等价的机器判据 = 从未在**铰链两端俱全都还在**时写入直锚",
          len(bad) == 0,
          "违规写入 %d 个（旧判据 `rodAnc0 is False` 把『解除后落表面被常规吸附』判成红）" % len(bad))


def g4_group(pg):
    global CUR
    CUR = "G4"
    print("\n=== G4 铰链刚性（R103-7）===")
    st = pg.evaluate(B_SETUP, dict(ax=500, ay=250, ah=28, len=150,
                                   cx=500, cy=520, ch=26))
    assert pg.evaluate(ALIVE, 2500), "模拟没在跑"
    pg.wait_for_timeout(1200)
    rd = pg.evaluate(r"""()=>{var W=window.__R103,H=W.H,C=W.C;
      return {d:+Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y).toFixed(2),
              cx:Math.round(C.x),cy:Math.round(C.y)};}""")
    check("初始 d≈0", rd["d"] < 1, "d=%s" % rd["d"])
    delivered = grab_obj(pg, rd["cx"] + 24, rd["cy"],
                         "grab.kind==='body'&&grab.obj===window.__R103.C")
    check("抓 C 送达（W 体认墨线）", delivered)
    if not delivered:
        return
    for k in range(1, 6):
        pg.mouse.move(rd["cx"] + 24, rd["cy"] - 40 * k)
        pg.wait_for_timeout(16)
    rel = pg.evaluate(r"""()=>{var H=window.__R103.H;
      return {d:+Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y).toFixed(2)};}""")
    pg.mouse.up()
    trail = []
    t0 = time.time()
    while (time.time() - t0) < 2.0:
        trail.append(pg.evaluate(r"""()=>{var H=window.__R103.H;
          if(!H||H.dead)return -1;
          return +Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y).toFixed(2);}"""))
        pg.wait_for_timeout(120)
    endd = trail[-1]
    print("  松手前 d=%s  松手后末态 d=%s" % (rel["d"], endd))
    check("松手后铰链收回 d<1（刚性，不被拉长）", endd < 1, "d=%s" % endd)


# ---------------------------------------------------------------- G5 限位+碰撞
D_SETUP = r"""(cfg)=>{
  window.__R103={};
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  if(typeof ensureMatter==='function')ensureMatter();
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var A=box(cfg.ax,cfg.ay,cfg.ah);A.fixed=true;
  Matter.Body.setStatic(A.mb,true);Matter.Sleeping.set(A.mb,false);
  var H=makeHinge(cfg.ax,cfg.ay+cfg.ah);
  H.e0.x=cfg.ax;H.e0.y=cfg.ay+cfg.ah;H.e1.x=H.e0.x;H.e1.y=H.e0.y;
  refreshSpringGeom(H);springTryAnchor(H);
  var B=box(cfg.bx,cfg.by,cfg.bh);
  Matter.Sleeping.set(B.mb,false);
  var q=hostClosestPoint(B,H.e0.x,H.e0.y);
  var i2=(H.anc[0]?1:0);
  var px=q?q.x:H.e0.x,py=q?q.y:H.e0.y;
  if(i2===0){H.e0.x=px;H.e0.y=py;}else{H.e1.x=px;H.e1.y=py;}
  refreshSpringGeom(H);springTryAnchor(H);
  window.__R103.H=H;window.__R103.A=A;window.__R103.B=B;
  function id(h){return h===A?'A':(h===B?'B':(h?'?':'null'));}
  return {hAnc0:id(H.anc[0]?H.anc[0].B:null),hAnc1:id(H.anc[1]?H.anc[1].B:null),
          agroup:(A.mb&&A.mb.collisionFilter)?A.mb.collisionFilter.group:null,
          bgroup:(B.mb&&B.mb.collisionFilter)?B.mb.collisionFilter.group:null};}"""

D_KICK = r"""(v)=>{var B=window.__R103.B;
  Matter.Body.setVelocity(B.mb,{x:v/60,y:0});Matter.Sleeping.set(B.mb,false);
  return {vx:B.mb.velocity.x*60};}"""

D_SAMPLE = r"""(ms)=>{
  var W=window.__R103,H=W.H,B=W.B,A=W.A;
  var px=H.e0.x,py=H.e0.y;
  var t0=performance.now(),mxA=-1e9,mnA=1e9,mxAbs=0,mnD=1e9,n=0;
  var endDepth=0,endAng=0;
  return new Promise(function(res){
    function tick(){
      var ang=Math.atan2(B.y-py,B.x-px)*57.2958;
      if(ang>mxA)mxA=ang;if(ang<mnA)mnA=ang;
      var a=Math.abs(ang);if(a>mxAbs)mxAbs=a;
      var d=Math.hypot(B.x-px,B.y-py);if(d<mnD)mnD=d;
      var el=performance.now()-t0;
      // 几何深度（Query.collides 不看过滤组，量的是纯几何）。判别力在**末段窗**：
      // 销钉在 A 边缘上，摆动途中凸多边形在销附近必然瞬时相交；
      // 等 2.5s 摆稳后取 0.6s 窗内最大深度 —— 有碰撞时静止后归 ~0，
      // 同组豁免（D1 被变异）则 B 会停在 A 体内 → 末段深度残留 30px 级。
      if(el>ms+2000){
        endAng=ang;
        if(typeof Matter!=='undefined'&&Matter.Query&&Matter.Query.collides){
          var cl=Matter.Query.collides(A.mb,[B.mb]);
          if(cl&&cl.length&&cl[0].depth>endDepth)endDepth=cl[0].depth;
        }
      }
      n++;
      if(el<ms+2600)requestAnimationFrame(tick);
      else res({angMin:+mnA.toFixed(1),angMax:+mxA.toFixed(1),angAbsMax:+mxAbs.toFixed(1),
                minCenterDist:+mnD.toFixed(1),endDepth:+endDepth.toFixed(2),
                endAng:+endAng.toFixed(1),n:n});}
    tick();});}"""


def g5_group(pg):
    global CUR
    CUR = "G5"
    print("\n=== G5 铰链限位+宿主碰撞（R103-8 + D1）===")
    st = pg.evaluate(D_SETUP, dict(ax=500, ay=200, ah=40, bx=500, by=330, bh=26))
    print("  G5_SETUP %s" % st)
    assert pg.evaluate(ALIVE, 2500), "模拟没在跑"
    pg.wait_for_timeout(700)
    # ★组号必须静置后读（按帧同步，SETUP 同步读是时序伪象 —— G2 踩过同一坑，
    #   M6/M7 变异靠它漏抓过一轮）
    g5g = pg.evaluate(r"""()=>{var W=window.__R103,A=W.A,B=W.B;
      return {ag:(A.mb&&A.mb.collisionFilter)?A.mb.collisionFilter.group:null,
              bg:(B.mb&&B.mb.collisionFilter)?B.mb.collisionFilter.group:null};}""")
    check("普通|普通 铰链不进 HINGE_CGROUP / SPR_CGROUP（D1+M7，碰撞通道开启）",
          g5g["ag"] == 0 and g5g["bg"] == 0,
          "A=%s B=%s" % (g5g["ag"], g5g["bg"]))
    pg.evaluate(D_KICK, 900)
    r = pg.evaluate(D_SAMPLE, 3000)
    print("  踢后 3s+2.6s 稳: 摆角 [%+.1f°, %+.1f°] |ang|max=%.1f°  末角 %+.1f°  末段深度=%.2f"
          % (r["angMin"], r["angMax"], r["angAbsMax"], r["endAng"], r["endDepth"]))
    check("限位兜住（|ang|max≤181）", r["angAbsMax"] <= 181.0, "max=%.1f°" % r["angAbsMax"])
    check("铰链刚性保持（销→心距稳定 ≥24）", r["minCenterDist"] >= 24, "min=%.1f" % r["minCenterDist"])
    # ★判据 = 末角（不是末段深度）：贴面堆叠几何（销钉在共享边缘上）下，B 悬挂时与 A
    #   永远保持贴面接触，深度是解算残差（实测 4~10px 抖动）；而**变异体**（D1 豁免 /
    #   去掉卡死门）的稳态是楔死在 ~140°、深度 29px 级 —— 末角 ±15° 判据对两者都有 3°+
    #   的实测裕度，且有明确物理含义：受扰后必须回落成悬挂稳态。
    check("回落悬挂稳态（末角 90°±15）", abs(r["endAng"] - 90.0) <= 15.0,
          "endAng=%.1f endDepth=%.2f(信息量)" % (r["endAng"], r["endDepth"]))


# ------------------------------------------------- G6 杆|铰链近边界完整性（保锚判据）
# 杆|物体铰链：C 与杆镜面板同组豁免（HINGE_CGROUP）—— C 的折叠没有碰撞阻挡。
# 摆放 C 在 −95°（fold 偏差 95°，刚超 hlim 90°）+ 弱踢 vx=40，验证限位在近边界
# 启动时**不破坏锚**（endD≤1、销→心距不塌方）且回落下半平面。
# ★限位「存在性」（M9）不可机器判别 —— 三条死路实测（全文见 INVARIANTS §40）：
#   ①世界角判据不诚实：杆是单端锚定的可转动体（双摆系统），限位开启 angMin 仍 −84.6；
#   ②折叠角动态段无分离窗口：踢 450~900 扫描两基线贴着走（限位=软停，
#     ω>0.08rad/子步×240Hz≈19.2rad/s 即冲破；静置 dev−130 实验两基线同步外翻）；
#   ③准静态「钉住 vs 单调外翻」是双稳态：摆放时悬挂相位 ±2° 决定落哪个盆地
#     （实测同一产品基线先后跑出钉住轨迹与爆炸轨迹各一次）⇒ 天生 flaky，弃用。
#   ⇒ M9 已从变异矩阵移除（已知仪器盲区）；限位的行为验证靠人工/截图。
# ★本组只保：近边界启动不破坏约束、不触发风车逃逸、无 pageerror。
G6_SAMPLE = r"""(ms)=>{
  var W=window.__R103,H=W.H,C=W.C;
  var px=H.e0.x,py=H.e0.y;
  var t0=performance.now(),mxA=-1e9,mnA=1e9,mnD=1e9,n=0,endAng=0;
  return new Promise(function(res){
    function tick(){
      var ang=Math.atan2(C.y-py,C.x-px)*57.2958;
      if(ang>mxA)mxA=ang;if(ang<mnA)mnA=ang;
      var d=Math.hypot(C.x-px,C.y-py);if(d<mnD)mnD=d;
      endAng=ang;n++;
      if(performance.now()-t0<ms)requestAnimationFrame(tick);
      else{var W2=window.__R103,H2=W2.H;
        res({angMin:+mnA.toFixed(1),angMax:+mxA.toFixed(1),endAng:+endAng.toFixed(1),
             minDist:+mnD.toFixed(1),
             endD:+Math.hypot(H2.e1.x-H2.e0.x,H2.e1.y-H2.e0.y).toFixed(3),n:n});}}
    tick();});}"""


def g6_group(pg):
    global CUR
    CUR = "G6"
    print("\n=== G6 杆|铰链近边界完整性（R103-8，保锚）===")
    st = pg.evaluate(B_SETUP, dict(ax=500, ay=250, ah=28, len=150,
                                   cx=500, cy=520, ch=26))
    print("  G6_SETUP %s" % st)
    assert pg.evaluate(ALIVE, 2500), "模拟没在跑"
    pg.wait_for_timeout(1200)
    # 确定性摆放：把 C 绕销转 95°（材质锚点 = 旋转中心，仍钉在销上，铰链不拉伸）
    # ⇒ fold 偏差 95°，刚超 hlim 90° 一点。★不要摆大角度（130°+/180°）：组件力矩
    #   随力臂暴涨，限位回转被杆锚约束对冲后整体甩飞（实测 dev 外翻到 −171/+136）。
    st2 = pg.evaluate(r"""()=>{
      var W=window.__R103,C=W.C,H=W.H;
      var px=H.e0.x,py=H.e0.y;
      Matter.Body.rotate(C.mb,-95*Math.PI/180,{x:px,y:py});
      C.x=C.mb.position.x;C.y=C.mb.position.y;C.th=(C.th||0)-95*Math.PI/180;
      Matter.Body.setVelocity(C.mb,{x:40/60,y:0});Matter.Sleeping.set(C.mb,false);
      C.mb.frictionAir=0.0001;
      refreshSpringGeom(H);
      var d=+Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y).toFixed(2);
      var ang=+(Math.atan2(C.y-py,C.x-px)*57.2958).toFixed(1);
      return {ang:ang,d:d};}""")
    print("  超95°摆放 %s（期望 ang≈-5、d≈0）" % st2)
    pg.wait_for_timeout(300)
    r = pg.evaluate(G6_SAMPLE, 2600)
    print("  踢后: 摆角 [%+.1f°, %+.1f°] 末角 %+.1f°  minDist=%s endD=%s"
          % (r["angMin"], r["angMax"], r["endAng"], r["minDist"], r["endD"]))
    # ★只作粗粒度兜底（排整体风车逃逸）：杆可绕远端锚转，双摆甩动让世界角方差大
    #   （同配置实测 −2.5 ~ −16.9），细判据不诚实；真正的完整性判据在下面。
    check("近边界启动无整体逃逸（angMin≥−60）", r["angMin"] >= -60.0,
          "angMin=%.1f" % r["angMin"])
    # ★锚完好只量 endD（铰链两端重合，约束的本体）：销→心距是几何导出量，
    #   conPull 瞬态滞后让它随摆速塌到 9~26 波动（实测），卡阈值必 flaky。
    check("末态锚完好（endD≤1）", r["endD"] <= 1.0, "endD=%s minDist=%s(信息量)" % (r["endD"], r["minDist"]))


# ------------------------------------------------- G7 直锚携带（抓 E5 变异）
# 杆**直接锚定**在动态方块上（无铰链）：拖杆时方块必须被 E5 的携带逻辑带着走 ——
# 铰链连接的物体靠约束跟随，直锚宿主只有 E5 这一条路，没有它杆会从方块上「抽走」。
G7_SETUP = r"""(cfg)=>{
  window.__R103={};
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  if(typeof ensureMatter==='function')ensureMatter();
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var B=box(cfg.bx,cfg.by,cfg.bh);          // 动态宿主
  Matter.Sleeping.set(B.mb,false);
  var R=makeRod(cfg.bx,cfg.by-cfg.bh-cfg.len/2,0,0);
  if(typeof setRodLen==='function')setRodLen(R,cfg.len,false);
  R.th=Math.PI/2;refresh(R);rodTryAnchor(R);
  window.__R103.R=R;window.__R103.B1=B;
  function id(h){return h===B?'B1':(h===R?'R':(h?'?':'null'));}
  return {anc0:R.anc[0]?id(R.anc[0].B):null,anc1:R.anc[1]?id(R.anc[1].B):null,
          bx:B?+B.x.toFixed(1):null};
}"""


def g7_group(pg):
    global CUR
    CUR = "G7"
    print("\n=== G7 直锚携带（R103-5，抓 E5 变异）===")
    st = pg.evaluate(G7_SETUP, dict(bx=500, by=650, bh=26, len=150))
    print("  G7_SETUP %s" % st)
    assert pg.evaluate(ALIVE, 2500), "模拟没在跑"
    check("杆下端直锚动态块", (st["anc0"] == "B1") != (st["anc1"] == "B1"),
          "anc0=%s anc1=%s" % (st["anc0"], st["anc1"]))
    pg.wait_for_timeout(1500)
    rd = pg.evaluate(r"""()=>{var W=window.__R103,R=W.R,B=W.B1;
      return {bx:+B.x.toFixed(1),rx:Math.round(R.x),ry:Math.round(R.y),
              anc:!!(R.anc[0]||R.anc[1])};}""")
    check("静置 1.5s 方块不漂（|dx|<3）", abs(rd["bx"] - 500.0) < 3, "bx=%s" % rd["bx"])
    delivered = grab_obj(pg, rd["rx"], rd["ry"],
                         "grab.kind==='body'&&grab.obj===window.__R103.R")
    check("拖杆送达", delivered)
    if not delivered:
        return
    for k in range(1, 13):
        pg.mouse.move(rd["rx"] + 10 * k, rd["ry"])
        pg.wait_for_timeout(30)
    mid = pg.evaluate(r"""()=>{var W=window.__R103;return {bx:+W.B1.x.toFixed(1)};}""")
    pg.mouse.up()
    pg.wait_for_timeout(500)
    end = pg.evaluate(r"""()=>{var W=window.__R103,R=W.R,B=W.B1;
      return {bx:+B.x.toFixed(1),anc:!!(R.anc[0]||R.anc[1])};}""")
    check("拖杆带直锚宿主（Δx>60）", mid["bx"] > 560, "峰值 bx=%s" % mid["bx"])
    check("松手后锚保持", end["anc"] is True)


def main():
    with Suite(viewport=(1400, 900), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(CLEAR)
        g1_group(pg)
        g2_group(pg)
        g3_group(pg)
        g4_group(pg)
        g5_group(pg)
        g6_group(pg)
        g7_group(pg)
        print("\n  pageerror: %s" % (s.pageerrors[:3] if s.pageerrors else "无"))
    n_ok = sum(1 for p in PASS if p)
    print("R103_PROBE %d/%d" % (n_ok, len(PASS)))
    print("R103_ALL_OK: %s" % (n_ok == len(PASS)))


if __name__ == "__main__":
    main()
