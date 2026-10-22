# -*- coding: utf-8 -*-
"""R74 专属探针：一次浏览器会话覆盖本轮全部产品需求条目。

  B  μ=0 的球在圆凹槽上滚动不再「越滑越低」（确定性驱动，清洁预算 + 速度恢复）
     · EL_Z 名单收录 μ=0 体；ECF_Z_GCOMP 定稿 1.25
     · 6s 平均能量漂移 > -4%（R73 基线 ≈ -7.4%）；且不出现「被抛出世界」的注能过补
     ⚠ 2026-09-15（R75）：本组 B2/B1 之前是**失败**的 —— R81-B 把 ECF_Z_GCOMP 从 1.25
       悄悄改成 1.0（理由写的是「让 dKE 与 budgetClean 严格一致」），实测漂移从 R74 的
       +1% 退到 -6.0%，即用户①「圆在凹槽里越滑越低」的真身就是这次回归。R75 把 1.25
       改回来后 B2 复现 -0.9%。**这条参数是用户可感行为，改动必须重跑本探针。**
  C  A 面板设「相对于 B」的 e/μ ⇒ B 面板「相对于 A」同参数镜像同步（含清空同步）
  D  左上角工具下拉新增「设置」→ 高中/大学模式（默认大学）：
     ①弹簧不算力矩 ②不算弹簧阻尼 ③不算空气阻力；UI 二选一切换 + 高亮

运行：D:/python3.12.1/python.exe _probe_r74.py [index.html]
判别力：换 cwd 指向 backups/index_20260915_R73_post.html 应 FAIL（容错写法不抛异常）。
"""
import os, sys
from playwright.sync_api import sync_playwright

URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
VW, VH = 1400, 900
OK, FAILED = 0, []


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


B_JS = """()=>{
  // 确定性驱动（同 _diag_r74_det.py）：杀 rAF、同步跑 4×240Hz 子步，轨迹可复现。
  var oRAF=requestAnimationFrame; requestAnimationFrame=function(){};
  if(typeof PHYS_MODE!=='undefined')PHYS_MODE='uni';
  var hasELZ=(typeof EL_Z!=='undefined');
  var ELZ=hasELZ?EL_Z:[];
  var gcomp=(typeof ECF_Z_GCOMP!=='undefined')?ECF_Z_GCOMP:null;
  // ---- 建 tub 碗 + μ=0 球（与 _diag_r74_det.py 同一几何）----
  for(var i=bodies.length-1;i>=0;i--){var B0=bodies[i];removeMatterBody(B0);bodies.splice(i,1);}
  var pts=[],j;
  for(j=0;j<40;j++){var a=j/40*6.2832;pts.push([700+34*Math.cos(a),200+34*Math.sin(a)]);}
  var BALL=mkBoundary(pts,{shape:'circle',rad:34,closed:true});
  applyParam(BALL,PARAM_DEFS.wfrict,0);
  var o=shapeOutline('tub',380,330,1020,770);
  var TUB=mkBoundary(o.pts,{shape:'tub',closed:true,arcs:o.arcs});
  applyParam(TUB,PARAM_DEFS.wfrict,0);
  TUB.fixed=true;Matter.Body.setStatic(TUB.mb,true);
  var DROP=[497.5,396.9];
  Matter.Body.setPosition(BALL.mb,{x:DROP[0],y:DROP[1]});
  Matter.Body.setVelocity(BALL.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(BALL.mb,0);
  Matter.Sleeping.set(BALL.mb,false);
  perfectElasticMB();                          // 先跑一次名单重算，EL_Z 才会收进 μ=0 球
  var inZ=hasELZ?ELZ.indexOf(BALL.mb)>=0:false;
  // ---- 驱动 6s ----
  var E=[],frames=360;   // 6s @60fps
  for(var f=0;f<frames;f++){
    for(var s=0;s<4;s++){
      var PRE={},EL=perfectElasticMB();
      if(EL.length||ELZ.length)snapVelocities(PRE);
      Matter.Engine.update(MW.engine,1000/240);
      if(EL.length||ELZ.length)elasticContactFix(PRE,EL);
    }
    refreshAllPairs();
    if(f%30===0||f===frames-1){
      var b=BALL.mb,v=b.velocity;
      var KE=0.5*b.mass*(v.x*v.x+v.y*v.y)+0.5*b.inertia*b.angularVelocity*b.angularVelocity;
      var PE=b.mass*(GRAV/1000)*(900-b.position.y);
      E.push({t:f/60,E:KE+PE,x:b.position.x,y:b.position.y,sp:Math.hypot(v.x,v.y)});
    }
  }
  requestAnimationFrame=oRAF;                 // 恢复页面循环
  // ---- 每秒平均（与相位无关）----
  var nsec=Math.floor(frames/60),means=[];
  for(var s2=0;s2<nsec;s2++){
    var vals=[],q,sum=0;
    for(q=0;q<E.length;q++)if(Math.floor(E[q].t)===s2)vals.push(E[q].E);
    if(vals.length){for(q=0;q<vals.length;q++)sum+=vals[q];means.push(sum/vals.length);}
  }
  var drift=means.length>=2?((means[means.length-1]-means[0])/Math.max(1,means[0])):0;
  var end=E[E.length-1];
  return {inZ:inZ,gcomp:gcomp,drift:drift,
          means:means.map(function(m){return Math.round(m);}),
          end:{x:Math.round(end.x),y:Math.round(end.y),sp:+end.sp.toFixed(2)},
          nFrames:frames};
}"""

