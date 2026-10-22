# -*- coding: utf-8 -*-
"""R84 验收：高中模式下「弹簧连接物体后转不动」的修复（旋转手柄的 45° 死区）。

用户原话（R84 第 4 条）：
  「还有一个bug，高中模式下，弹簧和物体连接后，则不可再旋转弹簧，除非拆分」

根因（`_diag_r84a_springrot.py` 实测）：
  R83① 给高中弹簧挂了**自动**方向锁 ⇒ `springCanRotate` 恒 true ⇒ 「连上物体」后旋转手柄
  第一次出现，且拖动被路由到 `springAssemblyRotate`；而那里在 R83 加了
  `tgt = Math.round(tgt/(π/2))·(π/2)`，调用方给的又是 `snapAngle90(th0+Δ指针)`。
  当 |Δ指针| < 45° 时「最近的 90° 倍数」恰好还是 th0 ⇒ `dth==0` ⇒ 函数在第 1974 行直接
  `return true`，**什么都没做**。实测：|Δ| ≤ 44° 一律不动、≥ 45° 才跳一格。
  用户读成「不能旋转」，其实要「拆分」也只是因为他以为卡死了。

修复：`springRotTargetHigh(th0,raw)`（纯函数，上层手柄路径唯一入口）
  —— 以**按下那一刻**的角度 th0 为基准跨一格：raw 偏离 th0 超过 SNAP_DEG 就跳到相邻的
  90° 倍数。死区从 45° 收到 SNAP_DEG(8°)，且与 `snapAngle90` 的「带内不动」语义无缝衔接。
  基准必须是 th0，**不能**用 seed.th —— 后者第一次跨格后已经变了，会来回振荡。

本探针分四组：
  A **纯函数**（无夹具）：逐 δ 直接量死区边界。判据 A2/A3 由 SNAP_DEG **现算**，不写死 8/9；
    负对照 A4 在**探针里独立重写** R83 的旧口径（`Math.round((th0+δ)/(π/2))·(π/2)`，不抄产品码），
    要求它的死区恰好 = 45°。若有人把修复回退，A3 与 A4 会**同时**红 —— 这就是判别力。
    ⚠ δ 正好 = SNAP_DEG 是浮点刀锋（`dev >= SNAP_DEG` 的边界上一次实测落在「不动」侧），
      按纪律**不对它下断言**，只打印。
  B **装配体链路**（`springRotTargetHigh → springAssemblyRotate`）：真实旋转要同时带动
    端点、方向锁导轨、并保持长度 —— B3/B4/B5 守这三条（只测「th 变了」会让把弹簧做成
    刚性杆的假修复通过）。
  C **真鼠标全链路**（用户的真实路径）：hover 弹簧 → 抓 #handle → 按住期间先在死区内拖
    （必须不动）→ 再跨格（必须跳 90°）→ 再拖回带内（跨格可逆）→ 松手稳定。
    ★R143-g2 追加 **C0d**：手柄**显示圆心**必须与旋转**支点**同源（DOM 真手柄 == `rotPivotOf` 圆心）。
      不同源（手柄绕中点画、角度按**锚定端**算）时，用户目视要把指针拖到 **75°** 才跳一格
      （R143-e 基线只要 **8°** = SNAP_DEG）—— 体感恰好就是本探针名字里那个「转不动」。
      L071 双版本标定：改前 `435ff3e6` ⇒ C0d=100.00px **红**；R143-e 基线 / 改后 ⇒ 0.00px **绿**。
      手柄圆心口径 = `rotPivotOf`（唯一真源，回落 `tAnchor`，见 HPOS 注释）。
  D **模式守卫**：mid 模式同样拖 30° 必须**不**被吸到 90° —— 高中专用逻辑不许外溢。

用法： D:/python3.12.1/python.exe _probe_r84.py [index.html]
"""
import math
import sys

from _harness import Suite


def sec(t):
    print("\n" + "-" * 96)
    print(t)
    print("-" * 96)


