# -*- coding: utf-8 -*-
"""_probe_r102.py —— R102 整轮探针（9 条用户需求中的 8 条行为/参数项 + 图标资产另行人工确认）。

判据总览（先量后改：数字全部来自 _diag_r102a_behavior.py 的量测）：
  A 轻质杆 = 无质量 ⇒ 不受重力（R102 用户规格，推翻 R80 的「杆有重力」）
     A1 吸附成立（锚记在哪一端由几何决定，两端都验）
     A2 静置后自由端抖动幅度 < 0.5px（用户报的「一直抽搐」）
     A3 甩起来后绕锚点转（摆幅 > 50px）且锚定端残差 max < 0.5px（铰链 = 刚性转动）
     A4 自由杆悬空 3.3s 不落（|dy| < 3px）—— 变异体（恢复杆重力）在此红 ~200px
     A5 〔★★R131-63c 语义变更〕杠杆通道已退役：`_hinge` 恒 false、杆无 Matter 镜面板。
        ★旧判据是「重物砸右端 ⇒ |Δθ|>0.1rad 且铰接帧>5」（R73-G/R88 的老需求）。
        用户 R131-21 拍板「杆没有碰撞箱，只是对物体起约束作用」后，该能力**已被删除**：
        产品 `rebuildRodMirror`（index.html:918-929）首行即 `removeMatterBody(B); return;`，
        注释逐字写着「物品不能再搁杆上（用户已拍板）」。⇒ 杆 B.mb 恒 null ⇒
        `rodResolve` 第二行 `if(B.dead||!B.mb)return;` **恒早退**（实测 3500ms 内 211 帧 hz=0）
        ⇒ `_hinge` 恒 false、杠杆撬动通道不可达。旧判据问的是**已被拍板删除的能力**，
        按 §43.12 登记后改写为新语义守卫；同源改写见 `_probe_r88.py` 组 G（口径必须一致，
        判别力由「整体撤销 R131-21」的变异体证明：撤销后 `_hinge` 立即出现 409/420 帧）。
  B 轻绳不可拉伸（900px/s 冲击载荷）
     B1 绳 maxOver < 15px   （实测 0~3.5px）
     B2 负对照：同夹具弹簧 maxOver > 100px（实测 ~228px）—— 没它 B1 在量空气
  C 铰链：一端一宿主 + 不许吸传送带
     C1 吸 A：anc0=A anc1=null（实测修复前 anc0=anc1=A —— 这就是「吸不上第二个物体」的根因）
     C2 再吸 B：anc0=A anc1=B
     C3 新铰链只放带子上：两端都 null
  D 双击解除连接（真鼠标；判定打在**已锚定的那一端**）
     D1 双击铰链 → 一端被解（修复前两端同拴 A ⇒ 解了一端看着还像没解）
     D2 双击杆的锚定端 → 锚清空
  E 传送带参数
     E1 CONV_DEF=130（=0.5 m/s，PX_PER_M=260）
     E2 角度「附近吸附」：±8° 带内吸到 45° 倍数、带外保持（40→45、20→20、50→45、92→90）
  F 页面零异常

基线透传：sys.argv[1] 传 html 文件名（变异测试用），缺省 index.html；始终打印实际基线名。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite                                    # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R102 探针  基线 = %s" % HTML)

CLEAR = r"""()=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  if(typeof ensureMatter==='function')ensureMatter();
  return bodies.length;}"""

# ---------------- A 轻杆 ----------------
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
  // 杆没有 e0/e1 字段：端点由 (x,y,th,len) 现算。先定锚定端要落在 A 的下表面，再反解杆心。
  var q=hostClosestPoint(A,cfg.mx,cfg.my);
  var ang=Math.PI/2, ux=Math.cos(ang), uy=Math.sin(ang);
  var ex=(q?q.x:cfg.mx), ey=(q?q.y:cfg.my);
  R.x=ex+ux*cfg.len/2; R.y=ey+uy*cfg.len/2; R.th=ang; R.vx=0; R.vy=0;
  refresh(R);
  rodTryAnchor(R);
  window.__R102.R=R;window.__R102.A=A;
  function id(a){return a?(a.B===A?'A':'other'):null;}
  return {anc0:id(R.anc[0]),anc1:id(R.anc[1]),anchored:!!(R.anc[0]||R.anc[1])};}"""