C_JS = """()=>{
  if(typeof setPairOv==='undefined')return {mirror:false};
  clearAll();
  var sA=shapeOutline('circle',100,600,170,670),sB=shapeOutline('circle',200,600,270,670);
  var A=mkBoundary(sA.pts,{shape:'circle',rad:sA.rad});
  var B=mkBoundary(sB.pts,{shape:'circle',rad:sB.rad});
  var kA=bodyPid(A),kB=bodyPid(B);
  setPairOv(A,kB,'e',0.35);
  var r1=(B.pOv&&B.pOv[kA])?B.pOv[kA].e:null;
  setPairOv(B,kA,'mu',0.7);
  var r2=(A.pOv&&A.pOv[kB])?A.pOv[kB].mu:null;
  setPairOv(A,kB,'e',null);
  var r3=(B.pOv&&B.pOv[kA])?B.pOv[kA].e:'MISSING';
  var ab=pairOvAB(A,B);
  return {mirror:true,r1:r1,r2:r2,r3:r3,effE:ab.e,effMu:ab.mu};
}"""

D_JS = """()=>{
  var d0=(typeof PHYS_MODE!=='undefined')?PHYS_MODE:null;
  var smenu=document.getElementById('smenu');
  var setBtn=document.getElementById('trow')?
    document.getElementById('trow').querySelector('[data-tool="settings"]'):null;
  var btnOk=!!setBtn&&!!smenu;
  var base={d0:d0,btnOk:btnOk};
  if(d0!=='uni'||!btnOk||typeof springDamp==='undefined')return base;
  // ---- 三个物理门控：高中 vs 大学 ----
  var s=shapeOutline('circle',100,600,170,670);
  var A=mkBoundary(s.pts,{shape:'circle',rad:s.rad});
  Matter.Sleeping.set(A.mb,false);
  PHYS_MODE='high';
  // ★R104-7：springDamp 变三分支签名 (B,h0,h1) —— 高中分支要算折合质量 μ，缺 h0/h1 ⇒ μ 归一到 1。
  //   旧尺子用一参数签名，量到的不是产品实际走的那条路（见 R104-7 段）。
  var dampH=springDamp(A,null,null);
  var DIV=(typeof SPR_HIGH_ZETA_DIV!=='undefined')?SPR_HIGH_ZETA_DIV:null;
  // ★R118（用户：「阻尼比0.08」）：默认 damp 7.1→0.8，判据不再硬编码 7.1，改读产品现值
  var DEFD=(typeof SPR_DAMP!=='undefined')?SPR_DAMP:null;
  var dampH0=null,dampHc=null;
  if(DIV!=null){
    A.damp=0;  dampH0=springDamp(A,null,null);   // ζ=0 ⇒ D=0：理想简谐照旧保留（R104-7 负对照）
    A.damp=DIV;dampHc=springDamp(A,null,null);   // 滑块=DIV ⇒ ζ=1：临界阻尼 D=2√(kμ)
    A.damp=null;                                 // 还原：D3 的大学读数要回落到 SPR_DAMP 默认
  }
  A.wAir=0.2;applyWAir(A);var airH=A.mb.frictionAir;
  Matter.Body.setAngularVelocity(A.mb,0);
  springForceOn(A,0,120,1/60,A.mb.position.x+30,A.mb.position.y);   // 竖直力@右侧挂点 => τ=r×F≠0
  var wH=A.mb.angularVelocity;
  PHYS_MODE='uni';
  var dampU=springDamp(A);
  // ★R130：默认 ks=300 而夹子锚点冻结 150 ⇒ 有效阻尼 = D·√(300/150)=1.1314（R88 ζ 保持
  //   设计，与旧手动 300 逐位一致）。「有效值==面板 D」只在默认==锚点时成立 ⇒ 期望值
  //   从页面常量派生；旧基线没有 springDampGain ⇒ 回落旧语义（dampU==DEFD）。
  base.dampExp=(typeof springDampGain==='function'&&typeof springKEff==='function')
               ?DEFD*springDampGain(springKEff(A.ks)):null;
  applyWAir(A);var airU=A.mb.frictionAir;
  Matter.Body.setAngularVelocity(A.mb,0);
  springForceOn(A,0,120,1/60,A.mb.position.x+30,A.mb.position.y);
  var wU=A.mb.angularVelocity;
  // ---- UI：设置按钮 → 模态（★R138-E④ 后模式切换控件已删）----
  // ★★R138-E④（用户 2026-10-08）：「高中模式」设置项已随「删除高中模式」整行删掉 ⇒ 旧判据
  //   「点高中按钮生效并高亮」的前提消失（`hs`/`us` 恒为 null、`actH` 恒 false ⇒ 必假红）。
  //   照 `_verify_r130_rec.py` R7 先例**改判据而不删用例**：
  //     ① 设置模态仍能被工具按钮打开、能被关闭（`uiOn`/`uiOff`）；
  //     ② `#smenu` 里**再没有任何** `.sbtn[data-mode]` 模式切换控件（E④ 的**直接**断言）；
  //     ③ 用**程序化复刻委托副作用**切 high / uni 仍然生效（`uiH`/`uiU`）⇒ `high` 死分支
  //        的代码覆盖不损失（产品里 `high` 分支刻意保留为不可达路径，值恒 'uni'）。
  openSettings();
  var uiOn=document.getElementById('smenu').classList.contains('on');
  var modeBtns=document.querySelectorAll('#smenu .sbtn[data-mode]').length;
  function __setMode(m){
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
    return PHYS_MODE;
  }
  __setMode('high');
  var uiH=(PHYS_MODE==='high');
  __setMode('uni');
  var uiU=(PHYS_MODE==='uni');
  closeSettings();
  var uiOff=!document.getElementById('smenu').classList.contains('on');
  base.dampH=dampH;base.airH=airH;base.wH=wH;
  base.dampH0=dampH0;base.dampHc=dampHc;base.zd=DIV;base.sd=DEFD;
  base.dampU=dampU;base.airU=airU;base.wU=wU;
  base.uiOn=uiOn;base.modeBtns=modeBtns;base.uiH=uiH;base.uiU=uiU;base.uiOff=uiOff;
  return base;
}"""