# ---------------------------------------------------------------- 夹具
# 与 _diag_r84a_springrot.py 同一套：one = 静态锚块 + 自由端（端点 1 拴在块上），
# two = 两端各一个**静态**块。静态的理由记在 diag 脚本里（动态块 140ms 漂 78px ⇒ hover 过期）。
FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  PHYS_MODE=cfg.phmode||'high';
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  var cx=cfg.cx, ay=cfg.ay, by=cfg.by;
  function blk(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var S=makeSpring(cx,ay,cx,by);
  if(!S)return {err:'no-spring'};
  if(cfg.mode==='one'){
    var b=blk(cx,by,18);
    if(!b)return {err:'no-blk'};
    b.fixed=true;Matter.Body.setStatic(b.mb,true);
    S.anc[1]={B:b};springAnchorOffset(S,1);
  }else if(cfg.mode==='two'){
    var b1=blk(cx,ay,18),b2=blk(cx,by,18);
    if(!b1||!b2)return {err:'no-blks'};
    b1.fixed=true;Matter.Body.setStatic(b1.mb,true);
    b2.fixed=true;Matter.Body.setStatic(b2.mb,true);
    S.anc[0]={B:b1};springAnchorOffset(S,0);
    S.anc[1]={B:b2};springAnchorOffset(S,1);
  }
  refreshAllPairs();
  window.__S=S;
  function deg(r){return Math.round(r*18000/Math.PI)/100;}
  // C0 夹具自证：派生量必须与初态推导一致（否则后面的断言可能量的是一个空夹具）
  return {mode:cfg.mode,phmode:PHYS_MODE,
          canRot:springCanRotate(S),
          asmLocked:(typeof springLockedAsmOf==='function')?!!springLockedAsmOf(S):null,
          dirLock:!!S.dirLock,auto:!!(S.dirLock&&S.dirLock.auto),
          th0:deg(S.th),anc:[!!S.anc[0],!!S.anc[1]],len:S.len,cur:S.cur,
          hasF:(typeof springRotTargetHigh==='function'),
          snapDeg:SNAP_DEG, e0:springEnd(S,0), e1:springEnd(S,1),
          x:S.x,y:S.y};
}"""

# ---------------------------------------------------------------- A 组：纯函数
A_PURE = r"""()=>{
  var Q=Math.PI/2, out={hasF:typeof springRotTargetHigh==='function',snap:SNAP_DEG};
  if(!out.hasF)return out;
  function deg(r){return Math.round(r*18000/Math.PI)/100;}
  // 旧口径（R83 的 Math.round）：探针里**独立重写**，不调产品码 —— 这样它才是负对照而不是自证。
  function oldTarget(th0,raw){return Math.round(raw/Q)*Q;}
  out.arms=[];
  var th0s=[0,Math.PI/2,Math.PI,3*Math.PI/2];
  for(var a=0;a<th0s.length;a++){
    var th0=th0s[a], arm={th0:deg(th0),newFirst:null,oldFirst:null,map:[]};
    for(var d=0;d<=60;d++){
      var raw=th0+d*Math.PI/180;
      var t=springRotTargetHigh(th0,raw);
      if(Math.abs(shortAng(t-th0))>1e-9&&arm.newFirst===null)arm.newFirst=d;
      if(Math.abs(shortAng(oldTarget(th0,raw)-th0))>1e-9&&arm.oldFirst===null)arm.oldFirst=d;
      if(d>=15&&d<=21)
        arm.map.push([d,deg(shortAng(t-th0)),deg(shortAng(oldTarget(th0,raw)-th0))]);
    }
    // 单格幅度：δ 从 9 到 179 都必须恰好跨一格（±90°），符号跟随 δ
    arm.step=[];arm.bad=[];
    var ds=[9,15,30,44,46,60,89,91,120,179];
    for(var i=0;i<ds.length;i++){
      var r2=th0+ds[i]*Math.PI/180;
      var s=shortAng(springRotTargetHigh(th0,r2)-th0);
      arm.step.push([ds[i],deg(s)]);
      if(Math.abs(Math.abs(s)-Q)>1e-9)arm.bad.push(ds[i]);
    }
    // 反向：δ 必须给相反的符号
    arm.neg=[];
    for(var j=0;j<ds.length;j++){
      var r3=th0-ds[j]*Math.PI/180;
      var s3=shortAng(springRotTargetHigh(th0,r3)-th0);
      arm.neg.push([-ds[j],deg(s3)]);
      if(Math.abs(Math.abs(s3)-Q)>1e-9)arm.bad.push(-ds[j]);
    }
    out.arms.push(arm);
  }
  return out;
}"""

# ---------------------------------------------------------------- B 组：装配体链路
B_CHAIN = r"""(deltas)=>{
  var S=window.__S,pivot=tAnchor(S),rows=[];
  function deg(r){return Math.round(r*18000/Math.PI)/100;}
  // 老基线上没有本函数 —— 直接返回空行，让 B1..B6 报红，而不是把探针抛异常打断
  //（探针要能在旧基线上跑完、把「红在预期的那几项」全打出来，才算有判别力）。
  if(typeof springRotTargetHigh!=='function')return {rows:rows,noF:true};
  // ⚠ 快照必须是**值拷贝**：`springEnd(B,i)` 返回的是 B.e0/B.e1 本体（活引用），
  //   直接留着会在旋转后跟着变，于是「期望 = 刚体旋转(旧值)」这条恒等式退化成
  //   「期望 = 刚体旋转(新值)」⇒ 恒假红（本探针第一版实测 141.4px = 100·√2，正是 90° 的位移量）。
  //   同一个坑在本项目里出现过（`hull2D(B.pts)` 与 `B.pts` 共享点对象）。
  function snap(e){return {x:e.x,y:e.y};}
  for(var i=0;i<deltas.length;i++){
    var th0=S.th, cur0=S.cur;
    var a0=snap(springEnd(S,0)), a1=snap(springEnd(S,1));
    var raw=th0+deltas[i]*Math.PI/180;
    var tgt=springRotTargetHigh(th0,raw);
    var ok=springAssemblyRotate(S,tgt,pivot);
    var th1=S.th, b0=snap(springEnd(S,0)), b1=snap(springEnd(S,1));
    var dth=shortAng(th1-th0), c=Math.cos(dth), sn=Math.sin(dth);
    // 两端都应绕 pivot 刚体旋转：端点几何由 refreshSpringGeom 从 e0/e1 派生，
    // 旋转后若端点没跟上（或长度被改），这条会红。
    var e0err=Math.hypot(b0.x-(pivot.x+(a0.x-pivot.x)*c-(a0.y-pivot.y)*sn),
                         b0.y-(pivot.y+(a0.x-pivot.x)*sn+(a0.y-pivot.y)*c));
    var e1err=Math.hypot(b1.x-(pivot.x+(a1.x-pivot.x)*c-(a1.y-pivot.y)*sn),
                         b1.y-(pivot.y+(a1.x-pivot.x)*sn+(a1.y-pivot.y)*c));
    rows.push({d:deltas[i],th0:deg(th0),tgt:deg(tgt),th1:deg(th1),dth:deg(dth),ok:ok,
               e0err:e0err,e1err:e1err,cur0:cur0,cur1:S.cur,
               dev:Math.min(Math.abs(Math.sin(th1)),Math.abs(Math.cos(th1))),
               ux:(S.dirLock?S.dirLock.ux:null),uy:(S.dirLock?S.dirLock.uy:null)});
    springAssemblyRotate(S,th0,pivot);      // 复位（diag 已验证复位不受同一死区影响）
    rows[rows.length-1].resetTh=deg(S.th);
    rows[rows.length-1].resetErr=Math.abs(shortAng(S.th-th0));
  }
  return {rows:rows};
}"""

# ---------------------------------------------------------------- 手柄坐标（世界 + 屏幕）
HPOS = r"""(deltas)=>{
  var S=window.__S;if(!S)return {err:'no-S'};
  /* ★★R143-g：手柄**圆心**必须是产品的旋转**支点**（`rotPivotOf` = 唯一真源）——
     产品也是这么画的（index.html 的 `#handle` 更新处同样调它）。若探针仍按中点算，
     按下时指针落的就是**过期位置**（C1 直接红：grab=None）。
     改前基线上没有 `rotPivotOf` ⇒ 回落 `tAnchor`（= 中点），正是旧口径。 */
  var s=(typeof rotPivotOf==='function')?rotPivotOf(S):tAnchor(S);
  var th=S.th||0, hh=Math.max(30,(S.hh||24))+26;
  var h0={x:s.x+Math.sin(th)*hh,y:s.y-Math.cos(th)*hh};
  var m=cvx.getTransform();
  function scr(p){return [m.a*p.x+m.c*p.y+m.e, m.b*p.x+m.d*p.y+m.f];}
  var pts={};
  for(var i=0;i<deltas.length;i++){
    var a=deltas[i]*Math.PI/180, c=Math.cos(a), sn=Math.sin(a);
    var vx=h0.x-s.x, vy=h0.y-s.y;
    pts[deltas[i]]=scr({x:s.x+vx*c-vy*sn, y:s.y+vx*sn+vy*c});
  }
  /* C0d 用：DOM 里的**真**手柄位置（世界坐标）—— 与上面「按支点算的期望位置」独立来源 */
  var el=document.getElementById('handle'), Hw=null;
  if(el){var r=el.getBoundingClientRect(), cr=cvx.canvas.getBoundingClientRect();
    Hw={x:(r.left+r.width/2-cr.left-m.e)/m.a, y:(r.top+r.height/2-cr.top-m.f)/m.d};}
  return {handle:scr(h0), handleWorld:h0, handleDom:Hw, mid:scr({x:S.x,y:S.y}), pivot:scr(s),
          pts:pts, th:th*180/Math.PI, cur:S.cur, len:S.len,
          on:el?el.classList.contains('on'):false,
          m:[m.a,m.b,m.c,m.d,m.e,m.f]};
}"""

HOVERQ = r"""()=>{var S=window.__S;
  var hb=(typeof hoverB!=='undefined')?hoverB:null;
  return {hoverIsS:hb===S, hoverKind:hb?(hb.kind||'?'):null,
          hoverBodySame:(typeof handleBody!=='undefined')&&handleBody===S,
          on:document.getElementById('handle').classList.contains('on'),
          grab:(typeof grab!=='undefined'&&grab)?grab.kind:null};}"""

THQ = r"""()=>({th:Math.round(window.__S.th*18000/Math.PI)/100,
               thRad:window.__S.th,
               cur:window.__S.cur,
               dev:Math.min(Math.abs(Math.sin(window.__S.th)),Math.abs(Math.cos(window.__S.th))),
               grab:(typeof grab!=='undefined'&&grab)?grab.kind:null});"""

# 同一次 evaluate 里「读→比」：避免往返期间物理又推进了（R78 纪律）。
# ⚠ 基准必须是**精确弧度**（thRad）：拿 THQ 那个四舍五入到 0.01° 的显示值当基准，
#   残差本身就有 8.7e-5 rad，比 1e-9 的判据大 5 个数量级 ⇒ 恒假红（本探针第一版实测）。
#   阈值 1e-4 rad = 0.0057°：比「看得见的转动」小 4 个数量级，比 90° 跳格小 6 个数量级，
#   两边都留有巨大判别余量。
THCMP = r"""(want)=>{
  var S=window.__S;
  var res=Math.abs(shortAng(S.th-want));
  return {th:Math.round(S.th*18000/Math.PI)/100, wantDeg:Math.round(want*18000/Math.PI)/100,
          res:res, ok:res<1e-4, cur:S.cur,
          dev:Math.min(Math.abs(Math.sin(S.th)),Math.abs(Math.cos(S.th)))};}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 96)
        print("R84 验收：高中模式弹簧「连接物体后转不动」  基线 = %s" % html)
        print("=" * 96)

        # ================================================= A 纯函数
        sec("A 纯函数 springRotTargetHigh：死区边界 + 单格幅度 + 负对照（旧口径）")
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        a = pg.evaluate(A_PURE)
        s.chk("A1 springRotTargetHigh 存在", bool(a.get("hasF")))
        if a.get("hasF"):
            snap = a["snap"]
            print("   SNAP_DEG = %g°  ⇒ 期望死区 = 同值、第一个会动的 δ = %g°+（浮点刀锋处不下断言）"
                  % (snap, snap))
            for arm in a["arms"]:
                print("   th0=%7.1f°  newFirst=%s°  oldFirst=%s°    "
                      "δ→(新,旧) Δth: %s" % (
                          arm["th0"], arm["newFirst"], arm["oldFirst"],
                          "  ".join("%d°:(%.1f,%.1f)" % tuple(r) for r in arm["map"])))
                print("            单格幅度（新）: %s"
                      % "  ".join("%d°:%+.1f" % tuple(r) for r in arm["step"]))
                print("            反向          : %s"
                      % "  ".join("%d°:%+.1f" % tuple(r) for r in arm["neg"]))
            # 判据由 SNAP_DEG 现算：带内（|dev| < SNAP_DEG）必须完全不动
            inner = float(snap) - 1.0
            bad_in = [arm["th0"] for arm in a["arms"] if arm["newFirst"] is None
                      or arm["newFirst"] < inner]
            s.chk("A2 |δ| ≤ SNAP_DEG−1 一律不动（带内是死区）",
                  not bad_in, "违例 th0=%s" % bad_in)
            bad_out = [arm["th0"] for arm in a["arms"]
                       if arm["newFirst"] is None or arm["newFirst"] > float(snap) + 1.0]
            s.chk("A3 |δ| ≥ SNAP_DEG+1 必须跨一格（死区已从 45° 收到 SNAP_DEG）",
                  not bad_out, "违例 th0=%s" % bad_out)
            oldf = [arm["oldFirst"] for arm in a["arms"]]
            s.chk("A4 负对照：R83 旧口径（探针内独立重写）死区仍是 45°",
                  all(v == 45 for v in oldf), "oldFirst=%s" % oldf)
            s.chk("A5 单格幅度恒为 90°、符号跟随 δ（10 档 × 4 个 th0 × 正反）",
                  all(not arm["bad"] for arm in a["arms"]),
                  "违例 %s" % [arm["bad"] for arm in a["arms"] if arm["bad"]])

        # ================================================= B 装配体链路
        sec("B 装配体链路 springRotTargetHigh → springAssemblyRotate（one 臂：静态锚 + 自由端）")
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        st = pg.evaluate(FIX, {"mode": "one", "phmode": "high", "cx": 700, "ay": 200.0, "by": 400.0})
        print("   C0 夹具：mode=%s phmode=%s canRot=%s asmLocked=%s dirLock=%s auto=%s "
              "th0=%.2f° anc=%s len=%.1f cur=%.1f"
              % (st.get("mode"), st.get("phmode"), st.get("canRot"), st.get("asmLocked"),
                 st.get("dirLock"), st.get("auto"), st.get("th0", -1), st.get("anc"),
                 st.get("len", -1), st.get("cur", -1)))
        s.chk("B0 夹具自证：高中弹簧带 auto 方向锁、装配体可旋转、th0=90°、两端几何一致",
              st.get("phmode") == "high" and st.get("canRot") is True
              and st.get("asmLocked") is True and st.get("auto") is True
              and abs(st.get("th0", 0) - 90.0) < 1e-6
              and abs(st.get("cur", -1) - st.get("len", -2)) < 1e-9,
              "th0=%s cur=%s len=%s" % (st.get("th0"), st.get("cur"), st.get("len")))
        ch = pg.evaluate(B_CHAIN, [9, -9, 44, -44, 89, -89])
        if ch.get("noF"):
            print("   ⚠ 基线上没有 springRotTargetHigh ⇒ B1..B6 全部报红（预期行为）")
        print("   δ(指针°)  th_前    tgt     th_后   Δth     asmOk  端点误差(e0/e1)      cur变化    dev")
        for r in ch["rows"]:
            print("   %7.1f  %7.2f  %7.2f  %7.2f  %+7.2f  %-6s %.2e/%.2e  %.2e  %.1e"
                  % (r["d"], r["th0"], r["tgt"], r["th1"], r["dth"], r["ok"],
                     r["e0err"], r["e1err"], abs(r["cur1"] - r["cur0"]), r["dev"]))
        rows = ch["rows"]
        if not rows:
            # 老基线（或夹具失败）没有数据行 —— 让 6 条判据**全部报红**，而不是空集合上
            # `all([])=True` 假绿 / `max([])` 抛异常打断探针。
            for nm in ("B1 跨格幅度恰好 ±90°（|δ|≥9）", "B2 符号跟随指针（+δ→+90°，−δ→−90°）",
                       "B3 两端点绕 pivot 刚体旋转（误差 < 1e-3px）",
                       "B4 旋转不改变长度 cur（< 1e-6px）",
                       "B5 旋转后仍严格轴对齐（R83① 不变式，dev < 1e-3）", "B6 复位成功"):
                s.chk(nm, False, "无数据行（基线缺 springRotTargetHigh）")
        else:
            s.chk("B1 跨格幅度恰好 ±90°（|δ|≥9）",
                  all(abs(abs(r["dth"]) - 90.0) < 1e-6 for r in rows),
                  "dth=%s" % [r["dth"] for r in rows])
            s.chk("B2 符号跟随指针（+δ→+90°，−δ→−90°）",
                  all(r["dth"] * r["d"] > 0 for r in rows))
            s.chk("B3 两端点绕 pivot 刚体旋转（误差 < 1e-3px）",
                  max(max(r["e0err"], r["e1err"]) for r in rows) < 1e-3,
                  "max=%.2e" % max(max(r["e0err"], r["e1err"]) for r in rows))
            s.chk("B4 旋转不改变长度 cur（< 1e-6px）",
                  max(abs(r["cur1"] - r["cur0"]) for r in rows) < 1e-6,
                  "max=%.2e" % max(abs(r["cur1"] - r["cur0"]) for r in rows))
            s.chk("B5 旋转后仍严格轴对齐（R83① 不变式，dev < 1e-3）",
                  max(r["dev"] for r in rows) < 1e-3,
                  "max dev=%.2e" % max(r["dev"] for r in rows))
            s.chk("B6 复位成功（每档转回后 th 无残差）",
                  all(r["resetErr"] < 1e-9 for r in rows),
                  "max=%.2e" % max(r["resetErr"] for r in rows))

        # ================================================= C 真鼠标全链路（高中）
        sec("C 真鼠标：hover 弹簧 → 抓 #handle → 按住期间「死区内不动 → 跨格跳 90° → 拖回可逆」")
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        st = pg.evaluate(FIX, {"mode": "one", "phmode": "high", "cx": 700, "ay": 200.0, "by": 400.0})
        pg.wait_for_timeout(300)
        p0 = pg.evaluate(HPOS, [2, 12, 3])
        print("   屏幕手柄 (%.1f,%.1f)  中点 (%.1f,%.1f)  支点 (%.1f,%.1f)  th=%.2f°  on=%s"
              % (p0["handle"][0], p0["handle"][1], p0["mid"][0], p0["mid"][1],
                 p0["pivot"][0], p0["pivot"][1], p0["th"], p0["on"]))
        s.chk("C0a 画布无 pan/zoom（世界坐标 == CSS px：变换是纯 dpr 缩放）",
              abs(p0["m"][1]) < 1e-9 and abs(p0["m"][2]) < 1e-9
              and abs(p0["m"][4]) < 1e-9 and abs(p0["m"][5]) < 1e-9,
              "m=%s" % p0["m"])
        pg.mouse.move(p0["mid"][0], p0["mid"][1])
        pg.wait_for_timeout(140)
        hq = pg.evaluate(HOVERQ)
        print("   hover 自证：hoverB===S ? %s（命中 kind=%s） handleBody===S ? %s  on=%s"
              % (hq["hoverIsS"], hq["hoverKind"], hq["hoverBodySame"], hq["on"]))
        s.chk("C0b 夹具自证：鼠标停在弹簧中点时 hover 命中弹簧、旋转手柄已出现",
              hq["hoverIsS"] is True and hq["on"] is True,
              "hoverKind=%s on=%s" % (hq["hoverKind"], hq["on"]))
        if hq["hoverIsS"]:
            p1 = pg.evaluate(HPOS, [2, 12, 3])
            drift = math.hypot(p1["handle"][0] - p0["handle"][0], p1["handle"][1] - p0["handle"][1])
            print("   手柄漂移 %.2fpx（夹具必须静止，否则鼠标按到的是过期位置）" % drift)
            s.chk("C0c 夹具静止：手柄漂移 < 2px", drift < 2.0, "%.2fpx" % drift)
            # ★R143-g 新增：**手柄显示必须与旋转支点同源**。
            #   不同源（手柄绕中点画、角度按锚点算）时，用户目视拖 Δ 而产品算出的 raw
            #   偏差被压小 ⇒ 实测首跳从 SNAP_DEG(8°) 涨到 **75°** ⇒ 体感「转不动」。
            hd = p1.get("handleDom")
            hw = p1.get("handleWorld")
            ddom = (math.hypot(hd["x"] - hw["x"], hd["y"] - hw["y"])
                    if (hd and hw) else 1e9)
            print("   真手柄(DOM) 与「按支点算的世界圆心」偏差 %.2fpx（on=%s）" % (ddom, p1["on"]))
            s.chk("C0d ★★手柄显示与旋转**支点**同源（DOM 真手柄 == rotPivotOf 圆心）",
                  ddom < 2.0, "%.2fpx" % ddom)
            pg.mouse.move(p1["handle"][0], p1["handle"][1])
            pg.wait_for_timeout(50)
            hq2 = pg.evaluate(HOVERQ)
            pg.mouse.down()
            pg.wait_for_timeout(60)
            q = pg.evaluate(THQ)
            print("   按在柄上：hover===S ? %s  on=%s  → 按下后 grab.kind=%s（应为 'rot'） th=%.2f°"
                  % (hq2["hoverIsS"], hq2["on"], q["grab"], q["th"]))
            s.chk("C1 真鼠标按下落进旋转通道（grab.kind=='rot'）",
                  q["grab"] == "rot", "grab=%s" % q["grab"])
            th_before = q["thRad"]
            # ① 死区内（+2°）——必须一动不动
            pg.mouse.move(p1["pts"]["2"][0], p1["pts"]["2"][1], steps=6)
            pg.wait_for_timeout(120)
            q2 = pg.evaluate(THCMP, th_before)
            print("   拖到 +2°（带内）⇒ th=%.2f°（基准 %.2f°）  残差 %.2e rad  ok=%s"
                  % (q2["th"], q2["wantDeg"], q2["res"], q2["ok"]))
            s.chk("C2 带内（+2°）不旋转 —— 死区语义保留（不是「碰一下就跳」）",
                  q2["ok"] is True, "res=%.2e rad" % q2["res"])
            # ② 跨格（+12°）——必须跳一格
            pg.mouse.move(p1["pts"]["12"][0], p1["pts"]["12"][1], steps=6)
            pg.wait_for_timeout(120)
            q3 = pg.evaluate(THQ)
            d3 = q3["th"] - math.degrees(th_before)
            print("   拖到 +12°（跨格）⇒ th=%.2f°（Δ %+.2f°）" % (q3["th"], d3))
            s.chk("C3 跨格后恰好跳 90°（用户报的「转不动」已修复）",
                  abs(abs(d3) - 90.0) < 1e-6, "Δ=%.2f°" % d3)
            s.chk("C4 跨格后仍严格轴对齐（高中只有 4 个方向）", q3["dev"] < 1e-3,
                  "dev=%.2e" % q3["dev"])
            # ③ 拖回带内 —— 跨格可逆（按住期间不锁死）
            pg.mouse.move(p1["pts"]["3"][0], p1["pts"]["3"][1], steps=6)
            pg.wait_for_timeout(120)
            q4 = pg.evaluate(THCMP, th_before)
            print("   拖回 +3°（带内）⇒ th=%.2f°（基准 %.2f°）  残差 %.2e rad  ok=%s"
                  % (q4["th"], q4["wantDeg"], q4["res"], q4["ok"]))
            s.chk("C5 按住期间拖回带内 → 回到原角（跨格可逆、不振荡锁死）",
                  q4["ok"] is True, "res=%.2e rad" % q4["res"])
            pg.mouse.up()
            pg.wait_for_timeout(250)
            q5 = pg.evaluate(THCMP, th_before)
            print("   松手后 th=%.2f°（基准 %.2f°）  残差 %.2e rad"
                  % (q5["th"], q5["wantDeg"], q5["res"]))
            s.chk("C6 松手后角度稳定（不继续漂）", q5["ok"] is True,
                  "res=%.2e rad" % q5["res"])

        # ================================================= D 模式守卫
        sec("D 模式守卫：mid 模式拖 30° 必须**不**被吸到 90°（高中逻辑不许外溢）")
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        # mid 模式没有 auto 锁 ⇒ springCanRotate 要求至少一端自由 ⇒ 用「两端都自由」的裸弹簧
        st = pg.evaluate(FIX, {"mode": "free", "phmode": "mid", "cx": 700, "ay": 200.0, "by": 400.0})
        pg.wait_for_timeout(300)
        print("   夹具：phmode=%s canRot=%s dirLock=%s auto=%s th0=%.2f°"
              % (st.get("phmode"), st.get("canRot"), st.get("dirLock"), st.get("auto"),
                 st.get("th0", -1)))
        s.chk("D0 mid 模式夹具可旋转且**没有**自动方向锁（R83 特性只在高中有）",
              st.get("canRot") is True and st.get("auto") is False,
              "canRot=%s auto=%s" % (st.get("canRot"), st.get("auto")))
        if st.get("canRot"):
            p0 = pg.evaluate(HPOS, [30])
            pg.mouse.move(p0["mid"][0], p0["mid"][1])
            pg.wait_for_timeout(140)
            hq = pg.evaluate(HOVERQ)
            print("   hover 自证：hoverB===S ? %s（命中 kind=%s） on=%s"
                  % (hq["hoverIsS"], hq["hoverKind"], hq["on"]))
            if hq["hoverIsS"]:
                p1 = pg.evaluate(HPOS, [30])
                pg.mouse.move(p1["handle"][0], p1["handle"][1])
                pg.wait_for_timeout(50)
                pg.mouse.down()
                pg.wait_for_timeout(60)
                q = pg.evaluate(THQ)
                th_before = math.degrees(q["thRad"])
                pg.mouse.move(p1["pts"]["30"][0], p1["pts"]["30"][1], steps=8)
                pg.wait_for_timeout(150)
                q2 = pg.evaluate(THQ)
                pg.mouse.up()
                d = q2["th"] - th_before
                print("   按下 grab=%s th=%.2f° → 拖到 +30° ⇒ th=%.2f°（Δ %+.2f°）"
                      % (q["grab"], th_before, q2["th"], d))
                s.chk("D1 mid 模式拖 30° → 实际转约 30°（未被吸成 90°）",
                      abs(d - 30.0) < 10.0, "Δ=%.2f°" % d)
            else:
                s.chk("D1 mid 模式 hover 命中弹簧", False, "hoverKind=%s" % hq["hoverKind"])

        sec("收尾")
        s.chk("E1 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:3]))
        print("\nPAGEERRORS:", s.pageerrors[:3])
        print("R84_ALL_OK:", not s.failed)
        if s.failed:
            print("FAILED:", s.failed)


if __name__ == "__main__":
    main()