A_FREE = r"""(ms)=>{
  var R=window.__R102.R;if(!R)return {err:'no rod'};
  var k=R.anc[0]?1:0;                    // 只量**自由端**（量锚定端恒 0，仪器自欺）
  var t0=performance.now(),out=[];
  return new Promise(function(res){
    function tick(){
      var e=rodEndWorld(R,k);
      var w=springAnchoredWorld(R,1-k),a=rodEndWorld(R,1-k);
      out.push([e.x,e.y,w?Math.hypot(a.x-w.x,a.y-w.y):-1]);
      if(performance.now()-t0<ms)requestAnimationFrame(tick);
      else res(out);
    }
    requestAnimationFrame(tick);
  });}"""

A_FALL = r"""(cfg)=>{
  window.__R102={};
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  if(typeof ensureMatter==='function')ensureMatter();
  var R=makeRod(cfg.x,cfg.y,0,0);
  if(typeof setRodLen==='function')setRodLen(R,170,false);
  R.vx=0;R.vy=0;R.om=0;
  window.__R102.FR=R;window.__R102.y0=R.y;   // ★y0 必须存窗口对象：FR 是杆，杆没有 y0 字段
  return {y0:R.y,groundY:groundY};}"""

A_FALL_READ = r"""()=>{
  var R=window.__R102.FR;if(!R)return {err:'no rod'};
  return {y:R.y,y0:window.__R102.y0,dy:R.y-window.__R102.y0};}"""

# A5 杠杆（R73-G/R88 老需求 × R102 杆无重力的连锁）：杆搁在静态支点上，重物砸右端，
# 左端必须真的被撬转。杆无重力后接触靠 rodResolve 的「静置补测」维持（ROD_REST_GAP）。
A5_SETUP = r"""(cfg)=>{
  window.__R102={};
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  if(typeof ensureMatter==='function')ensureMatter();
  var rod=makeRod(700,430,0,0);
  var sup=mkBoundary([[662,431],[738,431],[738,486],[662,486]],{shape:'poly',closed:true});
  sup.fixed=true;Matter.Body.setStatic(sup.mb,true);Matter.Sleeping.set(sup.mb,false);
  var hm=mkBoundary([[750,250],[810,250],[810,310],[750,310]],{shape:'poly',closed:true});
  var L={rod:rod,hz:0,n:0,th0:rod.th||0};
  window.__R102.L=L;
  // ★包 stepMatter 只包一层，且基础版只存一次（本探针同页跑多组，重复包裹会套娃）
  if(!window.__sm0)window.__sm0=window.stepMatter;
  window.stepMatter=function(dt){
    window.__sm0(dt);
    if(L.rod&&!L.rod.dead){L.n++;if(L.rod._hinge)L.hz++;}
  };
  return {ok:true};}"""

A5_READ = r"""()=>{
  var L=window.__R102.L;
  return {th:+(L.rod.th||0).toFixed(4),th0:L.th0,hz:L.hz,n:L.n,
          dTh:Math.abs((L.rod.th||0)-L.th0)};}"""

# ---------------- B 轻绳 ----------------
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
  var L=box(cfg.bx,cfg.by,cfg.bh);
  var E=(cfg.which==='rope')?makeRope(cfg.ax,cfg.ay+cfg.ah,cfg.bx,cfg.by-cfg.bh)
                            :makeSpring(cfg.ax,cfg.ay+cfg.ah,cfg.bx,cfg.by-cfg.bh);
  E.e0.x=cfg.ax;E.e0.y=cfg.ay+cfg.ah;
  E.e1.x=cfg.bx;E.e1.y=cfg.by-cfg.bh;
  E.len=cfg.len;
  E.anc[0]={B:A};springAnchorOffset(E,0);
  E.anc[1]={B:L};springAnchorOffset(E,1);
  refreshSpringGeom(E);
  window.__R102.E=E;window.__R102.L=L;
  return {d0:Math.round(Math.hypot(E.e1.x-E.e0.x,E.e1.y-E.e0.y)*100)/100,which:cfg.which};}"""

B_KICK = r"""()=>{
  var L=window.__R102.L;L.vy=900;
  if(L.mb&&MW){Matter.Body.setVelocity(L.mb,{x:0,y:900/60});
               Matter.Sleeping.set(L.mb,false);}
  return true;}"""

B_SAMPLE = r"""(ms)=>{
  var E=window.__R102.E;if(!E)return {err:'no element'};
  var t0=performance.now(),mx=-1e9,n=0;
  return new Promise(function(res){
    function tick(){
      var d=Math.hypot(E.e1.x-E.e0.x,E.e1.y-E.e0.y),ov=d-E.len;
      if(ov>mx)mx=ov;n++;
      if(performance.now()-t0<ms)requestAnimationFrame(tick);
      else res({maxOver:Math.round(mx*1000)/1000,n:n});}
    requestAnimationFrame(tick);});}"""

# ---------------- C 铰链 ----------------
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
  var bt=makeBelt(900,520);
  window.__R102.H=H;window.__R102.A=A;window.__R102.B=B;window.__R102.BELT=bt;
  return {hinge:!!H,belt:!!bt};}"""

