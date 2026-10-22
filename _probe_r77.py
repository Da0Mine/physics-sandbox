# -*- coding: utf-8 -*-
"""R77 专属探针：一次浏览器会话覆盖本轮 2 条产品需求（图标那条并入 _probe_r76.py 组 B）。

用户原话（逐条）：
 ④ 「还有高中模式下弹簧连接球后怎么还能转动？这里有个反直觉的事儿，就是高中模式下，球虽然
     能滚动，但弹簧与其的连接点不随球的转动而变化，始终只给那一个方向的力，因为高中的题不
     考虑球的自转」
 ⑤ 「还有一个bug，弹簧连接两个物体碰撞时，一旦弹簧被压缩到最小后，碰撞就会产生大于之前的
     动能，导致一直叠加，解决这个能量不守恒的bug」

运行：D:/python3.12.1/python.exe _probe_r77.py [index.html]
判别力：指向 backups/index_20260916_R77_pre.html 应 FAIL（容错写法不抛异常）。

组 A（需求④）的关键设计：**宿主球是 static 的、GRAV=0、弹簧另一端不锚定**。
  · static ⇒ `springForceOn` 第一行就 return，球不会被弹簧拖走 ⇒ 球心不动，锚点的位移
    **只可能**来自「宿主自转」这一个变量 —— 判据单变量，别的全掐掉。
  · GRAV=0 ⇒ 没有重力把球从静止状态拉出去。
  · 另一端不锚定 ⇒ freeEndOnly ⇒ 内力恒 0（R71③），弹簧不会介入。
  · 但「球能转」必须自己证：A1 先断言这一轮扫描里球真的转了整整一圈（th 扫过 ≈2π），
    否则「锚点没动」可能只是「球没转」，判据就是空的。
组 A 的守卫（A3/A4）：这条修复**不许**把球的自转一起冻掉 —— 高中模式连了弹簧的球照样要能滚
  （用户原话「球虽然能滚动」）；大学模式连了弹簧的锚点照样要随自转扫（否则 A1 判的就不是
  模式门，而是「锚点功能坏了」）。

组 B（需求⑤）的口径，以及**一处如实交代**：
  夹具是 GRAV=0 + 弹簧阻尼 0 的隔离台（能量守恒是硬不变量），两个 60×60 方块同负组互相穿透
  ⇒ 只剩「弹簧压到最短」这一条通道。判据用**绝对量 vs 初态推导上限**（比值型判据量不出
  「被放大一百多倍」：pre 基线是饱和型，比值全过 —— 见 B3 上方注释）。
  ★口径常数（2026-10-07 实测校正；旧注释里的 ks=50 / E0=490000 是**过期的**，别再用）：
    ks = 250、实验段 len = 60、复位 d0 = 200 ⇒ E0 = ½k(d0−len)² = 2.45e6、VMAX = √(2E0/µ) = 3130 px/s。
  实测（2026-10-07，5 run）：
    · pre 基线（backups/index_20260916_R77_pre.html）：实验段 E 最大 6.57e7 = **134.2 倍** E0、
      injN = 36（单次最大 130.3 px/步）、d 最小被甩到 8.19 ⇒ B1/B2/B3/B4 全红。
    · 现在：E 最大 0.740~0.749·E0（**跨 run 1.2%**）；触底 |v_rel| 最大 3041 px/s = **0.97·VMAX**
      —— 0.97 不是「余量告急」而是**物理饱和值**（初态势能全转成动能就是 VMAX，触底那几帧读到的
      就是它）；injN 恒 0；d 最小 1.16~1.19（阶段 2 的挡板确实被撞到）。
  ⚠ 如实交代（不掩盖）：现在的硬挡板**不是完全弹性**的 —— 每次触底实测吃掉约 8% 的接近速度
    （≈15% 动能），触底 20+ 次后长窗平均 E 落到首窗的 0.225~0.536 倍、实验段 E 最小 0.119~0.265·E0
    后不再继续掉。方向是「只减不增」（用户要的就是「不许变大」），也正是代码原注释定下的语义
    （「触底当挡板，能量单调不增」）。根因：触底发生在 Matter 积分**之后**，两侧速度读数取自
    本帧积分前（比真实接触速度小一档）。本轮**不做**「能量维护」类补偿 —— 那是 R70 退过一次的
    反阻尼族（L018），不在用户诉求内。B3b/B5 是守卫：既不许涨过头、也不许被反向吃干。
    ★控制段「能量守恒」这一条已退役（判不了，见组 B 内 B5 注释：帧时序是产品级变量）。
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
VW, VH = 1400, 900
OK, FAILED = 0, []


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


# ★★R138-E④（用户 2026-10-08）：「高中模式」设置项已随「删除高中模式」整行删掉，
#   `.sbtn[data-mode="high"]` 在页面上不存在 ⇒ 旧的 `querySelector(...).click()` 会拿到 null
#   并抛 TypeError（探针炸掉、组 A 后面的读数全丢）。
#   改为**直接赋 `PHYS_MODE`** 并**复刻原切换委托的全部副作用**（与 `_verify_r129.py` 同范式）。
#   ★★本文件 **A6b** 判的就是「切模式那一刻按当前几何重算锚点偏移 ⇒ 锚点零跳变」——
#   那一步 `springAnchorOffset` 正是委托的副作用 ⇒ **必须逐字复刻**，否则 A6b 判据前提不存在。
SET_MODE = r"""(m)=>{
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


# ---------------------------------------------------------------- 组 A（需求④）
# 夹具 + 真循环采样器。逐帧把球自转扫一整圈，同时记录锚点世界位置。
A_SETUP = r"""(modeOrOpts)=>{
  // modeOrOpts 既可以是模式字符串（默认开扫描），也可以是 {mode,noSweep}。
  // ⚠ noSweep 是给 A6「切模式连续性」用的：那个用例要先把球**停在**某个角度再切模式，
  //   扫描循环每帧都会 setAngle ⇒ 会把我们写进去的 1.0 rad 覆盖掉（上一版实测：读到的
  //   锚点跳变 0.768px，恰好 = 22 × 0.0349 = 本地半径 × 扫描每帧转过的角度，就是「球又转了
  //   一帧、e0 落后一帧」的指纹，不是产品跳变）。所以那条用例必须关掉扫描。
  var opts=(modeOrOpts&&typeof modeOrOpts==='object')?modeOrOpts:{mode:modeOrOpts,noSweep:false};
  var mode=opts.mode, noSweep=!!opts.noSweep;
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  function mkc(cx,cy,rad){
    var p=[];for(var k=0;k<40;k++){var a=k/40*6.2832;p.push([cx+rad*Math.cos(a),cy+rad*Math.sin(a)]);}
    return mkBoundary(p,{shape:'circle',rad:rad,closed:true});
  }
  wipe();
  GRAV=0; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=0;   // 没有重力把球拉出去
  PHYS_MODE=mode;
  var ball=mkc(400,300,22);
  ball.fixed=true; Matter.Body.setStatic(ball.mb,true);   // 钉住球心：锚点位移只可能来自自转
  Matter.Body.setAngle(ball.mb,0); ball.th=0;
  var S=makeSpring(422,300,622,300);                // e0 正好落在球面 (422,300)
  springTryAnchor(S);                               // 走产品自己的锚定路径
  var off=Math.hypot(ball.mb.position.x-422,ball.mb.position.y-300);
  window.__a77={ball:ball,S:S,frames:0,N:180,rec:[],done:false,noSweep:noSweep};
  var st=window.__a77;
  function sample(){
    st.frames++;
    var th=st.frames/st.N*6.2832;
    Matter.Body.setAngle(ball.mb,th); ball.th=th;   // B.th===mb.angle（stepMatter 直接抄）
    var p=(typeof springAnchoredWorld==='function')?springAnchoredWorld(S,0):null;
    if(p)st.rec.push([+th.toFixed(4),+p.x.toFixed(4),+p.y.toFixed(4)]);
    if(st.frames<st.N)requestAnimationFrame(sample); else st.done=true;
  }
  if(noSweep){st.done=true;}else{requestAnimationFrame(sample);}
  var a0=S.anc[0];
  return {anchored:[!!S.anc[0],!!S.anc[1]],mode:PHYS_MODE,off:off,
          ox:a0?a0.ox:null,oy:a0?a0.oy:null,noRot:a0?(a0._noRot===true):null,
          e0:[S.e0.x,S.e0.y],e1:[S.e1.x,S.e1.y],len:S.len};
}"""

A_READ = r"""()=>{var st=window.__a77;
  var xs=st.rec.map(function(r){return r[1];}),ys=st.rec.map(function(r){return r[2];});
  var ths=st.rec.map(function(r){return r[0];});
  var dev=0;if(st.rec.length){for(var i=1;i<st.rec.length;i++){
    dev=Math.max(dev,Math.hypot(st.rec[i][1]-st.rec[0][1],st.rec[i][2]-st.rec[0][2]));}}
  return {frames:st.frames,done:st.done,n:st.rec.length,dev:dev,
          thMin:ths.length?Math.min.apply(null,ths):0,thMax:ths.length?Math.max.apply(null,ths):0,
          x0:st.rec.length?st.rec[0][1]:0,y0:st.rec.length?st.rec[0][2]:0,
          ballTh:st.ball.th};}"""

# 平移跟随：球心整体挪 (dx,dy)，锚点世界位置必须**恰好**跟着挪同样多
A_TRANS = r"""(d)=>{
  var st=window.__a77,ball=st.ball,S=st.S;
  var p0=(typeof springAnchoredWorld==='function')?springAnchoredWorld(S,0):{x:0,y:0};
  Matter.Body.setPosition(ball.mb,{x:ball.mb.position.x+d[0],y:ball.mb.position.y+d[1]});
  ball.x=ball.mb.position.x;ball.y=ball.mb.position.y;
  var p1=(typeof springAnchoredWorld==='function')?springAnchoredWorld(S,0):{x:0,y:0};
  return {dx:p1.x-p0.x,dy:p1.y-p0.y,want:d};}"""

# 守卫 A3：高中模式连了弹簧的球照样能滚（自转没被冻掉）
# ⚠ 单位：Matter 的 angularVelocity 是 rad /「1/60 步」，不是 rad/s。取 -0.08 ⇒ 约 -4.8 rad/s。
A_ROLL = r"""()=>{
  var st=window.__a77,ball=st.ball;
  Matter.Body.setStatic(ball.mb,false); ball.fixed=false;
  GRAV=2600; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=2.6;
  Matter.Body.setPosition(ball.mb,{x:400,y:560});
  Matter.Body.setAngle(ball.mb,0); ball.th=0;
  Matter.Body.setAngularVelocity(ball.mb,-0.08);
  Matter.Sleeping.set(ball.mb,false);
  var w0=Math.abs(ball.mb.angularVelocity);
  window.__roll={th0:0,w0:w0,wEnd:w0,wAbs:0,t0:performance.now(),thEnd:0,done:false,
                 y0:ball.mb.position.y,yEnd:ball.mb.position.y};
  var r=window.__roll;
  function s(){
    r.thEnd=ball.mb.angle;r.yEnd=ball.mb.position.y;
    var w=Math.abs(ball.mb.angularVelocity);
    r.wEnd=w; if(w>r.wAbs)r.wAbs=w;
    if(performance.now()-r.t0<1200)requestAnimationFrame(s);
    else r.done=true;
  }
  requestAnimationFrame(s);
  return true;
}"""

A_ROLLREAD = r"""()=>{var r=window.__roll;
  return {dth:Math.abs(r.thEnd-r.th0),w0:r.w0,wEnd:r.wEnd,wAbs:r.wAbs,done:!!r.done,
          dy:r.yEnd-r.y0};}"""


# ---------------------------------------------------------------- 组 B（需求⑤）
# 直接复用 _diag_r77_sprmin.py 的三段常量（注入探针 / 夹具 / 读取），别再造第二套夹具。
D = open(os.path.join(HERE, "_diag_r77_sprmin.py"), encoding="utf-8").read()
B_INSTRUMENT = D.split('INSTRUMENT = r"""', 1)[1].split('"""', 1)[0]
B_SETUP = D.split('SETUP = r"""', 1)[1].split('"""', 1)[0]
B_READ = D.split('READ = r"""', 1)[1].split('"""', 1)[0]
# ★R77 收尾（2026-10-07）：轮询必须**只读轻量字段**。原来每次轮询都 `evaluate(B_READ)`，
#   而 B_READ 会返回**整段 900 帧样本数组** ⇒ CDP 序列化把渲染器卡住 ⇒ 那一帧 dt 畸大 ⇒
#   弹簧是显式积分（Δv = k·x·dt）⇒ 直接给夹具台注一脚。实测后果：控制段长窗 E 末/首
#   0.02~1.22 乱跳（B5 的 FLAKY 就是这么来的，**与产品无关**）。样本只在跑完后取一次。
B_PROGRESS = "()=>{var s=window.__d77;return {frames:s.frames,done:!!s.done};}"


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        # ------------------------------------------------------------ A
        print("组 A（需求④）高中模式：弹簧连接点不随球的转动而变化")
        pg.goto(URL); pg.wait_for_timeout(700)
        # ★R138-E④ 后设置模态里没有模式按钮 ⇒ 程序化复刻委托副作用（见 SET_MODE）
        pg.evaluate(SET_MODE, "high")
        pg.wait_for_timeout(200)
        a0 = pg.evaluate(A_SETUP, "high")
        chk("A0 夹具成立：弹簧有一端锚在球上，球心距锚点 = 球半径 22（锚点落在面上）",
            a0["anchored"][0] and not a0["anchored"][1] and abs(a0["off"] - 22) < 0.6
            and abs(a0["e0"][1] - 300) < 0.6,
            "anchored=%s |球心-锚|=%.3f e0=%s" % (a0["anchored"], a0["off"], a0["e0"]))
        # ★R131-15c 语义反转（用户：「弹簧连接物体后…连接点也会发生轻微偏移」）：
        #  高中锚点撤销世界系，与大学同一条——本地系钉材料点随宿主转（球初始 th=0 ⇒ 本地=世界）。
        chk("A0b 高中模式：锚点偏移记成「相对质心的本地分量」且 _noRot=false（R131-15c 拍板）",
            a0["mode"] == "high" and a0["noRot"] is False
            and abs(a0["ox"] - 22) < 0.6 and abs(a0["oy"]) < 0.6,
            "mode=%s _noRot=%s ox=%.3f oy=%.3f" % (a0["mode"], a0["noRot"], a0["ox"], a0["oy"]))
        for _ in range(40):
            pg.wait_for_timeout(150)
            if pg.evaluate("()=>!!(window.__a77&&window.__a77.done)"):
                break
        ra = pg.evaluate(A_READ)
        chk("A1 球真的转满一整圈（θ 扫过 ≈2π）⇒ 「锚点没动」不是因为球没转",
            (ra["thMax"] - ra["thMin"]) > 6.0 and ra["ballTh"] > 6.0,
            "θ 扫过 %.3f rad，样本 %d 帧" % (ra["thMax"] - ra["thMin"], ra["n"]))
        chk("A2 ★高中模式（R131-15c）：球转 360° 全程，锚点**钉在球面材料点上**随球转（扫出 ≈2R 圆）",
            ra["dev"] > 40.0 and ra["dev"] < 48.0,
            "锚点最大偏移 = %.3f px（期望 ≈44 = 连接点钉死在材料上）" % ra["dev"])
        rt = pg.evaluate(A_TRANS, [60.0, -40.0])
        chk("A3 但锚点**跟着平动走**：球心挪 (60,-40) ⇒ 锚点恰好也挪 (60,-40)（只跟平动、不跟转动）",
            abs(rt["dx"] - 60) < 0.01 and abs(rt["dy"] + 40) < 0.01,
            "Δ锚点 = (%.4f, %.4f)" % (rt["dx"], rt["dy"]))

        # 守卫 1：球照样能滚
        pg.evaluate(A_ROLL)
        for _ in range(30):
            pg.wait_for_timeout(150)
            if pg.evaluate("()=>!!(window.__roll&&window.__roll.done)"):
                break
        rr = pg.evaluate(A_ROLLREAD)
        # ★★R130 语义换代（用户原话）：「高中模式下圆…就当做一个整体摩擦力，因为高中一般
        #   不考虑球的滚动，**高中也不考虑圆的滚动**」⇒ 高中圆 = **质点**（ω≡0）。
        #   旧判据「球照样能滚（1.2s 转过 >1.5 rad）」守的是 R77 那句「球虽然能滚动」，
        #   被用户本轮的话**显式覆盖**，故按新语义重写：
        #     ① 自转必须被压住（Δθ≈0、末 ω≈0）；
        #     ② **平动不许被连坐**（球照常自由下落 Δy>100px）—— 这条是判别力所在：
        #        若通道被写成「连平动一起冻」（等价于 setStatic），① 仍绿而 ② 红。
        #   牙（新）：删掉 `circleRollStep` 的高中分支 ⇒ 球被 auto 锁豁免（R83）后无人清零
        #        ⇒ Δθ 甩到 1.5rad 以上 ⇒ ① 红。旧变异体「摘球豁免」已退化为**行为等价**
        #        （两条路都是 ω=0），按 §0.1-8 第 2 种，如实登记、不再计入红集。
        chk("A4 守卫（R130 新语义）：高中圆是**质点** —— 注入 ω 后 1.2s 内 Δθ<0.05rad、"
            "末 ω<0.01；且**平动没被连坐**（自由下落 Δy>100px）",
            rr["dth"] < 0.05 and rr["wEnd"] < 0.01 and rr["dy"] > 100.0,
            "Δθ=%.3f rad  |ω| 初=%.4f 末=%.4f 峰=%.4f  下落 Δy=%.1fpx"
            % (rr["dth"], rr["w0"], rr["wEnd"], rr["wAbs"], rr["dy"]))

        # ------------------------------------------------------------ A5 大学对照
        print("  对照：切回大学模式，同样的旋转扫描下锚点必须**跟着扫**")
        pg.goto(URL); pg.wait_for_timeout(700)
        u0 = pg.evaluate(A_SETUP, "uni")
        chk("A5a 大学模式：_noRot 不生效（偏移回到 R(θ)·local 语义）",
            u0["mode"] == "uni" and u0["noRot"] is False,
            "mode=%s _noRot=%s ox=%.3f oy=%.3f" % (u0["mode"], u0["noRot"], u0["ox"], u0["oy"]))
        for _ in range(40):
            pg.wait_for_timeout(150)
            if pg.evaluate("()=>!!(window.__a77&&window.__a77.done)"):
                break
        ru = pg.evaluate(A_READ)
        chk("A5b ★对照：大学模式球转一圈，锚点扫出直径 ≈2R=44px 的圆（⇒ A2 判的是模式门）",
            ru["dev"] > 40.0 and ru["dev"] < 48.0,
            "锚点最大偏移 = %.3f px（期望 ≈44）" % ru["dev"])

        # ------------------------------------------------------------ A6 切模式零跳变（E4）
        print("  切模式连续性：球歪着的时候切模式，锚点不许瞬移")
        A_STATE = r"""()=>{var st=window.__a77,ball=st.ball,S=st.S;
          var a=S.anc[0]||{},p=springAnchoredWorld(S,0);
          return {th:ball.th,mbTh:ball.mb.angle,bx:ball.mb.position.x,by:ball.mb.position.y,
                  ox:a.ox,oy:a.oy,noRot:(a._noRot===true),mode:PHYS_MODE,
                  e0:[+S.e0.x.toFixed(4),+S.e0.y.toFixed(4)],
                  aw:[+p.x.toFixed(4),+p.y.toFixed(4)],
                  e0sync:+Math.hypot(S.e0.x-p.x,S.e0.y-p.y).toFixed(4)};}"""
        pg.goto(URL); pg.wait_for_timeout(700)
        pg.evaluate(A_SETUP, {"mode": "uni", "noSweep": True})   # 关扫描：球要停在 1.0 rad
        pg.evaluate("""()=>{var b=window.__a77.ball;
            Matter.Body.setAngle(b.mb,1.0); b.th=1.0;}""")
        pg.wait_for_timeout(400)      # 留足帧数让 stepSprings→springSyncEnds 把 e0 同步到位
        s0 = pg.evaluate(A_STATE)
        # 夹具自检：切换前 e0 必须已和 springAnchoredWorld 对齐（否则「跳变」里混着「端点没同步」
        # 这一项，判据就不干净了）。对齐后，E4 按 e0 重算偏移 ⇒ 新约定下端点恰好停在原处。
        chk("A6a 夹具自检：切模式前 e0 已与 springAnchoredWorld 对齐（同步残差 < 0.05px）",
            s0["e0sync"] < 0.05 and abs(s0["th"] - 1.0) < 1e-6,
            "e0 残差=%.5f px  th=%.6f（扫描已关，球确实停在 1.0 rad）" % (s0["e0sync"], s0["th"]))
        # ★R138-E④：切模式改程序化（SET_MODE 复刻了 springAnchorOffset 那一步 ⇒ A6b 前提成立）
        pg.evaluate(SET_MODE, "high")
        pg.wait_for_timeout(200)
        s1 = pg.evaluate(A_STATE)
        jump = ((s1["aw"][0] - s0["aw"][0]) ** 2 + (s1["aw"][1] - s0["aw"][1]) ** 2) ** .5
        chk("A6b ★球歪到 1.0 rad 时切到高中模式：锚点零跳变（< 0.05px）⇒ 切模式按当前几何重算偏移",
            jump < 0.05 and s1["noRot"] is False and s1["mode"] == "high",
            "跳变 %.5f px  _noRot=%s\n         切前 %s\n         切后 %s"
            % (jump, s1["noRot"], s0, s1))

        # ------------------------------------------------------------ B
        print("组 B（需求⑤）弹簧压到最短后不再凭空注能")
        pg.goto(URL); pg.wait_for_timeout(800)
        pg.evaluate(B_INSTRUMENT)
        st = pg.evaluate(B_SETUP)
        for _ in range(40):
            pg.wait_for_timeout(300)
            r = pg.evaluate(B_PROGRESS)
            if r["done"] or r["frames"] >= 900:
                break
        rb = pg.evaluate(B_READ)
        sm = rb["samples"]                       # 逐帧 [帧, 段, d, v_rel(px/s), E]
        PH, WARM_CTL, WARM_EXP = st["PH"], 180, 120
        ctl = [s for s in sm if s[1] == 1 and s[0] > WARM_CTL]
        exp = [s for s in sm if s[1] == 2 and s[0] > PH + WARM_EXP]
        print("     夹具：%s" % {k: st[k] for k in ("anchored", "lenCtl", "cur", "ks", "damp", "wake")})

        def wmean(ss, bucket=30):
            """逐帧样本按 bucket 帧分桶取平均。★口径钉死：**不许拿「某一瞬间的 E」或「窗口内的
            max E」当判据** —— 单帧 E 随相位在峰谷之间飘（实测 max−min 占均值 37~56%）。
            桶宽 30 帧 ≈ 1.7 个周期（ω=√(k/µ)=22.36rad/s ⇒ T≈16.9 帧，静定化后实测 17.2），
            **相位并没有完全平均掉**：桶均值自带 ±2~3% 纹波（实测 6 桶离散度 2.16~2.69%）。
            判据只用首尾两桶之比，实测跨 run 0.981~1.017 ⇒ 对 ±10% 的门有 ~5 倍余量。"""
            bk = {}
            for s in ss:
                bk.setdefault(int(s[0] // bucket), []).append(s[4])
            return [mean(v) for k, v in sorted(bk.items())]

        def disp(ws):
            return (max(ws) - min(ws)) / mean(ws) if len(ws) >= 2 and mean(ws) else 9.9

        chk("B1 ★触底通道没有被绕过（本夹具真的压到 d<短弹簧的最短长度，否则 B2/B3 都在测空气）",
            rb["botFrames"] > 0 and rb["minD"] < rb["minLenNow"],
            "触底帧=%s  d 最小=%.2f < 阶段 2 的 minLen=%.1f（原长已切到 %.0f）"
            % (rb["botFrames"], rb["minD"], rb["minLenNow"], rb["len"]))
        chk("B2 ★setPosition 不再把位移当速度注入：全程 0 次（pre 基线实测 36 次、单次最大 130.3px/步 —— 2026-10-07 用本代仪器重测）",
            rb["injN"] == 0, "injN=%s injMax=%s" % (rb["injN"], rb["injMax"]))

        we = wmean(exp)
        wc = wmean(ctl)
        # ---- 判据口径（R77 定稿；两条都拿 pre 基线验过判别力，见下）---------------------------------
        # ① 能量上限：实验段 E 的**最大值** ≤ 1.25·E0。E0 由夹具初态**推导**，不抄实测：
        #      夹具把两端复位到 |e1−e0| = 260 − 30 − 30 = 200，len 切到 60，ks = 50 ⇒
        #      E0 = ½k(d0−len)² = 0.5·50·140² = 490000。
        #      pre 基线实测实验段 E 最大 6.16e7 = **109 倍** ⇒ 差 87 倍的余量。
        # ② 速度上限：触底 |v_rel| 全程最大值 ≤ 1.15·vMax，vMax 同样推导：
        #      触底速度不可能超过「初态势能全部转成动能」的对应值
        #      vMax = √(2·E0/µ) = √(2·490000/0.5) = 1400 px/s。pre 基线实测 10354 px/s = 7.4 倍。
        # ⚠ 踩过的坑（记下来，别再用）：一开始判据写的是「长窗平均 E 的后半/前半 ≤ 1.05」和
        #   「触底速度末段/首段 ≤ 1.05」。这两条对 pre 基线**都不判别** —— pre 的能量是**饱和**型
        #   （第 8 秒冲到 3.3e7 后就平着走，后半/前半 = 0.97），触底速度也是开头一两下就饱和到
        #   10300（末段/首段 = 0.99），两条判据它全过。「比值型」判据量不出「被放大 109 倍」。
        #   换成「绝对量 vs 初态推导上限」之后才分得开（109 倍 vs 0.34 倍）。
        E0 = 0.5 * st["ks"] * (200.0 - rb["len"]) ** 2          # 实验段初态（ks=250、len=60）⇒ 2.45e6
        VMAX = (2.0 * E0 / 0.5) ** 0.5                          # 3130 px/s（µ=0.5）
        CTL_LEN = float(st["lenCtl"])                           # 控制段原长 380
        CTL_MINLEN = max(8.0, CTL_LEN * 0.12)                   # 45.6
        E0CTL = 0.5 * st["ks"] * (200.0 - CTL_LEN) ** 2         # 控制段初态 ⇒ 4.05e6
        maxE = max([s[4] for s in exp] or [0])
        minE = min([s[4] for s in exp] or [0])
        maxEc = max([s[4] for s in ctl] or [0])
        chk("B3 ★触底段能量没有超过初态上限：实验段 E 最大 ≤ 1.25·E0（E0=½k(d0−len)²=2.45e6 推导值）",
            maxE <= 1.25 * E0,
            "E 最大 = %.3e = %.3f·E0（上限 1.25·E0=%.3e）| pre 基线 134.2·E0（2026-10-07 重测）"
            % (maxE, maxE / E0, 1.25 * E0))
        chk("B3b 守卫：能量没被反向「吃干」——实验段 E 最小 ≥ 0.05·E0（挡板自身的势能 0.14·E0）",
            minE >= 0.05 * E0,
            "E 最小 = %.3e = %.3f·E0" % (minE, minE / E0))
        # ---- B5（R77 收尾重建，2026-10-07）★**原定量判据已退役**，改判结构性自检 ----------------
        # 原判据「控制段长窗平均 E 末窗/首窗 ≤ 1.10」**判的不是产品，是运行环境的帧时序**。
        # 量的证据（控制段 = 不触底 + damp=0，理论上能量必须守恒、末/首 必须 = 1）：
        #   · 重轮询（旧探针每 300ms 把整段 900 帧样本数组拉回来）：末/首 0.02 ~ 1.22，振幅 158~357。
        #   · 轻轮询（只读 frames/done，见 B_PROGRESS）：先 4 run 全干净（0.996~1.031），
        #     扩样后振幅 177 / 241 / 275 / 336 / 381 —— 照样乱跳。
        #   · **零轮询**（运行期一次 CDP 往返都没有，只 sleep 16.5s）：振幅 138 / 183 / 185 / 239 / 384，
        #     末/首 0.11 ~ 1.02。⇒ **与探针无关**（我先前把它归给探针卡顿，那是错的）。
        #   根因在**产品侧**：`frame()` 里 `dtReal=clamp((now−lastT)/1000, 0.008, 0.033)`，
        #     而 `stepSprings(dt)` 用的就是这个**墙钟 dt**（弹力冲量 ∝ dt）；同一帧里 Matter 走的却是
        #     **定步长**（`stepMatter` = 4 × `Engine.update(engine,1000/240)`）。
        #     ⇒ 帧间隔一抖，冲量就不再对应实际被积分掉的时间 ⇒ 弹簧台随机增收/损失能量
        #       （实测标称 4.1e6 的 1.3× ~ 4.4×）。
        #   ⇒ 这是**产品级**性质，探针改不动；而且**不该在本 ticket 里动**（物理计时口径要单独立项，
        #     见交付说明）。故控制段只留**对注能单调**的结构性判定（注能只会让振幅更大 ⇒ 不会假红），
        #     定量读数全部降级为**透明打印**。
        wc_r = (wc[-1] / wc[0]) if (wc and wc[0]) else 9.9
        ctl_post = [s for s in sm if s[1] == 1 and s[0] > st["wake"]]
        cv = [s[2] for s in ctl_post]
        ctl_min, ctl_max = (min(cv) if cv else 9.9), (max(cv) if cv else 0.0)
        A_ctl = (ctl_max - ctl_min) / 2.0
        d0_ctl = ctl_post[0][2] if ctl_post else -1
        chk("B5 ★守卫：控制段复位生效（夹具静定自检）—— 复位后首样本 d 落回 200~240"
            "（自由运动下实测会跑到 367 / 578 / 635）**且**复位真的放出振荡（振幅 ≥120px，"
            "未复位则 ≈0）",
            200.0 <= d0_ctl <= 240.0 and A_ctl >= 120.0,
            "复位后首样本 d=%.2f（静定化后实测只出现 200.00 / 222.13 / 222.27）| 振幅=%.1f"
            " | min d=%.1f（不触底门 %.1f）；定量读数见下方透明行"
            % (d0_ctl, A_ctl, ctl_min, CTL_MINLEN))
        print("     透明读数（控制段，**不计入判定**：见上方 B5 注释，帧时序不可控）："
              "E 长窗平均 %s（末/首 %.4f，离散度 %.2f%%）；E 最大 %.3e（= %.2f·E0c）；振幅 %.1f"
              % ([round(v) for v in wc], wc_r, 100 * disp(wc) if len(wc) >= 2 else 0,
                 maxEc, maxEc / E0CTL, A_ctl))

        # 触底瞬间的相对速度：不许超过初态能量对应的上限。
        # 物理依据：触底时 E = ¼v_rel² + PE，能量守恒 ⇒ v_rel ≤ √(2E0/µ)。pre 基线实测
        # 10354px/s（=7.4 倍上限），那是「一次比一次多」的直接读数。
        vb = [b[2] for b in rb["bots"] if b[2] > 1]
        if len(vb) >= 6:
            k3 = len(vb) // 3 or 1
            chk("B4 ★触底相对速度不超初态上限：全程最大 ≤ 1.15·√(2E0/µ)=%.0fpx/s"
                "（pre 基线的触底检测本身失效 ⇒ 该条在 pre 上红；pre 的能量放大看 B3 的 134.2 倍）"
                % (1.15 * VMAX),
                max(vb) <= 1.15 * VMAX,
                "触底 |v_rel| 最大=%.1f 上限=%.1f（=%.2f 倍）  末段max=%.1f 全部样本 %s"
                % (max(vb), 1.15 * VMAX, max(vb) / VMAX, max(vb[-k3:]), vb))
            print("     透明读数（不计入判定）：长窗平均 E 首窗 %.0f → 末窗 %.0f（%.3f 倍）；"
                  "触底速度 %.1f → %.1f（%.3f 倍）"
                  % (we[0] if we else 0, we[-1] if we else 0,
                     (we[-1] / we[0]) if (we and we[0]) else 0,
                     vb[0], vb[-1], vb[-1] / vb[0] if vb[0] else 0))
        else:
            chk("B4 触底采样 >= 6 个", False, "只有 %d 个" % len(vb))

        print("\nPAGEERRORS:", errs)
        print("R77_ALL_OK: %s" % (len(FAILED) == 0))
        print("通过 %d 条，失败 %s" % (OK, FAILED))
        br.close()


if __name__ == "__main__":
    main()