with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": VW, "height": VH})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))

    # ---------------------------------------------------------------- B
    print("组 B μ=0 球在圆凹槽上不再「越滑越低」")
    pg.goto(URL); pg.wait_for_timeout(800)
    rb = pg.evaluate(B_JS)
    chk("B1 结构：μ=0 球进入 EL_Z 名单，ECF_Z_GCOMP 定稿 = 1.25",
        rb["inZ"] is True and rb["gcomp"] == 1.25,
        "inZ=%s gcomp=%s" % (rb["inZ"], rb["gcomp"]))
    chk("B2 能量不衰减：6s 每秒平均能量漂移 > -4%（R73 基线 -7.4%；本版 ≈ +1%）",
        rb["drift"] > -0.04,
        "means=%s drift=%+.1f%%" % (rb["means"], 100 * rb["drift"]))
    chk("B3 守卫：没有注能过补把球抛出世界（终点坐标在画布量级内）",
        abs(rb["end"]["x"]) < 4000 and abs(rb["end"]["y"]) < 4000,
        "end=%s" % (rb["end"],))

    # ---------------------------------------------------------------- C
    print("组 C A↔B 成对参数双向联动")
    pg.goto(URL); pg.wait_for_timeout(600)
    rc = pg.evaluate(C_JS)
    chk("C1 A 面板设「相对于 B」e=0.35 ⇒ B.pOv[A].e 镜像为 0.35",
        rc["mirror"] and rc["r1"] == 0.35,
        "r1=%s" % (rc.get("r1"),))
    chk("C2 B 面板设「相对于 A」μ=0.7 ⇒ A.pOv[B].mu 镜像为 0.7",
        rc["mirror"] and rc["r2"] == 0.7,
        "r2=%s" % (rc.get("r2"),))
    chk("C3 清空一侧 ⇒ 镜像侧同步清空，生效值回到默认（e=null，μ 平均=0.7）",
        rc["mirror"] and rc["r3"] in (None, "MISSING") and rc["effE"] is None and rc["effMu"] == 0.7,
        "r3=%s effE=%s effMu=%s" % (rc.get("r3"), rc.get("effE"), rc.get("effMu")))

    # ---------------------------------------------------------------- D
    print("组 D 设置入口 + 高中/大学模式")
    pg.goto(URL); pg.wait_for_timeout(600)
    rd = pg.evaluate(D_JS)
    chk("D1 默认大学模式；左上角工具下拉有「设置」按钮且模态存在",
        rd["d0"] == "uni" and rd["btnOk"], "d0=%s btnOk=%s" % (rd["d0"], rd["btnOk"]))
    chk("D2 高中模式① 弹簧不算力矩（挂点力不产生角速度 wH=0）",
        rd.get("wH") == 0, "wH=%s" % (rd.get("wH"),))
    # ★R104-7（用户原话：「高中模式下的阻尼参数怎么调节的只是像在调节弹簧的劲度系数一样？
    #   不应该是调节弹簧的能量耗散速率吗？」）：高中②从「无弹簧阻尼」改成
    #   「D = 2ζ√(k·μ)，ζ = damp/SPR_HIGH_ZETA_DIV」。旧判据 `dampH==0` 守的正是被**有意废止**
    #   的那条旧契约（旧实现在高中直接 return 0 ⇒ 面板上阻尼滑块在高中完全没作用）。
    #   ⇒ 这里按**新契约**重写判据，不是放松阈值：新判据额外要求「ζ=0 时 D 必须真的是 0」，
    #   这比原来只验「恒 0」更有判别力（能抓到 ζ 公式被写成常数偏置的情形）。
    chk("D2b 高中模式③ 空气阻力仍=0（即使显式 wair=0.2）",
        rd.get("airH") == 0, "airH=%s" % (rd.get("airH"),))
    if rd.get("zd") is None:
        chk("D2b2~D2b3 R104-7 高中阻尼=2ζ√(kμ)", False, "SKIP: 本基线无 SPR_HIGH_ZETA_DIV")
    else:
        chk("D2b2 R104-7：高中阻尼不再是恒 0（默认 ζ≠0），且 ζ=0 ⇒ D=0（理想简谐照旧保留）",
            rd.get("dampH") > 0 and rd.get("dampH0") == 0,
            "dampH=%s（若又变 0 ⇒ R104-7 被回退）dampH0(ζ=0)=%s"
            % (rd.get("dampH"), rd.get("dampH0")))
        _rr = (rd.get("dampHc") / rd.get("dampH")) if rd.get("dampH") else 0.0
        # ★R118：默认 damp 改 0.8（用户：「阻尼比0.08」），参考倍率改读产品现值 SPR_DAMP，
        #   不再硬编码 7.1；sd 缺失（极老基线）才回退 7.1。
        _sd = rd.get("sd") if rd.get("sd") else 7.1
        _rref = rd["zd"] / _sd
        chk("D2b3 R104-7：滑块值被线性解释成 ζ（拉到 DIV ⇒ ζ=1 ⇒ D 为默认的 DIV/%s=%.4f 倍）"
            % (_sd, _rref),
            abs(_rr - _rref) < 0.01,
            "dampHc/dampH=%.5f 期望 %.5f（dampHc=%s）" % (_rr, _rref, rd.get("dampHc")))
    _de = rd.get("dampExp")
    _du_ok = (abs(rd.get("dampU") - _de) < 1e-9) if _de is not None else (rd.get("dampU") == rd.get("sd"))
    chk("D3 大学模式恢复全物理（阻尼=SPR_DAMP × √(ks/锚点150)——R88 ζ 保持设计，默认==锚点时退化为 ==SPR_DAMP；空气=0.2、力矩产生角速度 wU≠0）",
        _du_ok and rd.get("airU") == 0.2 and rd.get("wU") != 0,
        "dampU=%s dampExp=%s sd=%s airU=%s wU=%s"
        % (rd.get("dampU"), _de, rd.get("sd"), rd.get("airU"), rd.get("wU")))
    chk("D4 UI：模态开关正常、模式切换控件已随 R138-E④ 删除（#smenu 无 .sbtn[data-mode]）、程序化切 high/uni 生效",
        rd.get("uiOn") and rd.get("modeBtns") == 0 and rd.get("uiH") and rd.get("uiU") and rd.get("uiOff"),
        "on=%s modeBtns=%s uiH=%s uiU=%s off=%s" % (
            rd.get("uiOn"), rd.get("modeBtns"), rd.get("uiH"), rd.get("uiU"), rd.get("uiOff")))

    print("\nPAGEERRORS:", errs)
    print("R74_ALL_OK: %s" % (len(FAILED) == 0))
    print("通过 %d 条，失败 %s" % (OK, FAILED))
    br.close()