C_STEP = r"""(cfg)=>{
  var H=window.__R102.H,A=window.__R102.A,B=window.__R102.B;
  var tgt=cfg.onto;
  var host=(tgt==='A')?A:(tgt==='B')?B:window.__R102.BELT;
  var i=(H.anc[0]?1:0);
  if(H.anc[0]&&H.anc[1])return {err:'both already anchored'};
  var q=hostClosestPoint(host,H.e0.x,H.e0.y);
  var px=q?q.x:H.e0.x, py=q?q.y:H.e0.y;
  H.e0.x=px;H.e0.y=py;H.e1.x=px;H.e1.y=py;
  refreshSpringGeom(H);
  springTryAnchor(H);
  function id(h){return h===A?'A':(h===B?'B':(h===window.__R102.BELT?'BELT':(h?'?':'null')));}
  return {anc0:id(H.anc[0]?H.anc[0].B:null),anc1:id(H.anc[1]?H.anc[1].B:null)};}"""

C_READ = r"""()=>{
  var H=window.__R102.H,A=window.__R102.A,B=window.__R102.B;
  function id(h){return h===A?'A':(h===B?'B':(h===window.__R102.BELT?'BELT':(h?'?':'null')));}
  return {anc0:id(H.anc[0]?H.anc[0].B:null),anc1:id(H.anc[1]?H.anc[1].B:null),
          pos:[Math.round(H.e0.x),Math.round(H.e0.y)]};}"""

D1_AIM = r"""()=>{
  // ★R105 补丁（2026-09-20 夜）：D1 的点击坐标必须取**当前**（渲染态）端点，并自证落在
  // SPR_PAD 内。详见 D1 处的长注释与 INVARIANTS §42.1 尾注。
  var H=window.__R102.H;
  var cx=Math.round(H.e0.x),cy=Math.round(H.e0.y);
  var dm=null,anc=[!!H.anc[0],!!H.anc[1]];
  for(var i=0;i<2;i++){
    if(!H.anc[i])continue;
    var p=anyEndPoint(H,i),d=Math.hypot(p.x-cx,p.y-cy);
    if(dm==null||d<dm)dm=d;
  }
  return {pos:[cx,cy],dmin:(dm==null?null:+dm.toFixed(3)),anc:anc,pad:SPR_PAD};}"""

