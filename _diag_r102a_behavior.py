# -*- coding: utf-8 -*-
"""_diag_r102a_behavior.py —— R102 的「量」。先量后改里的第一步。

本轮用户报的 9 条里有 4 条是**行为 bug**（不是参数/命名），这四条各自都要先有数字：
  A 轻杆吸附后另一端抽搐        → 量「静置后自由端的抖动幅度」与「总路程」
  B 轻绳还是松紧带（能被拉伸）  → 量 max(d − len)（负对照：同夹具的弹簧必须**振荡**）
  C 铰链吸不上第二个物体 / 会被吸到传送带上 → 量 anc 两端分别拴到谁
  D 铰链吸附后双击解不开        → 量真鼠标双击之后 anc 的变化
  E 传送带默认速度 + 角度「附近吸附」       → 量 conv 与 snapAngleDeg 的带内/带外行为

原则（照旧）：只量**产物**（端点位置 / d / anc / conv），不量「函数被调用了」；
瞬态不进判据（先 poll 到「模拟在跑」，稳定窗口起量）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite                                    # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R102a 行为尺子  基线 = %s" % HTML)

CLEAR = r"""()=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  if(typeof ensureMatter==='function')ensureMatter();
  return bodies.length;}"""

# ---------------------------------------------------------------- A 轻杆抽搐
A_SETUP = r"""(cfg)=>{
  window.__R102={};
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  if(typeof ensureMatter==='function')ensureMatter();
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var A=box(cfg.ax,cfg.ay,cfg.ah);
  A.fixed=true;Matter.Body.setStatic(A.mb,true);Matter.Sleeping.set(A.mb,false);
  var R=makeRod(cfg.rx,cfg.ry,0,0);
  if(typeof setRodLen==='function')setRodLen(R,cfg.len,false);
  // ★杆没有 e0/e1 字段：端点是 rodEndWorld 从 (x,y,th,len) 现算的（第一版按字段写 ⇒ TypeError）。
  //   所以先定「端点 0 要落在锚宿主的哪个表面点」，再反解杆心 = 该点 + u·len/2。
  var q=hostClosestPoint(A,cfg.mx,cfg.my);
  var ang=(cfg.ang!=null)?cfg.ang:Math.PI/2;      // 默认竖直向下挂
  var ux=Math.cos(ang),uy=Math.sin(ang);
  var ex=(q?q.x:cfg.mx), ey=(q?q.y:cfg.my);
  R.x=ex+ux*cfg.len/2; R.y=ey+uy*cfg.len/2; R.th=ang; R.vx=0; R.vy=0;
  refresh(R);
  rodTryAnchor(R);
  window.__R102.R=R;window.__R102.A=A;
  var p0=rodEndWorld(R,0),p1=rodEndWorld(R,1);
  // ★两端都报：rodEndWorld(0)=中心+u·L/2、rodEndWorld(1)=中心−u·L/2，
  //   而 rodTryAnchor 按**几何**判定 ⇒ 锚记在哪个索引是算出来的，不是「当然是 0」。
  //   （第一版只读 anc[0] ⇒ 明明锚上了却报 None，白测一轮。）
  function id(a){return a?(a.B===A?'A':'other'):null;}
  return {anc0:id(R.anc[0]),anc1:id(R.anc[1]),
          anchored:!!(R.anc[0]||R.anc[1]),
          len:R.len,th:Math.round((R.th||0)*57.2958*10)/10,
          e0:[Math.round(p0.x),Math.round(p0.y)],
          e1:[Math.round(p1.x),Math.round(p1.y)]};}"""

A_SAMPLE = r"""(ms)=>{
  var R=window.__R102.R;if(!R)return {err:'no rod'};
  // ★量**自由端**不是「1 号端」：锚记在哪个索引是 rodTryAnchor 按几何算出来的
  //   （本夹具实测记在 1）。照着写死 1 量到的是**被钉住的那一端** ⇒ 摆幅恒 0，仪器自欺。
  var k=R.anc[0]?1:0,ka=R.anc[0]?0:1;
  var t0=performance.now(),out=[];
  return new Promise(function(res){
    function tick(){
      var e=rodEndWorld(R,k);
      // 顺带记**锚定端残差** = |锚定端 − 锚点世界坐标|。这才是铰链约束真正要满足的量，
      //   也是「抽搐」最诚实的一把尺子（自由端动得再大也可能是正常摆动）。
      var w=springAnchoredWorld(R,ka),a=rodEndWorld(R,ka);
      out.push([e.x,e.y,w?Math.hypot(a.x-w.x,a.y-w.y):-1]);
      if(performance.now()-t0<ms)requestAnimationFrame(tick);
      else res(out);
    }
    requestAnimationFrame(tick);
  });}"""

# ---------------------------------------------------------------- B 轻绳拉伸
B_SETUP = r"""(cfg)=>{
  window.__R102={};
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  if(typeof ensureMatter==='function')ensureMatter();
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var A=box(cfg.ax,cfg.ay,cfg.ah);
  A.fixed=true;Matter.Body.setStatic(A.mb,true);Matter.Sleeping.set(A.mb,false);
  var L=box(cfg.bx,cfg.by,cfg.bh);          // 载荷：有意做大（重）
  var E=(cfg.which==='rope')?makeRope(cfg.ax,cfg.ay+cfg.ah,cfg.bx,cfg.by-cfg.bh)
                            :makeSpring(cfg.ax,cfg.ay+cfg.ah,cfg.bx,cfg.by-cfg.bh);
  E.e0.x=cfg.ax;E.e0.y=cfg.ay+cfg.ah;
  E.e1.x=cfg.bx;E.e1.y=cfg.by-cfg.bh;
  E.len=cfg.len;
  E.anc[0]={B:A};springAnchorOffset(E,0);
  E.anc[1]={B:L};springAnchorOffset(E,1);
  refreshSpringGeom(E);
  window.__R102.E=E;window.__R102.L=L;window.__R102.A=A;
  var d0=Math.hypot(E.e1.x-E.e0.x,E.e1.y-E.e0.y);
  return {d0:Math.round(d0*100)/100,len:E.len,which:cfg.which};}"""

B_SAMPLE = r"""(ms)=>{
  var E=window.__R102.E;if(!E)return {err:'no element'};
  var t0=performance.now(),mx=-1e9,mn=1e9,n=0;
  return new Promise(function(res){
    function tick(){
      var d=Math.hypot(E.e1.x-E.e0.x,E.e1.y-E.e0.y);
      var ov=d-E.len;
      if(ov>mx)mx=ov;if(ov<mn)mn=ov;n++;
      if(performance.now()-t0<ms)requestAnimationFrame(tick);
      else res({maxOver:Math.round(mx*1000)/1000,minOver:Math.round(mn*1000)/1000,
                n:n,lastD:Math.round(d*100)/100,len:E.len});
    }
    requestAnimationFrame(tick);
  });}"""

# ---------------------------------------------------------------- C 铰链吸附
C_SETUP = r"""(cfg)=>{
  window.__R102={};
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  if(typeof ensureMatter==='function')ensureMatter();
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var A=box(cfg.ax,cfg.ay,cfg.ah);A.fixed=true;
  Matter.Body.setStatic(A.mb,true);Matter.Sleeping.set(A.mb,false);
  var B=box(cfg.bx,cfg.by,cfg.bh);B.fixed=true;
  Matter.Body.setStatic(B.mb,true);Matter.Sleeping.set(B.mb,false);
  var H=makeHinge(cfg.ax,cfg.ay-cfg.ah);
  window.__R102.H=H;window.__R102.A=A;window.__R102.B=B;
  // ★传送带**必须在同一个 __R102 里造**：第一版在 C_SETUP 之后再单独 evaluate 造带子，
  //   而 C_SETUP 开头 `window.__R102={}` 把 BELT 冲掉了 ⇒ 测出「no host belt」是仪器自己的锅。
  var bt=makeBelt(cfg.btx!=null?cfg.btx:900,cfg.bty!=null?cfg.bty:520);
  window.__R102.BELT=bt;
  return {hinge:!!H,e0:[H.e0.x,H.e0.y],e1:[H.e1.x,H.e1.y],len:H.len,
          belt:!!bt,beltConv:bt?bt.conv:null};}"""

C_STEP = r"""(cfg)=>{
  var H=window.__R102.H,A=window.__R102.A,B=window.__R102.B;
  if(!H)return {err:'no hinge'};
  var tgt=cfg.onto;                       // 'A' | 'B' | 'belt'
  var host=(tgt==='A')?A:(tgt==='B')?B:window.__R102.BELT;
  if(!host)return {err:'no host '+tgt};
  // 把「还没拴住的那一端」摆到目标宿主表面上，再走产品的连接入口 springTryAnchor
  var i=(H.anc[0]?1:0);
  if(H.anc[0]&&H.anc[1])return {err:'both already anchored'};
  var q=hostClosestPoint(host,H.e0.x,H.e0.y);
  var px=q?q.x:H.e0.x, py=q?q.y:H.e0.y;
  // 铰链两端恒重合（len=0），所以两个端点一起摆过去
  H.e0.x=px;H.e0.y=py;H.e1.x=px;H.e1.y=py;
  refreshSpringGeom(H);
  springTryAnchor(H);
  function id(h){return h===A?'A':(h===B?'B':(h===window.__R102.BELT?'BELT':(h?'?':'null')));}
  return {onto:tgt,i:i,anc0:id(H.anc[0]?H.anc[0].B:null),anc1:id(H.anc[1]?H.anc[1].B:null)};}"""

C_BELT = r"""(cfg)=>{
  var bt=makeBelt(cfg.bx,cfg.by);
  window.__R102.BELT=bt;
  return {belt:!!bt,conv:bt?bt.conv:null};}"""

# ---------------------------------------------------------------- D 双击解锁
# ★用**真鼠标**双击（产品口径：dblState 只在 pointerup 里补记，evaluate 直接调函数
#   会把「双击到底送到了没」这一层跳过去 —— 那正是用户报的症状）。
#   送达自查用产品自己的口径读 dblState.body / dblState.t。
D_SETUP = r"""(cfg)=>{
  window.__R102={};
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  if(typeof ensureMatter==='function')ensureMatter();
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var A=box(cfg.ax,cfg.ay,cfg.ah);A.fixed=true;
  Matter.Body.setStatic(A.mb,true);Matter.Sleeping.set(A.mb,false);
  var B=box(cfg.bx,cfg.by,cfg.bh);B.fixed=true;
  Matter.Body.setStatic(B.mb,true);Matter.Sleeping.set(B.mb,false);
  var H=makeHinge(cfg.ax,cfg.ay-cfg.ah);
  // 先把铰链摆到 A 的上表面 → 走产品入口拴住
  var q=hostClosestPoint(A,H.e0.x,H.e0.y);
  if(q){H.e0.x=q.x;H.e0.y=q.y;H.e1.x=q.x;H.e1.y=q.y;refreshSpringGeom(H);}
  springTryAnchor(H);
  window.__R102.H=H;window.__R102.A=A;window.__R102.B=B;
  function id(h){return h===A?'A':(h===B?'B':(h?'?':'null'));}
  return {anc0:id(H.anc[0]?H.anc[0].B:null),anc1:id(H.anc[1]?H.anc[1].B:null),
          pos:[Math.round(H.e0.x),Math.round(H.e0.y)],SPR_PAD:SPR_PAD,
          kind:H.kind,hinge:!!H.hinge};}"""

# 把还没拴住的那一端摆到 B 表面再吸（与 C_STEP 同口径）
D_STEP_B = r"""(cfg)=>{
  var H=window.__R102.H,B=window.__R102.B;
  var q=hostClosestPoint(B,H.e0.x,H.e0.y);
  // 只搬**自由**的那一端；已拴住的端点由 springSyncEnds 维持，不许手动挪
  var i=(H.anc[0]?1:0);
  var px=q?q.x:H.e0.x, py=q?q.y:H.e0.y;
  if(i===0){H.e0.x=px;H.e0.y=py;}else{H.e1.x=px;H.e1.y=py;}
  refreshSpringGeom(H);
  springTryAnchor(H);
  function id(h){return h===window.__R102.A?'A':(h===B?'B':(h?'?':'null'));}
  return {i:i,anc0:id(H.anc[0]?H.anc[0].B:null),anc1:id(H.anc[1]?H.anc[1].B:null)};}"""

D_READ = r"""()=>{
  var H=window.__R102.H,A=window.__R102.A,B=window.__R102.B;
  if(!H)return {err:'no hinge'};
  function id(h){return h===A?'A':(h===B?'B':(h?'?':'null'));}
  return {anc0:id(H.anc[0]?H.anc[0].B:null),anc1:id(H.anc[1]?H.anc[1].B:null),
          pos:[Math.round(H.e0.x),Math.round(H.e0.y)],
          dblBody:(dblState.body===H)?'H':(dblState.body?'other':'null'),
          dblT:Math.round(dblState.t),dead:!!H.dead};}"""

# 杆：单端拴到 A，然后双击那个端点
D_ROD = r"""(cfg)=>{
  window.__R102={};
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  if(typeof ensureMatter==='function')ensureMatter();
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var A=box(cfg.ax,cfg.ay,cfg.ah);A.fixed=true;
  Matter.Body.setStatic(A.mb,true);Matter.Sleeping.set(A.mb,false);
  var R=makeRod(cfg.rx,cfg.ry,0,0);
  if(typeof setRodLen==='function')setRodLen(R,cfg.len,false);
  var ang=Math.PI/2;                       // 竖直向下挂
  var ux=Math.cos(ang),uy=Math.sin(ang);
  R.x=cfg.ax+ux*cfg.len/2; R.y=(cfg.ay-cfg.ah)+uy*cfg.len/2; R.th=ang; R.vx=0; R.vy=0;
  refresh(R);
  rodTryAnchor(R);
  window.__R102.R=R;window.__R102.A=A;
  var p0=rodEndWorld(R,0),p1=rodEndWorld(R,1);
  return {anc0:!!R.anc[0],anc1:!!R.anc[1],len:Math.round(R.len),
          e0:[Math.round(p0.x),Math.round(p0.y)],
          e1:[Math.round(p1.x),Math.round(p1.y)]};}"""

D_ROD_READ = r"""()=>{
  var R=window.__R102.R;if(!R)return {err:'no rod'};
  var p0=rodEndWorld(R,0),p1=rodEndWorld(R,1);
  // ★双击要打在**已锚定的那一端**（打自由端本来就该没反应 —— springDisconnectAtPoint
  //   只解已锚端点。第一版照着 e0 打，正好打在自由端 ⇒ 测出的「解不开」是仪器站错位置）
  var k=R.anc[0]?0:(R.anc[1]?1:-1);
  var p=(k===1)?p1:p0;
  return {anc0:!!R.anc[0],anc1:!!R.anc[1],len:Math.round(R.len*100)/100,
          e0:[Math.round(p0.x),Math.round(p0.y)],
          e1:[Math.round(p1.x),Math.round(p1.y)],
          anchoredEnd:k,apos:[Math.round(p.x),Math.round(p.y)],
          dblBody:(dblState.body===R)?'R':(dblState.body?'other':'null')};}"""

# ---------------------------------------------------------------- E 常量与吸附
E_PROBE = r"""()=>{
  var D=Math.PI/180;
  function deg(a){return Math.round(a/D*1000)/1000;}
  var cases=[0,2,8,20,30,40,44,45,46,50,60,88,90,92,-2,-10,-44,-50];
  var out={};
  for(var i=0;i<cases.length;i++){
    var a=cases[i];
    out[a]=deg(snapAngleDeg(a*D,BELT_ANG_SNAP));
  }
  var bt=null;
  return {snap:out,CONV_DEF:CONV_DEF,PX_PER_M:PX_PER_M,BELT_ANG_SNAP:BELT_ANG_SNAP,
          BELT_SNAP_DEG:(typeof BELT_SNAP_DEG!=='undefined')?BELT_SNAP_DEG:null};}"""


def main():
    with Suite(viewport=(1400, 900), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        print("清空后 bodies=%s" % pg.evaluate(CLEAR))

        # ---------- A 轻杆抽搐 ----------
        print("\n=== A 轻杆吸附后自由端是否抽搐 ===")
        st = pg.evaluate(A_SETUP, dict(ax=600, ay=300, ah=30, rx=600, ry=420,
                                       len=170, mx=600, my=336))
        print("  A 夹具 %s" % st)
        assert st.get("anchored"), "A 组夹具没拴上 —— 量到的是「无约束静置」的平凡 0，无效"
        # A2 先给一记角速度踢一下：铰链模式必须**摆动**（刚性转动），不能是「抽搐」也不能发散
        # ★踢**线速度**不是角速度：rodSyncAnchors 的铰链投影是 ω=(r×v)/|r|² 然后 v:=ωẑ×r，
        #   它把 ω **完全由线速度反算** ⇒ 直接写 R.om 会在下一子步被投影抹成 0（实测摆幅 0.0px，
        #   那不是「杆不摆」，是仪器喂错了量）。喂 vx=300 才真能把它甩起来。
        pg.evaluate("()=>{var R=window.__R102.R;R.vx=300;}")
        pts = pg.evaluate(A_SAMPLE, 2500)
        if pts and len(pts) > 5:
            xs2 = [p[0] for p in pts]
            # 「抽搐」= 高频抖，不是「摆得大」。用**二阶差分**（加加速度）量平滑度：
            #   正常的单摆轨迹平滑 ⇒ 二阶差分小；抽搐 ⇒ 逐帧方向反复 ⇒ 二阶差分大。
            j = 0.0
            for k in range(1, len(pts) - 1):
                j += abs(pts[k + 1][0] - 2 * pts[k][0] + pts[k - 1][0])
            res = max(p[2] for p in pts if p[2] >= 0)
            print("  A2 甩 vx=300px/s：摆幅=%.1fpx  二阶差分累计=%.2fpx  锚定端残差max=%.4fpx"
                  % (max(xs2) - min(xs2), j, res))
        pg.evaluate("()=>{var R=window.__R102.R;R.om=0;R.vx=0;R.vy=0;}")
        pg.wait_for_timeout(1200)                     # 先让它稳定下来
        pts = pg.evaluate(A_SAMPLE, 1500)
        if pts and len(pts) > 5:
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            amp = max(max(xs) - min(xs), max(ys) - min(ys))
            path = 0.0
            for k in range(1, len(pts)):
                path += ((pts[k][0] - pts[k - 1][0]) ** 2 + (pts[k][1] - pts[k - 1][1]) ** 2) ** 0.5
            print("  A 采样 %d 帧：抖动幅度(峰峰)=%.3fpx  总路程=%.3fpx  "
                  "末点=(%.1f,%.1f)" % (len(pts), amp, path, pts[-1][0], pts[-1][1]))
        else:
            print("  A 采样失败 %s" % pts)

        # ---------- B 轻绳拉伸 ----------
        print("\n=== B 轻绳（对照：弹簧）===")
        for which in ("rope", "spring"):
            st = pg.evaluate(B_SETUP, dict(ax=600, ay=250, ah=20, bx=600, by=430,
                                           bh=60, len=100, which=which))
            pg.wait_for_timeout(1200)
            # ★静载之后再来一记**冲击**：只量静载的话「绳与弹簧都刚好吊住」会变成平凡结果，
            #   真正的「松紧带」特征要在被拽的瞬间才现形（量纲：手写通道 px/s，Matter 要 /60）
            pg.evaluate("()=>{var L=window.__R102.L;L.vy=900;"
                        "if(L.mb&&MW){Matter.Body.setVelocity(L.mb,{x:0,y:900/60});"
                        "Matter.Sleeping.set(L.mb,false);}}")
            r = pg.evaluate(B_SAMPLE, 1500)
            print("  B[%s] %s -> 冲击后 %s" % (which, st, r))

        # ---------- C 铰链吸附 ----------
        print("\n=== C 铰链：吸 A -> 再吸 B -> 吸传送带 ===")
        st = pg.evaluate(C_SETUP, dict(ax=500, ay=400, ah=30, bx=700, by=400, bh=30,
                                       btx=900, bty=520))
        print("  C 夹具 %s" % st)
        print("  吸 A   : %s" % pg.evaluate(C_STEP, dict(onto="A")))
        print("  再吸 B : %s" % pg.evaluate(C_STEP, dict(onto="B")))
        # 换个新铰链，只让它去吸传送带 —— 期望 **两端都 null**（R102：铰链不许吸到带子上）
        pg.evaluate(C_SETUP, dict(ax=500, ay=400, ah=30, bx=700, by=400, bh=30,
                                  btx=900, bty=520))
        print("  新铰链只吸传送带 : %s（期望 anc0=null anc1=null）" %
              pg.evaluate(C_STEP, dict(onto="belt")))

        # ---------- D 双击解锁（真鼠标）----------
        print("\n=== D 双击解除连接（真鼠标）===")
        st = pg.evaluate(D_SETUP, dict(ax=500, ay=400, ah=30, bx=700, by=400, bh=30))
        print("  D 铰链 吸A后 %s" % st)
        print("    再吸B %s" % pg.evaluate(D_STEP_B, {}))
        hp = pg.evaluate(D_READ)["pos"]
        # ★真鼠标双击；送达自查按产品口径（dblState.body==='H' 且 t 被刷新）
        pg.mouse.move(hp[0], hp[1]); pg.mouse.down(); pg.mouse.up()
        pg.wait_for_timeout(120)
        pg.mouse.move(hp[0], hp[1]); pg.mouse.down(); pg.mouse.up()
        pg.wait_for_timeout(400)
        print("    双击铰链后 %s" % pg.evaluate(D_READ))

        st = pg.evaluate(D_ROD, dict(ax=500, ay=400, ah=30, rx=500, ry=470, len=170))
        print("  D 轻杆 吸附后 %s" % st)
        rd = pg.evaluate(D_ROD_READ)
        print("    锚定端 = #%s @ %s" % (rd["anchoredEnd"], rd["apos"]))
        rp = rd["apos"]
        pg.mouse.move(rp[0], rp[1]); pg.mouse.down(); pg.mouse.up()
        pg.wait_for_timeout(120)
        pg.mouse.move(rp[0], rp[1]); pg.mouse.down(); pg.mouse.up()
        pg.wait_for_timeout(400)
        print("    双击杆端点后 %s" % pg.evaluate(D_ROD_READ))

        # ---------- E 常量与吸附 ----------
        print("\n=== E 常量 / 角度吸附 ===")
        e = pg.evaluate(E_PROBE)
        print("  CONV_DEF=%s (px/s)  ⇒ %.3f m/s   PX_PER_M=%s" %
              (e["CONV_DEF"], e["CONV_DEF"] / float(e["PX_PER_M"]), e["PX_PER_M"]))
        print("  BELT_ANG_SNAP=%s°  BELT_SNAP_DEG=%s°" % (e["BELT_ANG_SNAP"], e["BELT_SNAP_DEG"]))
        for k in sorted(e["snap"], key=lambda v: int(v)):
            print("    %5s° -> %7s°" % (k, e["snap"][k]))

        s.chk("9a 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
    print("R102A_BEHAVIOR_DIAG_DONE")
    return True


if __name__ == "__main__":
    main()