# ---------------- D 双击（真鼠标）----------------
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
  var ang=Math.PI/2;
  R.x=cfg.ax; R.y=(cfg.ay-cfg.ah)+cfg.len/2; R.th=ang; R.vx=0; R.vy=0;
  refresh(R);
  rodTryAnchor(R);
  window.__R102.R=R;
  return {anchored:!!(R.anc[0]||R.anc[1])};}"""

D_ROD_AIM = r"""()=>{
  var R=window.__R102.R;
  var k=R.anc[0]?0:(R.anc[1]?1:-1);      // 双击必须打在**已锚定的那一端**
  var p=(k===1)?rodEndWorld(R,1):rodEndWorld(R,0);
  return {k:k,pos:[Math.round(p.x),Math.round(p.y)]};}"""

D_ROD_READ = r"""()=>{
  var R=window.__R102.R;
  return {n:!!R.anc[0]+!!R.anc[1]};}"""

# ---------------- E 常量 ----------------
E_PROBE = r"""()=>{
  var D=Math.PI/180;
  function deg(a){return Math.round(a/D*1000)/1000;}
  var cases=[20,30,40,44,46,50,88,92];
  var out={};
  for(var i=0;i<cases.length;i++){var a=cases[i];out[a]=deg(snapAngleDeg(a*D,BELT_ANG_SNAP));}
  return {snap:out,CONV_DEF:CONV_DEF,PX_PER_M:PX_PER_M};}"""


def main():
    with Suite(viewport=(1400, 900), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(CLEAR)

        # ---------- A 轻杆 ----------
        print("\n【A】轻质杆：无重力 + 吸附后铰链 + 不抽搐")
        st = pg.evaluate(A_SETUP, dict(ax=600, ay=300, ah=30, rx=600, ry=420,
                                       len=170, mx=600, my=336))
        s.chk("A1 杆吸附成立（锚记在哪端由几何决定，只验「拴上了」）",
              st.get("anchored") is True, str(st))
        pts = pg.evaluate(A_FREE, 1500)
        if pts and len(pts) > 5:
            xs = [p[0] for p in pts]
            amp = max(max(xs) - min(xs), max(p[1] for p in pts) - min(p[1] for p in pts))
            s.chk("A2 静置 1.5s 自由端抖动幅度 < 0.5px", amp < 0.5, "幅度=%.3fpx" % amp)
        else:
            s.chk("A2 静置采样", False, str(pts))
        pg.evaluate("()=>{window.__R102.R.vx=300;}")
        pts = pg.evaluate(A_FREE, 2000)
        if pts and len(pts) > 5:
            xs = [p[0] for p in pts]
            amp = max(xs) - min(xs)
            res = max(p[2] for p in pts if p[2] >= 0)
            s.chk("A3 甩动后绕锚点刚性转：摆幅>50px 且锚定端残差<0.5px",
                  amp > 50 and res < 0.5, "摆幅=%.1fpx 残差max=%.4fpx" % (amp, res))
        else:
            s.chk("A3 甩动采样", False, str(pts))
        pg.evaluate(A_FALL, dict(x=600, y=300))
        pg.wait_for_timeout(3300)
        fr = pg.evaluate(A_FALL_READ)
        s.chk("A4 自由杆悬空 3.3s 不落（R102：轻质杆无质量⇒不受重力）",
              abs(fr["dy"]) < 3.0, "dy=%+.2f" % fr["dy"])
        # A5 杠杆：★★★R131-63c 语义变更登记（用户拍板 R131-21）
        #   这条判据在 R88 里是同源的（那边 G1a/G1b 已按同一拍板改写，两边口径必须一致）。
        #   产品 `rebuildRodMirror`（index.html:918-929）首行 `removeMatterBody(B); return;`，
        #   注释逐字：「杆没有碰撞箱，只是对物体起约束作用」「物品不能再搁杆上（用户已拍板）」。
        #   ⇒ 杆 B.mb 恒 null ⇒ `rodResolve` 第二行 `if(B.dead||!B.mb)return;` 恒早退
        #     （实测 3500ms 内 hz=0/211 帧）⇒ `_hinge` 恒 false、杠杆撬动通道**已退役**。
        #   旧判据「|Δθ|>0.1rad 且铰接帧>5」问的是**已被删除的能力**，改为断言新语义。
        pg.evaluate(A5_SETUP, {})
        pg.wait_for_timeout(3500)
        lv = pg.evaluate(A5_READ)
        rodmb = pg.evaluate("()=>({mb:(window.__R102&&window.__R102.L&&window.__R102.L.rod"
                            "&&window.__R102.L.rod.mb)?'有':null})")
        s.chk("A5〔★R131-21 新语义〕杠杆通道已退役：`_hinge` 恒 false（旧判据要求 hz>5 ⇒ "
              "判的是已被用户拍板删除的能力）；|Δθ|=%.4f rad 仅作观测" % lv["dTh"],
              lv["hz"] == 0 and rodmb.get("mb") is None,
              "hz=%d/%d 帧；rod.mb=%s（None = 无板，符合 R131-21）" % (lv["hz"], lv["n"], rodmb.get("mb")))

        # ---------- B 轻绳 ----------
        print("\n【B】轻绳不可拉伸（900px/s 冲击；弹簧 = 负对照）")
        for which, lim, name in (("rope", 15, "B1 绳 maxOver < 15px"),
                                 ("spring", None, "B2 负对照：弹簧 maxOver > 100px")):
            pg.evaluate(CLEAR)
            pg.evaluate(B_SETUP, dict(ax=600, ay=250, ah=20, bx=600, by=430,
                                      bh=60, len=100, which=which))
            pg.wait_for_timeout(1200)
            pg.evaluate(B_KICK)
            r = pg.evaluate(B_SAMPLE, 1500)
            if which == "rope":
                s.chk(name, r.get("maxOver", 1e9) < lim, str(r))
            else:
                s.chk(name, r.get("maxOver", 0) > 100, str(r))

        # ---------- C 铰链 ----------
        print("\n【C】铰链：一端一宿主 + 不吸传送带")
        pg.evaluate(CLEAR)
        st = pg.evaluate(C_SETUP, dict(ax=500, ay=400, ah=30, bx=700, by=400, bh=30))
        r1 = pg.evaluate(C_STEP, dict(onto="A"))
        s.chk("C1 吸 A：anc0=A anc1=null（不许两端同拴一个宿主）",
              r1.get("anc0") == "A" and r1.get("anc1") == "null", str(r1))
        r2 = pg.evaluate(C_STEP, dict(onto="B"))
        s.chk("C2 再吸 B：anc0=A anc1=B（用户：铰链就是连两个物体的）",
              r2.get("anc0") == "A" and r2.get("anc1") == "B", str(r2))
        pg.evaluate(C_SETUP, dict(ax=500, ay=400, ah=30, bx=700, by=400, bh=30))
        r3 = pg.evaluate(C_STEP, dict(onto="belt"))
        s.chk("C3 新铰链只放带子上：两端都 null（R102：铰链不许吸传送带）",
              r3.get("anc0") == "null" and r3.get("anc1") == "null", str(r3))

        # ---------- D 双击解锁（真鼠标）----------
        print("\n【D】双击解除连接（真鼠标）")
        st = pg.evaluate(C_SETUP, dict(ax=500, ay=400, ah=30, bx=700, by=400, bh=30))
        pg.evaluate(C_STEP, dict(onto="A"))
        pg.evaluate(C_STEP, dict(onto="B"))
        # ★R105 补丁（2026-09-20 夜定性，见 INVARIANTS §42.1 尾注）：C_STEP 直接写 H.e0/e1，
        # 而铰链端点每帧由 (x,y,len) 重算 ⇒ 紧接着同帧读到的 pos 是**只活一帧的瞬时值**
        # （实测 [670,370] = B 的左上角），下一帧就归位成渲染值（[500,368]）。R105-2 的边中点
        # 吸附把「已锚端点」从角点挪到边中点后，这个瞬时点离锚点恰好 30.09px（> SPR_PAD=15）
        # ⇒ 点击落空、D1 红；而旧基线是**侥幸绿**（那时角点本身就是锚点，dmin=0）。
        # 纪律「判据禁瞬时读数」⇒ 先放一帧过去，再按**当前**端点取坐标，并自证落点在 SPR_PAD 内。
        pg.wait_for_timeout(80)
        aim = pg.evaluate(D1_AIM)
        hp = aim["pos"]
        s.chk("D1a 夹具自证：点击点落在某个已锚端点的 SPR_PAD 内（否则 D1 在量空气）",
              aim["dmin"] is not None and aim["dmin"] < aim["pad"],
              "dmin=%s px (SPR_PAD=%s), anc=%s" % (aim["dmin"], aim["pad"], aim["anc"]))
        pg.mouse.move(hp[0], hp[1]); pg.mouse.down(); pg.mouse.up()
        pg.wait_for_timeout(120)
        pg.mouse.move(hp[0], hp[1]); pg.mouse.down(); pg.mouse.up()
        pg.wait_for_timeout(400)
        after = pg.evaluate(C_READ)
        s.chk("D1 双击铰链 → 至少一端被解开（anc 数 < 2）",
              (after["anc0"] == "null") + (after["anc1"] == "null") >= 1, str(after))
        st = pg.evaluate(D_ROD, dict(ax=500, ay=400, ah=30, rx=500, ry=470, len=170))
        aim = pg.evaluate(D_ROD_AIM)
        s.chk("D2a 杆吸附成立且找得到锚定端", st.get("anchored") and aim["k"] >= 0,
              "%s %s" % (st, aim))
        pg.mouse.move(aim["pos"][0], aim["pos"][1]); pg.mouse.down(); pg.mouse.up()
        pg.wait_for_timeout(120)
        pg.mouse.move(aim["pos"][0], aim["pos"][1]); pg.mouse.down(); pg.mouse.up()
        pg.wait_for_timeout(400)
        r = pg.evaluate(D_ROD_READ)
        s.chk("D2 双击杆的锚定端 → 锚清空", r.get("n") == 0, str(r))

        # ---------- E 常量 ----------
        print("\n【E】传送带默认速度 + 角度附近吸附")
        e = pg.evaluate(E_PROBE)
        s.chk("E1 CONV_DEF=130（=0.5 m/s @ PX_PER_M=260）",
              e["CONV_DEF"] == 130 and e["PX_PER_M"] == 260,
              "CONV_DEF=%s PX_PER_M=%s" % (e["CONV_DEF"], e["PX_PER_M"]))
        sn = e["snap"]
        ok = (sn.get("40") == 45 and sn.get("44") == 45 and sn.get("46") == 45
              and sn.get("50") == 45 and sn.get("20") == 20 and sn.get("30") == 30
              and sn.get("88") == 90 and sn.get("92") == 90)
        s.chk("E2 带内(±8°)吸 45° 倍数、带外保持（40/44/46/50→45；20/30 保持；88/92→90）",
              ok, str(sn))

        s.chk("F 页面零异常", not s.pageerrors, str(s.pageerrors[:2]))
    print("R102_ALL_OK:", not s.failed)
    return not s.failed


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
